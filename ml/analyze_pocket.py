# pocket mode results for the final report
# first need to run python download_recordings.py to get the latest sessions and questionnaires
# then this file python analyze_pocket.py


'''
what i will be including here:
- take the pocket rides from game_sessions where mode is pocket
- then need to print 1 row per ride: who, phone, total time, steps n the avg server delay..
- then go through every pred the game saved in events n check if the model said the activity that part wanted
   - strict= model said exactly the wanted activity
   - accepted= model said one of the activities that part accepts (what the game actually counted, bcoz after the demo we let walking parts also count stairs etc.)
- then print SUS n NASA-TLX for the pocket questionnaires
- n then finally save 1 chart for strict vs accepted % for every wanted activity in figures..

ref1: https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html
ref2: https://docs.python.org/3/library/json.html
ref3: https://matplotlib.org/stable/gallery/lines_bars_and_markers/barchart.html


'''

import json
import matplotlib.pyplot as plt
import pandas as pd

# same lists as "accepts" in pocketStory... if we change one we change the other!!!
ACCEPTS = {
    'walk': ['walk', 'upstairs', 'downstairs'],
    'still': ['still'],
    'jog': ['jog', 'walk', 'upstairs', 'downstairs'],
    'upstairs': ['upstairs', 'downstairs', 'walk'],
}

# first pocket rides
rides = pd.read_csv('data/study/game_sessions.csv')

# i just realized that the first pocket rides which were around dec 7 were just us recording the game for demo so we need skip everything before the ones started
# created_at is in utc.. need to consider frpm S04 on 2026-12-09
demo_reco = '2026-12-08'
before = len(rides)
rides = rides[rides['created_at'] >= demo_reco]
print('Removed', before - len(rides), 'testing rides')

rides = rides[rides['mode'] == 'pocket']
if len(rides) == 0:
    print('No pocket rides yet.. play some pocket sessions n run download_recordings.py again')
    raise SystemExit
print('Pocket rides:', len(rides), '| players:', rides['participant_code'].nunique())
print('team (P codes):', rides['participant_code'].str.startswith('P').sum(), '| outside players (S codes):', rides['participant_code'].str.startswith('S').sum())

# now one row per ride
print('\nEvery ride:')
print(rides[['participant_code', 'device', 'total_seconds', 'steps', 'avg_delay_ms']].to_string(index=False))
print('Median total time:', rides['total_seconds'].median(), 's | median server delay:', rides['avg_delay_ms'].median(), 'ms')

# now every prediction from events column
rows = []
for _, ride in rides.iterrows():
    events = json.loads(ride['events'])
    for event in events:
        if event['type'] == 'prediction':
            wanted = event['wanted']
            said = event['activity']
            rows.append({
                'player': ride['participant_code'],
                'wanted': wanted,
                'said': said,
                'strict': said == wanted,
                'accepted': said in ACCEPTS.get(wanted, [wanted]),
                'delay_ms': event['delay_ms'],
            })
predictions = pd.DataFrame(rows)

print('\nPredictions in real play:', len(predictions))
print('strict (exactly right):', round(predictions['strict'].mean() * 100), '%')
print('accepted (what the game counted):', round(predictions['accepted'].mean() * 100), '%')
print('median delay per prediction:', predictions['delay_ms'].median(), 'ms')

# per wanted activity in %
per_activity = predictions.groupby('wanted')[['strict', 'accepted']].mean() * 100
print('\n% of predictions per wanted activity:')
print(per_activity.round(0).to_string())

# what did the model say instead.. rows = wanted, cols = what the model said
print('\nWhat the model said for each wanted activity (counts):')
print(pd.crosstab(predictions['wanted'], predictions['said']).to_string())

# pocket questionnaires
answers = pd.read_csv('data/study/questionnaires.csv')
pocket_answers = answers[answers['mode'] == 'pocket']
# same here.. skipping the pocket surveys we filled while testing
pocket_answers = pocket_answers[pocket_answers['created_at'] >= demo_reco]
print('\nPocket questionnaires:', len(pocket_answers))
if len(pocket_answers) > 0:
    print('SUS median:', pocket_answers['sus_score'].median(), '| NASA-TLX median:', pocket_answers['tlx_score'].median())
    # the same people's hand mode scores, just to show side by side (too few people for a test)
    hand_answers = answers[(answers['mode'] == 'hand') & answers['participant_code'].isin(pocket_answers['participant_code'])]
    if len(hand_answers) > 0:
        print('same people in hand mode -> SUS median:', hand_answers['sus_score'].median(), '| NASA-TLX median:', hand_answers['tlx_score'].median())

# now chart for strict vs accepted per wanted activity
ax = per_activity.plot(kind='bar', color=['#257de0', '#f47230'], figsize=(8, 5), rot=0)
ax.set_ylabel('% of predictions')
ax.set_xlabel('Activity the game asked for')
ax.set_ylim(0, 105)
ax.set_title('Pocket mode in real play: did the model agree with the game?', loc='left')
ax.legend(['Strict (exact activity)', 'Accepted (what the game counted)'], frameon=False)
plt.tight_layout()
plt.savefig('figures/pocket_recognition.png', dpi=200)
