#!/usr/bin/env python3
"""
Simple demo for logistics simulation and Godot integration
Uses only ASCII characters to avoid encoding issues
"""
import sys
import os
import time
import requests
from pathlib import Path

def test_server_connection():
    """Test if WEB server is running"""
    print("\n[1] Testing WEB server connection...")

    try:
        response = requests.get("http://127.0.0.1:5000/api/status", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"   OK: Server is running")
            print(f"   Status: {data.get('status', 'unknown')}")
            print(f"   Simulations: {data.get('simulation_count', 0)}")
            return True
        else:
            print(f"   ERROR: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"   ERROR: {e}")
        return False

def test_api_endpoints():
    """Test API endpoints"""
    print("\n[2] Testing API endpoints...")

    endpoints = [
        ("GET", "/api/status", "Server status"),
        ("GET", "/api/docs", "API documentation"),
        ("GET", "/api/test", "Test simulation"),
    ]

    all_ok = True
    for method, endpoint, desc in endpoints:
        try:
            response = requests.get(f"http://127.0.0.1:5000{endpoint}", timeout=5)
            status = "OK" if response.status_code == 200 else "ERROR"
            print(f"   {method} {endpoint}: {status} ({desc})")
            if response.status_code != 200:
                all_ok = False
        except Exception as e:
            print(f"   {method} {endpoint}: ERROR - {e}")
            all_ok = False

    return all_ok

def run_example_simulation():
    """Run example simulation"""
    print("\n[3] Running example simulation...")

    example_file = Path(__file__).parent / "examples" / "test_simple.json"

    if not example_file.exists():
        print(f"   ERROR: Example file not found: {example_file}")
        return False

    try:
        import json
        with open(example_file, 'r', encoding='utf-8') as f:
            example_data = json.load(f)

        # Modify sim_id to avoid duplicates
        if 'meta' not in example_data:
            example_data['meta'] = {}
        example_data['meta']['sim_id'] = f"demo_{int(time.time())}"

        print(f"   Sending simulation request...")
        response = requests.post(
            "http://127.0.0.1:5000/api/simulate",
            json=example_data,
            timeout=30
        )

        print(f"   Response: HTTP {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            status = result.get('status', 'unknown')
            sim_id = result.get('sim_id', 'unknown')

            print(f"   Simulation ID: {sim_id}")
            print(f"   Status: {status}")

            if status == 'success':
                data = result.get('data', {})
                task_results = data.get('task_results', [])
                print(f"   SUCCESS: {len(task_results)} tasks processed")

                # Show task details
                for i, task in enumerate(task_results[:3]):
                    print(f"     Task {i+1}: {task.get('task_id')} - {task.get('status')}")

                return True
            else:
                error_msg = result.get('error', 'Unknown error')
                print(f"   ERROR: {error_msg[:100]}")
                return False
        else:
            print(f"   ERROR: Request failed: {response.text[:100]}")
            return False

    except Exception as e:
        print(f"   ERROR: Simulation failed: {e}")
        return False

def check_godot_files():
    """Check Godot integration files"""
    print("\n[4] Checking Godot integration files...")

    godot_dir = Path(__file__).parent / "web_interface" / "godot"

    if not godot_dir.exists():
        print(f"   ERROR: Godot directory not found: {godot_dir}")
        return False

    files_needed = [
        "SimulationClient.gd",
        "SimulationUI.gd",
        "NetworkView.gd"
    ]

    all_found = True
    for filename in files_needed:
        file_path = godot_dir / filename
        if file_path.exists():
            size = file_path.stat().st_size
            print(f"   OK: {filename} ({size} bytes)")
        else:
            print(f"   ERROR: {filename} not found")
            all_found = False

    if all_found:
        print("\n   Godot integration files are ready!")
        print("   Copy these files to your Godot project:")
        print("     - SimulationClient.gd (HTTP client)")
        print("     - SimulationUI.gd (User interface)")
        print("     - NetworkView.gd (Network visualization)")

    return all_found

def main():
    """Main function"""
    print("="*60)
    print("Logistics Simulation and Godot Integration Demo")
    print("="*60)

    try:
        # Test 1: Server connection
        if not test_server_connection():
            print("\n[ERROR] WEB server is not running")
            print("Start server with: python web_interface/web_server.py")
            print("Or run: scripts/start_webserver.bat")
            return 1

        # Test 2: API endpoints
        test_api_endpoints()

        # Test 3: Run simulation
        print("\nRun simulation test? (y/n): ", end="")
        run_sim = input().strip().lower()
        if run_sim in ['y', 'yes']:
            run_example_simulation()
        else:
            print("Skipping simulation test")

        # Test 4: Godot files
        check_godot_files()

        print("\n" + "="*60)
        print("DEMO COMPLETE!")
        print("="*60)
        print("\nNext steps:")
        print("1. WEB server is running at http://127.0.0.1:5000")
        print("2. Copy .gd files to your Godot project")
        print("3. Create SimulationClient node in Godot")
        print("4. Set server address to: 127.0.0.1:5000")
        print("5. Test connection from Godot")
        print("\nAPI Documentation: http://127.0.0.1:5000/api/docs")

        return 0

    except KeyboardInterrupt:
        print("\nDemo interrupted by user")
        return 0
    except Exception as e:
        print(f"\nERROR: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())