import matplotlib.pyplot as plt

# Data
total_true_detections_high_performers = 69 + 90 + 75 + 78
total_trials_high_performers = 4 * 100
total_false_detections_high_performers = total_trials_high_performers - total_true_detections_high_performers

labels = [
    f'Successful Detections ({total_true_detections_high_performers})',
    f'Failed Detections ({total_false_detections_high_performers})'
]
sizes = [total_true_detections_high_performers, total_false_detections_high_performers]
colors = ['#f7c6c7', '#d88fa1']
explode = (0.04, 0)

# Font settings for general text
plt.rcParams.update({
    'font.size': 12,
    'font.family': 'DejaVu Sans',
    'text.color': '#333333'
})

# Create high-resolution figure
fig, ax = plt.subplots(figsize=(10, 10), dpi=200)
wedges, texts, autotexts = ax.pie(
    sizes,
    explode=explode,
    labels=None,
    colors=colors,
    autopct='%1.1f%%',
    shadow=True,
    startangle=135,
    wedgeprops={'edgecolor': 'white', 'linewidth': 1.2},
    pctdistance=0.80
)

# Style the percentage text on pie
for autotext in autotexts:
    autotext.set_color('#2f2f2f')
    autotext.set_fontsize(16)  # Bigger font for percentages
    autotext.set_fontname('DejaVu Serif')  # Different font for emphasis
    autotext.set_fontweight('bold')

# Title placed below the chart
fig.text(0.5, 0.03, 'Overall Detection Performance\nHigh-Performing Objects (Bottle, Scissors, Fork, Cup)',
         ha='center', va='center', fontsize=15, fontweight='semibold')

# Legend in top-right
ax.legend(
    wedges,
    labels,
    title="Detection Outcome",
    title_fontsize='13',
    loc="upper right",
    bbox_to_anchor=(1.3, 1),
    fontsize=12
)

ax.axis('equal')  # Keep pie chart circular
plt.tight_layout(rect=[0, 0.1, 0.85, 0.95])  # Space for legend and title
plt.show()
