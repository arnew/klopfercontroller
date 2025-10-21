import wifi, socketpool, ipaddress, time, microcontroller, os

def setup_network():
    ssid = os.getenv("CIRCUITPY_WIFI_SSID")
    password = os.getenv("CIRCUITPY_WIFI_PASSWORD")
    hostname = os.getenv("HOSTNAME") or "klopferlight"

    if not ssid or not password:
        raise RuntimeError("WiFi credentials missing in settings.toml")

    wifi.radio.hostname = hostname
    print(f"Connecting to {ssid}…")
    wifi.radio.connect(ssid, password)
    print(f"Connected, IP: {wifi.radio.ipv4_address}")

    pool = socketpool.SocketPool(wifi.radio)
    return pool
