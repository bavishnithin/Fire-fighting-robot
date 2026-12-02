Code for manually testing the robot using laptop keyboard controls.
### 🎮 Manual Control Test

The `Manual_Control_Test` folder contains `manual_control.py` and `rover_server.py`, used to test the rover's motors, camera, movement, and water pump before autonomous operation.

**Requirements and Configuration:**
- `manual_control.py` runs on a Windows laptop; requires Python and OpenCV (`opencv-python`).
- `rover_server.py` runs on the Raspberry Pi; requires OpenCV, Flask, and RPi.GPIO.
- Update `PI_IP` in `manual_control.py` with the Raspberry Pi's current IP address.
- Both programs use UDP port `5005` for control and HTTP port `5000` for the camera feed.
- Ensure the required Python packages are installed on the respective devices.

**Keyboard Controls:**

| Key | Function |
|---|---|
| W / S | Move forward / backward |
| A / D | Turn left / right |
| E / C | Increase / decrease speed |
| P | Toggle water pump ON / OFF |
| Space | Stop the rover |
| Q | Quit the program |

**Note:** The IP address in the code is a private network address and may need to be updated when connecting to a different Wi-Fi network.
