# EcoTwin - Technology Stack

## 1. Programming Language
Python is used for simulation integration, reinforcement learning, data processing, and backend development.

## 2. Traffic Simulation
- SUMO: Simulates urban traffic, vehicles, roads, and traffic signals.
- TraCI: Connects Python with SUMO for retrieving traffic data and controlling signals.

## 3. Reinforcement Learning
- Gymnasium: Defines the RL environment, observations, actions, and rewards.
- Ray RLlib: Supports PPO agent training and evaluation.
- PyTorch: Supports deep learning operations.

## 4. Backend
- FastAPI: Provides backend APIs.
- Uvicorn: Runs the FastAPI application.
- WebSockets: Supports real-time communication.

## 5. Frontend
- React: Builds the interactive dashboard.
- Deck.gl / Leaflet: Supports geographical traffic visualization.

## 6. Data Analysis
- NumPy: Numerical computations.
- Pandas: Traffic data processing.
- Matplotlib: Data visualization.
- Scikit-learn: Analytical and machine learning utilities.

## 7. Development Tools
- Git and GitHub: Version control and source code management.
- Docker: Supports reproducible application environments.

## 8. Integration Overview
SUMO generates traffic simulation data. TraCI connects the simulation with Python. The RL agent processes observations and selects traffic signal actions. FastAPI and WebSockets communicate relevant information to the React dashboard.

## 9. Development Status
This document describes the proposed technology stack. Actual integration, compatibility, and functionality will be verified during implementation.
