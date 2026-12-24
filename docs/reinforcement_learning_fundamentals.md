# Reinforcement Learning Fundamentals for EcoTwin

## 1. What is Reinforcement Learning?

Reinforcement Learning (RL) is a machine learning approach in which an agent learns to make decisions by interacting with an environment and receiving rewards or penalties.

## 2. Core Components

### Agent
The decision-making entity that learns a strategy. In EcoTwin, the agent represents the traffic signal controller.

### Environment
The system in which the agent operates. In EcoTwin, SUMO provides the simulated urban traffic environment.

### State
The information describing the current environment. It may include vehicle queues, waiting times, traffic density, and signal status.

### Action
A decision taken by the agent. In EcoTwin, an action may select a valid traffic signal phase.

### Reward
Feedback received after an action. The reward function will encourage better traffic flow and discourage excessive waiting and congestion.

## 3. Agent-Environment Interaction

1. The environment provides the current traffic state.
2. The agent observes the state.
3. The agent selects an action.
4. The environment applies the action.
5. The environment provides updated observations and a reward.
6. The agent uses this feedback to improve its future decisions.

## 4. Application in EcoTwin

EcoTwin will explore RL-based traffic signal control to improve traffic management in a simulated urban road network.

The agent will use traffic observations to select signal actions. Its performance will be evaluated against a fixed-time traffic signal baseline.

## 5. Important RL Concepts

- Policy: The strategy used by the agent to select actions.
- Episode: A sequence of interactions between the agent and environment.
- Return: The cumulative reward collected over time.
- Exploration: Trying different actions to learn their outcomes.
- Exploitation: Selecting actions based on the current learned policy.

## 6. Project Status

This document introduces the theoretical foundation of reinforcement learning. The actual EcoTwin RL environment, reward function, and agent implementation remain pending development and verification.
