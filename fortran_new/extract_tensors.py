import os
import glob
import numpy as np
import meshio

def extract_tensors():
    out_dir = "ml_dataset_tensors"
    os.makedirs(out_dir, exist_ok=True)

    doe_folders = [f for f in os.listdir('.') if f.startswith('DOE_P') and os.path.isdir(f)]

    if not doe_folders:
        print("No DOE folders found for extraction.")
        return

    print(f"Extracting VTK data from {len(doe_folders)} folders using meshio...")
    success_count = 0

    for folder in doe_folders:
        vtk_dir = os.path.join(folder, "result", folder)
        
        if not os.path.exists(vtk_dir):
            continue
            
        vtk_files = sorted(glob.glob(os.path.join(vtk_dir, "*.vtk")))
        if not vtk_files:
            continue
            
        temp_series = []
        
        for vtk_file in vtk_files:
            try:
                # Meshio strictly reads the data arrays without attempting to render
                mesh = meshio.read(vtk_file)
                
                # Check point data first, fallback to cell data
                T = mesh.point_data.get('Temperature')
                if T is None:
                    T = mesh.cell_data.get('Temperature')
                
                if T is not None:
                    temp_series.append(T)
            except Exception as e:
                print(f"Error reading {vtk_file}: {e}")
        
        if temp_series:
            tensor_data = np.stack(temp_series)
            save_path = os.path.join(out_dir, f"{folder}_tensor.npz")
            np.savez_compressed(save_path, temperature=tensor_data)
            print(f"Saved compressed tensor: {save_path}")
            success_count += 1

    # Return system exit code 1 if it completely failed, which triggers the safety lock
    if success_count == 0:
        exit(1)

if __name__ == "__main__":
    extract_tensors()