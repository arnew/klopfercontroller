import os
import board
import asyncio
import wifi
import socketpool
import ipaddress
import microcontroller
import time

from klopferlight import Matrix, Klopferlight_TR


# === Configuration ===
SSID = os.getenv("CIRCUITPY_WIFI_SSID")
PASSWORD = os.getenv("CIRCUITPY_WIFI_PASSWORD")
HOSTNAME = os.getenv("HOSTNAME") or "klopferlight"
TCP_PORT = int(os.getenv("TCP_PORT") or 1337)
UDP_PORT = int(os.getenv("UDP_PORT") or 1337)
FPS = int(os.getenv("FPS") or 30)

# === WiFi Setup ===
def connect_wifi():
    if not SSID or not PASSWORD:
        raise RuntimeError("Missing WiFi credentials in settings.toml")
    wifi.radio.hostname = HOSTNAME
    print(f"Connecting to WiFi SSID '{SSID}'…")
    wifi.radio.connect(SSID, PASSWORD)
    print(f"Connected, IP: {wifi.radio.ipv4_address}")
    pool = socketpool.SocketPool(wifi.radio)
    return pool


# === Display Setup ===
class Display:
    def __init__(self, matrix, target_fps=30):
        self.matrix = matrix
        self.target_fps = target_fps
        self.frame_time = 1.0 / target_fps
        self.last_update = 0
        self.color_wheel_offset = 0

    def wheel(self, pos):
        pos = pos % 255
        if pos < 85:
            return (pos * 3, 255 - pos * 3, 0)
        elif pos < 170:
            pos -= 85
            return (255 - pos * 3, 0, pos * 3)
        else:
            pos -= 170
            return (0, pos * 3, 255 - pos * 3)

    def draw_idle(self):
        n = len(self.matrix._mapping)
        for i in range(n):
            color = self.wheel((i * 256 // n) + self.color_wheel_offset)
            self.matrix[i] = color
        self.color_wheel_offset = (self.color_wheel_offset + 1) % 256

    async def run(self):
        """Main display coroutine."""
        print(f"Display running at {self.target_fps} FPS")
        while True:
            start = time.monotonic()
            self.draw_idle()   # For now: idle animation
            self.matrix.show()
            elapsed = time.monotonic() - start
            await asyncio.sleep(max(0, self.frame_time - elapsed))


# === Networking ===
async def network_task(pool, display):
    tcp_server = pool.socket()
    tcp_server.bind(("", TCP_PORT))
    tcp_server.listen(5)
    tcp_server.setblocking(False)

    udp_server = pool.socket(type=pool.SOCK_DGRAM)
    udp_server.bind(("", UDP_PORT))
    udp_server.setblocking(False)

    read_list = [tcp_server, udp_server]
    udp_buffer = bytearray(2048)
    tcp_buffer = bytearray(2048)

    print(f"Listening on TCP/UDP {TCP_PORT}")

    while True:
        readable, _, _ = await asyncio.wait_for(asyncio.run_in_executor(None, lambda: select.select(read_list, [], [], 0.05)), timeout=0.1)
        for s in readable:
            if s is tcp_server:
                try:
                    client, addr = tcp_server.accept()
                    client.setblocking(False)
                    print("TCP connection from", addr)
                    read_list.append(client)
                except Exception:
                    pass
            elif s is udp_server:
                try:
                    size, addr = udp_server.recvfrom_into(udp_buffer)
                    print(f"UDP {size} bytes from {addr}")
                    # TODO: feed CRAP/ArtNet handler
                except Exception as e:
                    print("UDP error:", e)
            else:
                try:
                    size = s.recv_into(tcp_buffer)
                    if size:
                        msg = tcp_buffer[:size].decode("utf-8").strip()
                        print("TCP text:", msg)
                        # TODO: queue marquee
                    else:
                        s.close()
                        read_list.remove(s)
                except Exception as e:
                    print("TCP error:", e)
        await asyncio.sleep(0)  # yield


# === Main entrypoint ===
async def main():
    pool = connect_wifi()

    pixel_pin = board.GP4
    pixels = Matrix([[Klopferlight_TR]], [[(0, 0)]], pixel_pin)
    display = Display(pixels, FPS)

    await asyncio.gather(
        display.run(),
        network_task(pool, display)
    )


try:
    asyncio.run(main())
except Exception as e:
    print("Fatal error:", e)
    time.sleep(10)
    microcontroller.reset()
