#!/usr/bin/env python3
"""Raspberry Pi 5 autonomous fire-approach controller."""

import time
import socket
import struct
import cv2
import RPi.GPIO as GPIO
from ultralytics import YOLO

# ---------- SETTINGS ----------
MODEL_PATH = "/home/ragul/best.pt"
CAMERA_ID = 0
STREAM_PORT = 5002
RELAY_PIN = 16

# L298N direction inputs (BCM numbering)
LEFT_IN1 = 25
LEFT_IN2 = 27
RIGHT_IN1 = 22
RIGHT_IN2 = 23

# L298N enable pins connected to BCM GPIO 12 and GPIO 13.
# Remove ENA/ENB jumpers and connect the enable pins to these GPIOs for full-on control.
ENA = 12
ENB = 13

CONFIDENCE = 0.45
IMAGE_SIZE = 320

# Slightly wider horizontal alignment tolerance (normalized frame width).
CENTER_TOLERANCE = 0.14

# Fire bounding-box height / frame height.
# The wider middle range is the ordinary spray/target zone.
FORWARD_BELOW = 0.28
REVERSE_ABOVE = 0.52

# Use bounding-box height as a simple proximity estimate.
# Between these thresholds is the stationary spray/idle buffer zone.
TURN_SECONDS = 0.10
FORWARD_SECONDS = 0.30
REVERSE_SECONDS = 0.18
REVERSE_SPEED = 0.55  # reverse more gently than full-speed forward

PUMP_CONFIRM_FRAMES = 3
PUMP_MAX_SECONDS = 3.0
PUMP_REST_SECONDS = 0.5  # brief pause before re-spraying if the same fire remains
JPEG_QUALITY = 75
POST_TURN_WAIT_SECONDS = 2.5


# ---------- GPIO / MOTOR CONTROL ----------
def pump_off():
    # Preserve the relay OFF method previously used on this rover.
    GPIO.setup(RELAY_PIN, GPIO.IN)


def pump_on():
    # Active-low relay ON.
    GPIO.setup(RELAY_PIN, GPIO.OUT, initial=GPIO.LOW)


def set_motor_speeds(left, right):
    left = max(-1.0, min(1.0, float(left)))
    right = max(-1.0, min(1.0, float(right)))

    if left > 0:
        GPIO.output(LEFT_IN1, GPIO.HIGH)
        GPIO.output(LEFT_IN2, GPIO.LOW)
    elif left < 0:
        GPIO.output(LEFT_IN1, GPIO.LOW)
        GPIO.output(LEFT_IN2, GPIO.HIGH)
    else:
        GPIO.output(LEFT_IN1, GPIO.LOW)
        GPIO.output(LEFT_IN2, GPIO.LOW)

    if right > 0:
        GPIO.output(RIGHT_IN1, GPIO.HIGH)
        GPIO.output(RIGHT_IN2, GPIO.LOW)
    elif right < 0:
        GPIO.output(RIGHT_IN1, GPIO.LOW)
        GPIO.output(RIGHT_IN2, GPIO.HIGH)
    else:
        GPIO.output(RIGHT_IN1, GPIO.LOW)
        GPIO.output(RIGHT_IN2, GPIO.LOW)

    GPIO.output(ENA, GPIO.HIGH if left != 0 else GPIO.LOW)
    GPIO.output(ENB, GPIO.HIGH if right != 0 else GPIO.LOW)

def stop_motors():
    set_motor_speeds(0, 0)


def forward():
    set_motor_speeds(1.0, 1.0)


def reverse():
    # Lower reverse speed helps avoid backing away too abruptly.
    set_motor_speeds(-REVERSE_SPEED, -REVERSE_SPEED)


def turn_left():
    # Reversed from the previous mapping because the observed physical turn was opposite.
    set_motor_speeds(1.0, -1.0)


def turn_right():
    # Reversed from the previous mapping because the observed physical turn was opposite.
    set_motor_speeds(-1.0, 1.0)


def get_fire_box(result):
    """Return the highest-confidence Fire box as x1, y1, x2, y2, confidence."""
    best = None
    if result.boxes is None:
        return None

    for box in result.boxes:
        cls_id = int(box.cls[0].item())
        name = str(result.names.get(cls_id, cls_id)).strip().lower()
        if name != "fire":
            continue

        confidence = float(box.conf[0].item())
        if confidence < CONFIDENCE:
            continue

        coords = box.xyxy[0].tolist()
        candidate = (*[float(v) for v in coords], confidence)
        if best is None or confidence > best[4]:
            best = candidate

    return best


def send_frame(client, frame):
    success, encoded = cv2.imencode(
        ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
    )
    if not success:
        raise RuntimeError("Could not encode camera frame")

    data = encoded.tobytes()
    client.sendall(struct.pack("!I", len(data)) + data)


