"""Runs PyInstaller for an .exe with a splash screen: the picture it shows while it unpacks itself.

    python packaging/splash.py FOLDER PYINSTALLER-ARGUMENT...

build_exe.ps1 does this when app.toml has `splash`: a FOLDER with the picture at each display
scaling, named by the percentage: 100.png, 125.png, ... (100.png at most 760 x 480 pixels).

PyInstaller itself takes one picture, which Windows enlarges, and so blurs, on a scaled display.
So this puts them all into the script that PyInstaller runs for its splash screen, to choose from,
and the .exe tells Windows that it takes care of the scaling itself. The app needs that anyway:
CustomTkinter says the same, but only after Tk has asked how big the screen is.

The app takes the picture away when its window is up (smoke_hook.py checks that it does):

    if "_PYI_SPLASH_IPC" in os.environ:  # Set by an .exe with a splash screen only.
        import pyi_splash
        pyi_splash.close()

If the app doesn't get that far, the picture goes by itself after SECONDS.
"""
import base64
import sys
from pathlib import Path

import PyInstaller.__main__
from PyInstaller.building import splash_templates
from PyInstaller.utils.win32 import winmanifest

SECONDS = 30


def add(module, name, after, text):
    """Add text to one of PyInstaller's templates. Stop if a newer PyInstaller has another one."""
    template = getattr(module, name)
    if template.count(after) != 1:
        sys.exit(f"splash.py: this PyInstaller has another {name}; bring splash.py up to date")
    setattr(module, name, template.replace(after, after + text))


def main(folder, arguments):
    # [0-9]: not the ._100.png that a Mac's tar puts beside a 100.png.
    pictures = sorted((int(file.stem), file) for file in Path(folder).glob("[0-9]*.png"))
    # The largest one that isn't larger than the display's scaling.
    choice = "".join(f"if {{$scaling >= {percent}}} {{set _image_data {base64.b64encode(file.read_bytes()).decode()}}}\n"
                     for percent, file in pictures)
    add(splash_templates, "image_script", "image create photo splash_image\n",
        f"set scaling [expr {{round([winfo fpixels . 1i] / 0.96)}}]\n{choice}after {SECONDS * 1000} exit\n")
    add(winmanifest, "_DEFAULT_MANIFEST_XML", b"<windowsSettings>",
        b'<dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true/pm</dpiAware>')
    PyInstaller.__main__.run([*arguments, "--splash", str(dict(pictures)[100])])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
