#!/usr/bin/env python3
"""Planejador de IMC — ponto de entrada."""
import sys


def main() -> None:
    if sys.platform.startswith("win"):  # nitidez e escala corretas em telas com DPI alto
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    from ui.app import App
    App().mainloop()


if __name__ == "__main__":
    main()
