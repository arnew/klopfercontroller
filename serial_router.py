# serial_router.py
import usb_cdc

class SerialRouter:
    """
    Reads from usb_cdc.data only.
    Routes complete lines:
      :xxxx   → SerialHexSource
      other   → CLI
    """

    def __init__(self, hex_source, cli):
        self.hex_source = hex_source
        self.cli = cli
        self.buf = ""

    def poll(self):
        d = usb_cdc.data
        while d.in_waiting:
            byte = d.read(1)
            #print("read byte", byte)
            if not byte:
                break
            ch = byte.decode("ascii", "ignore")
            if ch == "\n" or ch == "\r":
                line = self.buf.strip()
                self.buf = ""
                if line.startswith(":"):
                    self.hex_source.handle_hex_line(line[1:])
                else:
                    self.cli.handle_command(line)
            else:
                self.buf += ch
