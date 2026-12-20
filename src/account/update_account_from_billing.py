import os
from os.path import join as pjoin
import sys
import math
import pandas as pd
import subprocess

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
FOLDER_DATA = pjoin(FOLDER_PROJECT, 'data')
FOLDER_SPLITDAY = pjoin(FOLDER_DATA, 'split_day')

import lib.DataProcessing as wedolib

year = '2026'
# update: update from current 
# rewrite: re write histroty from the first file 
MODE = "update" #
# FOLDER_BADMINTON_ONEDRIVE = os.path.join(r'C:\Users\Panna\OneDrive\Projects\badminton-payment')

# load daily player checklist
if MODE == "update":
    folder_player_checker = os.path.join(FOLDER_SPLITDAY, 'player_excel', year)
    folder_player_checked = os.path.join(FOLDER_DATA, 'checked', 'player_excel', year)
    wedolib.isFolderExist(folder_player_checked)

elif MODE == "rewrite":
    raise ValueError("mode rewrite is under maintainence !")
    # folder_player_checker = os.path.join(FOLDER_PROJECT, 'data', 'checked', 'player')
    # folder_account_date = os.path.join(FOLDER_PROJECT, 'account', 'by_date')
    # list_dir, list_folder, list_file = wedolib.findFile(folder_account_date, '*.csv', 0)
    # for path_delete in list_dir:
    #     os.remove(path_delete)

    # folder_account_player = os.path.join(FOLDER_PROJECT, 'account', 'by_player')
    # list_dir, list_folder, list_file = wedolib.findFile(folder_account_player, '*.csv', -1)
    # for path_delete in list_dir:
    #     os.remove(path_delete)

PATH_USER_CODE = pjoin(FOLDER_PROJECT, 'data', 'user_id', 'user_code.csv')
df_user_code = pd.read_csv(PATH_USER_CODE)
df_user_code.set_index('player_code', inplace=True)

list_dir, list_folder, list_file = wedolib.findFile(folder_player_checker, '*.xlsx')
list_dir.sort()
list_folder.sort()
list_file.sort()
n_file = len(list_file)

# check every player code before billing anyone: stopping halfway through a day
# would bill the first players again on the next run
list_unknown_player = []
for path_file_listplayer in list_dir:
    dfPlayerCheck = pd.read_excel(path_file_listplayer)
    for player_code in dfPlayerCheck['player_code'].unique():
        if player_code not in df_user_code.index:
            list_unknown_player.append(f'{os.path.basename(path_file_listplayer)}: {player_code}')
if len(list_unknown_player) > 0:
    raise ValueError('player_code not found in user_code.csv, no one was billed:\n' + '\n'.join(list_unknown_player))

