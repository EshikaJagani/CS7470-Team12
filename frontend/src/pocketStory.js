// Eshika
// now comes the quest for pocket mode: each part will need a few seconds of 1 activity that our ML model will recognize
// activity names are exactly the 5 classes of our model: walk, jog, upstairs, downstairs, still (still will include both stand and sit reco)
// canSkip for stairs bcoz not everyone has stairs at home lol
// rn adding only these many, but later on we can change it as demo must be only for 5 mins..

export const ACTIVITY_NAMES = {
  walk: 'Walk',
  jog: 'Jog',
  upstairs: 'Climb up stairs',
  downstairs: 'Go down stairs',
  still: 'Stand still',
}

export const POCKET_STORY = [
  { place: 'The stable path', text: 'Walk with your horse to the stable.', activity: 'walk', seconds: 5, accepts: ['walk', 'upstairs', 'downstairs'] },
  { place: 'The river', text: 'Stand still so your horse can drink.', activity: 'still', seconds: 5 },
  { place: 'The open field', text: 'Jog across the field!', activity: 'jog', seconds: 5, accepts: ['jog', 'walk', 'upstairs', 'downstairs'] },
  { place: 'The hill', text: 'Climb up the stairs (or skip if there are none).', activity: 'upstairs', seconds: 10, canSkip: true, accepts: ['walk', 'upstairs', 'downstairs'] },
  { place: 'The way home', text: 'Walk back home.', activity: 'walk', seconds: 5, accepts: ['walk', 'upstairs', 'downstairs'] },

]
