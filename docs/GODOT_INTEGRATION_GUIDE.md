# Godot Integration Guide
Complete guide to integrate logistics simulation with Godot

## Current Status
✅ **WEB Server**: Running at http://127.0.0.1:5000
✅ **Simulation System**: Fixed and working
✅ **API Endpoints**: All accessible
✅ **Godot Scripts**: Ready to use

## Step 1: Copy Godot Scripts

Copy these files from `web_interface/godot/` to your Godot project:

```
SimulationClient.gd     - HTTP client for server communication
SimulationUI.gd         - User interface controller  
NetworkView.gd          - Network visualization renderer
```

### Recommended folder structure in Godot:
```
your_godot_project/
├── project.godot
├── scenes/
│   ├── main.tscn
│   └── simulation_ui.tscn
├── scripts/
│   ├── SimulationClient.gd    (copied)
│   ├── SimulationUI.gd        (copied)
│   └── NetworkView.gd         (copied)
└── resources/
```

## Step 2: Create Scene Structure in Godot

### Option A: Manual Setup
1. **Create a Control node** (this will be your main UI)
2. **Add Script** to it: select `SimulationUI.gd`
3. **Create child nodes**:
   - `Node` (name: "SimulationClient") → set script to `SimulationClient.gd`
   - `Control` (name: "NetworkView") → set script to `NetworkView.gd`
   - `Panel` (name: "Panel") for UI controls

### Option B: Use Pre-made Template (recommended)

Create a new scene with this structure:

```gdscript
# Save as: scenes/simulation_ui.tscn
[gd_scene load_steps=7 format=3]

[ext_resource type="Script" path="res://scripts/SimulationClient.gd" id="1"]
[ext_resource type="Script" path="res://scripts/SimulationUI.gd" id="2"]
[ext_resource type="Script" path="res://scripts/NetworkView.gd" id="3"]

[node name="SimulationUI" type="Control"]
script = ExtResource("2")

[node name="SimulationClient" type="Node" parent="."]
script = ExtResource("1")

[node name="NetworkView" type="Control" parent="."]
script = ExtResource("3")
position = Vector2(300, 50)
size = Vector2(600, 400)

[node name="Panel" type="Panel" parent="."]
layout_mode = 1
anchors_preset = 0
size = Vector2(280, 500)
position = Vector2(10, 50)

[node name="VBoxContainer" type="VBoxContainer" parent="Panel"]
layout_mode = 1
anchors_preset = 17
offset_left = 10.0
offset_top = 10.0
offset_right = -10.0
offset_bottom = -10.0

[node name="StatusLabel" type="Label" parent="Panel/VBoxContainer"]
text = "Server: Not Connected"

[node name="ConnectButton" type="Button" parent="Panel/VBoxContainer"]
text = "Connect to Server"

[node name="RunTestButton" type="Button" parent="Panel/VBoxContainer"]
text = "Run Test Simulation"
disabled = true

[node name="HSeparator" type="HSeparator" parent="Panel/VBoxContainer"]

[node name="InputLabel" type="Label" parent="Panel/VBoxContainer"]
text = "Input Data:"

[node name="InputEditor" type="TextEdit" parent="Panel/VBoxContainer"]
size_flags_vertical = 3
custom_minimum_size = Vector2(0, 150)

[node name="OutputLabel" type="Label" parent="Panel/VBoxContainer"]
text = "Results:"

[node name="OutputDisplay" type="RichTextLabel" parent="Panel/VBoxContainer"]
size_flags_vertical = 3
custom_minimum_size = Vector2(0, 150)
```

## Step 3: Connect UI Elements

After creating the scene, connect the UI elements in the SimulationUI script:

1. Select the `SimulationUI` node
2. Go to the **Node** tab
3. Connect the signals:
   - `SimulationClient.simulation_completed` → `_on_simulation_completed`
   - `SimulationClient.simulation_error` → `_on_simulation_error`
   - `SimulationClient.connection_status_changed` → `_on_connection_status_changed`

4. Or add this code to `SimulationUI` script:

