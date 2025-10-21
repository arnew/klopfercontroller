import select, time

def run_mainloop(pool, display, tcp_port, udp_port):
    tcp_server = pool.socket()
    tcp_server.bind(("", tcp_port))
    tcp_server.listen(5)
    tcp_server.setblocking(False)

    udp_server = pool.socket(type=pool.SOCK_DGRAM)
    udp_server.bind(("", udp_port))
    udp_server.setblocking(False)

    read_list = [tcp_server, udp_server]
    udp_buffer = bytearray(2048)
    tcp_buffer = bytearray(2048)

    print(f"Listening on TCP/UDP {tcp_port}")

    while True:
        try:
            readable, _, _ = select.select(read_list, [], [], 0.05)
            for s in readable:
                if s is tcp_server:
                    try:
                        client, addr = tcp_server.accept()
                        print("TCP connection from", addr)
                        client.setblocking(False)
                        read_list.append(client)
                    except Exception:
                        pass
                elif s is udp_server:
                    size, addr = udp_server.recvfrom_into(udp_buffer)
                    print(f"UDP {size} bytes from {addr}")
                    # TODO: feed CRAP/ArtNet handler
                else:
                    size = s.recv_into(tcp_buffer)
                    if size:
                        msg = tcp_buffer[:size].decode("utf-8").strip()
                        print("TCP text:", msg)
                        # TODO: queue marquee
                    else:
                        s.close()
                        read_list.remove(s)
        except Exception as e:
            print("Mainloop error:", e)
            time.sleep(2)
