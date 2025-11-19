from cx_Freeze import setup, Executable
import sys
import os

# Only include non-Python data files/dirs (e.g., configs, assets)
include_files = [
    # Configuration files
    "connect_config.json",
    "oscilloscope_config.json",
    # UI and documentation
    "about_content/",
    "keltron-Logo.ico",
    # Font resources
    "Funnel_Display/"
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
        # Python standard library modules needed by pyqtgraph/PyQt5
        "pydoc", "doctest", "inspect", "pprint", "collections", "itertools",
        # Low-level modules
        "_ctypes", "_socket", "ctypes", "socket",
        # Add more if needed (e.g., for pyqtgraph's opengl or print support)
        "pyqtgraph.opengl",  # If using 3D views
        "scipy.fft",  # If FFT is used
    ],
    "includes": [
        # Force-include any modules that cx_Freeze might miss due to dynamic imports
        # Example: if your code does runtime imports, list them here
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
    "zip_include_packages": "*",  # Embed as many packages as possible into library.zip for self-containment
    "zip_exclude_packages": "",  # No exclusions from zip
    "build_exe": "build/KVOA_v4.0"  # Custom build directory
}

# GUI base (no console window)
base = "Win32GUI" if sys.platform == "win32" else None

setup(
    name="KVO",
    version="4.2",
    description="Keltron Virtual Oscilloscope",
    author="KELTRON",
    options={"build_exe": build_exe_options},
    executables=[
        Executable(
            "layout_generated.py",
            base=base,
            target_name="KVO.exe",
            icon="keltron-Logo.ico",  # Use the custom oscilloscope icon
            copyright="© 2025 KELTRON"
        )
    ]
)