```gdscript
func _ready():
    # Get references to child nodes
    var client = $SimulationClient
    var network_view = $NetworkView
    
    # Connect signals
    client.simulation_completed.connect(_on_simulation_completed)
    client.simulation_error.connect(_on_simulation_error)
    client.connection_status_changed.connect(_on_connection_status_changed)
    
    # Connect UI buttons (if using the template)
    if has_node("Panel/VBoxContainer/ConnectButton"):
        $Panel/VBoxContainer/ConnectButton.pressed.connect(_on_connect_button_pressed)
    if has_node("Panel/VBoxContainer/RunTestButton"):
        $Panel/VBoxContainer/RunTestButton.pressed.connect(_on_run_test_button_pressed)

func _on_connect_button_pressed():
    $SimulationClient.check_server_connection()

func _on_run_test_button_pressed():
    var input_data = $SimulationClient.create_test_input()
    $SimulationClient.run_simulation(input_data)

func _on_simulation_completed(sim_id: String, result: Dictionary):
    print("Simulation completed:", sim_id)
    # Update UI here

func _on_simulation_error(error_message: String):
    print("Simulation error:", error_message)
    # Show error in UI

func _on_connection_status_changed(is_connected: bool):
    print("Connection status:", is_connected)
    # Update UI status
```

## Step 4: Configure Server Settings

### Option A: In Editor
1. Select the `SimulationClient` node
2. In the Inspector, set:
   - `server_address`: "http://127.0.0.1"
   - `server_port`: 5000
   - `auto_connect`: true (optional)

### Option B: In Code
```gdscript
func _ready():
    $SimulationClient.server_address = "http://127.0.0.1"
    $SimulationClient.server_port = 5000
    $SimulationClient.auto_connect = true
```

## Step 5: Test the Integration

### Quick Test Script
Create a test script in Godot:

```gdscript
# test_integration.gd
extends Node

func _ready():
    # Create simulation client
    var client = load("res://scripts/SimulationClient.gd").new()
    add_child(client)
    
    # Configure server
    client.server_address = "127.0.0.1"
    client.server_port = 5000
    
    # Connect signals
    client.simulation_completed.connect(_on_simulation_completed)
    client.simulation_error.connect(_on_simulation_error)
    client.connection_status_changed.connect(_on_connection_status_changed)
    
    # Test connection
    print("Testing connection...")
    client.check_server_connection()

func _on_simulation_completed(sim_id: String, result: Dictionary):
    print("SUCCESS: Simulation completed!")
    print("  ID:", sim_id)
    print("  Tasks:", len(result.get("task_results", [])))
    
    # Print task details
    for task in result.get("task_results", []):
        print("    -", task.get("task_id"), ":", task.get("status"))

func _on_simulation_error(error_message: String):
    print("ERROR:", error_message)

func _on_connection_status_changed(is_connected: bool):
    if is_connected:
        print("Connected to server!")
        # Run a test simulation
        var client = get_node("SimulationClient")
        var test_data = client.create_test_input()
        client.run_simulation(test_data)
    else:
        print("Disconnected from server")
```

### Run the Test:
1. Save the script as `test_integration.gd`
2. Create a new scene with a Node
3. Attach the script
4. Run the scene

## Step 6: Create Complete UI (Optional)

For a complete user interface, create a `SimulationUI.tscn` with:

