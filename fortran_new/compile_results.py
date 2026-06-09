import os
import re
import csv

def parse_report_file(file_path):
    metrics = {
        "Total_Porosity_Pct": "0.0",
        "LOF_Porosity_Pct": "0.0",
        "Keyhole_Porosity_Pct": "0.0"
    }
    with open(file_path, 'r') as f:
        content = f.read()
        
    total_match = re.search(r"Defect fraction:\s*([\d\.]+)\s*%", content)
    lof_match = re.search(r"Lack-of-fusion fraction:\s*([\d\.]+)\s*%", content)
    key_match = re.search(r"Keyhole porosity fraction:\s*([\d\.]+)\s*%", content)
    
    if total_match: metrics["Total_Porosity_Pct"] = total_match.group(1)
    if lof_match:   metrics["LOF_Porosity_Pct"] = lof_match.group(1)
    if key_match:   metrics["Keyhole_Porosity_Pct"] = key_match.group(1)
        
    return metrics

def main():
    csv_file = 'ml_dataset_compiled.csv'
    
    # Check if file exists so we only write the header once
    file_exists = os.path.isfile(csv_file)
    
    # Open in APPEND mode ('a') so batches stack up safely
    with open(csv_file, 'a', newline='') as f:
        writer = csv.writer(f)
        
        if not file_exists:
            writer.writerow(["Folder", "Power_W", "Speed_ms", "Total_Porosity_Pct", "LOF_Porosity_Pct", "Keyhole_Porosity_Pct"])
        
        count = 0
        for folder_name in os.listdir('.'):
            # Only process valid DOE folders in the current batch
            if not folder_name.startswith('DOE_P') or not os.path.isdir(folder_name):
                continue
            
            # Dynamically extract Power and Speed from the new folder format
            try:
                parts = folder_name.split('_')
                power = parts[1].replace('P', '')
                speed = parts[2].replace('V', '').replace('p', '.')
            except Exception:
                continue
                
            nested_result_dir = os.path.join(folder_name, "result", folder_name)
            report_files = [f for f in os.listdir(nested_result_dir) if f.endswith("_defect_report.txt")] if os.path.exists(nested_result_dir) else []
            
            if report_files:
                report_path = os.path.join(nested_result_dir, report_files[0])
                metrics = parse_report_file(report_path)
                writer.writerow([
                    folder_name, power, speed, 
                    metrics["Total_Porosity_Pct"], 
                    metrics["LOF_Porosity_Pct"], 
                    metrics["Keyhole_Porosity_Pct"]
                ])
            else:
                writer.writerow([folder_name, power, speed, "CRASHED/NO_OUTPUT", "", ""])
            
            count += 1
            
    print(f"Compilation Complete! Successfully parsed {count} folders into '{csv_file}'.")

if __name__ == "__main__":
    main()