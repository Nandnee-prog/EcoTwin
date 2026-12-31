# Reinforcement Learning Environment Design

## 1. Purpose

The EcoTwin RL environment will connect the SUMO traffic simulator with a reinforcement learning agent through TraCI and the Gymnasium API.

It will provide traffic observations, execute agent actions, and calculate rewards.

## 2. Environment Responsibilities

The environment will be responsible for:

- Starting and resetting SUMO simulations.
- Collecting traffic information through TraCI.
- Converting simulation data into observations.
- Validating and applying agent actions.
- Advancing simulation steps.
- Calculating rewards.
- Returning episode status and diagnostic information.

## 3. Gymnasium API

### reset()

The reset method will initialize a new simulation episode.

It will return:

- Initial observation.
- Additional initialization information.

### step(action)

The step method will process an agent action and advance the simulation.

It will return:

- observation: Updated traffic observation.
- reward: Feedback calculated from traffic metrics.
- terminated: Whether a natural terminal condition occurred.
- truncated: Whether an external episode limit was reached.
- info: Additional diagnostic and evaluation metrics.

### close()

The close method will safely release simulation and TraCI resources.

## 4. Observation Space

Potential observation features include:

- Vehicle counts by incoming direction.
- Queue lengths.
- Accumulated waiting times.
- Current traffic signal phase.

The final observation dimensions and data types will be determined after inspecting the SUMO network.

## 5. Action Space

The initial design may use discrete actions representing valid traffic signal phases.

Variable green duration may be considered as a future extension.

All actions must pass through traffic signal safety validation before execution.

## 6. Reward Calculation

Potential reward components:

- Average or cumulative waiting time.
- Queue length.
- Vehicle throughput.
- Simulated vehicle CO2 emissions.

Reward components should be normalized where appropriate.

The final reward formula and weights require controlled simulation experiments.

## 7. SUMO and TraCI Integration

The proposed interaction sequence is:

1. Gymnasium environment receives an action.
2. The controller validates the action.
3. TraCI applies the corresponding signal command.
4. SUMO advances the simulation.
5. TraCI collects updated traffic metrics.
6. The environment constructs the next observation.
7. The reward and episode status are calculated.

## 8. Testing Considerations

The environment should be tested for:

- Correct observation shape and data types.
- Valid action handling.
- Reward calculation consistency.
- Episode termination and truncation.
- Safe simulation shutdown.
- Reproducible reset behavior.

Gymnasium environment checks should be performed before RL training.

## 9. Implementation Status

This document describes the proposed environment design.

The Gymnasium environment, SUMO integration, reward function, and automated tests have not been verified as implemented.
