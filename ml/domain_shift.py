# now what this does is that the we need to check 
# if the model our game uses rn (which was trained on MotionSense w 24 people) still work on our phones or not??
# before running this file run these:
# first need to create .env file and store supa url and secret key
# then run download_recordings.py
# then run prepare_own_data.py this will create a csv
# then run this file
# this will finally make domain_shift.png and store it in figures folder

'''
# now this is the part taht we said in proposal that we will check the performance of our model on both the data:
- first loading the same model our server uses, so this is just like pocket mode
- then testing it on our own pocket data reco which is own_windows from prepare_own_data
- then comparing with the macro f1 from evaluate.py so this will be like testing model on unseen data..
- if our score is lower = domain shift: different phones, different people, browser sensors instead of an app
- then we will need to retrain with our own data = future work (if not enough time then we will need to cut it from the plan)
'''

import os

import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, f1_score

model_info = joblib.load(os.path.join('..', 'backend', 'models', 'activity_model.pkl'))
model = model_info['model']
feature_names = model_info['feature_names']

own = pd.read_csv(os.path.join('data', 'own_windows.csv'))
predictions = model.predict(own[feature_names].values)

score = f1_score(own['label'], predictions, average='macro')
print('MotionSense model tested on our phones: macro F1 =', round(score, 3))
print('(compare with the leave-one-person-out score on MotionSense from evaluate.py)')
print()

# same score for each of us.. if 1 person is much lower, maybe their phone or pocket was diff
for person in sorted(own['person'].unique()):
    rows = own['person'] == person
    person_score = f1_score(own.loc[rows, 'label'], predictions[rows], average='macro')
    print('  ', person, '-> macro F1 =', round(person_score, 3))
print()

# per activity: which ones break on our phones?
print(classification_report(own['label'], predictions, digits=3, zero_division=0))

# picture for the report n demo video: rows = what we really did, cols = what the model said
figure, axis = plt.subplots(figsize=(6, 5))
ConfusionMatrixDisplay.from_predictions(own['label'], predictions, normalize='true', values_format='.2f', ax=axis, colorbar=False)
axis.set_title('MotionSense model on our phones (macro F1 ' + str(round(score, 2)) + ')')
plt.tight_layout()
os.makedirs('figures', exist_ok=True)
plt.savefig(os.path.join('figures', 'domain_shift.png'))
print('Saved figures/domain_shift.png')

