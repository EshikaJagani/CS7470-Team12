# Made by Rohan

# Analyze MotionQuest user sensor data by comparing continuous and 
# success-only feedback in hand mode using paired measurements
# descriptive statistics, and the Wilcoxon signed-rank test

# References:
# https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html
# https://pandas.pydata.org/docs/reference/api/pandas.pivot_table.html

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

from scipy.stats import wilcoxon

# Simple empty check for csv to prevent crashing
# When reading the csv, the select only calls 1000 rows, we only have at most ~350 so no problems
def load_csv(path):
    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()

# keep_study_players the data to only include study participants who have an S code
def keep_study_players(data):
    if data.empty:
        return data.copy()

    return data[
        data["participant_code"].str.startswith("S", na=False)
    ]


# Contstant conditions for the pivot table
CONDITIONS = ["continuous", "success_only"]

# Reusable function to create pivot tables
def create_paired_table(data, measurement):

    if data.empty:
        return pd.DataFrame(columns=CONDITIONS)

    data = data.copy()

    data[measurement] = pd.to_numeric(
        data[measurement], errors="coerce"
    )

    data[measurement] = data[measurement].replace(
        [np.inf, -np.inf], np.nan
    )

    table = data.pivot_table(
        index="participant_code",
        columns="feedback",
        values=measurement,
        aggfunc="mean"
    )

    # Check that both feedback conditions exist
    if not all(
        condition in table.columns
        for condition in CONDITIONS
    ):
        print(f"Skipping {measurement}: missing A or B data")

        return pd.DataFrame(columns=CONDITIONS)

    table = table.reindex(columns=CONDITIONS)

    # Remove participants without both conditions
    table = table.dropna()

    return table

# Reusable function to analyze the Wilcoxon test measurements
def analyze_measurement(table, name):

    # Check whether both conditions exist
    if not all(
        condition in table.columns
        for condition in CONDITIONS
    ):
        print(f"Skipping {name}: missing feedback condition")
        return None

    # Check whether complete participant pairs exist
    table = table[CONDITIONS].dropna()

    if table.empty:
        print(f"Skipping {name}: no complete participant pairs")
        return None

    a = table["continuous"]
    b = table["success_only"]

    differences = b - a

    p_value = np.nan

    if (differences != 0).sum() >= 2:
        result = wilcoxon(a, b)
        p_value = result.pvalue

    return {
        "Measurement": name,
        "A Mean": a.mean(),
        "A SD": a.std(),
        "B Mean": b.mean(),
        "B SD": b.std(),
        "Participants": len(table),
        "p-value": p_value
    }

# Function to plot charts using matplotlib
def plot_measurement(ax, table, title):

    ax.set_title(title)
    ax.set_xticks([0, 1])

    ax.set_xticklabels([
        "A - continuous",
        "B - success only"
    ])

    ax.set_xlim(-0.2, 1.2)
    ax.grid(axis="y", alpha=0.2)

    # Check for missing conditions or insufficient data
    if (
        table.empty or
        not all(c in table.columns for c in CONDITIONS)
    ):
        ax.text(
            0.5, 0.5,
            "Not enough paired data",
            transform=ax.transAxes,
            ha="center"
        )
        return

    table = table[CONDITIONS].dropna()

    if table.empty:
        ax.text(
            0.5, 0.5,
            "Not enough paired data",
            transform=ax.transAxes,
            ha="center"
        )
        return

    # Individual participant lines
    for _, row in table.iterrows():

        ax.plot(
            [0, 1],
            [
                row["continuous"],
                row["success_only"]
            ],
            color="grey",
            alpha=0.6,
            marker="o"
        )

    # Average line
    ax.plot(
        [0, 1],
        [
            table["continuous"].mean(),
            table["success_only"].mean()
        ],
        color="#f2b544",
        linewidth=3,
        marker="o",
        label="Mean"
    )

    ax.legend()

# Sessions
ses = load_csv("data/study/game_sessions.csv")
ses = keep_study_players(ses)

#Questionnaires
que = load_csv("data/study/questionnaires.csv")
que = keep_study_players(que)

# print("Number of participants: ", len(p_code))
# print("Participant_codes: ", p_code)

# Calculating the amount of users then storing the data in variables
participant_codes = sorted(
    set(ses.get("participant_code", [])) |
    set(que.get("participant_code", []))
)

