# KELTRON VIRTUAL OSCILLOSCOPE V3.1
## Technical Datasheet

---

### PRODUCT OVERVIEW

The Keltron Virtual Oscilloscope V3.1 is a professional-grade digital oscilloscope software application designed for real-time waveform analysis, measurement, and signal processing. Built with PyQt5 and PyQtGraph, it provides a comprehensive virtual oscilloscope experience with multi-channel acquisition, advanced triggering, mathematical operations, and precision measurement capabilities.

**Key Features:**
- 4-channel simultaneous acquisition
- Real-time data processing and display
- Advanced triggering system with multiple modes
- Mathematical channel operations
- FFT frequency analysis
- Precision cursor measurements
- Multiple data source connectivity
- Professional-grade user interface

---

### TECHNICAL SPECIFICATIONS

| **Parameter** | **Specification** |
|---------------|-------------------|
| **Channels** | 4 analog channels (Ch1-Ch4) |
| **Sampling Rate** | 8 kHz - 16 kHz (configurable per channel) |
| **Default Sampling Rate** | 9 kHz |
| **Bit Depth** | 8-bit, 16-bit |
| **Data Buffer Size** | 1000 samples per channel |
| **Display Update Rate** | 30 FPS (33ms intervals) |
| **Voltage Range** | ±6V (8-bit), ±12V (16-bit) |
| **Time Base Range** | 1 ns to 5 s per division |
| **Voltage Scale Range** | 1 mV to 5 V per division |
| **Trigger Modes** | Auto, Normal, Single |
| **Trigger Edges** | Rising, Falling |
| **Math Operations** | +, -, ×, ÷ |
| **Connectivity** | Serial (COM Port), File Input |
| **File Formats** | Binary (.bin) with configurable formats |

---

### CHANNEL SPECIFICATIONS

| **Parameter** | **Ch1-Ch4 Specifications** |
|---------------|---------------------------|
| **Input Sources** | COM Port, File Data |
| **Independent Controls** | Voltage Scale, Position, Enable/Disable |
| **Color Coding** | Red, Blue, Green, Yellow |
| **Data Processing** | Real-time streaming |
| **Trigger Source** | Any channel selectable |
| **Math Sources** | Available for mathematical operations |

---

### VERTICAL SYSTEM (VOLTAGE)

| **Parameter** | **Specification** |
|---------------|-------------------|
| **Voltage Divisions** | 12 ranges: 1mV, 2mV, 5mV, 10mV, 20mV, 50mV, 100mV, 200mV, 500mV, 1V, 2V, 5V |
| **Default Scale** | 1V/div |
| **Position Range** | ±4 divisions |
| **Resolution** | 8-bit: 256 levels, 16-bit: 65536 levels |
| **Accuracy** | ±0.1% (software-based) |
| **Bandwidth** | Limited by sampling rate (Nyquist: fs/2) |

---

### HORIZONTAL SYSTEM (TIME BASE)

| **Parameter** | **Specification** |
|---------------|-------------------|
| **Time Divisions** | 30 ranges: 1ns to 5s per division |
| **Range Details** | 1ns, 2ns, 5ns, 10ns, 20ns, 50ns, 100ns, 200ns, 500ns, 1μs, 2μs, 5μs, 10μs, 20μs, 50μs, 100μs, 200μs, 500μs, 1ms, 2ms, 5ms, 10ms, 20ms, 50ms, 100ms, 200ms, 500ms, 1s, 2s, 5s |
| **Default Scale** | 5ms/div |
| **Position Range** | ±4 divisions |
| **Time Resolution** | 1/sampling_rate |
| **Maximum Record Length** | 1000 samples per channel |

---

### TRIGGER SYSTEM

| **Parameter** | **Specification** |
|---------------|-------------------|
| **Trigger Modes** | Auto, Normal, Single |
| **Trigger Sources** | Ch1, Ch2, Ch3, Ch4 |
| **Trigger Edges** | Rising Edge (↑), Falling Edge (↓) |
| **Trigger Level** | Adjustable: ±4 divisions from center |
| **Trigger Sensitivity** | Software-configurable |
| **Trigger Position** | Pre-trigger: 50% of buffer |
| **Holdoff** | Not implemented (future enhancement) |

---

### ACQUISITION SYSTEM

| **Parameter** | **Specification** |
|---------------|-------------------|
| **Acquisition Modes** | Real-time streaming |
| **Data Sources** | Serial (COM Port), File Input |
| **Serial Communication** | RS-232/USB Serial, 115200 baud |
| **Data Formats** | Offset Binary, 2's Complement, Signed/Unsigned Integer |
| **Endianness** | Little Endian, Big Endian |
| **Buffer Management** | Circular buffer with trigger support |
| **Data Processing** | Real-time conversion to voltage values |

---

### MATH & MEASUREMENT FUNCTIONS

#### Mathematical Operations
| **Operation** | **Description** |
|---------------|-----------------|
| **Addition (+)** | Ch1 + Ch2 |
| **Subtraction (-)** | Ch1 - Ch2 |
| **Multiplication (×)** | Ch1 × Ch2 |
| **Division (÷)** | Ch1 ÷ Ch2 (with zero-division protection) |

#### Measurement Capabilities
| **Measurement** | **Method** | **Accuracy** |
|-----------------|------------|--------------|
| **Frequency** | FFT-based analysis | ±1% typical |
| **Peak-to-Peak** | Max - Min voltage | ±0.1% |
| **RMS** | Root Mean Square calculation | ±0.1% |
| **Average** | Mean value calculation | ±0.1% |
| **Maximum** | Peak voltage detection | ±0.1% |
| **Minimum** | Valley voltage detection | ±0.1% |

