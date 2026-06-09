import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# 1. Load the compiled dataset
try:
    df = pd.read_csv('doe_compiled_results.csv')
except FileNotFoundError:
    print("Error: 'doe_compiled_results.csv' not found. Run compile_results.py first.")
    exit()

# Clean up any whitespace in column names
df.columns = df.columns.str.strip()

# Convert Delt_s to numeric to ensure proper sorting on the X-axis
df['Delt_s'] = pd.to_numeric(df['Delt_s'], errors='coerce')
df['Keyhole_Porosity_Pct'] = pd.to_numeric(df['Keyhole_Porosity_Pct'], errors='coerce')

# Filter out the anomalous D0.00016 case which mathematically broke the physics
df_clean = df[df['Delt_s'] < 0.0001].copy()

# Sort by time step size for clean line plotting
df_clean = df_clean.sort_values(by='Delt_s')

# 2. Setup Plot
plt.style.use('default')
fig, ax = plt.subplots(figsize=(8, 5), dpi=150)

# Group by Power and plot individual lines
colors = {200: '#1f77b4', 250: '#2ca02c', 300: '#ff7f0e', 350: '#d62728'}
markers = {200: 'o', 250: 's', 300: '^', 350: 'd'}

for power, group in df_clean.groupby('Power_W'):
    ax.plot(
        group['Delt_s'], 
        group['Keyhole_Porosity_Pct'], 
        label=f'Laser Power: {power}W',
        color=colors.get(power, '#7f7f7f'),
        marker=markers.get(power, 'x'),
        linewidth=2, 
        markersize=6
    )

# 3. Refine Labels & Aesthetics
ax.set_title('Impact of Numerical Time-Step Size ($\Delta t$) on Keyhole Porosity Prediction', fontsize=12, fontweight='bold', pad=15)
ax.set_xlabel('Time-Step Size $\Delta t$ (seconds)', fontsize=10, labelpad=10)
ax.set_ylabel('Predicted Keyhole Porosity (%)', fontsize=10, labelpad=10)

# Format X-axis to scientific notation naturally
ax.ticklabel_format(axis='x', style='sci', scilimits=(0,0))

ax.legend(frameon=True, facecolor='white', edgecolor='none', fontsize=9)
ax.set_ylim(bottom=-0.02)

plt.tight_layout()
plt.savefig('keyhole_porosity_vs_timestep.png', bbox_inches='tight')
print("Successfully generated trend plot: 'keyhole_porosity_vs_timestep.png'")