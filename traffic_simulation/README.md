# EcoTwin – Traffic Simulation & Environment

## 1. Overview

This module is responsible for building and simulating the traffic environment for the EcoTwin project using **SUMO (Simulation of Urban Mobility)**.

It provides traffic data, congestion analysis, multiple traffic scenarios, traffic signal monitoring, and an experimental adaptive traffic signal controller.

## 2. Technologies Used

- SUMO 1.29.0 – Traffic simulation
- Python – Simulation scripts and analysis
- TraCI – Communication between Python and SUMO
- pandas – Data processing
- NumPy – Numerical operations
- Matplotlib – Graph generation

## 3. Project Structure

```text
traffic_simulation/
│
├── config/
│   ├── eco_twin.sumocfg
│   ├── low_traffic.sumocfg
│   ├── medium_traffic.sumocfg
│   ├── high_traffic.sumocfg
│   ├── signal_simulation.sumocfg
│   └── high_traffic_signals.sumocfg
│
├── network/
│   ├── eco_twin.net.xml
│   ├── eco_twin_backup.net.xml
│   ├── eco_twin_signals.net.xml
│   └── eco_twin_signals_v2.net.xml
│
├── routes/
│   ├── eco_twin.rou.xml
│   ├── low_traffic.rou.xml
│   ├── medium_traffic.rou.xml
│   ├── high_traffic.rou.xml
│   └── trips.trips.xml
│
├── scripts/
│   ├── traffic_monitor.py
│   ├── congestion_detector.py
│   ├── scenario_comparison.py
│   ├── traffic_visualization.py
│   ├── signal_monitor.py
│   ├── signal_analysis.py
│   ├── signal_controller.py
│   ├── adaptive_signal_controller.py
│   ├── signal_performance_comparison.py
│   ├── test_signal_controller.py
│   └── test_adaptive_controller.py
│
└── output/
    ├── traffic_data.csv
    ├── traffic_analysis.csv
    ├── scenario_comparison.csv
    ├── signal_data.csv
    ├── signal_analysis.csv
    ├── signal_performance_comparison.csv
    └── graphs/
```

## 4. Module Features

### A. Traffic Network

- Created a 3×3 grid road network using SUMO.
- Generated vehicle routes for traffic simulation.
- Created a separate signalized network for traffic signal experiments.

### B. Traffic Monitoring

`traffic_monitor.py`

Collects traffic information during simulation:

- Simulation time
- Vehicle count
- Average vehicle speed
- Traffic density estimate
- Average current vehicle waiting time
- Number of halted vehicles

Output: `output/traffic_data.csv`

### C. Congestion Detection

`congestion_detector.py`

Analyzes collected traffic data and classifies traffic conditions into:

- No Traffic
- Low Congestion
- Moderate Congestion
- High Congestion

The classification uses speed and halted-vehicle thresholds.

Output: `output/traffic_analysis.csv`

### D. Traffic Scenario Comparison

Three traffic scenarios are available:

| Scenario | Route file | Configuration |
|---|---|---|
| Low Traffic | `low_traffic.rou.xml` | `low_traffic.sumocfg` |
| Medium Traffic | `medium_traffic.rou.xml` | `medium_traffic.sumocfg` |
| High Traffic | `high_traffic.rou.xml` | `high_traffic.sumocfg` |

`scenario_comparison.py` compares the scenarios using:

- Average speed
- Maximum vehicle count
- Average and maximum halted vehicles
- Average waiting time
- Congestion percentages

Output: `output/scenario_comparison.csv`

### E. Traffic Visualization

`traffic_visualization.py`

Generates graphs to visualize traffic conditions and scenario comparisons.

Graphs are saved in:

`output/graphs/`

### F. Traffic Signal Monitoring

`signal_monitor.py`

Monitors the signalized junctions and records their signal states.

The current signalized network contains four traffic-light junctions:

- A1
- B0
- B1
- C1

