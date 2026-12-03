import os

import pandas as pd

from features import FEATURE_NAMES, STEP_SIZE, WINDOW_SIZE, make_features
from own_data import OWN_FOLDER, load_recording, to_model_units

# 100 readings = 2 sec at 50 Hz, cut at both ends (phone going into / out of the pocket)
TRIM = 100

# MotionSense merges both still stand and sit into still
LABEL_MAP = {
    'walk': 'walk',
    'jog': 'jog',
    'upstairs': 'upstairs',
    'downstairs': 'downstairs',
    'still_stand': 'still',
    'still_sit': 'still',
}

OUTPUT_PATH = os.path.join('data', 'own_windows.csv')


"""
Read data/own/recordings.csv.
recordings = the recordings.csv table (one row per recording)
gives back a table with FEATURE_NAMES + label + person, one row per window
"""
def build_own_windows(recordings: pd.DataFrame):
    all_rows = []

    # For each row whose label is in LABEL_MAP:
    for _, rec in recordings.iterrows():
        if rec['label'] not in LABEL_MAP:
            continue
        label = LABEL_MAP[rec['label']]
        person = rec['participant_code']

        # a. load with load_recording, at 50 Hz
        table = load_recording(rec['file_path'])

        # b. drop the first and last 2 sec where the phone goes in and out of the participant's pocket
        table = table.iloc[TRIM : len(table) - TRIM].reset_index(drop=True)

        # c. g and radians per sec, same as MotionSense
        # Reference: https://github.com/mmalekzadeh/motion-sense
        acc, gyro = to_model_units(table)

        # d. same sliding window as prepare_data.py while only full windows are kept
        start = 0
        while start + WINDOW_SIZE <= len(table):
            features = make_features(acc[start : start + WINDOW_SIZE], gyro[start : start + WINDOW_SIZE])
            all_rows.append(features + [label, person])
            start = start + STEP_SIZE

    return pd.DataFrame(all_rows, columns=FEATURE_NAMES + ['label', 'person'])


"""
Program entrypoint.
"""
def main():
    recordings = pd.read_csv(os.path.join(OWN_FOLDER, 'recordings.csv'))

    table = build_own_windows(recordings)
    table.to_csv(OUTPUT_PATH, index=False)

    print('Windows made:', len(table))
    # one row per person, one column per label
    print(pd.crosstab(table['person'], table['label']))
    print('Saved', OUTPUT_PATH)


if __name__ == '__main__':
    main()
