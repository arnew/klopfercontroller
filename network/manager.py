# network/manager.py
# Revised: uses non-blocking sockets with recv_into/recvfrom_into,
# per-client accumulation buffers and robust EAGAIN handling.

import select
import asyncio
import errno

class NetworkManager:
    def __init__(self, pool, display, tcp_port=1337, udp_port=1337, artnet_port=6454):
        self.display = display
        self.pool = pool
        self.tcp_port = tcp_port
        self.udp_port = udp_port
        self.artnet_port = artnet_port

        # server sockets
        self.tcp_server = None
        self.udp_server = None
        self.artnet_server = None

        # sockets we pass to select
        self.read_list = []

        # per-client TCP buffers (socket -> bytearray)
        self.client_buffers = {}

        # shared IO buffers
        self._tcp_tmp = bytearray(1024)
        self._udp_tmp = bytearray(8192)

        self._setup()

    def _setup(self):
        # TCP
        s_tcp = self.pool.socket()
        s_tcp.bind(("", self.tcp_port))
        s_tcp.listen(8)
        s_tcp.setblocking(False)
        self.tcp_server = s_tcp

        # UDP (CRAP)
        s_udp = self.pool.socket(type=self.pool.SOCK_DGRAM)
        s_udp.bind(("", self.udp_port))
        s_udp.setblocking(False)
        self.udp_server = s_udp

        # Art-Net
        s_art = self.pool.socket(type=self.pool.SOCK_DGRAM)
        try:
            s_art.bind(("", self.artnet_port))
            s_art.setblocking(False)
            self.artnet_server = s_art
            has_artnet = True
        except Exception:
            # best-effort: if the port can't be bound, continue without artnet socket
            self.artnet_server = None
            has_artnet = False

        # Select list
        self.read_list = [self.tcp_server, self.udp_server]
        if self.artnet_server:
            self.read_list.append(self.artnet_server)

        print("NetworkManager setup: TCP", self.tcp_port, "UDP", self.udp_port, "ArtNet", has_artnet)

    async def run(self):
        # main loop
        while True:
            # non-blocking select
            readable, _, _ = select.select(self.read_list, [], [], 0)
            for s in readable:
                # new incoming TCP connection
                if s is self.tcp_server:
                    try:
                        client, addr = self.tcp_server.accept()
                        client.setblocking(False)
                        print("TCP accept from", addr)
                        # track client and create accumulation buffer
                        self.client_buffers[client] = bytearray()
                        self.read_list.append(client)
                    except Exception as ex:
                        # accept may EAGAIN occasionally on some ports/drivers
                        # ignore and continue
                        try:
                            err = ex.args[0]
                        except Exception:
                            err = None
                        if err not in [errno.EAGAIN]:
                            print("TCP accept error:", ex)
                    continue

                # UDP CRAP packets
                if s is self.udp_server:
                    try:
                        size, addr = s.recvfrom_into(self._udp_tmp)
                        if size and size > 0:
                            data = bytes(self._udp_tmp[:size])
                            # feed into display controller (CRAP expects (addr, bytes))
                            # we use display.handle_crap_packet(addr, data) naming per your code
                            # adapt to whatever API your display expects
                            try:
                                self.display.handle_crap_packet(data, addr)
                            except Exception as e:
                                print("Error feeding CRAP:", e)
                    except Exception as ex:
                        try:
                            err = ex.args[0]
                        except Exception:
                            err = None
                        if err not in [errno.EAGAIN]:
                            print("UDP recv error:", ex)
                    continue

                # Art-Net socket
                if self.artnet_server is not None and s is self.artnet_server:
                    try:
                        size, addr = s.recvfrom_into(self._udp_tmp)
                        if size and size > 0:
                            data = bytes(self._udp_tmp[:size])
                            try:
                                self.display.handle_artnet_packet(data, addr)
                            except Exception as e:
                                print("Error feeding ArtNet:", e)
                    except Exception as ex:
                        try:
                            err = ex.args[0]
                        except Exception:
                            err = None
                        if err not in (errno.EAGAIN, errno.EWOULDBLOCK):
                            print("ArtNet recv error:", ex)
                    continue

                # Otherwise, ready TCP client socket (existing connection)
                # Read into tmp buffer with recv_into
                client = s
                try:
                    n = client.recv_into(self._tcp_tmp)
                    if n is None:
                        # some CircuitPython variants return None when nothing read
                        continue
                    if n == 0:
                        # remote closed
                        print("TCP client closed")
                        try:
                            client.close()
                        except Exception:
                            pass
                        if client in self.read_list:
                            self.read_list.remove(client)
                        if client in self.client_buffers:
                            del self.client_buffers[client]
                        continue

                    # append bytes to client's accumulation buffer
                    buf = self.client_buffers.get(client)
                    if buf is None:
                        buf = bytearray()
                        self.client_buffers[client] = buf
                    buf.extend(self._tcp_tmp[:n])

                    # extract newline-terminated lines
                    while True:
                        idx = None
                        for i, b in enumerate(buf):
                            if b == 10:  # newline '\n'
                                idx = i
                                break
                        if idx is None:
                            break
                        line = bytes(buf[:idx]).decode("utf-8", "replace").strip()
                        # remove consumed bytes including newline
                        del buf[:idx+1]
                        # hand line to display's marquee queue
                        try:
                            self.display.add_marquee_text(line)
                        except Exception as e:
                            print("Error queueing marquee:", e)

                except Exception as ex:
                    # handle non-blocking EAGAIN/EWOULDBLOCK quietly
                    try:
                        err = ex.args[0]
                    except Exception:
                        err = None
                    if err in [errno.EAGAIN]:
                        # nothing to read right now
                        continue
                    # otherwise print and drop client
                    print("TCP client recv error:", ex)
                    try:
                        client.close()
                    except Exception:
                        pass
                    if client in self.read_list:
                        self.read_list.remove(client)
                    if client in self.client_buffers:
                        del self.client_buffers[client]
            # cooperative yield
            await asyncio.sleep(0)