#### Cursor Measurements
| **Cursor Type** | **Function** |
|----------------|--------------|
| **X1/X2 Cursors** | Time measurements (ΔT, 1/ΔT) |
| **Y1/Y2 Cursors** | Voltage measurements (ΔV) |
| **FFT Cursor** | Frequency domain measurements |

---

### DISPLAY SPECIFICATIONS

| **Parameter** | **Specification** |
|---------------|-------------------|
| **Display Engine** | PyQtGraph |
| **Update Rate** | 30 FPS |
| **Grid** | 10x10 division grid |
| **Colors** | Ch1: Red, Ch2: Blue, Ch3: Green, Ch4: Yellow, Math: White |
| **Background** | Dark theme (professional) |
| **Scaling** | DPI-aware responsive design |
| **Zoom** | Software-based zoom capabilities |

---

### INPUT/OUTPUT CONNECTIVITY

#### Serial Communication
| **Parameter** | **Specification** |
|---------------|-------------------|
| **Interface** | RS-232/USB Serial |
| **Baud Rate** | 115200 bps |
| **Data Bits** | 8 |
| **Stop Bits** | 1 |
| **Parity** | None |
| **Flow Control** | None |
| **Auto-Detection** | Available COM port scanning |

#### File Input
| **Parameter** | **Specification** |
|---------------|-------------------|
| **File Format** | Binary (.bin) |
| **Bit Depths** | 8-bit, 16-bit |
| **Data Formats** | Offset Binary, 2's Complement, Signed/Unsigned |
| **Endianness** | Little Endian, Big Endian |
| **Loop Mode** | Continuous file reading |
| **File Size** | Limited by system memory |

---

### SOFTWARE FEATURES & USER INTERFACE

#### Control Panel
| **Component** | **Function** |
|---------------|--------------|
| **Time Division Knob** | Horizontal time scale adjustment |
| **Voltage Division Knobs** | Per-channel vertical scale adjustment |
| **Position Controls** | Channel positioning |
| **Trigger Controls** | Level, source, edge, mode selection |
| **Math Panel** | Operation and source selection |
| **Console A Panel** | Cursor control and mode selection |

#### Main Control Buttons
| **Button** | **Function** | **Keyboard Shortcut** |
|-----------|--------------|----------------------|
| **Run/Stop** | Toggle data acquisition | S |
| **Clear** | Clear display | R |
| **Measure** | Toggle measurements | M |
| **Auto** | Auto setup | A |
| **Default** | Reset to defaults | D |
| **Undo** | Undo last action | U |
| **Config** | Open configuration | C |

---

### KEYBOARD SHORTCUTS REFERENCE

| **Shortcut** | **Function** |
|--------------|--------------|
| **S** | Run/Stop data acquisition |
| **R** | Clear display |
| **M** | Toggle measurements |
| **A** | Auto setup |
| **D** | Default settings |
| **U** | Undo last action |
| **C** | Configuration dialog |
| **1-4** | Toggle channels 1-4 |
| **Shift+M** | Toggle Math Function |

---

### SYSTEM REQUIREMENTS

| **Component** | **Minimum Requirement** |
|---------------|-------------------------|
| **Operating System** | Windows 10/11 |
| **Python** | 3.7+ |
| **RAM** | 4 GB |
| **Storage** | 500 MB |
| **Display** | 1024×768 minimum |
| **Dependencies** | PyQt5, PyQtGraph, NumPy, SciPy, PySerial |

---

### FILE FORMAT SUPPORT

#### Binary Data Files (.bin)
| **Parameter** | **Supported Values** |
|---------------|---------------------|
| **Bit Depth** | 8-bit, 16-bit |
| **Data Format** | Offset Binary, 2's Complement, Signed Integer, Unsigned Integer |
| **Endianness** | Little Endian, Big Endian |
| **Sampling Rate** | Configurable (8kHz - 16kHz) |
| **File Structure** | Raw binary data stream |

---

### CURRENT LIMITATIONS & FUTURE ENHANCEMENTS

#### Current Limitations
- **Bandwidth**: Limited by software sampling rate
- **Memory Depth**: Fixed 1000 samples per channel
- **Hardware Integration**: Software-only implementation
- **Advanced Triggering**: No holdoff, pattern, or pulse width triggering
- **Protocol Analysis**: No serial protocol decoding
- **Storage**: No waveform storage/recall functionality

#### Planned Enhancements (Future Hardware Version)
- **Hardware ADC Integration**: Real analog-to-digital conversion
- **Higher Bandwidth**: MHz-range sampling capabilities
- **Deep Memory**: Extended record lengths
- **Advanced Triggering**: Pattern, pulse width, and protocol triggers
- **Protocol Analysis**: Serial bus decoding
- **Waveform Storage**: Save/recall functionality
- **Network Connectivity**: Ethernet/WiFi data streaming
- **Probe Compensation**: Hardware probe calibration

---

### CONFIGURATION MANAGEMENT

#### Channel Configuration Format (JSON)
```json
{
    "channels": {
        "channel_0": {
            "source_type": "COMPort",
            "com_port": "COM3",
            "sampling_rate": "9000",
            "bit_depth": "int16",
            "data_format": "2's Complement",
            "endianness": "Little Endian",
            "enabled": true
        }
    }
}
```

---

### TECHNICAL SUPPORT & DOCUMENTATION

- **Version**: 3.1
- **Developer**: Keltron Development Team
- **Documentation**: Integrated help system with tabbed information
- **Configuration**: JSON-based configuration files
- **Logging**: Comprehensive debug logging system

---

*This datasheet documents the current capabilities of the Keltron Virtual Oscilloscope V3.1 software implementation. Specifications are subject to change in future hardware versions.*

**© 2024 Keltron Development Team. All rights reserved.**

