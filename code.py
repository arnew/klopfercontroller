import os
import board
import asyncio
import wifi
import socketpool
import microcontroller
import time

from klopferlight import Matrix, Klopferlight_TR
from display_controller import DisplayController
from network_manager import NetworkManager


# === Load Config ===
SSID = os.getenv("CIRCUITPY_WIFI_SSID")
PASSWORD = os.getenv("CIRCUITPY_WIFI_PASSWORD")
HOSTNAME = os.getenv("HOSTNAME") or "klopferlight"
TCP_PORT = int(os.getenv("TCP_PORT") or 1337)
UDP_PORT = int(os.getenv("UDP_PORT") or 1337)
FPS = int(os.getenv("FPS") or 30)


# === Wi-Fi ===
def connect_wifi():
    if not SSID or not PASSWORD:
        raise RuntimeError("Missing WiFi credentials in settings.toml")
    wifi.radio.hostname = HOSTNAME
    print(f"Connecting to WiFi SSID '{SSID}'…")
    wifi.radio.connect(SSID, PASSWORD)
    print(f"Connected, IP: {wifi.radio.ipv4_address}")
    pool = socketpool.SocketPool(wifi.radio)
    return pool


# === Main ===
async def main():
    pool = connect_wifi()

    pixel_pin = board.GP4
    pixels = Matrix([[Klopferlight_TR]], [[(0, 0)]], pixel_pin)
    display = DisplayController(pixels, target_fps=FPS)
    network = NetworkManager(pool, display, TCP_PORT, UDP_PORT)

    await asyncio.gather(
        display.run(),
        network.run()
    )


try:
    asyncio.run(main())
except Exception as e:
    print("Fatal error:", e)
    time.sleep(10)
    microcontroller.reset()
