import traci
from adaptive_signal_controller import AdaptiveSignalController

CONFIG_FILE = "traffic_simulation/config/high_traffic_signals.sumocfg"

try:
    traci.start(["sumo", "-c", CONFIG_FILE])

    adaptive_controller = AdaptiveSignalController()

    print("\n===== ECOTWIN ADAPTIVE SIGNAL TEST =====")

    for step in range(100):

        traci.simulationStep()

        print(f"\nSimulation Step: {step + 1}")

        adaptive_controller.optimize_signals()

    print("\nAdaptive controller test completed!")

finally:
    if traci.isLoaded():
        traci.close()