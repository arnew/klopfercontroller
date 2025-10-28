import os, time, asyncio, wifi, ipaddress, socketpool, board
from lib.klopferlight import Matrix, Klopferlight_TL, Klopferlight_TR, Klopferlight_BL, Klopferlight_BR
from display.controller import DisplayController
from network.manager import NetworkManager
import microcontroller
from config_matrix import load_matrix_from_settings
from display.sources.serial_hex import SerialHexSource
from serial_router import SerialRouter
from cli import CLI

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
    matrix = load_matrix_from_settings(board.GP4)

    display = DisplayController(matrix)

    cli = CLI(display, matrix)
    router = SerialRouter(display.serial, cli)

    while True:
        display.update()
        router.poll()
        await asyncio.sleep(0)

asyncio.run(main())


try:
    asyncio.run(main())
except Exception as e:
    print("Fatal error:", e)
    print(e.__traceback__)
    time.sleep(10)
    microcontroller.reset()
