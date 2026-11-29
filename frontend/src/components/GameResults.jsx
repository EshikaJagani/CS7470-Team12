// GameResults - Jason Kalmer

import { BarElement, CategoryScale, Chart as ChartJS, LinearScale, Tooltip } from 'chart.js'
import { Bar } from 'react-chartjs-2'

// Reference: Register the chart elements and scales used by the bar chart.
// https://www.chartjs.org/docs/latest/getting-started/integration.html
// Reference: Chart.js React components — https://react-chartjs-2.js.org/
ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip)

// Reference: Horizontal bars keep the part names readable on narrow screens.
// https://www.chartjs.org/docs/latest/charts/bar.html#horizontal-bar-chart
const chartOptions = {
  indexAxis: 'y',
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    x: {
      beginAtZero: true,
      title: { display: true, text: 'seconds' },
    },
    y: {
      ticks: { autoSkip: false },
    },
  },
}

// Reference: Pass the ride data and page actions in as props.
// https://react.dev/learn/passing-props-to-a-component
export default function GameResults({ result, partNames, saveMessage, onPlayAgain, onSurvey }) {
  const isPocket = result.mode === 'pocket'
  const totalSeconds = result.total_seconds
  const falseTriggersPerMinute =
    !isPocket && totalSeconds > 0 ? result.false_triggers * 60 / totalSeconds : 0
  const feedbackLabel = result.feedback === 'success_only' ? 'B - success only' : 'A - continuous'

  const chartData = {
    labels: partNames,
    datasets: [
      {
        label: 'Seconds',
        data: result.part_seconds,
        backgroundColor: '#f2b544',
      },
    ],
  }

  return (
    <section className="card" aria-labelledby="ride-results-title">
      <h2 id="ride-results-title">Your ride</h2>

      <div className="stats">
        <div className="stat">
          <p>Total time</p>
          <p className="big-number">{totalSeconds.toFixed(1)}s</p>
        </div>

        {/* Reference: Show the stats that apply to the completed ride mode.
            https://react.dev/learn/conditional-rendering */}
        {isPocket ? (
          <>
            <div className="stat">
              <p>Steps</p>
              <p className="big-number">{result.steps}</p>
            </div>
            {result.avg_delay_ms != null && (
              <div className="stat">
                <p>Average server delay</p>
                <p className="big-number">{Math.round(result.avg_delay_ms)} ms</p>
              </div>
            )}
          </>
        ) : (
          <>
            <div className="stat">
              <p>False triggers</p>
              <p className="big-number">{result.false_triggers}</p>
              <p>{falseTriggersPerMinute.toFixed(1)} per minute</p>
            </div>
            <div className="stat">
              <p>Wrong buttons</p>
              <p className="big-number">{result.wrong_buttons}</p>
            </div>
          </>
        )}
      </div>

      <h3>Time for each part</h3>
      <div className="ride-chart">
        <Bar
          data={chartData}
          options={chartOptions}
          role="img"
          aria-label={partNames
            .map((name, index) => `${name}: ${result.part_seconds[index]} seconds`)
            .join(', ')}
        />
      </div>

      <p>
        Mode: {isPocket ? 'Phone in pocket' : 'Phone in hand'} · Played with:{' '}
        {result.controls === 'phone' ? 'Phone sensors' : 'Buttons'} · Feedback:{' '}
        {feedbackLabel} · Player: {result.participant_code}
      </p>
      <p role="status">{saveMessage}</p>

      <button type="button" onClick={onPlayAgain}>Play again</button>
      <button type="button" onClick={onSurvey}>Answer the questionnaire</button>
    </section>
  )
}