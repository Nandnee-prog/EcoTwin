# Adaptive Traffic Signal Control Design

## 1. Overview

EcoTwin explores reinforcement learning-based adaptive traffic signal control in a simulated urban road network.

The objective is to improve traffic flow by adapting signal decisions to changing traffic conditions.

## 2. Fixed-Time and Adaptive Signal Control

### Fixed-Time Control

Fixed-time control uses predefined signal durations and phase sequences.

Its timing does not automatically adapt to changing traffic demand.

### Adaptive Control

Adaptive control uses observed traffic conditions to select signal actions.

An RL-based controller can learn a policy through repeated interaction with the traffic simulation.

## 3. Observation Space Considerations

Potential observation features include:

- Vehicle count per incoming direction.
- Queue length per incoming lane.
- Accumulated vehicle waiting time.
- Current traffic signal phase.
- Traffic density.

The final observation space must be selected after examining the SUMO network and available TraCI measurements.

## 4. Action Space Considerations

Two possible approaches are:

### Discrete Actions

- Select North-South green phase.
- Select East-West green phase.
- Maintain the current valid phase.

### Continuous or Parameterized Actions

The controller may also determine green duration within predefined limits.

The final action representation will depend on the selected RL algorithm and signal-control design.

## 5. Traffic Signal Safety Constraints

The RL agent must not independently override essential traffic safety rules.

The controller should enforce:

- No conflicting green phases.
- Minimum and maximum green durations.
- Required yellow transitions.
- Valid phase sequences.
- Safe transition handling.

A safety layer should validate agent actions before applying them through TraCI.

## 6. Reward Function Considerations

Potential reward components include:

- Vehicle waiting time.
- Queue length.
- Traffic throughput.
- Simulated vehicle CO2 emissions.

The reward function may combine these metrics using normalized values and configurable weights.

The final formula and weights require simulation-based experimentation.

## 7. Evaluation Strategy

Adaptive control should be compared against a fixed-time baseline under identical simulation scenarios.

Potential evaluation metrics:

- Average waiting time.
- Average travel time.
- Vehicle throughput.
- Total simulated CO2 emissions.
- Traffic congestion.

Experiments should use reproducible traffic demand and simulation settings.

## 8. Pending Design Decisions

The following decisions remain open:

1. Final SUMO network and junction configuration.
2. Exact observation-space dimensions.
3. Valid signal phases and action mapping.
4. Fixed or variable green duration.
5. Final reward formula and component weights.
6. PPO or DQN algorithm selection.
7. Simulation-based safety and performance validation.

## 9. Implementation Status

This document records the proposed adaptive traffic signal control design considerations.

It does not represent a completed traffic controller, trained RL model, or verified performance result.
