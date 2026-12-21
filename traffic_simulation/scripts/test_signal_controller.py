import traci
from signal_controller import SignalController

CONFIG_FILE = "traffic_simulation/config/signal_simulation.sumocfg"

try:
    # Start SUMO
    traci.start(["sumo", "-c", CONFIG_FILE])

    controller = SignalController()

    print("\n===== ECO TWIN SIGNAL CONTROLLER TEST =====")

    # Advance simulation
    for step in range(5):
        traci.simulationStep()

        print(f"\nSimulation Step: {step + 1}")

        # Read all four junctions
        states = controller.get_all_traffic_states()

        for state in states:
            print(state)

    # Test phase information
    print("\n===== TESTING SIGNAL CONTROL =====")

    junction_id = "A1"
    current_phase = traci.trafficlight.getPhase(junction_id)
    phase_count = controller.get_phase_count(junction_id)

    print("Current phase:", current_phase)
    print("Available phases:", phase_count)

    # Change to the next available phase
    next_phase = (current_phase + 1) % phase_count

    controller.change_phase(junction_id, next_phase)

    print("New phase:", traci.trafficlight.getPhase(junction_id))

    print("\nController test completed successfully!")

finally:
    if traci.isLoaded():
        traci.close()