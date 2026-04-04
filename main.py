#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image Downloader Pro - Aplicación principal
Descarga imágenes y videos desde múltiples motores de búsqueda
Versión para Windows
"""

import sys
import os

# Asegurar que el directorio del script está en el path
if getattr(sys, 'frozen', False):
    script_dir = os.path.dirname(sys.executable)
else:
    script_dir = os.path.dirname(os.path.abspath(__file__))

os.chdir(script_dir)
sys.path.insert(0, script_dir)

# Verificar Python 3.7+
if sys.version_info < (3, 7):
    print("ERROR: Se requiere Python 3.7 o superior")
    input("Presiona Enter para salir...")
    sys.exit(1)

try:
    from gui import ImageDownloaderGUI
    import tkinter as tk
except ImportError as e:
    print(f"ERROR: Falta dependencia - {e}")
    print("Ejecuta: pip install -r requirements.txt")
    input("Presiona Enter para salir...")
    sys.exit(1)


def main():
    """Punto de entrada principal de la aplicación"""
    try:
        root = tk.Tk()
        root.title("Image & Video Downloader Pro")
        app = ImageDownloaderGUI(root)
        root.mainloop()
    except Exception as e:
        print(f"ERROR CRÍTICO: {e}")
        import traceback
        traceback.print_exc()
        input("Presiona Enter para salir...")
        sys.exit(1)


if __name__ == "__main__":
    main()
