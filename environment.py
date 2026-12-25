
import gymnasium as gym
from gymnasium import spaces
import numpy as np


class TrafficEnvironment(gym.Env):

    def __init__(self):

        super().__init__()

        # Two possible traffic signal actions
        self.action_space = spaces.Discrete(2)

        # Number of waiting vehicles on two roads
        self.observation_space = spaces.Box(
            low=0,
            high=100,
            shape=(2,),
            dtype=np.float32
        )

        self.vehicles = np.array([10, 10], dtype=np.float32)

    def reset(self, seed=None, options=None):

        super().reset(seed=seed)

        self.vehicles = np.array([10, 10], dtype=np.float32)

        return self.vehicles, {}

    def step(self, action):

        if action == 0:
            self.vehicles[0] = max(0, self.vehicles[0] - 3)
        else:
            self.vehicles[1] = max(0, self.vehicles[1] - 3)

        reward = -sum(self.vehicles)

        terminated = False
        truncated = False

        return self.vehicles, reward, terminated, truncated, {}


# Create the environment
env = TrafficEnvironment()

# Start the environment
observation, info = env.reset()

print("Initial traffic:", observation)

# Let the agent choose actions randomly
for step in range(5):

    action = env.action_space.sample()

    observation, reward, terminated, truncated, info = env.step(action)

    print("Step:", step + 1)
    print("Action:", action)
    print("Traffic:", observation)
    print("Reward:", reward)
    print("-------------------")