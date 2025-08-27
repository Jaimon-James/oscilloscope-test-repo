# KVOA v3.0 Build Instructions

## Keltron Virtual Oscilloscope Application - Build Guide

### 📋 Prerequisites

1. **Python 3.9+** installed on your system
2. **pip** package manager
3. **Windows 10/11** (for Windows builds)

### 🔧 Quick Build Process

#### Option 1: Automated Build (Recommended)
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run automated build script
python build_oscilloscope.py
```

#### Option 2: Manual Build
```bash
# 1. Install dependencies
pip install cx-Freeze PyQt5 numpy scipy pyqtgraph pyserial psutil

# 2. Clean previous builds
rmdir /s build dist __pycache__

# 3. Run build
python setup.py build

# 4. Find executable in build/KVOA_v3.0/KVOA.exe
```

### 📦 Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| cx-Freeze | ≥6.14.0 | Build system for creating executables |
| PyQt5 | ≥5.15.0 | GUI framework |
| numpy | ≥1.21.0 | Numerical computing |
| scipy | ≥1.7.0 | Signal processing (FFT, windowing) |
| pyqtgraph | ≥0.12.0 | High-performance plotting |
| pyserial | ≥3.5 | Serial communication |
| psutil | ≥5.8.0 | System monitoring |

### 🚀 Features in v3.0

- **Advanced FFT Analysis**: Professional frequency domain analysis with multiple window functions
- **Intelligent Trigger System**: Auto/Normal/Single trigger modes with precise edge detection
- **PyQtGraph Performance**: Hardware-accelerated plotting for smooth real-time display
- **Professional UI**: DPI-aware interface with custom fonts and responsive design
- **Multi-channel Support**: 4-channel oscilloscope with independent controls
- **Configuration Management**: Persistent settings and hardware configuration

### 📁 Build Output

After successful build:
```
dist/
└── KVOA_v3.0_YYYYMMDD_HHMMSS/
    ├── KVOA.exe                 # Main executable
    ├── Run_KVOA.bat            # Convenience launcher
    ├── python39.dll            # Python runtime
    ├── connect_config.json     # Hardware configuration
    ├── oscilloscope_config.json # Application settings
    └── lib/                    # Dependencies
```

### 🔍 Troubleshooting

#### Common Issues:

1. **Missing dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Build fails with PyQt5 errors**
   ```bash
   pip uninstall PyQt5
   pip install PyQt5==5.15.7
   ```

3. **cx_Freeze import errors**
   ```bash
   pip install --upgrade cx-Freeze
   ```

4. **Missing Visual C++ Runtime**
   - Install Microsoft Visual C++ Redistributable
   - Or use `include_msvcr: True` in setup.py (already enabled)

#### Build Verification:

1. Check that `KVOA.exe` runs without errors
2. Verify all configuration files are included
3. Test FFT functionality
4. Test trigger system
5. Test serial communication (if hardware available)

### 📊 Build Statistics

- **Typical build time**: 2-5 minutes
- **Executable size**: ~50-80 MB
- **Total distribution size**: ~100-150 MB
- **Startup time**: 2-4 seconds

### 🎯 Distribution

The built application is self-contained and can be distributed as a ZIP file. Users only need to:

1. Extract the distribution package
2. Run `KVOA.exe` or `Run_KVOA.bat`
3. Configure hardware connection if needed

### 📝 Version History

- **v3.0**: Advanced FFT & Trigger System, PyQtGraph performance
- **v2.0**: Basic oscilloscope functionality
- **v1.0**: Initial release

### 🔧 Development

For development builds:
```bash
# Install development dependencies
pip install -r requirements.txt pytest black flake8

# Run tests
python -m pytest

# Format code
black *.py

# Lint code
flake8 *.py
```

### 📞 Support

For build issues or questions:
- Check the troubleshooting section above
- Verify all dependencies are correctly installed
- Ensure Python 3.9+ is being used
- Check that all source files are present
