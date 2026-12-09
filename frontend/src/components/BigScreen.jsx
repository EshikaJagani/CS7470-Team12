/*
 * Phone-controlled big-screen mode — implementation references
 *
 * Supabase Realtime Broadcast and channel cleanup
 * https://supabase.com/docs/guides/realtime/broadcast
 * https://supabase.com/docs/reference/javascript/removechannel
 *
 * React effects, refs, memoized snapshots, and view state
 * https://react.dev/reference/react/useEffect
 * https://react.dev/reference/react/useRef
 * https://react.dev/reference/react/useMemo
 * https://react.dev/reference/react/useState
 *
 * Room IDs, pairing URLs, and copying the phone link
 * https://developer.mozilla.org/en-US/docs/Web/API/Crypto/randomUUID
 * https://developer.mozilla.org/en-US/docs/Web/API/URL
 * https://developer.mozilla.org/en-US/docs/Web/API/URLSearchParams
 * https://developer.mozilla.org/en-US/docs/Web/API/Clipboard/writeText
 *
 * Broadcast timing and connection timeout
 * https://developer.mozilla.org/en-US/docs/Web/API/Window/setInterval
 * https://developer.mozilla.org/en-US/docs/Web/API/Window/setTimeout
 *
 * Existing phone motion input used by the controller
 * https://developer.mozilla.org/en-US/docs/Web/API/DeviceMotionEvent
 * https://developer.mozilla.org/en-US/docs/Web/API/DeviceOrientationEvent
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import HorseScene from './HorseScene.jsx'
import { MOVE_NAMES, STORY } from '../story.js'
import { ACTIVITY_NAMES, POCKET_STORY } from '../pocketStory.js'
import { supabase } from '../supabase.js'
const EVENT = 'ride-state'
function roomChannel(room) {
  return supabase.channel(`motionquest-display:${room}`, {
    config: { private: false, broadcast: { self: false } },
  })
}
const pendingRoomCloses = new Map()

function connectRoom(room, onConnect) {
  let active = true
  let channel

  void (pendingRoomCloses.get(room) ?? Promise.resolve()).then(() => {
    if (!active) return
    channel = roomChannel(room)
    onConnect(channel)
  })

  return () => {
    active = false
    if (!channel) return

    const closing = supabase.removeChannel(channel).catch(() => {})
    pendingRoomCloses.set(room, closing)
    void closing.then(() => {
      if (pendingRoomCloses.get(room) === closing) pendingRoomCloses.delete(room)
    })
  }
}
function pairingLink(room) {
  const url = new URL(window.location.href)
  url.search = ''
  url.hash = ''
  url.searchParams.set('controller', room)
  return url.href
}

export function BigScreenBroadcast({ room, partNumber, lean, jumping, message, mode = 'hand', progress = 0 }) {
  const snapshot = useMemo(
    () => ({ partNumber, lean, jumping, message, mode, progress }),
    [partNumber, lean, jumping, message, mode, progress],
  )
  const latest = useRef(snapshot)
  const [status, setStatus] = useState('Connecting to viewing screen…')
  useEffect(() => {
    latest.current = snapshot
  }, [snapshot])
  useEffect(() => {
    if (!room || !supabase) return

    let active = true
    let timer

    const disconnect = connectRoom(room, channel => {
      channel.subscribe(state => {
        if (!active) return
        window.clearInterval(timer)

        if (state !== 'SUBSCRIBED') {
          setStatus('Reconnecting to the room…')
          return
        }

        setStatus('Broadcasting to the room')
        timer = window.setInterval(() => {
          void channel.send({
            type: 'broadcast',
            event: EVENT,
            payload: latest.current,
          }).catch(() => {})
        }, 100)
      })
    })

    return () => {
      active = false
      window.clearInterval(timer)
      disconnect()
    }
  }, [room])

  if (!room) return null
  return <p role="status">{supabase ? status : 'Viewing screen connection is unavailable, please try again.'}</p>
}

export default function BigScreen() {
  const [room] = useState(() => crypto.randomUUID())
  const [snapshot, setSnapshot] = useState(null)
  const [status, setStatus] = useState('Connecting to the room…')
  const [copyStatus, setCopyStatus] = useState('')
  const link = pairingLink(room)
  const isPocket = snapshot?.mode === 'pocket'
  const story = isPocket ? POCKET_STORY : STORY
  const part = snapshot ? story [snapshot.partNumber] : null
  

  useEffect(() => {
    if (!supabase) return

    let active = true
    let disconnectTimer

    const disconnect = connectRoom(room, channel => {
      channel
        .on('broadcast', { event: EVENT }, ({ payload }) => {
          if (!active) return
          if (
            !payload ||
            !Number.isInteger(payload.partNumber) ||
            (payload.mode !== 'hand' && payload.mode !== 'pocket') ||
            payload.partNumber < -1 ||
            payload.partNumber > (payload.mode === 'pocket' ? POCKET_STORY.length : STORY.length) ||
            !Number.isFinite(payload.lean) ||
            typeof payload.jumping !== 'boolean' ||
            typeof payload.message !== 'string'
          ) return

          setSnapshot(payload)
          setStatus('Receiving game updates')
          window.clearTimeout(disconnectTimer)
          disconnectTimer = window.setTimeout(() => {
            setStatus('Updates paused. Reopen Play or Pocket on the phone to reconnect.')
          }, 2500)
        })
        .subscribe(state => {
          if (!active) return
          setStatus(
            state === 'SUBSCRIBED'
              ? 'Waiting for the phone to open Play or Pocket…'
              : 'Reconnecting to the room…',
          )
        })
    })

    return () => {
      active = false
      window.clearTimeout(disconnectTimer)
      disconnect()
    }
  }, [room])

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(link)
      setCopyStatus('Link copied.')
    } catch {
      setCopyStatus('Select and copy the link from the field.')
    }
  }

  if (!supabase) {
    return <p>Big screen requires the project’s Supabase configuration.</p>
  }

  return (
    <section className="card">
      <h2>Big screen</h2>

      {!snapshot && (
        <div className="big-screen-pairing">
          <label htmlFor="controller-link">Open this link on the phone</label>
          <input id="controller-link" value={link} readOnly />
          <button type="button" onClick={copyLink}>Copy phone link</button>
          {copyStatus && <p role="status">{copyStatus}</p>}
        </div>
      )}

      <p role="status">{status}</p>
      <HorseScene lean={snapshot?.lean ?? 0} jumping={snapshot?.jumping ?? false} />

      {part && (
        <>
          <h3>Part {snapshot.partNumber + 1} of {story.length} · {part.place}</h3>
          <p>{part.text}</p>
          <p><strong>
            {isPocket ? `${ACTIVITY_NAMES[part.activity]} (${snapshot.progress} of ${part.seconds} sec)` : MOVE_NAMES[part.move]}
          </strong></p>
        </>
      )}

      {snapshot && <p>{snapshot.message}</p>}
    </section>
  )
}