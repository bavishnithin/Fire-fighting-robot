# 🔥 Autonomous Firefighting Rover

An autonomous firefighting rover designed to detect fire using a camera and an AI-based object detection model. The system uses a Raspberry Pi 5 to process live camera footage, control the rover's movement, and activate a water pump when fire is detected.

## Project Images

![Rover Testing](rover.jpg)

![Rover Overview](rover_overview.jpg)

![Hardware Assembly](hardware_assembly.jpg)


## 🚀 Features

- 🔥 AI-based fire detection using a pretrained YOLO model
- 📷 Real-time video capture using a USB webcam
- 🤖 Autonomous movement based on detected fire
- 💧 Automatic water pump activation
- 🍓 Raspberry Pi 5-based processing

## 🧩 System Workflow

1. The USB camera continuously captures video.
2. The YOLO model processes the frames and detects fire.
3. The rover analyses the detected fire's position and size.
4. Based on the detection, the rover decides whether to move, stop, or approach the fire.
5. The water pump is activated according to the programmed response logic.
6. The annotated video feed can be viewed on a connected laptop.

## 🛠️ Hardware Components

- Raspberry Pi 5
- Logitech C270 USB Webcam
- L298N Motor Driver
- Four DC Gear Motors
- Relay Module
- Water Pump
- Battery and Power Supply

Manual control was used during initial testing to verify the operation of the motors and hardware components.

## 🔧 Hardware Assembly and Power Connections

- **Raspberry Pi 5:** Powered independently using a DC power adapter.
- **Water Pump:** Powered by a separate 3.7V rechargeable lithium-ion battery and controlled through a relay module, which switches the pump ON and OFF.
- **L298N Motor Driver:** Powered using a separate battery pack consisting of two 3.7V rechargeable lithium-ion cells connected in series (7.4V nominal).
- **Motors:** The L298N motor driver's two output channels (OUT1–OUT2 and OUT3–OUT4) are connected to the left and right sides of the rover, respectively. Each side contains one front motor and one rear motor.
- **Camera:** Connected directly to the Raspberry Pi through a USB port.

**Note:** All power sources are kept separate for the Raspberry Pi, motors, and water pump. The Raspberry Pi and motor driver share a common ground for reliable control but this can be made by using a single battery of sufficient capacity also.

## 🔌 GPIO Connections

The following connections use BCM GPIO numbering.

| Component        | GPIO Pin |
| ---------------- | -------- |
| Left Motor IN1   | GPIO25   |
| Left Motor IN2   | GPIO27   |
| Right Motor IN3  | GPIO22   |
| Right Motor IN4  | GPIO23   |
| Motor Driver ENA | GPIO12   |
| Motor Driver ENB | GPIO13   |
| Water Pump Relay | GPIO16   |

## 🧠 Software and Technologies

- **Python** – Main programming language
- **OpenCV** – Camera capture and image processing
- **Ultralytics YOLO** – Object detection
- **PyTorch** – Model inference
- **RPi.GPIO** – Motor and relay control

## 🔥 Fire Detection Model

This project uses pretrained `best.pt` weights from the following Hugging Face repository:

**Model:** YOLO Fire and Smoke Detection
**Hugging Face account:** TommyNgx

[View the pretrained model](https://huggingface.co/TommyNgx/YOLOv10-Fire-and-Smoke-Detection)

The model is used to detect fire and smoke in camera frames. The downloaded weights are loaded locally on the Raspberry Pi, and inference is performed using the CPU.

The project uses the existing pretrained weights rather than training a new model from scratch.

## ▶️ Running the Project

**On the Raspberry Pi:**

1. Connect the camera and hardware components.
2. Activate the Python virtual environment.
3. Make sure the `best.pt` model file is available at the path specified in the code.
4. Run `auto_fire.py`.

**On the Laptop:**

1. Run `view_auto_fire.py`.
2. Connect to the Raspberry Pi using its current IP address.
3. The video window opens when the viewer connects and starts receiving the camera feed.

Press `Ctrl + C` to stop the programs.

## 📁 Project Files

| File / Folder | Description |
| --- | --- |
| `auto_fire.py` | Main autonomous fire detection and rover control program |
| `view_auto_fire.py` | Displays the live annotated video feed |
| `best.pt` | Pretrained fire detection model weights |
| `manual_control_test/` | Contains test programs to check motor operation, camera capture, and rover movements such as forward, backward, and turning manually using keyboard conttrol. |


