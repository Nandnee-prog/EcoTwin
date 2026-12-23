# EcoTwin - Traffic Simulation Design

## 1. Objective
The traffic simulation module will provide a virtual urban road network for testing traffic signal control strategies.

## 2. Simulation Components

### Road Network
A simulated urban network will contain interconnected roads, junctions, and lanes.

### Vehicles and Routes
Vehicles will follow predefined routes through the network to represent traffic demand.

### Traffic Signals
Signalized junctions will control vehicle movement through different traffic phases.

### Simulation Data
SUMO will provide vehicle-level information such as speed, waiting time, vehicle count, and simulated CO2 emissions.

## 3. Python Integration
TraCI will be used to connect Python with SUMO. It will allow the application to retrieve simulation data and control traffic signals programmatically.

## 4. Planned Simulation Workflow
1. Prepare the road network.
2. Configure vehicle routes and traffic demand.
3. Define traffic signal phases.
4. Run the simulation.
5. Retrieve traffic and emission information using TraCI.
6. Store relevant observations for analysis and reinforcement learning.

## 5. Design Considerations
- Use consistent simulation scenarios for baseline and RL evaluation.
- Keep simulation configuration separate from application code.
- Validate vehicle routes and traffic signal behavior before RL integration.
- Record simulation settings to support reproducible experiments.

## 6. Current Status
This document defines the proposed simulation design. Network creation, configuration, and simulation testing are pending implementation.
