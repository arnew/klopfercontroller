# utils/fonts.py
from adafruit_bitmap_font import bitmap_font

def get_best_font_size(target_h, available):
    """Pick the largest font <= target_h."""
    if not available:
        return 5
    best = min(available)
    for s in available:
        if s <= target_h and s > best:
            best = s
    return best

# Minimal fallback 5px font (same as old)
FALLBACK_FONT_5 = bitmap_font.load_font("/fonts/tom-thumb.bdf")

def draw_glyph(matrix, x, y, glyph, color):
    bmp = glyph.bitmap
    for gy in range(glyph.height):
        for gx in range(glyph.width):
            if bmp[gx, gy]:
                px = x + gx + glyph.dx
                py = y + gy + glyph.dy
                if 0 <= px < matrix._matrix_width and 0 <= py < matrix._matrix_height:
                    matrix[py*matrix._matrix_width + px] = color
