#portion have no use
from cx_Freeze import setup, Executable
import sys
import os

# DEBUG VERSION - includes console and verbose options
#portion have no use
include_files = [
    "connect_config.json",
    "oscilloscope_config.json",
    "OSCILOSCOPEV3_Backend.py",
    "ab_knob.py",
    "config_manager.py", 
    "configuration_dialog.py",
    "display.py",
    "pyqtgraph_display.py",
    "utils.py",
    "widgets.py",
    "about_dialog.py",
    "about_content/",
    "Funnel_Display/"
]

build_exe_options = {
    "packages": [
        "os", "sys", "json", "time", "threading", "queue",
        "PyQt5.QtWidgets", "PyQt5.QtCore", "PyQt5.QtGui",
        "numpy", "scipy", "scipy.signal", "scipy.signal.windows",
        "serial", "serial.tools", "serial.tools.list_ports",
        "psutil", "pyqtgraph", "typing"
    ],
    "include_files": include_files,
    "excludes": [],  # Don't exclude anything for debugging
    "include_msvcr": True,
    "build_exe": "build/KVOA_debug"
}

# CONSOLE MODE for debugging (shows error messages)
base = None  # This will show console window

setup(
    name="KVOA_Debug",
    version="3.0_debug",
    description="KVOA Debug Version",
    options={"build_exe": build_exe_options},
    executables=[Executable("main.py", base=base, target_name="KVOA_debug.exe")]
)
#portion have no use
