import select
import asyncio


class NetworkManager:
    def __init__(self, pool, display, tcp_port=1337, udp_port=1337):
        self.pool = pool
        self.display = display
        self.tcp_port = tcp_port
        self.udp_port = udp_port
        self.read_list = []
        self.udp_buffer = bytearray(4096)
        self.tcp_buffer = bytearray(1024)

    def setup(self):
        tcp_server = self.pool.socket()
        tcp_server.bind(("", self.tcp_port))
        tcp_server.listen(5)
        tcp_server.setblocking(False)

        udp_server = self.pool.socket(type=self.pool.SOCK_DGRAM)
        udp_server.bind(("", self.udp_port))
        udp_server.setblocking(False)

        self.read_list = [tcp_server, udp_server]
        print(f"NetworkManager: TCP/UDP {self.tcp_port}")
        return tcp_server, udp_server

    async def run(self):
        tcp_server, udp_server = self.setup()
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
                            # Feed CRAP data directly to display
                            self.display.set_crap_frame(self.udp_buffer[:size])
                    except Exception as e:
                        print("UDP error:", e)
                else:
                    try:
                        size = s.recv_into(self.tcp_buffer)
                        if size:
                            msg = self.tcp_buffer[:size].decode("utf-8").strip()
                            print("TCP text:", msg)
                            self.display.add_marquee_text(msg)
                        else:
                            s.close()
                            self.read_list.remove(s)
                    except Exception as e:
                        print("TCP error:", e)
            await asyncio.sleep(0)
