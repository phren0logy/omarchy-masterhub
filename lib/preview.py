"""Small JPEG faces for the physical theme browser."""

import base64
import io
import math
import re

import cairo
import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf


class Face:
    def __init__(self, size, background, turn, font):
        self.size = size
        self.surface = cairo.ImageSurface(cairo.FORMAT_RGB24, size, size)
        self.ctx = cairo.Context(self.surface)
        self.ctx.translate(size / 2, size / 2)
        self.ctx.rotate(math.radians(turn))
        self.ctx.translate(-size / 2, -size / 2)
        self.ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        self.color(background)
        self.ctx.paint()

    def color(self, value):
        if not re.fullmatch("#[0-9a-fA-F]{6}", value):
            raise ValueError("Invalid theme colour")
        self.ctx.set_source_rgb(*(x / 255 for x in bytes.fromhex(value[1:])))

    def label(self, text, y, px, color, width):
        self.color(color)
        while px > 10:
            self.ctx.set_font_size(px)
            if self.ctx.text_extents(text).width <= width:
                break
            px -= 1
        self.ctx.set_font_size(px)
        if self.ctx.text_extents(text).width > width:
            while text and self.ctx.text_extents(text + "…").width > width:
                text = text[:-1]
            text += "…"
        ext = self.ctx.text_extents(text)
        self.ctx.move_to((self.size - ext.width) / 2 - ext.x_bearing, y - ext.height / 2 - ext.y_bearing)
        self.ctx.show_text(text)

    def jpeg(self):
        png = io.BytesIO()
        self.surface.write_to_png(png)
        loader = GdkPixbuf.PixbufLoader.new_with_type("png")
        loader.write(png.getvalue())
        loader.close()
        ok, data = loader.get_pixbuf().save_to_bufferv("jpeg", ["quality"], ["94"])
        if not ok:
            raise ValueError("Could not encode preview")
        return base64.b64encode(data).decode("ascii")


def frames(name, position, count, current, confirm, colors, text, palette, font, turns):
    keys = [
        ("Exit", "navigation"),
        ("Media", "media"),
        ("Audio", "audio"),
        ("OBS", "obs"),
        ("Apps", "general"),
        ("Sessions", "sessions"),
        ("Profiles", "profiles"),
        ("Nav", "navigation"),
        ("Text", "general"),
        ("Music", "media"),
        ("‹ Prev", "navigation"),
        ("Next ›", "navigation"),
        (f"{position}/{count}", "general"),
        ("Reset", "profiles"),
        ("Apply" if confirm else "Review", "audio" if confirm else "sessions"),
    ]
    result = {}
    for i, (label, role) in enumerate(keys):
        face = Face(72, colors[role], turns[0], font)
        face.label(label, 36, 15, text[role], 63)
        result[i] = face.jpeg()

    dial = Face(240, palette["background"], turns[1], font)
    ctx = dial.ctx
    for i, role in enumerate(("media", "audio", "obs", "sessions", "profiles", "navigation")):
        dial.color(colors[role])
        ctx.set_line_width(9)
        a = i * math.pi / 3 - math.pi / 2
        ctx.arc(120, 120, 110, a + 0.024, a + math.pi / 3 - 0.024)
        ctx.stroke()
    fg = palette["foreground"]
    eyebrow = "APPLY THEME?" if confirm else ("CURRENT" if current else "PREVIEW")
    dial.label(eyebrow, 56, 15, fg, 136)
    dial.label(name, 103, 27, fg, 188)
    for i, color in enumerate(("red", "orange", "yellow", "green", "cyan", "blue", "magenta")):
        dial.color(palette.get(color, palette["accent"]))
        ctx.arc(54 + 22 * i, 140, 8.5, 0, 2 * math.pi)
        ctx.fill()
    dial.label("Press Apply" if confirm else "Turn to browse", 171, 14, fg, 162)
    dial.label("Press to go back" if confirm else "Press to review", 190, 12, fg, 134)
    result[255] = dial.jpeg()
    return result
