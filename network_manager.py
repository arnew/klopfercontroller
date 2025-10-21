# network_manager.py
import select
import os
import socket
import asyncio

ARTNET_PORT = 6454
CRAP_PORT_DEFAULT = int(os.getenv("UDP_PORT", "1337"))
TCP_PORT_DEFAULT = int(os.getenv("TCP_PORT", "1337"))

# Art-Net constants
ARTNET_HEADER = b"Art-Net\x00"
OP_DMX = 0x5000  # OpDmx opcode (low byte first in packet; network is little-endian here)

class NetworkManager:
    def __init__(self, pool, display, tcp_port=TCP_PORT_DEFAULT, udp_port=CRAP_PORT_DEFAULT):
        self.pool = pool
        self.display = display
        self.tcp_port = tcp_port
        self.udp_port = udp_port
        self.read_list = []
        self.udp_buffer = bytearray(8192)
        self.tcp_buffer = bytearray(2048)

    def setup(self):
        tcp_server = self.pool.socket()
        tcp_server.bind(("", self.tcp_port))
        tcp_server.listen(5)
        tcp_server.setblocking(False)

        udp_server = self.pool.socket(type=self.pool.SOCK_DGRAM)
        udp_server.bind(("", self.udp_port))
        udp_server.setblocking(False)

        # artnet socket on standard port too (optional)
        art_net_socket = self.pool.socket(type=self.pool.SOCK_DGRAM)
        try:
            art_net_socket.bind(("", ARTNET_PORT))
            art_net_socket.setblocking(False)
            has_artnet = True
        except Exception:
            # if port already used or not allowed, we ignore
            has_artnet = False

        self.read_list = [tcp_server, udp_server]
        if has_artnet:
            self.read_list.append(art_net_socket)
        print("NetworkManager: listening TCP/UDP", self.tcp_port, self.udp_port, "Art-Net:", has_artnet)
        return tcp_server, udp_server, (art_net_socket if has_artnet else None)

    def _handle_artnet_packet(self, data, addr):
        """
        Simple Art-Net OpDmx handling.
        Packet layout (Art-Net):
          - 8 bytes "Art-Net\\0"
          - opcode (2 bytes little-endian)
          - protverhi/protverlo (2 bytes)
          - sequence, physical, universe (1,1,2)
          - length hi/lo (2 bytes) -> length of DMX payload
          - DMX data...
        We accept a single-universe packet and map the data to the display if long enough.
        """
        if len(data) < 18:
            return False
        if not data.startswith(ARTNET_HEADER):
            return False
        # opcode at bytes 8..9 little-endian
        opcode = data[8] | (data[9] << 8)
        if opcode != OP_DMX:
            return False
        # length hi/lo at bytes 17..18? spec: length hi at 16, lo at 17 (0-based)
        length = (data[16] << 8) | data[17]
        dmx = data[18:18+length]
        if not dmx:
            return False
        # map DMX to pixels if length matches
        needed = self.display.matrix._matrix_width * self.display.matrix._matrix_height * 3
        if len(dmx) >= needed:
            # feed as CRAP-like frame (no addr)
            self.display.set_crap_frame(('artnet',0), dmx[:needed])
            return True
        return False

    async def run(self):
        tcp_server, udp_server, artnet_socket = self.setup()

        while True:
            readable, _, _ = select.select(self.read_list, [], [], 0)
            for s in readable:
                if s is tcp_server:
                    try:
                        client, addr = tcp_server.accept()
                        client.setblocking(False)
                        print("TCP connect:", addr)
                        self.read_list.append(client)
                    except Exception:
                        pass
                elif s is udp_server:
                    try:
                        size, addr = udp_server.recvfrom_into(self.udp_buffer)
                        if size > 0:
                            # CRAP packet expected: width*height*3 bytes
                            data = bytes(self.udp_buffer[:size])
                            # feed with client address key
                            self.display.set_crap_frame(addr, data)
                    except Exception as e:
                        print("UDP error:", e)
                elif artnet_socket is not None and s is artnet_socket:
                    try:
                        size, addr = artnet_socket.recvfrom_into(self.udp_buffer)
                        if size > 0:
                            data = bytes(self.udp_buffer[:size])
                            handled = self._handle_artnet_packet(data, addr)
                            if handled:
                                print("ArtNet frame from", addr)
                    except Exception as e:
                        print("ArtNet error:", e)
                else:
                    # TCP client or other socket ready for read
                    try:
                        size = s.recv_into(self.tcp_buffer)
                        if size:
                            msg = self.tcp_buffer[:size].decode("utf-8", errors="replace").strip()
                            print("TCP text:", msg)
                            # queue into marquee (use default font height 5)
                            self.display.add_marquee_text(msg)
                        else:
                            # closed
                            s.close()
                            if s in self.read_list:
                                self.read_list.remove(s)
                    except Exception as e:
                        print("TCP client error:", e)
                        try:
                            s.close()
                        except Exception:
                            pass
                        if s in self.read_list:
                            self.read_list.remove(s)
            await asyncio.sleep(0)
