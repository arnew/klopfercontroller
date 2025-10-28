# cli.py

class CLI:
    def __init__(self, display, matrix):
        self.display = display
        self.matrix = matrix

    def handle_command(self, cmd):
        if cmd == "help":
            print("Commands: help, status, dump_led_mapping")
        elif cmd == "status":
            print("Active source:", self.display.active_source_name())
        elif cmd == "dump_led_mapping":
            print("Mapping:", self.matrix._mapping)
        else:
            print("Unknown:", cmd)
