#!/usr/bin/env python3
import socket, time, random

TARGET = "klopferlight"
TCP_PORT = 1337
UDP_PORT = 1337

def send_text(msg):
    with socket.create_connection((TARGET, TCP_PORT), timeout=2) as s:
        s.sendall((msg + "\n").encode("utf-8"))

def send_crap_frame(w=4, h=5):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    data = bytearray()
    for _ in range(w * h):
        data += bytes([random.randint(0,255), random.randint(0,255), random.randint(0,255)])
    s.sendto(data, (TARGET, UDP_PORT))
    s.close()

def send_artnet_frame():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    packet = bytearray(b"Art-Net\x00") + b"DMX\x00\x00" + bytes([0,14])  # header
    packet += bytes([0]*512)
    for i in range(0,512,3):
        packet[18+i:18+i+3] = [random.randint(0,255) for _ in range(3)]
    s.sendto(packet, (TARGET, 6454))
    s.close()

print("Testing TCP marquee...")
send_text("Hello World!")
time.sleep(10)

print("Testing CRAP streaming...")
for _ in range(10):
    send_crap_frame()
    time.sleep(0.05)

time.sleep(10)

print("Testing ArtNet...")
for _ in range(20):
    send_artnet_frame()
    time.sleep(0.05)

time.sleep(10)

print("Done.")
