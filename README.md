# Virtual Oscilloscope - Ableton Style Interface

A modern, professional-grade virtual oscilloscope application built with Python and PyQt5, featuring an Ableton-inspired user interface with high DPI awareness and modular architecture.

## Features

### 🎛️ Professional UI Design
- **Ableton-style Interface**: Modern, dark theme with professional controls
- **High DPI Awareness**: Fully responsive design that scales perfectly on all display types
- **Custom Knobs & Controls**: Hand-crafted widgets with smooth animations
- **Intuitive Layout**: Professional oscilloscope panel layout with logical control grouping

### 📊 Advanced Display Capabilities
- **Multi-Channel Support**: 4-channel simultaneous display with individual controls
- **Real-time Waveform Display**: High-performance rendering with PyQtGraph integration
- **FFT Analysis**: Built-in frequency domain analysis with multiple window functions
- **Mathematical Operations**: Channel-to-channel math operations (+, -, *, /)

### ⚡ Performance Optimized
- **Throttled Updates**: Intelligent update throttling for smooth 60+ FPS performance
- **CPU Profiling**: Built-in performance monitoring and optimization
- **Efficient Rendering**: Choice between custom QPainter and PyQtGraph backends
- **Background Processing**: Non-blocking data processing and file loading

### 🔧 Advanced Features
- **File Loading**: Support for binary waveform files (.bin, .dat, .raw)
- **Trigger System**: Configurable trigger modes with rising/falling edge detection
- **Measurement Suite**: Comprehensive signal measurements (frequency, amplitude, RMS, etc.)
- **Export/Import**: Settings save/load functionality
- **Cross-platform**: Works on macOS, Windows, and Linux

## Architecture

### Modular Design
The application follows a clean, modular architecture:

```
├── main.py                 # Main application and UI
├── display.py              # Custom QPainter oscilloscope display
├── pyqtgraph_display.py    # High-performance PyQtGraph display
├── widgets.py              # Custom UI widgets (knobs, controls)
├── utils.py                # Utility functions and DPI management
├── add_backend/            # Backend processing modules
│   ├── data_source.py      # Data source management
│   ├── signal_processing.py # Signal processing algorithms
│   ├── trigger_system.py   # Trigger detection and management
│   └── math_operations.py  # Mathematical operations
└── profiler.py             # Performance profiling tools
```

### Key Components

#### Display Engine
- **ResponsiveOscilloscopeDisplay**: Custom QPainter-based display with precise control
- **PyQtGraphOscilloscopeDisplay**: High-performance alternative using PyQtGraph
- **Corner Controls**: Interactive channel toggles and measurement cursors

#### Control System
- **AbletonKnob**: Custom knob widget with smooth value changes
- **BipolarControlWidget**: Specialized control for cursor positioning
- **KnobWithControlsWidget**: Enhanced knobs with increment/decrement buttons

#### Backend Integration
- **DataSourceManager**: Handles multiple data sources (files, generators, real hardware)
- **TriggerSystem**: Advanced trigger detection with configurable parameters
- **SignalProcessing**: FFT, filtering, and mathematical operations

## Installation

### Prerequisites
- Python 3.8+
- PyQt5
- NumPy
- PyQtGraph (optional, for enhanced performance)

### Setup
1. Clone the repository:
```bash
git clone https://github.com/afnaayusuf/OscsilloscopeProject.git
cd OscsilloscopeProject
```

2. Install dependencies:
```bash
pip install PyQt5 numpy pyqtgraph
```

3. Run the application:
```bash
python main.py
```

## Usage

### Basic Operation
1. **Channel Selection**: Use the TRIGGER panel dropdown to select active channels
2. **Waveform Loading**: File → Load Waveform to import binary waveform data
3. **Time/Voltage Control**: Use DIV BASE knobs to adjust time and voltage divisions
4. **Trigger Configuration**: Set trigger level, edge, and mode in TRIGGER panel

### Advanced Features
- **FFT Analysis**: Enable FFT panel to view frequency domain
- **Math Operations**: Use MATH panel to perform channel calculations
- **Cursor Control**: Console A panel for precise measurement cursors
- **Performance Monitoring**: Built-in profiler tracks CPU usage and frame rates

### File Formats
Supported waveform file formats:
- `.bin` - Binary data files
- `.dat` - Data files
- `.raw` - Raw binary data

Data format: 16-bit signed integers, configurable sampling rate

## Configuration

The application uses `oscilloscope_config.json` for persistent settings:
```json
{
    "display": {
        "theme": "dark",
        "dpi_scaling": "auto"
    },
    "channels": {
        "count": 4,
        "default_enabled": [false, false, false, false]
    },
    "performance": {
        "enable_profiling": true,
        "target_fps": 60
    }
}
```

## Performance

### Optimization Features
- **Update Throttling**: Separate throttling for display (8ms), UI (100ms), and terminal (200ms)
- **Batch Processing**: Groups multiple UI updates to reduce overhead
- **Efficient Memory Management**: Optimized data structures and caching
- **Background Processing**: Non-blocking file I/O and data processing

### Benchmarks
- **Frame Rate**: 60-120 FPS on modern hardware
- **CPU Usage**: <15% on typical workloads
- **Memory Usage**: <100MB for normal operation
- **File Loading**: Sub-second loading for typical waveform files

## Development

### Contributing
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Code Structure
- **main.py**: Main application window and UI setup
- **display.py**: Core oscilloscope display logic
- **widgets.py**: Custom UI components
- **add_backend/**: Modular backend processing
- **profiler.py**: Performance monitoring tools

### Testing
Run the profiler to analyze performance:
```bash
python run_profiler.py
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Inspired by professional oscilloscope interfaces
- Ableton Live UI design principles
- PyQt5 and PyQtGraph communities
- Open source signal processing libraries

## Screenshots

*Coming soon - Application screenshots and feature demonstrations*

## Roadmap

- [ ] Real hardware integration (USB/Ethernet oscilloscopes)
- [ ] Advanced trigger modes (pulse width, pattern)
- [ ] Spectrum analyzer mode
- [ ] Plugin architecture for custom measurements
- [ ] Web-based remote control interface
- [ ] Export to common formats (CSV, PNG, PDF)

---

**Author**: Afnaan T K  
**Contact**: afnaayusuf@gmail.com  
**GitHub**: [@afnaayusuf](https://github.com/afnaayusuf)
