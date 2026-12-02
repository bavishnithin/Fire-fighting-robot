import cv2
import socket
import struct
import numpy as np

PI_IP = "10.244.175.134"  # Update if the Raspberry Pi IP changes
PORT = 5002


def receive_exact(sock, size):
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            return None
        data.extend(chunk)
    return bytes(data)


sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.settimeout(15)

try:
    print(f"Connecting to Raspberry Pi at {PI_IP}:{PORT}...")
    print("Start auto_fire.py on the Pi first; it will wait for this viewer.")
    sock.connect((PI_IP, PORT))
    sock.settimeout(None)
    print("Connected. Live detections and action labels are streaming.")
    print("Press Q in the video window to close the viewer.")
    print("Closing the viewer will stop the autonomous controller for safety.")

    while True:
        header = receive_exact(sock, 4)
        if header is None:
            print("Pi disconnected.")
            break

        frame_size = struct.unpack("!I", header)[0]
        if frame_size <= 0 or frame_size > 5_000_000:
            print("Invalid frame size:", frame_size)
            break

        jpg_data = receive_exact(sock, frame_size)
        if jpg_data is None:
            print("Incomplete frame received.")
            break

        frame = cv2.imdecode(
            np.frombuffer(jpg_data, dtype=np.uint8),
            cv2.IMREAD_COLOR
        )
        if frame is not None:
            cv2.imshow("Rover Live View - Detection + Action", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

except Exception as error:
    print("Viewer error:", error)
finally:
    sock.close()
    cv2.destroyAllWindows()
    print("Viewer closed.")
