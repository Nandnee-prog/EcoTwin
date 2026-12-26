import TrafficMap from './TrafficMap'
import './App.css'

function App() {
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
          <span className="status">● System Ready</span>
        </header>

        <section className="metrics">
          <div className="metric-card">
            <p>Total Vehicles</p>
            <h2>--</h2>
          </div>
          <div className="metric-card">
            <p>CO₂ Emissions</p>
            <h2>--</h2>
            <span>g/s</span>
          </div>
          <div className="metric-card">
            <p>Average Waiting Time</p>
            <h2>--</h2>
            <span>seconds</span>
          </div>
          <div className="metric-card">
            <p>Queue Length</p>
            <h2>--</h2>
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
</div>
        </section>

        <section className="bottom-panels">
          <div className="panel">
            <h2>Carbon Emission Analysis</h2>
            <p>Emission trends will appear here</p>
          </div>
          <div className="panel">
            <h2>Simulation Controls</h2>
            <p>Simulation controls will appear here</p>
          </div>
        </section>
      </main>
    </div>
  )
}

export default App
