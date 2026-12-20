import os
from os.path import join as pjoin
import sys
import pandas as pd

def checkSysPathAndAppend(path, stepBack = 0):
    if stepBack > 0:
        for istep in range(stepBack):
            if istep == 0:
                pathStepBack = path
            pathStepBack, filename = os.path.split(pathStepBack)
    else:
        pathStepBack = path

    if not pathStepBack in sys.path:
        sys.path.append(pathStepBack)

    return pathStepBack

folderFile, filename = os.path.split(os.path.realpath(__file__))
FOLDER_PROJECT = checkSysPathAndAppend(folderFile, 2)
FOLDER_LANDING = pjoin(FOLDER_PROJECT, 'data', 'ggsheet', 'landing')

import lib.DataProcessing as mylib

'''
Stop before any balance is changed if a synced name is not in user_code.csv.
A new player and a typo look the same here, so a person has to decide which it is.
'''

df_user_code = pd.read_csv(pjoin(FOLDER_PROJECT, 'data', 'user_id', 'user_code.csv'))

def find_unknown(log_type, index_col, list_known):
    list_unknown = []
    list_dir, _, list_name = mylib.findFile(pjoin(FOLDER_LANDING, log_type), '*.csv', 0)
    for path_file, filename in zip(list_dir, list_name):
        df_log = pd.read_csv(path_file)
        for _, row in df_log.iterrows():
            name = row.iloc[index_col]
            if name not in list_known:
                name_show = '(blank)' if pd.isna(name) else name
                list_unknown.append(f'  {log_type}/{filename}  {row.iloc[0]}  {name_show}')

    return list_unknown

# player log: timestamp, player_code
# payment log: timestamp, path_slip, payment, name
list_unknown = find_unknown('player', 1, df_user_code['player_code'].to_list())
list_unknown += find_unknown('payment', 3, df_user_code['name_on_form'].to_list())

if len(list_unknown) > 0:
    sys.exit('\n'.join([
        '',
        'STOP: these names are not in user_code.csv (no balance was changed)',
        *list_unknown,
        '',
        'new player > add a line to data/user_id/user_code.csv',
        'typo       > correct the name in the file above, in data/ggsheet/landing',
        'then run: python src/main.py local',
        ''
    ]))

print(f"[Done] {sys.argv[0]}")
