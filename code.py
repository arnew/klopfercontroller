import os, time, ipaddress, board, neopixel
import wifi, socketpool, microcontroller
import _thread

from klopferlight import Matrix, Klopferlight_TR
from display import Display
from network import setup_network
from mainloop import run_mainloop

# === Load configuration ===
ssid = os.getenv("CIRCUITPY_WIFI_SSID")
password = os.getenv("CIRCUITPY_WIFI_PASSWORD")
hostname = os.getenv("HOSTNAME") or "klopferlight"
tcp_port = int(os.getenv("TCP_PORT") or 1337)
udp_port = int(os.getenv("UDP_PORT") or 1337)

# === Connect WiFi ===
wifi.radio.hostname = hostname
print(f"Connecting to WiFi as {hostname}…")
wifi.radio.connect(ssid, password)
print(f"Connected, IP: {wifi.radio.ipv4_address}")
pool = socketpool.SocketPool(wifi.radio)

# === Setup display ===
pixel_pin = board.GP4
pixels = Matrix([[Klopferlight_TR]], [[(0, 0)]], pixel_pin)
display = Display(pixels, target_fps=int(os.getenv("FPS") or 30))

# === Start display updater on second core ===
_thread.start_new_thread(display.run, ())

# === Launch main network loop ===
run_mainloop(pool, display, tcp_port, udp_port)
