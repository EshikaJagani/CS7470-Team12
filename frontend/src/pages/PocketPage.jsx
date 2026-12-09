// -- Eshika
// pocket mode: now here, the phone will go in the front pocket n the player will really walk, jog, climb stairs or stand still
// every 1 sec the last 2.56 sec of readings go to our python server /predict n the ML model will predict which activity it was
import { useEffect, useRef, useState } from 'react'
import api, { API_URL } from '../api.js'
import GameResults from '../components/GameResults.jsx'
import HorseScene from '../components/HorseScene.jsx'
import { makeWindow } from '../makeWindow.js'
import { ACTIVITY_NAMES, POCKET_STORY } from '../pocketStory.js'
import { askForSensorPermission, startSensors } from '../sensors.js'
import { getDeviceType, getFeedbackStyle, getParticipant, saveGameSession } from '../session.js'
import { addReading, createStepCounter } from '../stepCounter.js'
import { BigScreenBroadcast } from '../components/BigScreen.jsx'


/* now how we planned to approach this is:
- first turn on sensors -> then press Start -> in 5 sec we will put the phone in pocket -> n then quest starts
- every 1 sec: makeWindow 128 readings -> POST /predict -> {activity, confidence}
- if the activity is the one this part wants aanndd the model is at least 50% sure then that part gets +1 sec
- after this, when a part has enough seconds -> next part.. 
- the phone will announce out loud each part bcoz we cant look at the screen in a pocket and rn we havent done setup for bigscreen mode..
- then we will measuring how long the server takes to answer this is the delay, this bcoz we mentioned in our proposal
- then every prediction gets saved in events with the activity the game wanted, 
so in python we can calculate how often the model was right in real play 
- the target activity = the real answer
- for organizing my thoughts for implementing this page and resolving the errors i ran into, i took help from AI..

problems:
- screens get turned off for our phones when we put it in pocket.. n then the browser stops getting sensor data!!!
- this was a huge problem while recording my data as well as my family members' data..
- even after keeping the screen timeout more, when we used to keep the phone in pocket 
or acci touched the screen, then the game stopped and the counter didnt countdown..
- so using a "wake lock" here to keep the screen on: https://developer.mozilla.org/en-US/docs/Web/API/Screen_Wake_Lock_API
*/

// time in ms since the page opened (this will use same clock as the sensor readings)
function now() {
  return performance.now()
}

function round1(num) {
  return Math.round(num * 10) / 10
}

// saying the instructions out loud
// for this part i took help from AI
// ref: https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis
function say(text) {
  if (!('speechSynthesis' in window)) return
  window.speechSynthesis.cancel()
  window.speechSynthesis.speak(new SpeechSynthesisUtterance(text))
}