TOTAL_COUNT = len(participant_codes)

# print("Total participants:", TOTAL_COUNT)

device_frames = []

for data in [ses, que]:
    if {"participant_code", "device"}.issubset(data.columns):
        device_frames.append(
            data[["participant_code", "device"]]
        )

if device_frames:
    devices = pd.concat(device_frames, ignore_index=True)

    devices = devices.dropna(subset=["device"])

    devices["device"] = (
        devices["device"].str.strip().str.lower()
    )

    device_types = (
        devices.groupby("participant_code")["device"]
        .agg(set)
    )

    ANDROID_COUNT = sum(
        values == {"android"} for values in device_types
    )

    IOS_COUNT = sum(
        values == {"ios"} for values in device_types
    )

    OTHER_COUNT = TOTAL_COUNT - ANDROID_COUNT - IOS_COUNT

    # print("Android participants:", ANDROID_COUNT)
    # print("iOS participants:", IOS_COUNT)
    # print("Unknown or mixed OS:", OTHER_COUNT)

else:
    print("Operating system information unavailable.")

hand_ses = ses.copy()
hand_que = que.copy()

if not ses.empty:
    hand_ses = ses[
        (ses["mode"] == "hand") &
        (ses["controls"] == "phone")
    ].copy()

if not que.empty:
    hand_que = que[
        que["mode"] == "hand"
    ].copy()

if not hand_ses.empty:
    hand_ses["total_seconds"] = pd.to_numeric(
        hand_ses["total_seconds"], errors="coerce"
    )

    hand_ses["false_triggers"] = pd.to_numeric(
        hand_ses["false_triggers"], errors="coerce"
    )

    # Prevents divide by 0 error
    duration = hand_ses["total_seconds"].where(
        hand_ses["total_seconds"] > 0
    )

    hand_ses["false_triggers_per_min"] = (
        hand_ses["false_triggers"] / (duration / 60)
    )

# print(hand_ses.head())
# print(hand_ses.columns.to_list())
# print(hand_ses.shape)

time_table = create_paired_table(
    hand_ses, "total_seconds"
)

false_trigger_table = create_paired_table(
    hand_ses, "false_triggers_per_min"
)

sus_table = create_paired_table(
    hand_que, "sus_score"
)

tlx_table = create_paired_table(
    hand_que, "tlx_score"
)

# print(time_table.to_string())           
# print(time_table.columns.to_list())
# print(time_table.shape)            

# Using the Wilcoxon paired test to test the results and print them out
results = [
    analyze_measurement(time_table, "Total seconds"),

    analyze_measurement(
        false_trigger_table, "False triggers/min"
    ),

    analyze_measurement(sus_table, "SUS"),

    analyze_measurement(tlx_table, "NASA-TLX")
]

results = [
    result for result in results
    if result is not None
]

summary = pd.DataFrame(results)

print("\nHand-mode A vs B results:")
print(summary.round(3).to_string(index=False))


# ---------------------------------------------
# Starting pocket mode sessions analysis here
# ---------------------------------------------

print("\nPocket-mode results:")

pocket_sessions = ses[
    ses["mode"] == "pocket"
].copy() if not ses.empty else ses.copy()

# print("Number of pocket sessions:", len(pocket_sessions))

if pocket_sessions.empty:
    print("Not enough pocket sessions yet.")
else:
    print("Pocket-mode analysis not yet performed.")


# ---------------------------------------------
# Code to actually plot the charts
# ---------------------------------------------

fig, axes = plt.subplots(
    1, 3, figsize=(15, 5)
)

plot_measurement(
    axes[0],
    false_trigger_table,
    "False triggers per minute"
)

plot_measurement(
    axes[1],
    sus_table,
    "System Usability Scale"
)

plot_measurement(
    axes[2],
    tlx_table,
    "NASA-TLX"
)

axes[0].set_ylabel("Triggers per minute")
axes[1].set_ylabel("SUS score")
axes[2].set_ylabel("NASA-TLX score")

axes[0].set_ylim(bottom=0)
axes[1].set_ylim(0, 100)

fig.suptitle("MotionQuest Hand-Mode User Study")

plt.tight_layout()

os.makedirs("figures", exist_ok=True)

plt.savefig(
    "figures/user_study.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print("\nSaved figures/user_study.png")
