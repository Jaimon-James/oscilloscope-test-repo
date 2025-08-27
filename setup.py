from cx_Freeze import setup, Executable
import sys
import os

# Files and directories needed by the app
include_files = [
    # Configuration files
    "connect_config.json",
    "oscilloscope_config.json",

    # Core Python modules
    "OSCILOSCOPEV3_Backend.py",
    "main.py",
    "ab_knob.py",
    "config_manager.py",
    "configuration_dialog.py",
    "display.py",
    "pyqtgraph_display.py",
    "utils.py",
    "widgets.py",

    # UI and documentation
    "about_dialog.py",
    "about_content/",
    "keltron-Logo.ico",

    # Font resources (critical for UI)
    "Funnel_Display/",
    "bin_files/",

    

    # Documentation
    "README_About_Dialog.md"
]

# Packages and dependencies used by the application
build_exe_options = {
    "packages": [
        # Core Python packages
        "os", "sys", "json", "time", "threading", "queue",

        # PyQt5 modules (comprehensive list)
        "PyQt5.QtWidgets", "PyQt5.QtCore", "PyQt5.QtGui",

        # Scientific computing
        "numpy", "scipy", "scipy.signal", "scipy.signal.windows",

        # Hardware communication
        "serial", "serial.tools", "serial.tools.list_ports",

        # Performance monitoring
        "psutil",

        # PyQtGraph for high-performance plotting
        "pyqtgraph",

        # Additional utilities
        "typing",

        # Python standard library modules needed by pyqtgraph
        "pydoc", "doctest", "inspect", "pprint",

        # Low-level modules
        "_ctypes", "_socket", "ctypes", "socket"
    ],
    "include_files": include_files,
    "excludes": [
        # Exclude unnecessary PyQt5 modules to reduce size
        "PyQt5.QtQml", "PyQt5.QtQuick", "PyQt5.QtWebEngine",
        "PyQt5.QtWebEngineWidgets", "PyQt5.QtSql", "PyQt5.QtNetwork",
        "PyQt5.QtMultimedia", "PyQt5.QtMultimediaWidgets",

        # Exclude development tools (but keep pydoc, doctest needed by pyqtgraph)
        "unittest", "pdb",

        # Exclude unused scientific packages
        "matplotlib", "pandas", "sklearn"
    ],
    "include_msvcr": True,
    "optimize": 2,  # Optimize bytecode
    "build_exe": "build/KVOA_v3.1"  # Custom build directory
}

# GUI base (no console window)
base = "Win32GUI" if sys.platform == "win32" else None

setup(
    name="KVOA",
    version="3.1",
    description="Keltron Virtual Oscilloscope Application",
    author="KELTRON",
    options={"build_exe": build_exe_options},
    executables=[
        Executable(
            "main.py",
            base=base,
            target_name="KVOA.exe",
            icon="Keltron-Logo.ico",  # Use the custom oscilloscope icon
            copyright="© 2025 KELTRON"
        )
    ]
)
