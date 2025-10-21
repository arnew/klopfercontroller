# SPDX-FileCopyrightText: 2022 Liz Clark for Adafruit Industries
#
# SPDX-License-Identifier: MIT

import os
import ipaddress
import wifi
import socketpool
import time
import microcontroller


# Get WiFi details, ensure these are setup in settings.toml
ssid = os.getenv("CIRCUITPY_WIFI_SSID")
password = os.getenv("CIRCUITPY_WIFI_PASSWORD")

if None in [ssid, password]:
    raise RuntimeError(
        "WiFi settings are kept in settings.toml, "
        "please add them there. The settings file must contain "
        "'CIRCUITPY_WIFI_SSID', 'CIRCUITPY_WIFI_PASSWORD', "
        "at a minimum."
    )

wifi.radio.hostname = "klopferlight"

print()
print("Connecting to WiFi")
try:
#  connect to your SSID
    try:
        wifi.radio.connect(ssid, password)
    except TypeError:
        print("Could not find WiFi info. Check your settings.toml file!")
        raise

    print("Connected to WiFi")

    pool = socketpool.SocketPool(wifi.radio)

    #  prints MAC address to REPL
    print("My MAC addr:", [hex(i) for i in wifi.radio.mac_address])

    #  prints IP address to REPL
    print(f"My IP address is {wifi.radio.ipv4_address}")

    #  pings Google
    ipv4 = ipaddress.ip_address("8.8.4.4")
    print("Ping google.com: %f ms" % (wifi.radio.ping(ipv4)*1000))
except Exception as e:
    print("Error:\n", str(e))
    print("Resetting microcontroller in 10 seconds")
    time.sleep(10)
    microcontroller.reset()



# SPDX-FileCopyrightText: 2021 ladyada for Adafruit Industries
# SPDX-License-Identifier: MIT

import board
import neopixel

import klopferlight as kl

# On CircuitPlayground Express, and boards with built in status NeoPixel -> board.NEOPIXEL
# Otherwise choose an open pin connected to the Data In of the NeoPixel strip, i.e. board.D1
pixel_pin = board.GP4

# On a Raspberry pi, use this instead, not all pins are supported
# pixel_pin = board.D18

# The number of NeoPixels

# The order of the pixel colors - RGB or GRB. Some NeoPixels have red and green reversed!
# For RGBW NeoPixels, simply change the ORDER to RGBW or GRBW.
ORDER = neopixel.GRB

#pixels = neopixel.NeoPixel(
#    pixel_pin, num_pixels, brightness=1.0, auto_write=False, pixel_order=ORDER
#)

#pixels = Matrix(
#    [[Klopferlight_BL, Klopferlight_BL,Klopferlight_BL, Klopferlight_BL,Klopferlight_TR, Klopferlight_TR,Klopferlight_TR, Klopferlight_TR]],
#    [[(0,0)],[(0,1)],[(0,2)],[(0,3)],[(0,4)],[(0,5)],[(0,6)],[(0,7)]])
#pixels = Matrix(
#    [[Klopferlight_BL, Klopferlight_BL],[Klopferlight_TR, Klopferlight_TR]], 
#    [[(0,0),(0,1)],[(1,0),(1,1)]])
pixels = kl.Matrix(
    [[kl.Klopferlight_TR]],
    [[(0,0)]], pixel_pin)
#pixels = kl.Matrix(
#    [[kl.Klopferlight_TL, kl.Klopferlight_TL],[kl.Klopferlight_BR, kl.Klopferlight_BR]],
#    [[(0,0),(1,0)],[(0,1),(1,1)]])

#orientation = 

#pixels = CrateBuf(strands, matrix)
num_pixels = len(pixels._mapping)

def wheel(pos):
    # Input a value 0 to 255 to get a color value.
    # The colours are a transition r - g - b - back to r.
    if pos < 0 or pos > 255:
        r = g = b = 0
    elif pos < 85:
        r = int(pos * 3)
        g = int(255 - pos * 3)
        b = 0
    elif pos < 170:
        pos -= 85
        r = int(255 - pos * 3)
        g = 0
        b = int(pos * 3)
    else:
        pos -= 170
        r = 0
        g = int(pos * 3)
        b = int(255 - pos * 3)
    return (r, g, b) if ORDER in (neopixel.RGB, neopixel.GRB) else (r, g, b, 0)


