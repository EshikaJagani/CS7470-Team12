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

print("Number of participants: ", len(p_code))
print("Participant_codes: ", p_code)

# Calculating the amount of users then storing the data in variables
# print(dev["device"].value_counts())
total_count = 6
android_count = 4
ios_count = 2

# print(ses.head())
# print(ses.columns.tolist())
# print(ses.shape)

# print(que.head())
# print(que.columns.tolist())
# print(que.shape)
