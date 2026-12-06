import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import json
import os

from scipy.stats import wilcoxon

# Simple empty check for csv to prevent crashing
# When reading the csv, the select only calls 1000 rows, we only have at most ~350 so no problems
def load_csv(path):
    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()

# Filter the data to only include study participants who have an S code
def filter(data):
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

    table = data.pivot_table(
        index="participant_code",
        columns="feedback",
        values=measurement,
        aggfunc="mean"
    )

    return table

# Reusable function to analyze the Wilcoxon test measurements
def analyze_measurement(table, name):

    if table.empty:
        return None

    a = table["continuous"]
    b = table["success_only"]

    differences = b - a

    p_value = np.nan

    # At least two participants must have a difference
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

# Sessions
ses = load_csv("data/study/game_sessions.csv")
ses = filter(ses)

#Questionnaires
que = load_csv("data/study/questionnaires.csv")
que = filter(que)

# Recordings
rec = load_csv("data/own/recordings.csv")
rec = filter(rec)

# Goes through sessions and questionnaire to find unique participants
p_code = sorted(
    set(que.get("participant_code", []))
    | set(ses.get("participant_code", []))
)

# Perhaps the check is not needed, but safety
# Code to count how many people are using iOS and Android
if not ses.empty:
    dev = ses[
        ["participant_code", "device"]
    ].dropna().copy()

    dev["device"] = dev["device"].str.strip().str.lower()

    dev = dev.drop_duplicates(
        subset="participant_code"
    )

# print("Number of participants: ", len(p_code))
# print("Participant_codes: ", p_code)

# Calculating the amount of users then storing the data in variables
# print(dev["device"].value_counts())
TOTAL_COUNT = 22
ANDROID_COUNT = 4
IOS_COUNT = 10

hand_ses = ses[
    (ses["mode"] == "hand") &
    (ses["controls"] == "phone")
].copy()

# hand_que = que.copy()
if not que.empty:
    hand_que = que[
        (que["mode"] == "hand")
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
).dropna()

false_trigger_table = create_paired_table(
    hand_ses, "false_triggers_per_min"
).dropna()

sus_table = create_paired_table(
    hand_que, "sus_score"
).dropna()

tlx_table = create_paired_table(
    hand_que, "tlx_score"
).dropna()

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



