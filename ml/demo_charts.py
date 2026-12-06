# saving this file here for creating charts, plots etc for the final demo slides
# need to run these commands before running this file:
# python download_recordings.py
# python prepare_data.py
# python prepare_own_data.py
# then run python demo_charts.py


# chart 1 is for demo_per_activity_f1.png: f1 per activity, MotionSense vs our phones
# chart 2 is for demo_ab_results.png: hand mode A vs B, 1 grey line per player + median in blue

# ref1: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.LeaveOneGroupOut.html
# ref2: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html
# ref3: https://matplotlib.org/stable/gallery/lines_bars_and_markers/barh.html


import os

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict

from features import FEATURE_NAMES

BLUE = '#257de0'
ORANGE = '#f47230'
GREY = '#9c9c9c'
ACTIVITIES = ['still', 'walk', 'jog', 'upstairs', 'downstairs']

plt.rcParams.update({'font.size': 14, 'axes.spines.top': False, 'axes.spines.right': False})
os.makedirs('figures', exist_ok=True)


# chart 1: f1 per activity, MotionSense (leave one person out) vs our phones (deployed model)
ms = pd.read_csv('data/windows.csv')
rf = RandomForestClassifier(n_estimators=100, min_samples_leaf=5, random_state=0, n_jobs=-1)
ms_pred = cross_val_predict(rf, ms[FEATURE_NAMES], ms['label'], groups=ms['person'], cv=LeaveOneGroupOut())
ms_f1 = f1_score(ms['label'], ms_pred, labels=ACTIVITIES, average=None)

info = joblib.load('../backend/models/activity_model.pkl')
own = pd.read_csv('data/own_windows.csv')
own_pred = info['model'].predict(own[info['feature_names']].values)
own_f1 = f1_score(own['label'], own_pred, labels=ACTIVITIES, average=None)

fig, ax = plt.subplots(figsize=(11, 6))
y = np.arange(len(ACTIVITIES))[::-1]
ax.barh(y + 0.2, ms_f1, height=0.36, color=BLUE, label='MotionSense (unseen people)')
ax.barh(y - 0.2, own_f1, height=0.36, color=ORANGE, label='Our phones (20 people)')
for i in range(len(ACTIVITIES)):
    ax.text(ms_f1[i] + 0.01, y[i] + 0.2, f'{ms_f1[i]:.2f}', va='center')
    ax.text(own_f1[i] + 0.01, y[i] - 0.2, f'{own_f1[i]:.2f}', va='center')
ax.set_yticks(y)
ax.set_yticklabels(ACTIVITIES)
ax.set_xlim(0, 1.08)
ax.set_xlabel('F1 score (1 = perfect)')
ax.set_title(f"Same model, new phones: macro F1 {f1_score(ms['label'], ms_pred, average='macro'):.3f}"
             f" → {f1_score(own['label'], own_pred, average='macro'):.3f}", loc='left', pad=40)
ax.legend(loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2, frameon=False)
fig.tight_layout()
fig.savefig('figures/demo_per_activity_f1.png', dpi=200, transparent=True)


# chart 2: hand mode A vs B (study players, phone controls, first A ride n first B ride only)
rides = pd.read_csv('data/study/game_sessions.csv')
rides = rides[rides['participant_code'].str.startswith('S') & (rides['mode'] == 'hand') & (rides['controls'] == 'phone')]
rides = rides.sort_values('created_at').groupby(['participant_code', 'feedback']).head(1)
rides['false_per_min'] = rides['false_triggers'] / (rides['total_seconds'] / 60)

surveys = pd.read_csv('data/study/questionnaires.csv')
surveys = surveys[surveys['participant_code'].str.startswith('S') & (surveys['mode'] == 'hand')]

panels = [(rides, 'total_seconds', 'Time to finish (s)'),
          (rides, 'false_per_min', 'False triggers / min'),
          (surveys, 'sus_score', 'SUS usability (0–100)'),
          (surveys, 'tlx_score', 'NASA-TLX workload (0–100)')]

fig, axes = plt.subplots(1, 4, figsize=(16, 5.5))
for ax, (data, column, title) in zip(axes, panels):
    # 1 row per player, A n B side by side, only players who did both
    table = data.pivot_table(index='participant_code', columns='feedback', values=column)
    table = table[['continuous', 'success_only']].dropna()
    for _, row in table.iterrows():
        ax.plot([0, 1], [row['continuous'], row['success_only']], color=GREY, alpha=0.6)
    medians = [table['continuous'].median(), table['success_only'].median()]
    ax.plot([0, 1], medians, color=BLUE, linewidth=3, marker='o', markersize=10)
    ax.text(-0.08, medians[0], f'{medians[0]:.1f}', ha='right', va='center')
    ax.text(1.08, medians[1], f'{medians[1]:.1f}', ha='left', va='center')
    p = wilcoxon(table['continuous'], table['success_only']).pvalue
    ax.set_title(f'{title}\nn = {len(table)} · p = {p:.2f}', fontsize=13)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(['A\ncontinuous', 'B\nsuccess only'])
    ax.set_xlim(-0.45, 1.45)

fig.suptitle('Hand mode: feedback A vs B (grey = one player, blue = median)', x=0.01, ha='left')
fig.tight_layout()
fig.savefig('figures/demo_ab_results.png', dpi=200, transparent=True)