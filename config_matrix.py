# config_matrix.py
import os, json
import lib.klopferlight as klopferlight

def load_matrix_from_settings(pixel_pin):
    print(os.getenv("CRATES"))
    crates = json.loads(os.getenv("CRATES"))
    crate_pos = json.loads(os.getenv("CRATE_POS"))

    # eval crate names into objects from klopferlight
    layout = [[eval(f"klopferlight.{name}") for name in row] for row in crates]

    return klopferlight.Matrix(layout, crate_pos, pixel_pin)

