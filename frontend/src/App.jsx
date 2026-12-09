// using the same default code and customizing it
import { useState } from 'react'
import BigScreen from './components/BigScreen.jsx'
import HomePage from './pages/HomePage.jsx'
import PlayPage from './pages/PlayPage.jsx'
import PocketPage from './pages/PocketPage.jsx'
import SensorsPage from './pages/SensorsPage.jsx'
import RecordPage from './pages/RecordPage.jsx'
import QuestionnairePage from './pages/QuestionnairePage.jsx'

function readControllerRoom() {
  const room = new URLSearchParams(window.location.search).get('controller')
  const roomPattern = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i
  return room && roomPattern.test(room) ? room.toLowerCase() : null
}

function App() {
  const [controllerRoom] = useState(readControllerRoom)
  const [page, setPage] = useState(() => (controllerRoom ? 'play' : 'home'))

  return (
    <div className="app">
      <header className="header">
        <h1 className="title">MotionQuest</h1>
        <nav className="nav">
          <button onClick={() => setPage('home')}>Home</button>
          <button onClick={() => setPage('play')}>Play</button>
          <button onClick={() => setPage('pocket')}>Pocket</button>
          <button onClick={() => setPage('big-screen')}>Big screen</button>
          <button onClick={() => setPage('sensors')}>Sensors</button>
          <button onClick={() => setPage('record')}>Record</button>
          <button onClick={() => setPage('survey')}>Survey</button>
        </nav>
      </header>

      <main className={page === 'big-screen' ? 'main main--big-screen' : 'main'}>
        {page === 'home' && <HomePage goTo={setPage} />}
        {page === 'play' && <PlayPage goTo={setPage} controllerRoom={controllerRoom} />}
        {page === 'pocket' && <PocketPage goTo={setPage} controllerRoom={controllerRoom} />}
        {page === 'big-screen' && <BigScreen />}
        {page === 'sensors' && <SensorsPage />}
        {page === 'record' && <RecordPage />}
        {page === 'survey' && <QuestionnairePage />}
      </main>

      <footer className="footer">CS 7470 - Team 12</footer>
    </div>
  )
}

export default App

// commenting React's default code
/*
import { useState } from 'react'
import heroImg from './assets/hero.png'
import reactLogo from './assets/react.svg'
import viteLogo from './assets/vite.svg'
import './App.css'

function App() {
  const [count, setCount] = useState(0)

  return (
    <>
      <section id="center">
        <div className="hero">
          <img src={heroImg} className="base" width="170" height="179" alt="" />
          <img src={reactLogo} className="framework" alt="React logo" />
          <img src={viteLogo} className="vite" alt="Vite logo" />
        </div>
        <div>
          <h1>Get started</h1>
          <p>
            Edit <code>src/App.jsx</code> and save to test <code>HMR</code>
          </p>
        </div>
        <button
          type="button"
          className="counter"
          onClick={() => setCount((count) => count + 1)}
        >
          Count is {count}
        </button>
      </section>

      <div className="ticks"></div>

      <section id="next-steps">
        <div id="docs">
          <svg className="icon" role="presentation" aria-hidden="true">
            <use href="/icons.svg#documentation-icon"></use>
          </svg>
          <h2>Documentation</h2>
          <p>Your questions, answered</p>
          <ul>
            <li>
              <a href="https://vite.dev/" target="_blank">
                <img className="logo" src={viteLogo} alt="" />
                Explore Vite
              </a>
            </li>
            <li>
              <a href="https://react.dev/" target="_blank">
                <img className="button-icon" src={reactLogo} alt="" />
                Learn more
              </a>
            </li>
          </ul>
        </div>
        <div id="social">
          <svg className="icon" role="presentation" aria-hidden="true">
            <use href="/icons.svg#social-icon"></use>
          </svg>
          <h2>Connect with us</h2>
          <p>Join the Vite community</p>
          <ul>
            <li>
              <a href="https://github.com/vitejs/vite" target="_blank">
                <svg
                  className="button-icon"
                  role="presentation"
                  aria-hidden="true"
                >
                  <use href="/icons.svg#github-icon"></use>
                </svg>
                GitHub
              </a>
            </li>
            <li>
              <a href="https://chat.vite.dev/" target="_blank">
                <svg
                  className="button-icon"
                  role="presentation"
                  aria-hidden="true"
                >
                  <use href="/icons.svg#discord-icon"></use>
                </svg>
                Discord
              </a>
            </li>
            <li>
              <a href="https://x.com/vite_js" target="_blank">
                <svg
                  className="button-icon"
                  role="presentation"
                  aria-hidden="true"
                >
                  <use href="/icons.svg#x-icon"></use>
                </svg>
                X.com
              </a>
            </li>
            <li>
              <a href="https://bsky.app/profile/vite.dev" target="_blank">
                <svg
                  className="button-icon"
                  role="presentation"
                  aria-hidden="true"
                >
                  <use href="/icons.svg#bluesky-icon"></use>
                </svg>
                Bluesky
              </a>
            </li>
          </ul>
        </div>
      </section>

      <div className="ticks"></div>
      <section id="spacer"></section>
    </>
  )
}

export default App
*/