Output: `output/signal_data.csv`

`signal_analysis.py` analyzes the recorded green, yellow, and red signal-state observations.

Output: `output/signal_analysis.csv`

### G. Traffic Signal Controller

`signal_controller.py`

Provides functions to:

- Read traffic conditions at signalized junctions.
- Retrieve the current signal phase and state.
- Identify the number of phases.
- Change a signal phase for controller testing.

`test_signal_controller.py` tests the controller functions.

### H. Experimental Adaptive Signal Controller

`adaptive_signal_controller.py`

Implements an experimental rule-based approach that uses waiting-vehicle information to decide when to extend the current green phase.

`test_adaptive_controller.py` tests the adaptive controller.

The controller is an experimental prototype and should not be considered a production-ready traffic signal optimization system.

### I. Signal Performance Comparison

`signal_performance_comparison.py`

Compares the baseline signal simulation with the experimental adaptive controller.

The comparison includes:

- Average vehicle speed
- Average current waiting time
- Average halted vehicles
- Maximum halted vehicles
- Completed vehicles

Output: `output/signal_performance_comparison.csv`

## 5. Installation and Requirements

Install SUMO and make sure its executable tools are available through the system PATH.

Set the `SUMO_HOME` environment variable to your SUMO installation directory.

Install the required Python packages:

```powershell
pip install traci sumolib pandas numpy matplotlib
```

Check the SUMO installation:

```powershell
sumo --version
sumo-gui --version
```

## 6. Running the Module

Run these commands from the **EcoTwin repository root directory**.

### Step 1: Collect Traffic Data

```powershell
python traffic_simulation/scripts/traffic_monitor.py
```

### Step 2: Detect Congestion

```powershell
python traffic_simulation/scripts/congestion_detector.py
```

### Step 3: Compare Traffic Scenarios

```powershell
python traffic_simulation/scripts/scenario_comparison.py
```

### Step 4: Generate Traffic Graphs

```powershell
python traffic_simulation/scripts/traffic_visualization.py
```

### Step 5: Monitor Traffic Signals

```powershell
python traffic_simulation/scripts/signal_monitor.py
```

### Step 6: Analyze Signal States

```powershell
python traffic_simulation/scripts/signal_analysis.py
```

### Step 7: Test the Signal Controller

```powershell
python traffic_simulation/scripts/test_signal_controller.py
```

### Step 8: Test the Adaptive Controller

```powershell
python traffic_simulation/scripts/test_adaptive_controller.py
```

### Step 9: Compare Signal Performance

```powershell
python traffic_simulation/scripts/signal_performance_comparison.py
```

## 7. Outputs

All generated CSV files are stored in:

`traffic_simulation/output/`

All generated graphs are stored in:

`traffic_simulation/output/graphs/`

These outputs can be used by other EcoTwin modules for further analysis and integration.

## 8. Important Notes and Limitations

- Congestion categories currently use heuristic thresholds and have not been calibrated against real-world traffic data.
- Traffic density is an estimate based on simulation readings.
- Average waiting time represents current waiting-time observations, not total accumulated trip waiting time.
- Signal-state percentages describe observed signal states; they do not independently measure traffic efficiency.
- The adaptive signal controller is experimental.
- The current performance comparison is based on a single simulation run. Its results are not sufficient to establish consistent improvement.
- In the initial comparison, average speed and halted-vehicle metrics improved, while average waiting time increased. Further testing with multiple random seeds is required.

## 9. Module Responsibility

**Member 1 – Traffic Simulation & Environment (SUMO)**

Responsible for:

- Creating the SUMO road network.
- Generating vehicle routes.
- Running traffic simulations.
- Collecting traffic data.
- Detecting congestion.
- Comparing traffic scenarios.
- Monitoring traffic signals.
- Developing and testing the experimental signal controller.
- Generating traffic analysis outputs and visualizations.
- Providing simulation outputs for integration with the other EcoTwin modules.