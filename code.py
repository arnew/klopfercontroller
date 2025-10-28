import os, time, asyncio, wifi, ipaddress, socketpool, board
from klopferlight import Matrix, Klopferlight_TL, Klopferlight_TR, Klopferlight_BL, Klopferlight_BR
from display.controller import DisplayController
from network.manager import NetworkManager
import microcontroller

def connect_wifi():
    ssid = os.getenv("CIRCUITPY_WIFI_SSID")
    pw = os.getenv("CIRCUITPY_WIFI_PASSWORD")
    wifi.radio.hostname = os.getenv("HOSTNAME") or "klopferlight"
    print("Connecting to WiFi...")
    wifi.radio.connect(ssid, pw)
    print("Connected, IP:", wifi.radio.ipv4_address)
    pool = socketpool.SocketPool(wifi.radio)
    return pool

async def main():
    pool = connect_wifi()
    pixel_pin = board.GP4
    #pixels = Matrix([[Klopferlight_TL, Klopferlight_TL],
    #                 [Klopferlight_BR, Klopferlight_BR]],
    #                [[(0,0),(1,0)],[(0,1),(1,1)]],
    #                pixel_pin)
    pixels = Matrix([[Klopferlight_TR]], [[(0, 0)]], pixel_pin)

    display = DisplayController(
        pixels,
        target_fps=int(os.getenv("FPS") or "30"),
    )
    network = NetworkManager(pool, display)
    await asyncio.gather(network.run(), _update_loop(display))

async def _update_loop(display):
    while True:
        display.update()
        await asyncio.sleep(0)

asyncio.run(main())

try:
    asyncio.run(main())
except Exception as e:
    print("Fatal error:", e)
    print(e.__traceback__)
    time.sleep(10)
    microcontroller.reset()
