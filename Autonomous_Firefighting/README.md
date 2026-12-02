# Autonomous Control

This folder contains the Python programs for autonomous operation of the firefighting rover using YOLO-based fire detection.

## Files
- `auto_fire.py` – Main autonomous control program.
- `view_auto_fire.py` – Displays the live camera feed on the laptop.
- best.pt – YOLO model weights required for fire detection. Keep this file on the Raspberry Pi at the path specified in auto_fire.py. Download from the link in main README file.

## Dependencies
- **Raspberry Pi:** Python 3, Ultralytics, PyTorch, OpenCV, RPi.GPIO.
- **Laptop:** Python 3, OpenCV.

## Network Configuration
- Update the Raspberry Pi's IP address in `view_auto_fire.py` whenever its network IP changes.
- Ensure both devices are connected to the same network.
- Video communication uses TCP port `5002`.

## Execution
1. Run `auto_fire.py` on the Raspberry Pi.
2. Run `view_auto_fire.py` on the laptop to view the live camera feed.
