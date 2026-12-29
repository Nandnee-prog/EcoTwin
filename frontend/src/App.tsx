import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import { useEffect, useState } from 'react'
import TrafficMap from './TrafficMap'
import './App.css'

const emissionData = [
  { time: '00:00', emissions: 42 },
  { time: '00:05', emissions: 48 },
  { time: '00:10', emissions: 45 },
  { time: '00:15', emissions: 53 },
  { time: '00:20', emissions: 47 },
  { time: '00:25', emissions: 56 },
  { time: '00:30', emissions: 50 },
]

const waitingData = [
  { time: '00:00', waiting: 12 },
  { time: '00:05', waiting: 15 },
  { time: '00:10', waiting: 11 },
  { time: '00:15', waiting: 18 },
  { time: '00:20', waiting: 14 },
  { time: '00:25', waiting: 10 },
  { time: '00:30', waiting: 8 },
]
function App() {
  const [metrics, setMetrics] = useState({
    vehicles: 25,
    emissions: 45.6,
    waitingTime: 12.4,
    queueLength: 8,
  })
  const [isRunning, setIsRunning] = useState(true)

    useEffect(() => {
    const timer = setInterval(() => {
      if (isRunning) {
        setMetrics((prev) => ({
          vehicles: Math.max(5, prev.vehicles + Math.floor(Math.random() * 5) - 2),
          emissions: Math.max(10, +(prev.emissions + (Math.random() * 2 - 1)).toFixed(1)),
          waitingTime: Math.max(2, +(prev.waitingTime + (Math.random() * 2 - 1)).toFixed(1)),
          queueLength: Math.max(0, prev.queueLength + Math.floor(Math.random() * 3) - 1),
        }))
      }
    }, 2000)

    return () => clearInterval(timer)
  }, [isRunning])

  return (
    <div className="dashboard">
      <aside className="sidebar">
        <h2>EcoTwin</h2>
        <p className="tagline">Urban Carbon Intelligence</p>

        <nav>
          <a className="active" href="#">Dashboard</a>
          <a href="#">Live Simulation</a>
          <a href="#">Traffic Analysis</a>
          <a href="#">Carbon Emissions</a>
        </nav>

        <div className="sidebar-bottom">
          <p>Reinforcement Learning</p>
          <span>PPO Model</span>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <h1>City Dashboard</h1>
            <p>Monitor urban traffic and carbon emissions</p>
          </div>
          <span className="status">
  ●        {isRunning ? 'System Running' : 'System Paused'}
          </span>
        </header>

        <section className="metrics">
          <div className="metric-card">
            <p>Total Vehicles</p>
            <h2>{metrics.vehicles}</h2>
          </div>
          <div className="metric-card">
            <p>CO₂ Emissions</p>
            <h2>{metrics.emissions}</h2>
            <span>g/s</span>
          </div>
          <div className="metric-card">
            <p>Average Waiting Time</p>
            <h2>{metrics.waitingTime}</h2>
            <span>seconds</span>
          </div>
          <div className="metric-card">
            <p>Queue Length</p>
            <h2>{metrics.queueLength}</h2>
          </div>
        </section>

        <section className="simulation-panel">
          <div className="panel-heading">
            <div>
              <h2>Urban Traffic Simulation</h2>
              <p>Live city traffic visualization</p>
            </div>
            <span className="live-label">● LIVE VIEW</span>
          </div>

      <div className="map-placeholder">
       <TrafficMap />

       <div className="map-legend">
        <strong>CO₂ Emission Levels</strong>

         <div><span className="legend-dot low"></span> Low</div>
         <div><span className="legend-dot medium"></span> Medium</div>
         <div><span className="legend-dot high"></span> High</div>
       </div>
     </div>
        </section>

        <section className="bottom-panels">
          <div className="panel">
  <h2>Carbon Emission Analysis</h2>
  <p>CO₂ emission trend over simulation time</p>

  <ResponsiveContainer width="100%" height={250}>
    <LineChart data={emissionData}>
      <CartesianGrid strokeDasharray="3 3" stroke="#34445c" />
      <XAxis dataKey="time" stroke="#9ca3af" />
      <YAxis stroke="#9ca3af" />
      <Tooltip />
      <Line
        type="monotone"
        dataKey="emissions"
        stroke="#42d9b9"
        strokeWidth={3}
        dot={{ r: 4 }}
      />
    </LineChart>
  </ResponsiveContainer>
</div>
<div className="panel">
  <h2>Waiting Time Analysis</h2>
  <p>Average vehicle waiting time over simulation time</p>

  <ResponsiveContainer width="100%" height={250}>
    <LineChart data={waitingData}>
      <CartesianGrid strokeDasharray="3 3" stroke="#34445c" />
      <XAxis dataKey="time" stroke="#9ca3af" />
      <YAxis stroke="#9ca3af" />
      <Tooltip />
      <Line
        type="monotone"
        dataKey="waiting"
        stroke="#f5b942"
        strokeWidth={3}
        dot={{ r: 4 }}
      />
    </LineChart>
  </ResponsiveContainer>
</div>
<div className="panel">
  <h2>Simulation Controls</h2>
  <p>Manage the urban traffic simulation</p>
  <div className="simulation-buttons">
<button onClick={() => setIsRunning(true)}>Start</button>
<button onClick={() => setIsRunning(false)}>Pause</button>
<button onClick={() => {
  setIsRunning(false)
  setMetrics({
    vehicles: 25,
    emissions: 45.6,
    waitingTime: 12.4,
    queueLength: 8,
  })
}}>Reset</button>
  </div>
</div>
        </section>
      </main>
    </div>
  )
}

export default App