if n_file > 0:
    # sort by date
    for ifile in range(n_file):
        folder_file = list_folder[ifile]
        path_file_listplayer = list_dir[ifile]
        filename_listplayer = list_file[ifile]
        date_log = filename_listplayer.split('_')[0]
        dfPlayerCome = pd.read_excel(path_file_listplayer)

        # player come
        list_playercode_come = list(dfPlayerCome['player_code'].unique())
        n_player = dfPlayerCome.shape[0]
        price_per_player = dfPlayerCome.iloc[0]['price_per_player']
        price_per_player = math.ceil(price_per_player)

        dictNewPlayer = {
            'team': [],
            'player_name': [],
            'player_code': [],
            'balance': []
        }
        for iplayer in range(n_player):
            is_play = dfPlayerCome.iloc[iplayer]['is_play']
            player_code = dfPlayerCome.iloc[iplayer]['player_code']
            player_bill = dfPlayerCome.iloc[iplayer]['bill']
            player_bill = math.ceil(player_bill)
            player_pay = dfPlayerCome.iloc[iplayer]['payment']

            player_team = df_user_code.loc[player_code, "team"]
            player_name = df_user_code.loc[player_code, "name"]

            print(f'day {ifile+1}/{n_file}  player {iplayer+1}/{n_player} {date_log} {player_code}')

            # # load balance
            # if MODE == "update" or (MODE == "rewrite" and ifile > 0):
            #     path_lasted_balance = os.path.join(FOLDER_PROJECT, 'account', 'wedo_badminton_balance.csv')

            # elif MODE == "rewrite":  
            #     path_lasted_balance = os.path.join(FOLDER_PROJECT, 'account', 'initial', 'account_balance_init.csv')

            # dfBalance = pd.read_csv(path_lasted_balance)
            # list_playercode_balance = list(dfBalance['player_code'].unique())
            # dfBalancePlayer = dfBalance.copy()
            # dfBalancePlayer['player_index'] = dfBalancePlayer['player_code']
            # dfBalancePlayer.set_index('player_index', inplace=True)

            filename_balance = f'balance_{player_team}_{player_name}.csv'
            folder_balance = os.path.join(FOLDER_PROJECT, 'account', 'by_player', player_team)
            path_lasted_balance = os.path.join(folder_balance, filename_balance)

            if os.path.exists(path_lasted_balance):
                # update balance
                # balance_prev = dfBalancePlayer.loc[player_code, 'balance']
                dfBalancePlayer = pd.read_csv(path_lasted_balance)
                balance_prev = int(dfBalancePlayer['balance'].values[-1])
                balance_current = balance_prev - player_bill + player_pay
                dfBalancePlayer.loc[player_code, 'balance'] = balance_current

            else:
                # add new player, assume balance = 0
                balance_prev = 0
                balance_current = balance_prev - player_bill + player_pay

                # dictNewPlayer['team'].append(player_team)
                # dictNewPlayer['player_name'].append(player_name)
                # dictNewPlayer['player_code'].append(player_code)
                # dictNewPlayer['balance'].append(balance_current)

            # update player history
            filename_player_balance = f'balance_{player_team}_{player_name}.csv'
            FOLDER_ACCOUNT_PLAYER = os.path.join(FOLDER_PROJECT, 'account', 'by_player', player_team)
            if not os.path.exists(FOLDER_ACCOUNT_PLAYER):
                os.makedirs(FOLDER_ACCOUNT_PLAYER)
            PATH_ACCOUNT_PLAYER = os.path.join(FOLDER_ACCOUNT_PLAYER, filename_player_balance)
            # PATH_ACCOUNT_PLAYER_ONEDRIVE = os.path.join(FOLDER_BADMINTON_ONEDRIVE, 'account', 'by_player', filename_player_balance)
            dictHist = {
                "date": date_log,
                "team": player_team,
                "player_name": player_name,
                "player_code": player_code,
                "price_per_player": price_per_player,
                "n_player_come": is_play,
                "balance_prev": balance_prev,
                "bill": player_bill,
                "payment": player_pay,
                "balance": balance_current
            }
            dfBalancePlayerHistNew = pd.DataFrame(dictHist, index=[0])
            if os.path.exists(PATH_ACCOUNT_PLAYER):
                # load and append
                dfBalancePlayerHist = pd.read_csv(PATH_ACCOUNT_PLAYER, index_col=False)
                # dfBalancePlayerHist = dfBalancePlayerHist.append(dfBalancePlayerHistNew)
                dfBalancePlayerHist = pd.concat([dfBalancePlayerHist, dfBalancePlayerHistNew], ignore_index=True)
                dfBalancePlayerHist.to_csv(PATH_ACCOUNT_PLAYER, index=False)

            else:
                # create new 
                dfBalancePlayerHistNew.to_csv(PATH_ACCOUNT_PLAYER, index=False)
    
        # add new player
        # dfNewPlayer = pd.DataFrame(dictNewPlayer)
        # dfBalancePlayerWrite = dfBalancePlayer.append(dfNewPlayer, ignore_index=True)
        # dfBalancePlayerWrite = pd.concat([dfBalancePlayer, dfNewPlayer], ignore_index=True)

        # write balance date
        # filename_balance = f'{date_log}_wedo_badminton_balance.csv'
        # FOLDER_DATE = os.path.join(FOLDER_PROJECT, 'account', 'by_date')
        # if not os.path.exists(FOLDER_DATE):
            # os.makedirs(FOLDER_DATE)
        # PATH_ACCOUNT_DATE = os.path.join(FOLDER_DATE, filename_balance)
        # dfBalancePlayerWrite.to_csv(PATH_ACCOUNT_DATE, index=False)
        # write to onedrive
        # PATH_ACCOUNT_DATE_ONEDRIVE = os.path.join(FOLDER_BADMINTON_ONEDRIVE, 'account', 'by_date', filename_balance)
        # dfBalancePlayerWrite.to_csv(PATH_ACCOUNT_DATE_ONEDRIVE, index=False)

        # move listplayer to checked
        if MODE == 'update':
            path_listplayer_new = os.path.join(folder_player_checked, filename_listplayer)
            os.rename(path_file_listplayer, path_listplayer_new)

        # write balance current
        # filename = 'wedo_badminton_balance.csv'
        # path_write = os.path.join(FOLDER_PROJECT, 'account', filename)
        # dfBalancePlayerWrite.to_csv(path_write, index=False)

        # print("Generating image....")
        # path_script = os.path.join(FOLDER_PROJECT, 'src', 'billing', 'gen_img_balance.py')
        # os.system(f"python {path_script}")
        # subprocess.run(["python", path_script, date_log])

else:
    print("file is checklist player is empty !")

# move checked file to data
# subfolder = 'billing'
# filename = 'move_processed_log.py'
# PATH_SCRIPT = pjoin(FOLDER_PROJECT, 'src', subfolder, filename)
# subprocess.run(['python', PATH_SCRIPT])


print(f"[Done] {sys.argv[0]}")