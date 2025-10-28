# network_manager.py
import select
import os
#import socket
import asyncio

ARTNET_PORT = 6454
CRAP_PORT_DEFAULT = int(os.getenv("UDP_PORT", "1337"))

class NetworkManager:
    def __init__(self, pool, display, udp_port=CRAP_PORT_DEFAULT):
        self.pool = pool
        self.display = display
        self.udp_port = udp_port
        self.read_list = []
        self.udp_buffer = bytearray(8192)
        self.tcp_buffer = bytearray(2048)

    def setup(self):
        udp_server = self.pool.socket(type=self.pool.SOCK_DGRAM)
        udp_server.bind(("", self.udp_port))
        udp_server.setblocking(False)

        art_net_socket = self.pool.socket(type=self.pool.SOCK_DGRAM)
        art_net_socket.bind(("", ARTNET_PORT))
        art_net_socket.setblocking(False)

        self.read_list = [udp_server, art_net_socket]

        print("NetworkManager: listening UDP", self.udp_port, "and Art-Net:")
        return udp_server, art_net_socket

    async def run(self):
        udp_server, artnet_socket = self.setup()

        while True:
            readable, _, _ = select.select(self.read_list, [], [], 0)
            for s in readable:
                if s is udp_server:
                    try:
                        size, addr = udp_server.recvfrom_into(self.udp_buffer)
                        if size > 0:
                            # CRAP packet expected: width*height*3 bytes
                            data = bytes(self.udp_buffer[:size])
                            # feed with client address key
                            self.display.handle_crap_packet(data, addr)
                    except Exception as e:
                        print("UDP error:", e)
                elif artnet_socket is not None and s is artnet_socket:
                    try:
                        size, addr = artnet_socket.recvfrom_into(self.udp_buffer)
                        if size > 0:
                            data = bytes(self.udp_buffer[:size])
                            self.display.handle_artnet_packet(data, addr)
                    except Exception as e:
                        print("ArtNet error:", e)
            await asyncio.sleep(0)
