import os
import shutil
import subprocess
import math

def generate_toolpath(file_path):
    """Generates a shorter 3-track rectangle that FITS inside the 2mm mesh."""
    pts = []
    t = 0.0
    scan_speed, turnaround_time = 1.2, 0.0005
    tracks = [
        (0.0004, 0.0005, 0.0016, 0.0005), # Track 1: L to R (ends at 1.6mm)
        (0.0016, 0.0006, 0.0004, 0.0006), # Track 2: R to L
        (0.0004, 0.0007, 0.0016, 0.0007)  # Track 3: L to R
    ]
    for sx, sy, ex, ey in tracks:
        pts.append((t, sx, sy, 0.0007, 0))
        pts.append((t, sx, sy, 0.0007, 1))
        t += math.hypot(ex - sx, ey - sy) / scan_speed
        pts.append((t, ex, ey, 0.0007, 1))
        pts.append((t, ex, ey, 0.0007, 0))
        t += turnaround_time

    with open(file_path, 'w') as f:
        for p in pts:
            f.write(f"{p[0]:.6f} {p[1]:.6f} {p[2]:.6f} {p[3]:.6f} {p[4]}\n")

def generate_input_param(file_path, case_name, power, delt):
    """Writes the PHOENIX namelist using strict single lines to satisfy Fortran's parser."""
    config = f"""!-----geometrical parameters---------
1
2.0e-3
180
1
1
2.0e-3
100
1
2
0.5e-3  0.2e-3
10  40
-1.5  1

&process_parameters  alaspow=0, alaseta=0, alasrb=0.05e-3, alasfact=2/
&volumetric_parameters alaspowvol={power}, alasetavol=0.3512, sourcerad=31.71e-6, sourcedepth=109.63e-6/
&material_properties  dens=8440, denl=7640, viscos=0.007, tsolid=1563, tliquid=1623, tboiling=2650, hlatnt=290e3, acpa=0.2441,acpb=338.59, acpl=709.25, thconsa=0.0155, thconsb=5.0435, thconl=30.078, beta=5e-5, emiss=0.3, dgdtp=-3.8e-4/
&powder_properties layerheight=0.04e-3, pden=4330, pcpa=0.2508, pcpb=357.7, pthcona=0, pthconb=0.995/
&numerical_relax maxit=120, delt={delt}, timax=0.005, urfu=0.5, urfv=0.5, urfw=0.5, urfp=0.5, urfh=0.4 /
&boundary_conditions  htci=5, htcj=5, htck1=5, htckn=5, tempWest=293, tempEast=293, tempNorth=293, tempBottom=293, tempPreheat=293, tempAmb=293  /
&output_control outputintervel=999999, case_name='{case_name}', toolpath_file='./ToolFiles/path.crs', species_flag=0, predict_flag=1 /
&adaptive_mesh adaptive_flag=1, amr_local_half_x=0.8e-3, amr_local_half_y=2.0e-4, amr_dx_fine=10.0e-6, remesh_interval=10 /
&mechanical_params mechanical_flag=0, mech_interval=25, mech_output_interval=3, mech_mesh_ratio=2 /
"""
    with open(file_path, 'w') as f:
        f.write(config)

def main():
    powers = [200, 250, 300, 350]
    delts = [2e-5, 4e-5, 8e-5, 1.6e-4] 
    threads_per_job = 8 
    processes = []

    print("Architecting and launching 16 isolated parallel simulations...")
    job_idx = 0
    for p in powers:
        for d in delts:
            case_name = f"DOE_P{p}_D{d}"
            
            os.makedirs(case_name, exist_ok=True)
            
            if os.path.exists(f"{case_name}/inputfile"):
                shutil.rmtree(f"{case_name}/inputfile")
                
            if os.path.exists("inputfile"):
                shutil.copytree("inputfile", f"{case_name}/inputfile")
            else:
                os.makedirs(f"{case_name}/inputfile")
                
            os.makedirs(f"{case_name}/ToolFiles", exist_ok=True)
            os.makedirs(f"{case_name}/result", exist_ok=True)
            shutil.copy("cluster_main", f"{case_name}/cluster_main")

            generate_toolpath(f"{case_name}/ToolFiles/path.crs")
            generate_input_param(f"{case_name}/inputfile/input_param.txt", case_name, p, d)

            start_core = job_idx * threads_per_job
            end_core = start_core + (threads_per_job - 1)
            
            env = os.environ.copy()
            env["OMP_NUM_THREADS"] = str(threads_per_job)
            cmd = f"taskset -c {start_core}-{end_core} ./cluster_main"
            
            proc = subprocess.Popen(cmd, shell=True, cwd=case_name, env=env, stdout=subprocess.DEVNULL)
            processes.append(proc)
            
            print(f"Launched {case_name} on cores {start_core}-{end_core}")
            job_idx += 1

    for p in processes:
        p.wait()
        
    print("\nAll simulations completed!")

if __name__ == "__main__":
    main()