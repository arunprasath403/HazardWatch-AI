"""
HazardWatch-AI: Unified Command-Line Interface.
"""
import sys
import argparse

def launch_edge():
    from edge.edge_worker import run
    print("\n🚀 Starting Edge Vision Worker...")
    run()

def launch_simulation():
    from tests.test_agent_simulation import sample_fire_event
    from backend.agent_runner import process_incident_telemetry
    print("\n🔥 Starting End-to-End Simulation Test...")
    process_incident_telemetry(sample_fire_event)

def launch_downloader():
    from edge.download_weights import main as dl_main
    dl_main()

def main():
    parser = argparse.ArgumentParser(description="HazardWatch-AI Command Center")
    parser.add_argument(
        "--mode", 
        choices=["edge", "simulate", "download"],
        default=None,
        help="Execution mode"
    )
    args = parser.parse_args()

    if args.mode == "edge":
        launch_edge()
    elif args.mode == "simulate":
        launch_simulation()
    elif args.mode == "download":
        launch_downloader()
    else:
        print("=" * 60)
        print("🛡️  HAZARDWATCH-AI: AUTONOMOUS SAFETY NETWORK")
        print("=" * 60)
        print("1. 🎥 Launch Live Edge Vision Worker (CCTV / Webcam)")
        print("2. 🧠 Run Bedrock AgentCore Simulation Test")
        print("3. 📥 Download / Verify YOLO Safety Weights")
        print("4. 🚪 Exit")
        print("=" * 60)

        choice = input("Select an option [1-4]: ").strip()
        if choice == "1":
            launch_edge()
        elif choice == "2":
            launch_simulation()
        elif choice == "3":
            launch_downloader()
        elif choice == "4":
            print("Exiting...")
            sys.exit(0)
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()