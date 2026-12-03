import os

import numpy as np
import pandas as pd

# CONSTANTS
RATE = 50
STEP_MS = 1000 // RATE      # step of 20ms
OWN_FOLDER = os.path.join('data', 'own')
SIGN = -1

ACC_COLUMNS = ['lx', 'ly', 'lz']
GYRO_COLUMNS = ['gx', 'gy', 'gz']


"""
Load recordings from local files, downloaded from remote app sample and Supabase server
"""
def load_recording(file_path : str):
    # file_path comes from recordings.csv, like P01/downstairs/1795973809640.csv
    # read the csv into a pandas dataframe
    # Reference: https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html
    path = os.path.join(OWN_FOLDER, 'files', file_path)
    data = pd.read_csv(path)

    # sort by time
    data = data.sort_values('time').reset_index(drop=True)

    # new evenly spaced times: first reading to last reading, every 20 ms
    first = data['time'].iloc[0]
    last = data['time'].iloc[-1]
    new_times = pd.DataFrame({'time': np.arange(first, last + 1e-9, STEP_MS, dtype=float)})

    data['time'] = data['time'].astype(float)

    # take the closest real reading with the direction set to "nearest"
    # Reference: https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html
    resampled = pd.merge_asof(
        new_times,
        data[['time'] + ACC_COLUMNS + GYRO_COLUMNS],
        on='time',
        direction='nearest',
    )

    return resampled


"""
Acceleration: m/s² -> g, with the sign flip
Reference: https://docs.python.org/3/library/math.html#math.radians
"""
def to_model_units(table):
    acc = SIGN * table[ACC_COLUMNS].values / 9.81
    gyro = np.radians(table[GYRO_COLUMNS].values)
    return acc, gyro
