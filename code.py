import os
import board
import asyncio
import wifi
import socketpool
import microcontroller
import time

from klopferlight import Matrix, Klopferlight_TR, Klopferlight_TL, Klopferlight_BR, Klopferlight_BL
from display_controller import DisplayController
from network_manager import NetworkManager


def connect_wifi():
    ssid = os.getenv("CIRCUITPY_WIFI_SSID")
    password = os.getenv("CIRCUITPY_WIFI_PASSWORD")
    if not ssid or not password:
        raise RuntimeError("Missing WiFi credentials")
    wifi.radio.hostname = "klopferlight"
    print("Connecting to WiFi…")
    wifi.radio.connect(ssid, password)
    print("Connected, IP:", wifi.radio.ipv4_address)
    return socketpool.SocketPool(wifi.radio)


async def main():
    pool = connect_wifi()
    pixel_pin = board.GP4
#    pixels = Matrix([[Klopferlight_TR]], [[(0, 0)]], pixel_pin)
    pixels = Matrix( [[Klopferlight_TL, Klopferlight_TL],[Klopferlight_BR, Klopferlight_BR]], [[(0,0),(1,0)],[(0,1),(1,1)]], pixel_pin)
    display = DisplayController(pixels, 
                                target_fps=30, 
                                font_paths= {
                                    5: os.getenv("FONT_5"),
                                    10: os.getenv("FONT_10"),
                                    16: os.getenv("FONT_16")})
    network = NetworkManager(pool, display, tcp_port=1337, udp_port=1337)

    await asyncio.gather(
        display.run(),
        network.run(),
    )


try:
    asyncio.run(main())
except Exception as e:
    print("Fatal error:", e)
    time.sleep(10)
    microcontroller.reset()
