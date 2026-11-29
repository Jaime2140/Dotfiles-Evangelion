"""Escala el panal de Wlogout con el acomodo de referencia de 1920 × 1080."""

import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

REFERENCE_WIDTH = 1920
REFERENCE_HEIGHT = 1080
REFERENCE_MARGIN = 230  # Margen que Wlogout usa por defecto en el diseño original.
REFERENCE_OFFSET_X = 30  # El margen negativo de los botones desplaza el panal a la izquierda.


def focused_geometry():
    try:
        import gi

        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk

        monitors = json.loads(subprocess.check_output(
            ["hyprctl", "-j", "monitors"], timeout=0.5, stderr=subprocess.DEVNULL,
        ))
        focused = next((monitor for monitor in monitors if monitor.get("focused")), None)
        display = Gdk.Display.get_default()
        if not focused or display is None:
            return None
        for index in range(display.get_n_monitors()):
            geometry = display.get_monitor(index).get_geometry()
            if (geometry.x, geometry.y) == (focused["x"], focused["y"]):
                return index, geometry.width, geometry.height
    except (ImportError, OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def scaled_layout(width, height):
    factor = min(1.0, width / REFERENCE_WIDTH, height / REFERENCE_HEIGHT)
    horizontal = (width - (REFERENCE_WIDTH - 2 * REFERENCE_MARGIN) * factor) / 2
    vertical = (height - (REFERENCE_HEIGHT - 2 * REFERENCE_MARGIN) * factor) / 2
    # En 1080p se conserva el acomodo hecho a mano, incluido su desplazamiento.
    offset = REFERENCE_OFFSET_X * factor if factor < 1 else 0
    return factor, (round(horizontal + offset), round(horizontal - offset), round(vertical))


def scaled_css(stylesheet, factor):
    text = re.sub(r"(-?\d+(?:\.\d+)?)px",
                  lambda match: f"{round(float(match[1]) * factor)}px",
                  stylesheet.read_text())
    return re.sub(r'url\("(\./[^"]+)"\)',
                  lambda match: f'url("{(stylesheet.parent / match[1]).resolve().as_uri()}")',
                  text)


def main():
    theme = (Path.home() / ".config/wlogout").resolve()
    stylesheet = theme / "style.css"
    command = ["wlogout", "-l", str(theme / "layout"), "-b", "5"]
    geometry = focused_geometry()
    if geometry is None:
        os.execvp(command[0], command + ["-C", str(stylesheet)])

    index, width, height = geometry
    factor, (left, right, vertical) = scaled_layout(width, height)
    command += ["-P", str(index), "-L", str(left), "-R", str(right), "-T", str(vertical), "-B", str(vertical)]
    if factor == 1:
        os.execvp(command[0], command + ["-C", str(stylesheet)])

    with TemporaryDirectory(prefix="wlogout-eva-") as scratch:
        css = Path(scratch) / "style.css"
        css.write_text(scaled_css(stylesheet, factor))
        return subprocess.call(command + ["-C", str(css)])


if __name__ == "__main__":
    raise SystemExit(main())
