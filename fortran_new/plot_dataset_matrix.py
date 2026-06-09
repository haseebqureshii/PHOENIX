import pandas as pd
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv('ml_dataset_compiled.csv')
df.columns = df.columns.str.strip()
matrix_data = df.pivot(index='Power_W', columns='Speed_ms', values='Total_Porosity_Pct')
matrix_data = matrix_data.sort_index(ascending=False)

# Pure Matplotlib Heatmap (No seaborn dependency)
plt.figure(figsize=(10, 8))
plt.imshow(matrix_data, cmap='YlOrRd', interpolation='nearest', aspect='auto')
plt.colorbar(label='Total Porosity (%)')
plt.title('HPC Dataset Map: Porosity vs Parameters')
plt.xlabel('Scan Speed (m/s)')
plt.ylabel('Laser Power (W)')

# Add ticks manually
plt.xticks(ticks=range(len(matrix_data.columns)), labels=matrix_data.columns, rotation=45)
plt.yticks(ticks=range(len(matrix_data.index)), labels=matrix_data.index)

plt.tight_layout()
plt.savefig('ml_dataset_processing_window.png')
print("Successfully generated dataset map using pure Matplotlib.")