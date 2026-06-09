import os
import shutil
import subprocess
import re
import numpy as np
import itertools
import time

BATCH_SIZE = 10 
TOTAL_RUNS = 100

def create_case(power, speed, case_name):
    os.makedirs(case_name, exist_ok=True)
    
    dest_inputfile = f"{case_name}/inputfile"
    if os.path.exists(dest_inputfile):
        shutil.rmtree(dest_inputfile)
        
    if os.path.exists("inputfile"):
        shutil.copytree("inputfile", dest_inputfile)
    else:
        os.makedirs(dest_inputfile, exist_ok=True)
        
    os.makedirs(f"{case_name}/ToolFiles", exist_ok=True)
    os.makedirs(f"{case_name}/result", exist_ok=True)
    
    # Synchronous copy to prevent Linux file locks
    if os.path.exists("cluster_main"):
        shutil.copy("cluster_main", f"{case_name}/cluster_main")
        os.chmod(f"{case_name}/cluster_main", 0o755)
    
    cmd = f"cd ToolFiles && python3 toolpath_generator_rectangle.py --start_x 0.0005 --start_y 0.0005 --start_z 0.0006975 --size_x 0.003 --size_y 0.003 --scan_axis x --bidirectional --hatch_spacing 0.0001 --scan_speed {speed:.2f} --turnaround_time 0.0005 --rotation_angle 0 --output ../{case_name}/ToolFiles/path.crs"
    subprocess.run(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    input_path = f"{case_name}/inputfile/input_param.txt"
    with open(input_path, 'r') as file:
        content = file.read()
    
    # Standard numerical parameters
    content = re.sub(r'alaspowvol\s*=\s*[\d\.]+', f'alaspowvol={power:.1f}', content)
    content = re.sub(r'delt\s*=\s*[\d\.e\-]+', 'delt=2e-05', content)
    content = re.sub(r'timax\s*=\s*[\d\.]+', 'timax=0.005', content)
    content = re.sub(r"toolpath_file\s*=\s*['\"].*?['\"]", "toolpath_file='./ToolFiles/path.crs'", content)
    
    # Turn off VTK outputs to save disk space, turn off predict_flag to prevent cold-run crashes
    content = re.sub(r'outputintervel\s*=\s*\d+', 'outputintervel=999999', content)
    content = re.sub(r'predict_flag\s*=\s*\d+', 'predict_flag=0', content)

    with open(input_path, 'w') as file:
        file.write(content)

    return case_name

def main():
    powers = np.linspace(150, 375, 10)
    speeds = np.linspace(0.4, 1.2, 10)
    
    parameter_matrix = list(itertools.product(powers, speeds))

    print(f"Building {TOTAL_RUNS}-Run Dataset Grid...")
    
    for batch_start in range(0, TOTAL_RUNS, BATCH_SIZE):
        batch_pairs = parameter_matrix[batch_start:batch_start + BATCH_SIZE]
        batch_num = (batch_start // BATCH_SIZE) + 1
        
        print(f"\n==================================================")
        print(f" STARTING BATCH {batch_num} OF {TOTAL_RUNS // BATCH_SIZE}")
        print(f"==================================================")
        
        active_cases = []
        
        for power, speed in batch_pairs:
            case_name = f"DOE_P{power:.0f}_V{speed:.2f}".replace('.', 'p')
            active_cases.append(case_name)
            create_case(power, speed, case_name)
            
            print(f"Launching {case_name}...")
            cmd = f"cd {case_name} && bash ../run.sh {case_name} 8 &"
            subprocess.run(cmd, shell=True)

        print("\nWaiting for all simulations to converge...")
        while True:
            out = subprocess.run("pgrep cluster_main", shell=True, stdout=subprocess.PIPE, universal_newlines=True)
            if not out.stdout.strip():
                break
            time.sleep(15)
            
        print("\nBatch compute finished. Executing aggregation and cleanup...")
        
        # Aggregate the data immediately
        subprocess.run("python3 compile_results.py", shell=True)
        
        # Unconditional cleanup to guarantee disk space is reclaimed
        for case in active_cases:
            shutil.rmtree(case, ignore_errors=True)
            
        print(f"Batch {batch_num} cleaned. Disk space reclaimed.")

if __name__ == "__main__":
    main()