# ---------- MAIN ----------
def main():

    GPIO.setwarnings(False)
    GPIO.setmode(GPIO.BCM)

    camera = None
    server = None
    client = None
    pump_started = None
    pump_attempted = False
    pump_cooldown_until = 0.0
    target_count = 0

    try:
        # Configure motor direction pins and enable pins; no PWM is used.
        for pin in (LEFT_IN1, LEFT_IN2, RIGHT_IN1, RIGHT_IN2):
            GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)

        GPIO.setup([ENA, ENB], GPIO.OUT, initial=GPIO.LOW)
        stop_motors()
        pump_off()
        print("Full-on motor drive ready: BCM GPIO12/ENA and GPIO13/ENB.")

        print("Loading YOLO model...")
        model = YOLO(MODEL_PATH)

        camera = cv2.VideoCapture(CAMERA_ID)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
        camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if not camera.isOpened():
            raise RuntimeError("Cannot open camera /dev/video0")

        # Wait for the laptop viewer before autonomous movement.
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", STREAM_PORT))
        server.listen(1)

        print(f"Waiting for laptop viewer on port {STREAM_PORT}...")
        client, address = server.accept()
        print("Laptop connected:", address)
        print("Autonomous mode started. Ctrl+C stops the rover.")
        print("Keep wheels raised and pump disconnected for initial testing.")

        while True:
            ok, frame = camera.read()
            if not ok:
                stop_motors()
                pump_off()
                pump_started = None
                pump_attempted = False
                target_count = 0
                raise RuntimeError("Camera read failed; rover stopped")

            height, width = frame.shape[:2]
            result = model.predict(
                frame,
                imgsz=IMAGE_SIZE,
                conf=CONFIDENCE,
                device="cpu",
                verbose=False,
            )[0]

            fire = get_fire_box(result)
            annotated = result.plot()
            action = "NO FIRE: STOP + PUMP OFF"

            if fire is None:
                stop_motors()
                pump_off()
                pump_started = None
                pump_attempted = False
                target_count = 0
            else:
                x1, y1, x2, y2, confidence = fire
                box_center_x = (x1 + x2) / 2
                box_width = max(0, x2 - x1)
                box_height_pixels = max(0, y2 - y1)
                box_height = box_height_pixels / height
                box_area_ratio = (box_width * box_height_pixels) / (width * height)
                horizontal_error = (box_center_x - width / 2) / width

                cv2.putText(
                    annotated,
                    f"Fire {confidence:.2f} | H {box_height:.0%} | Area {box_area_ratio:.0%}",
                    (8, height - 8),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    (0, 255, 255),
                    1,
                )

                # PRIORITY 1: Too close -> reverse gently without turning.
                # This prevents a close fire from being handled by the alignment branch.
                if box_height > REVERSE_ABOVE:
                    stop_motors()
                    pump_off()
                    pump_started = None
                    pump_attempted = False
                    target_count = 0
                    reverse()
                    time.sleep(REVERSE_SECONDS)
                    stop_motors()
                    action = "TOO CLOSE: SLOW REVERSE"

                # PRIORITY 2: Far away -> align and approach.
                elif box_height < FORWARD_BELOW:
                    if horizontal_error < -CENTER_TOLERANCE:
                        stop_motors()
                        pump_off()
                        pump_started = None
                        pump_attempted = False
                        target_count = 0
                        turn_left()
                        time.sleep(TURN_SECONDS)
                        stop_motors()
                        action = "TURN LEFT"
                    elif horizontal_error > CENTER_TOLERANCE:
                        stop_motors()
                        pump_off()
                        pump_started = None
                        pump_attempted = False
                        target_count = 0
                        turn_right()
                        time.sleep(TURN_SECONDS)
                        stop_motors()
                        action = "TURN RIGHT"
                    else:
                        stop_motors()
                        pump_off()
                        pump_started = None
                        pump_attempted = False
                        target_count = 0
                        forward()
                        time.sleep(FORWARD_SECONDS)
                        stop_motors()
                        action = "CENTERED: FORWARD BURST"

                # PRIORITY 3: Middle buffer/idle zone -> do not move; spray.
                # Small horizontal errors are tolerated here so turning is not mandatory.
                else:
                    stop_motors()
                    target_count += 1
                    action = f"SPRAY BUFFER: {target_count}/{PUMP_CONFIRM_FRAMES}"

                    if target_count >= PUMP_CONFIRM_FRAMES:
                        now = time.monotonic()

                        # Re-trigger after a short rest if the same fire is still
                        # detected in the spray buffer, instead of latching off forever.
                        if (not pump_attempted) and now >= pump_cooldown_until:
                            pump_on()
                            pump_started = now
                            pump_attempted = True
                            action = "SPRAY BUFFER: PUMP ON"
                        elif pump_started is not None and now - pump_started >= PUMP_MAX_SECONDS:
                            pump_off()
                            pump_started = None
                            pump_attempted = False
                            pump_cooldown_until = now + PUMP_REST_SECONDS
                            action = "PUMP REST: RECHECKING FIRE"
                        elif pump_started is None and now < pump_cooldown_until:
                            pump_off()
                            action = "PUMP REST: WAITING"
                    else:
                        pump_off()
                        pump_started = None
                        pump_attempted = False

            cv2.putText(
                annotated,
                action,
                (8, 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.48,
                (0, 255, 255),
                1,
            )

            # Send the result of this decision immediately to the laptop viewer.
            send_frame(client, annotated)

            # After a turn, hold still for 4 seconds, then analyze a new camera frame.
            # The viewer stream pauses during this deliberate recheck interval.
            if action in ("TURN LEFT", "TURN RIGHT"):
                time.sleep(POST_TURN_WAIT_SECONDS)

    except KeyboardInterrupt:
        print("\nStopping on Ctrl+C.")
    finally:
        # Stop motors and turn off pump before releasing GPIO.
        try:
            stop_motors()
        except Exception as exc:
            print(f"Warning while stopping motors: {exc}")

        try:
            pump_off()
        except Exception as exc:
            print(f"Warning while switching pump off: {exc}")

        if camera is not None:
            camera.release()
        if client is not None:
            try:
                client.close()
            except OSError:
                pass
        if server is not None:
            try:
                server.close()
            except OSError:
                pass

        GPIO.cleanup()

        print("Motors stopped; pump OFF; GPIO cleaned up.")


if __name__ == "__main__":
    main()
