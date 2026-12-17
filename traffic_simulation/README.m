#Eco Twin – Traffic Simulation &Environment

## 1. Overview

This module is responsible for creating and managing the traffic simulation environment for the Eco Twin project using SUMO (Simulation of Urban Mobility).

It simulates vehicle movement, monitors traffic conditions, collects traffic metrics and detects congestion levels.

## 2. Technology Stack

- SUMO – Traffic simulation.
- Python – Programming language.
- TraCI – Communication between Python and SUMO.
- SUMOLib – SUMO utilities.
- CSV – Traffic data storage.

## 3. Project Structure

```text
traffic_simulation/
│
├── config/
│   └── eco_twin.sumocfg
│
├── network/
│   └── eco_twin.net.xml
│
├── routes/
│   └── eco_twin.rou.xml
│
├── scripts/
│   ├── traffic_monitor.py
│   └── congestion_detector.py
│
├── output/
│   ├── traffic_data.csv
│   └── traffic_analysis.csv
│
└── README.md
```

## 4. Implemented Features

### 4.1 Road Network Generation
- Generated a 3×3 grid-based road network.
- Configured connected roads and intersections.

### 4.2 Vehicle Generation
- Generated vehicle routes using SUMO's randomTrips.py tool.
- Configured vehicle departure times.
- Simulated vehicle movement.

### 4.3 Traffic Monitoring
Python communicates with SUMO using TraCI.

The monitoring module collects:

- Simulation time.
- Active vehicle count.
- Average vehicle speed.
- Traffic density.
- Average waiting time.
- Number of halting vehicles.

### 4.4 Congestion Detection

The congestion detector analyses traffic measurements and classifies conditions into:

- LOW
- MODERATE
- HIGH
- NO TRAFFIC

The initial classification uses average speed and halting vehicle ratio.

## 5. Output Files

### traffic_data.csv

Contains raw traffic simulation measurements.

### traffic_analysis.csv

Contains traffic measurements along with their corresponding congestion classifications.

## 6. Installation Requirements

- SUMO
- Python 3.12
- TraCI
- SUMOLib
- Pandas
- NumPy

Install Python packages:

```bash
python -m pip install traci sumolib pandas numpy
```

## 7. Running the Simulation

From the repository root:

```bash
sumo-gui -c traffic_simulation/config/eco_twin.sumocfg
```

## 8. Running Traffic Monitoring

```bash
python traffic_simulation/scripts/traffic_monitor.py
```

## 9. Running Congestion Detection

```bash
python traffic_simulation/scripts/congestion_detector.py
```

## 10. Current Development Status

- [x] SUMO environment setup.
- [x] Road network generation.
- [x] Vehicle route generation.
- [x] Traffic simulation.
- [x] Python and TraCI integration.
- [x] Traffic data collection.
- [x] CSV data export.
- [x] Basic congestion detection.

## 11. Future Improvements

- Multiple traffic demand scenarios.
- Improved traffic congestion analysis.
- Traffic signal monitoring.
- Advanced traffic metrics.
- Integration with other Eco Twin modules.
- Real-time traffic data exchange.