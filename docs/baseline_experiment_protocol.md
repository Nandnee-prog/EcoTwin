# Baseline Experiment Protocol

## 1. Purpose

This document defines a proposed evaluation protocol for comparing fixed-time traffic signal control with reinforcement learning-based adaptive control in EcoTwin.

The objective is to establish a consistent and reproducible comparison methodology.

## 2. Control Strategies

### Fixed-Time Control

Traffic signals follow predefined phase durations and a fixed signal cycle.

### Reinforcement Learning Control

An RL agent observes traffic conditions and selects valid signal-control actions based on its learned policy.

## 3. Experimental Conditions

Both strategies should use identical:

- Road network configuration.
- Traffic demand and vehicle routes.
- Simulation duration.
- Simulation step length.
- Vehicle and emission settings.
- Initial simulation conditions.

Different random seeds may be evaluated to understand result variability.

## 4. Evaluation Metrics

The following metrics will be collected:

- Average vehicle waiting time.
- Average vehicle travel time.
- Total vehicle throughput.
- Traffic queue length.
- Total simulated vehicle CO2 emissions.

Training reward progression will be recorded separately for the RL agent.

## 5. Experimental Procedure

1. Load the selected SUMO network and traffic demand.
2. Configure the fixed-time signal strategy.
3. Run the simulation and collect evaluation metrics.
4. Reset the scenario using the same experimental conditions.
5. Run the RL-based signal strategy.
6. Collect the same evaluation metrics.
7. Repeat experiments using selected random seeds.
8. Compare the aggregated results.

## 6. Result Analysis

Results should be organized in a common table.

For each metric, report the baseline value, RL value, and relative change where applicable.

Lower waiting time, travel time, queue length, and simulated CO2 emissions are generally desirable. Higher throughput is desirable.

Metric definitions and units must remain consistent across both strategies.

## 7. Reproducibility

Each experiment should record:

- SUMO configuration.
- Traffic demand configuration.
- Simulation duration and step length.
- Random seed.
- Controller configuration.
- RL model and checkpoint identifier, where applicable.
- Software and dependency versions.

## 8. Limitations

SUMO emission outputs represent simulated vehicle emissions under the configured model.

They do not directly measure atmospheric CO2 concentration or establish real-world pollution reduction.

## 9. Implementation Status

This document defines a proposed evaluation protocol.

The experiments, measurements, and comparative results have not yet been completed or verified.
