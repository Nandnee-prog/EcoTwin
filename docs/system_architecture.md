# EcoTwin - System Architecture

## 1. Project Overview

EcoTwin is a Reinforcement Learning-based urban traffic management project. It aims to optimize traffic signal phases to improve traffic flow, reduce vehicle waiting time, and minimize simulated vehicle CO2 emissions.

## 2. Proposed System Modules

### Module 1: Traffic Simulation
- Technology: SUMO and TraCI
- Create a simulated urban road network.
- Define vehicles, routes, traffic signals, and traffic demand.
- Collect traffic and vehicle emission data.

### Module 2: Reinforcement Learning Environment
- Technology: Python, Gymnasium, Ray RLlib, PyTorch
- Define observation and action spaces.
- Design a reward function for traffic signal optimization.
- Explore PPO-based traffic signal control.

### Module 3: Backend
- Technology: FastAPI, Uvicorn, WebSockets
- Provide communication between simulation, RL agent, and dashboard.
- Expose simulation metrics through backend interfaces.
- Support live dashboard updates.

### Module 4: Frontend Dashboard
- Technology: React, Deck.gl or Leaflet
- Visualize the simulated road network and vehicles.
- Display traffic signal states and performance metrics.
- Visualize simulated CO2 emission distribution.

### Module 5: Integration and Evaluation
- Connect the simulation, RL environment, backend, and frontend.
- Compare fixed-time and RL-based traffic signal control.
- Evaluate performance using consistent simulation scenarios.

## 3. Proposed Data Flow

1. SUMO generates simulated traffic conditions.
2. TraCI communicates simulation information to Python.
3. Gymnasium provides observations and actions to the RL agent.
4. The RL agent selects traffic signal actions.
5. FastAPI and WebSockets communicate relevant data to React.
6. The dashboard displays traffic conditions and performance metrics.

## 4. Evaluation Metrics

- Average vehicle waiting time.
- Average travel time.
- Traffic throughput.
- Total simulated vehicle CO2 emissions.
- Traffic congestion.
- Training reward progression.

## 5. Development Status

This document describes the proposed architecture. All modules and integrations are pending implementation and verification.

## 6. Important Assumption

SUMO emission outputs represent simulated vehicle emissions. They do not directly represent real-world atmospheric CO2 concentration or validated pollution dispersion.