function PocketPage({ goTo, controllerRoom }) {
  const [sensorsOn, setSensorsOn] = useState(false)
  // -1 = not started, 0..4 = playing, 5 = finished
  const [partNumber, setPartNumber] = useState(-1)
  const [countdown, setCountdown] = useState(0)
  const [message, setMessage] = useState('Turn on the sensors, then press Start.')
  // seconds of the right activity collected in this part
  const [progress, setProgress] = useState(0)
  const [lastPrediction, setLastPrediction] = useState(null)
  const [steps, setSteps] = useState(0)
  const [jumping, setJumping] = useState(false)
  const [result, setResult] = useState(null)
  const [saveMessage, setSaveMessage] = useState('')

  const feedback = getFeedbackStyle()
  const participant = getParticipant()

  const stopSensorsRef = useRef(null)
  // the last few seconds of readings (we only keep 4 sec so the list doesnt grow forever)
  const readingsRef = useRef([])
  const stepCounterRef = useRef(createStepCounter())
  const timerRef = useRef(null)
  const wakeLockRef = useRef(null)
  // game state that the 1-sec timer needs (refs bcoz the timer fn would see old state values)
  const partRef = useRef(-1)
  const progressRef = useRef(0)
  const gameStartRef = useRef(0)
  const partStartRef = useRef(0)
  const partTimesRef = useRef([])
  const delaysRef = useRef([])
  const eventsRef = useRef([])
  const busyRef = useRef(false)

  const isPlaying = partNumber >= 0 && partNumber < POCKET_STORY.length
  const part = isPlaying ? POCKET_STORY[partNumber] : null

  function logEvent(type, details) {
    const seconds = round1((now() - gameStartRef.current) / 1000)
    eventsRef.current.push({ t: seconds, type: type, ...details })
  }

  async function turnOnSensors() {
    const answer = await askForSensorPermission()
    if (answer !== 'granted') {
      setMessage('Could not turn on sensors: ' + answer + '. Open the Sensors page for help.')
      return
    }
    setSensorsOn(true)
    setMessage('Sensors on. Press Start, then put the phone in your front pocket.')
    stopSensorsRef.current = startSensors(function (reading) {
      readingsRef.current.push(reading)
      // throwing away readings older than 4 sec
      while (readingsRef.current.length > 0 && readingsRef.current[0].time < reading.time - 4000) {
        readingsRef.current.shift()
      }
      if (addReading(stepCounterRef.current, reading)) {
        setSteps(stepCounterRef.current.steps)
        }
    })
  }

  async function keepScreenOn() {
    try {
      if ('wakeLock' in navigator) {
        wakeLockRef.current = await navigator.wakeLock.request('screen')
      }
    } catch {
      // not supported or not allowed.. the game still works if the screen stays on by itself
    }
  }

  function startQuest() {
    if (!API_URL) {
      setMessage('The server address (VITE_API_URL) is not set, so pocket mode cannot work yet.')
      return
    }
    keepScreenOn()
    setResult(null)
    setSaveMessage('')
    // 5 sec to put the phone in the pocket
    let left = 5
    setCountdown(left)
    say('Put your phone in your front pocket.')
    const countdownTimer = setInterval(function () {
      left = left - 1
      setCountdown(left)
      if (left <= 0) {
        clearInterval(countdownTimer)
        beginParts()
      }
    }, 1000)
  }

  function beginParts() {
    stepCounterRef.current = createStepCounter()
    setSteps(0)
    gameStartRef.current = now()
    partStartRef.current = now()
    partTimesRef.current = []
    delaysRef.current = []
    eventsRef.current = []
    logEvent('start', { feedback: feedback })
    goToPart(0)
    // every 1 sec ask the server
    timerRef.current = setInterval(askServer, 1000)
  }

  function goToPart(number) {
    partRef.current = number
    progressRef.current = 0
    setProgress(0)
    setPartNumber(number)
    if (number < POCKET_STORY.length) {
      const next = POCKET_STORY[number]
      setMessage(next.text)
      say(next.text)
    }
  }

  function finishPart(skipped) {
    const seconds = round1((now() - partStartRef.current) / 1000)
    partTimesRef.current.push(seconds)
    partStartRef.current = now()
    logEvent(skipped ? 'skipped' : 'success', { part: partRef.current + 1, seconds: seconds })
    const next = partRef.current + 1
    if (next === POCKET_STORY.length) {
      finishGame()
    } else {
      say('Well done!')
      goToPart(next)
    }
  }

  async function askServer() {
    const number = partRef.current
    if (number < 0 || number >= POCKET_STORY.length) return
    // if the last request is still waiting, dont send another one
    if (busyRef.current) return
    const data = makeWindow(readingsRef.current)
    if (!data) return

    busyRef.current = true
    const sentAt = now()
    try {
      const response = await api.post('/predict', data)
      const delay = Math.round(now() - sentAt)
      delaysRef.current.push(delay)
      const prediction = response.data
      const wanted = POCKET_STORY[number].activity
      setLastPrediction(prediction)
      logEvent('prediction', {
        part: number + 1,
        wanted: wanted,
        activity: prediction.activity,
        confidence: prediction.confidence,
        delay_ms: delay,
        // this is for how sure the model was about every activity
        chances: prediction.chances,
      })

      // the horse will bounce when we move
      if (prediction.activity !== 'still') {
        setJumping(true)
        setTimeout(() => setJumping(false), 300)
        }

      // if (prediction.activity === wanted && prediction.confidence >= 0.5) {
      // our model mixes up walking n stairs on new phones (M4: walk F1 0.35), so for walking parts
      // any "on foot" activity counts.. we add up the chances of all the accepted activities
      const accepts = POCKET_STORY[number].accepts || [wanted]
      let chance = 0
      for (const name of accepts) {
        chance = chance + (prediction.chances[name] || 0)
      }
      if (chance >= 0.5) {
        progressRef.current = progressRef.current + 1
        setProgress(progressRef.current)
        if (progressRef.current >= POCKET_STORY[number].seconds) {
          finishPart(false)
        }
      }
    } catch (error) {
      setMessage('Could not reach the server: ' + error.message)
    }
    busyRef.current = false
  }

  function finishGame() {
    clearInterval(timerRef.current)
    partRef.current = POCKET_STORY.length
    setPartNumber(POCKET_STORY.length)
    setMessage('You made it home! 🎉')
    say('You made it home! Take the phone out of your pocket.')
    if (wakeLockRef.current) wakeLockRef.current.release()

    let delayTotal = 0
    for (const d of delaysRef.current) delayTotal = delayTotal + d
    const avgDelay = delaysRef.current.length > 0 ? Math.round(delayTotal / delaysRef.current.length) : null

    const summary = {
      participant_code: participant || 'NONE',
      mode: 'pocket',
      controls: 'phone',
      feedback: feedback,
      device: getDeviceType(),
      total_seconds: round1((now() - gameStartRef.current) / 1000),
      part_seconds: partTimesRef.current,
      false_triggers: null,
      wrong_buttons: null,
      steps: stepCounterRef.current.steps,
      avg_delay_ms: avgDelay,
      events: eventsRef.current,
    }
    setResult(summary)
    setSaveMessage('Saving...')
    saveGameSession(summary).then(function (answer) {
      setSaveMessage(answer === 'ok' ? 'Saved to the database ✓' : answer)
    })
  }

  // when we r leaving the page stop timer, sensors, speech n the wake lock..
  useEffect(function () {
    return function () {
      clearInterval(timerRef.current)
      if (stopSensorsRef.current) stopSensorsRef.current()
      if (wakeLockRef.current) wakeLockRef.current.release()
        if ('speechSynthesis' in window) window.speechSynthesis.cancel()
    }
  }, [])

  return (
    <div>
      <h2>Pocket mode</h2>
      <p>
        Player: <b>{participant || 'not set (go to Home)'}</b>
      </p>

      <div className="card">
        <HorseScene lean={0} jumping={jumping} />

        {countdown > 0 && <p className="big-number">{countdown}</p>}

        {part && (
          <div>
            <p>
              <b>
                Part {partNumber + 1} of {POCKET_STORY.length} · {part.place}
              </b>
            </p>
            <p>
              Do this: <b>{ACTIVITY_NAMES[part.activity]}</b> ({progress} of {part.seconds} sec)
            </p>
            <div className="hold-bar">
              <div className="hold-fill" style={{ width: (progress / part.seconds) * 100 + '%' }}></div>
            </div>
            {part.canSkip && <button onClick={() => finishPart(true)}>No stairs? Skip</button>}
          </div>
        )}

        <p>{message}</p>
        {lastPrediction && isPlaying && (
          <p>
            The model thinks: <b>{lastPrediction.activity}</b> ({Math.round(lastPrediction.confidence * 100)}% sure) ·
            Steps: <b>{steps}</b>
          </p>
        )}

        {!isPlaying && countdown === 0 && !result && (
          <button onClick={startQuest} disabled={!sensorsOn}>
            Start
          </button>
        )}
        {!sensorsOn && <button onClick={turnOnSensors}>Turn on sensors</button>}
      </div>
      {/* Anish: Added big screen support for pocket mode.
          Sends the current quest activity and progress from the phone to the laptop. */}
      <BigScreenBroadcast
        room={controllerRoom}
        mode="pocket"
        partNumber={partNumber}
        lean={0}
        jumping={jumping}
        message={message}
        progress={progress}
      />
      {result && (
        <GameResults
        result={result}
          partNames={POCKET_STORY.map((p, i) => i + 1 + '. ' + p.place)}
          saveMessage={saveMessage}
          onPlayAgain={startQuest}
          onSurvey={() => goTo('survey')}
        />
      )}
    </div>
  )
}

export default PocketPage