```gdscript
# Complete UI example
extends Control

@onready var client = $SimulationClient
@onready var network_view = $NetworkView
@onready var status_label = $Panel/StatusLabel
@onready var connect_button = $Panel/ConnectButton
@onready var run_button = $Panel/RunButton
@onready var input_editor = $Panel/InputEditor
@onready var output_display = $Panel/OutputDisplay

func _ready():
    # Connect signals
    client.simulation_completed.connect(_on_simulation_completed)
    client.simulation_error.connect(_on_simulation_error)
    client.connection_status_changed.connect(_on_connection_status_changed)
    
    # Set initial input
    input_editor.text = JSON.stringify(client.create_test_input(), "\t")

func _on_connect_button_pressed():
    status_label.text = "Connecting..."
    client.check_server_connection()

func _on_run_button_pressed():
    # Parse input from editor
    var json = JSON.new()
    var error = json.parse(input_editor.text)
    
    if error == OK:
        var input_data = json.get_data()
        client.run_simulation(input_data)
        status_label.text = "Running simulation..."
    else:
        output_display.text = "Input JSON error: " + json.get_error_message()

func _on_simulation_completed(sim_id: String, result: Dictionary):
    status_label.text = "Simulation completed: " + sim_id
    
    # Update output display
    var output = "Simulation Results (ID: " + sim_id + ")\n"
    output += "=" * 40 + "\n"
    
    for task in result.get("task_results", []):
        output += task.get("task_id") + ": " + task.get("status") + "\n"
    
    output_display.text = output
    
    # Update network view
    network_view.update_network(result)

func _on_simulation_error(error_message: String):
    status_label.text = "Error: " + error_message
    output_display.text = "ERROR: " + error_message

func _on_connection_status_changed(is_connected: bool):
    if is_connected:
        status_label.text = "Connected to server"
        connect_button.text = "Disconnect"
        run_button.disabled = false
    else:
        status_label.text = "Disconnected"
        connect_button.text = "Connect"
        run_button.disabled = true
```

## Step 7: Test Complete Workflow

1. **Start WEB Server** (if not already running):
   ```bash
   cd C:\Users\28702\Desktop\my-claude-projects\projects\logistics-sim
   scripts\start_webserver.bat
   ```

2. **Open Godot Project** with the integrated scripts

3. **Run the SimulationUI scene**

4. **Test connection** → Click "Connect to Server"

5. **Run test simulation** → Click "Run Test Simulation"

6. **Verify results** should appear in the UI and network view

## Troubleshooting

### Common Issues:

#### 1. "Cannot connect to server"
- Check if server is running: `curl http://127.0.0.1:5000/api/status`
- Verify firewall isn't blocking port 5000
- Ensure correct server address (127.0.0.1:5000)

#### 2. "Script compilation error"
- Ensure using Godot 4.x
- Check syntax in .gd files
- Verify all required nodes exist in scene

#### 3. "Network view not showing"
- Verify NetworkView node is visible
- Check that simulation data contains network information
- Ensure NetworkView.update_network() is being called

#### 4. "Simulation results empty"
- Check server logs for errors
- Verify input data format is correct
- Test with `curl -X POST http://127.0.0.1:5000/api/simulate ...`

### Debug Commands:

```gdscript
# Print debug information
print("Server address:", client.server_address)
print("Server port:", client.server_port)
print("Is connected:", client._is_connected)

# Test direct HTTP request
var http_request = HTTPRequest.new()
add_child(http_request)
http_request.request("http://127.0.0.1:5000/api/status")
```

## Sample Integration Project

A complete Godot project example is available at:
- `godot_example/` directory (contains README with setup instructions)

## API Reference

### SimulationClient API:
```gdscript
.run_simulation(input_data)           # Run simulation
.check_server_connection()            # Test connection
.get_simulation_result(sim_id)        # Get result
.list_simulation_results()            # List all results
.run_test_simulation()                # Run test
.create_test_input()                  # Create test data
```

### Server API:
```
GET    /api/status      Server status
POST   /api/simulate    Run simulation
GET    /api/results     List results
GET    /api/test        Test endpoint
GET    /api/docs        API documentation
```

## Next Steps

1. **Customize UI** - Modify SimulationUI.gd for your needs
2. **Add features** - Save/load simulations, export data
3. **Enhance visualization** - 3D rendering, animations
4. **Multi-player** - Multiple Godot clients connecting to one server

## Support

1. Check server logs: `web_interface/logs/web_server.log`
2. Test API manually with curl commands
3. Run simple demo: `python simple_demo.py`
4. Check Godot output in console

---

**Success Criteria:**
- ✅ Godot connects to http://127.0.0.1:5000
- ✅ Simulation requests are sent and received
- ✅ Results display in Godot UI
- ✅ Network visualization updates