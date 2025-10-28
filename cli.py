# cli.py
import usb_cdc

class CLI:
    def __init__(self, display, matrix):
        self.display = display
        self.matrix = matrix

    def handle_command(self, cmd):
        if cmd == "help":
            usb_cdc.data.write("Commands: help, dump, test\n:RRGGBB... for frame data\n")
        elif cmd == "dump":
            usb_cdc.data.write("Mapping: {}\n".format(self.matrix._mapping))
        elif cmd == "test":
            self.display.test.trigger()
        else:
            usb_cdc.data.write("Unknown: {}\n".format(cmd))