def rainbow_cycle(wait):
    for j in range(255):
        for i in range(num_pixels):
            pixel_index = (i * 256 // num_pixels) + j
            pixels[i] = wheel(pixel_index & 255)
        pixels.show()
        time.sleep(wait)

# Comment this line out if you have RGBW/GRBW NeoPixels
pixels.fill((255, 0, 0))
# Uncomment this line if you have RGBW/GRBW NeoPixels
# pixels.fill((255, 0, 0, 0))
pixels.show()
time.sleep(1)

# Comment this line out if you have RGBW/GRBW NeoPixels
pixels.fill((0, 255, 0))
# Uncomment this line if you have RGBW/GRBW NeoPixels
# pixels.fill((0, 255, 0, 0))
pixels.show()
time.sleep(1)

# Comment this line out if you have RGBW/GRBW NeoPixels
pixels.fill((0, 0, 255))
# Uncomment this line if you have RGBW/GRBW NeoPixels
# pixels.fill((0, 0, 255, 0))
pixels.show()
time.sleep(1)

pixels.fill((0, 0, 0))
for i in range(num_pixels):
    pixels[i] = (255,255,255)
    pixels.show()
    time.sleep(0.05)

# Architecture
# The server listens on TCP and UDP ports 1337. 
# Any text arriving through TCP is rendered as a marquee, 
# interpreting ANSI escape sequences (colors, blink etc.). 
# The TCP interface accepts one line per connection queuing lines in times of high demand. 
# If there is no more text to render, the system defaults to a list of lines to scroll that is read from the text file default.lines. 
# When the end of that list has been reached, the file is automatically reloaded enabling run-time configuration.
# 
# The UDP port accepts CRAP, our Custom advanced video stReAming Protocol. 
# A CRAP packet contains three bytes of RGB data per pixel in 16 rows of 40 columns 
# (i.e. [R0,0 G0,0 B0,0 R0,1 G0,1 B0,1 ... R0,39 G0,39 B0,39 R1,0 G1,0 B1,0 ... R15,39 G15,39 B15,39]). 
# A CRC-32 can optionally be added at the end of the packet. 
# A CRAP connection is considered terminated when no packets are received for an interval of by default 3 seconds. 
# CRAP has precedence over text scrolling, any text scrolling when a CRAP connection is initiated is paused and incoming text during a CRAP connection is put into a queue. 
# When multiple CRAP clients are connected, the system by default rotates every 30 seconds to a random new client.
import time, select, socketpool, wifi
import microcontroller

pool = socketpool.SocketPool(wifi.radio)

TCP_PORT = 1337
UDP_PORT = 1337

# TCP server
tcp_server = pool.socket()
tcp_server.bind(("", TCP_PORT))
tcp_server.listen(5)
tcp_server.setblocking(False)

# UDP server
udp_server = pool.socket(type=pool.SOCK_DGRAM)
udp_server.bind(("", UDP_PORT))
udp_server.setblocking(False)

read_list = [tcp_server, udp_server]
udp_buffer = bytearray(2048)
tcp_buffer = bytearray(2048)

clients = []

def handle_tcp_client(sock):
    try:
        size, addr = sock.recvfrom_into(tcp_buffer)
        if size > 0:
            line = tcp_buffer.decode("utf-8").strip()
            print("TCP text:", line)
            # TODO: queue marquee text here
        else:
            print("TCP client disconnected")
            sock.close()
            read_list.remove(sock)
    except Exception as e:
        print("TCP error:", e)
        sock.close()
        read_list.remove(sock)

def handle_udp_packet(sock):
    try:
        size, addr = sock.recvfrom_into(udp_buffer)
        if size > 0:
            # Handle CRAP packet
            print(f"Got {size} bytes from {addr}")
            # TODO: feed to display renderer
    except Exception as e:
        print("UDP error:", e)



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
                except Exception as e:
                    # Non-blocking accept may EAGAIN occasionally
                    pass
            elif s is udp_server:
                handle_udp_packet(s)
            else:
                handle_tcp_client(s)
        display_pixels
        rainbow_cycle(0.02)
    except Exception as e:
        print("Loop error:", e)
        time.sleep(5)
        microcontroller.reset()
