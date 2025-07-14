# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a virtual oscilloscope simulation built with PyQt5, featuring an Ableton-style UI design. The project creates a comprehensive digital oscilloscope interface with custom knob controls, waveform display, and measurement capabilities.

## Development Commands

### Running the Application
```bash
python virtual_oscilloscope.py    # Main oscilloscope application with DPI-aware scaling
python enhanced_oscilloscope.py   # Enhanced version with multiple channels and image knobs
python ab_knob.py                 # Test the custom Ableton-style knob widget
python temp_file.py               # Development/testing version with optimized layout
```

### Dependencies
The project requires PyQt5 with the following modules:
- QtWidgets, QtCore, QtGui
- numpy for mathematical calculations
- math for trigonometric functions
- os for file path operations

Install dependencies:
```bash
pip install PyQt5 numpy
```

## Code Architecture

### Core Components

1. **Main Application Classes**:
   - `ResponsiveVirtualOscilloscope` (virtual_oscilloscope.py) - Main window with DPI-aware scaling
   - `VirtualOscilloscopeEnhanced` (enhanced_oscilloscope.py) - Enhanced version with image-based knobs
   - `AbletonKnobApp` (ab_knob.py) - Standalone knob testing application

2. **Custom UI Widgets**:
   - `AbletonKnob` (ab_knob.py) - Custom rotary knob with precise 270° rotation and cyan progress arc
   - `ResponsiveRotaryKnob` (virtual_oscilloscope.py) - DPI-aware knob widget with fallback design
   - `ImageRotaryKnob` (enhanced_oscilloscope.py) - Image-based rotary knob with pixmap rotation
   - `ResponsiveXYPad` - Interactive quadrant-based position controller
   - `ResponsiveOscilloscopeDisplay` - Main waveform display with animated signals
   - `SlidingFFTPanel` - Animated slide-up FFT analysis panel at bottom of graph console
   - `ResponsiveTerminalDisplay` - Command terminal interface
   - `MathModulePanel` - Mathematical operations panel with ON/OFF toggle

3. **UI Management**:
   - `DPIManager` - Handles high-DPI scaling across different displays
   - `ResponsiveControlSection` - Consistent panel styling with borders
   - `ResponsiveStyledButton` - Custom button styling
   - `ResponsiveMeasurementDisplay` - Measurement readouts panel

### Font System
The project uses custom "Funnel Display" fonts located in `Funnel_Display/static/`:
- FunnelDisplay-Regular.ttf
- FunnelDisplay-Medium.ttf  
- FunnelDisplay-SemiBold.ttf
- FunnelDisplay-Bold.ttf

Fonts are loaded via `load_fonts()` function with different implementations:
- **virtual_oscilloscope.py**: Returns single font family name "Funnel Display"
- **temp_file.py**: Returns dictionary with font weights (`FONTS['semibold']`, `FONTS['medium']`)
- **enhanced_oscilloscope.py**: Enhanced font loading with fallback to Arial
- **Fallback**: Arial for system compatibility when custom fonts unavailable

### DPI Scaling System
The `DPIManager` class provides responsive scaling:
- `scale_size(size)` - Scale pixel dimensions
- `scale_font_size(point_size)` - Scale font sizes with 20% increase (1.2x multiplier) for better readability
- `get_scaled_margins()` and `get_scaled_spacing()` - Layout spacing

**Note**: DPI scaling has been optimized in `temp_file.py` to prevent horizontal scrolling issues. Component sizes have been reduced by approximately 25% while maintaining visual consistency.

### Control Panel Architecture
The interface uses a proportional layout structure optimized for screen real estate:

**Layout Distribution:**
- **Graph Console (Oscilloscope Display)**: 70% width - Main waveform display area
- **Controls Panel**: 30% width - All control interfaces in scrollable area

**Controls Panel Structure:**
**Row 1**: DIV BASE (timebase/voltage knobs) | TRIGGER (trigger knob + dropdowns) | SCALE&POS (control knob + dropdowns)
**Row 2**: NIT (Non-Interactive Terminal - 50% width) | MATH Panel (ON/OFF button + operation dropdowns - 50% width)

**Bottom Section (Full Width):**
**Row 3**: Main control buttons (RUN/STOP, CLEAR, MEASURE, AUTO, DEFAULT, UNDO)
**Row 4**: Status bar

**Note**: Layout uses `QHBoxLayout` with stretch factors (70:30) to ensure exact proportional distribution regardless of screen size.

### Knob Implementation Details

**AbletonKnob** (ab_knob.py) - Primary knob implementation:
- 0% at 135° (7-8 o'clock position)
- 50% at 270° (6 o'clock position)  
- 100% at 45° (1-2 o'clock position)
- Total range: 270 degrees
- Cyan progress arc with 90° offset from pointer
- Black pointer tip indicates exact value position
- Mouse drag interaction for value changes

**ImageRotaryKnob** (enhanced_oscilloscope.py) - Image-based alternative:
- Uses external knob image files (PNG/pixmap)
- QTransform rotation based on value percentage
- Fallback to drawn knob if image unavailable
- Same 270° rotation range as AbletonKnob

### Color Scheme
- Background: #ACAEAE (light gray)
- Panels: #4A4A4A (dark gray) with black borders
- Terminal: #2A2A2A (darker gray) with black borders
- Accent: Cyan (#00B4C8) for active elements
- Terminal Text: Cyan (#00FFFF) for measurements and status
- Text: White/light gray on dark backgrounds, dark gray on light backgrounds

## Important Patterns

### Panel Creation
Control panels follow this pattern:
1. Create QWidget with specific styling (background #4A4A4A, 2px black border)
2. Add header label with bottom border
3. Add control widgets (knobs, dropdowns) with proper spacing
4. Use DPI-aware dimensions throughout

### Knob Integration
When adding new knobs:
1. Import from `ab_knob import AbletonKnob`
2. Create with: `AbletonKnob(size=45, min_val=0, max_val=100, initial_val=50)` (size=45 for optimized layouts)
3. Connect `valueChanged` signal to handler
4. Update corresponding value display labels

**Note**: Knob size has been reduced from 60 to 45 pixels in optimized layouts to prevent DPI scaling issues.

### DPI Awareness
Always use DPI manager for sizing:
```python
size = dpi_manager.scale_size(60)  # Instead of hardcoded 60
font_size = dpi_manager.scale_font_size(12)  # Instead of hardcoded 12
spacing = dpi_manager.get_scaled_spacing(8)  # For layouts
```

### Waveform Animation
The oscilloscope display uses QTimer with 50ms intervals (~20 FPS) for smooth waveform animation. Waveforms are generated mathematically with harmonics for realistic appearance.

## Advanced Features

### Slide-Up FFT Panel
The oscilloscope includes an animated slide-up FFT analysis panel that provides detailed frequency domain analysis:

**Features:**
- **Smooth Animation**: Panel slides up from bottom of graph console with 300ms cubic easing
- **Professional Styling**: Semi-transparent cyan-bordered panel with neon FFT visualization
- **Real-time Analysis**: Connected to existing FFT calculation system for live frequency data
- **Interactive Controls**: Close button and keyboard shortcuts for easy access

**Access Methods:**
- **Keyboard Shortcut**: Press `F` key to toggle panel visibility
- **Corner Controls**: Click "FFT Panel (F)" button in top-right corner overlay
- **Mouse Integration**: Panel responds to parent display resize events

**Implementation:**
- `SlidingFFTPanel` class in `display.py` provides the animated widget
- QPropertyAnimation with OutCubic easing for smooth slide transitions
- Automatically positioned at bottom of graph console with 10px margins
- FFT visualization uses same neon rendering system as main waveforms

**Usage Notes:**
- Panel overlays the bottom portion of the graph console when active
- FFT data is rendered in real-time using existing calculation threads
- Panel state persists during resize operations
- Professional cyan accent color matches overall UI theme

### Multi-Layer Rendering Architecture
The graph console implements a sophisticated layered rendering system:
- **Background Layer**: Grid and static elements cached for performance
- **Waveform Layers**: Individual channel buffers with alpha blending
- **FFT Overlay Layer**: Semi-transparent frequency domain overlays
- **Cursor Layer**: Professional measurement cursors with crosshair display
- **Interactive Layer**: Corner controls and hover tooltips

### Professional Cursor System
Advanced measurement cursors with:
- **Peak Snapping**: Cursors automatically snap to waveform peaks
- **Dual Cursor Mode**: C1 and C2 cursors for differential measurements
- **Real-time Updates**: Automatic measurement calculations and display
- **Visual Feedback**: Crosshair display with labeled positions

### Interactive Mouse Controls
Enhanced mouse interaction system:
- **Zoom Control**: Horizontal and vertical zoom with mouse wheel
- **Pan Navigation**: Click and drag to pan waveform view
- **Hover Tooltips**: Real-time measurement display at cursor position
- **Context Menus**: Right-click access to advanced options

## Testing
- `ab_knob.py` provides standalone knob testing with multiple knob instances
- `temp_file.py` serves as development/testing version with layout optimizations
- Each widget can be tested independently by running its respective file
- No dedicated test files - testing done through main application entry points

## Latest Critical Configuration System Fixes (Updated 2025-01-07)

### **Backend Integration Fixes - Final Resolution**

#### **Configuration Dialog COM Port Selection** ✅ FIXED
- **Issue**: COM port selections in configuration dialog were not being saved to JSON
- **Fix**: Added `on_com_port_changed()` method in `configuration_dialog.py` (lines 432-443)
- **Enhancement**: COM port dropdown now shows current selection when loading configuration (lines 312-319)
- **Result**: COM port assignments now properly persist in `connect_config.json`

#### **Backend Data Access Method Alignment** ✅ VERIFIED
- **Analysis**: Confirmed PyQtGraph display correctly calls `backend_manager.get_display_data()` (no parameters)
- **Architecture**: Backend method returns proper `{"channels": {...}, "timestamp": ..., "display_settings": {...}}` structure
- **Status**: Data flow architecture confirmed functional - no changes needed

#### **COM Port Data Reading Implementation** ✅ IMPLEMENTED
- **Implementation**: Complete COM port support in `Backend_Manager.py` (lines 844-895)
  - Serial connection management with proper error handling
  - Support for different bit depths (int8, int16, int32)
  - Non-blocking reads with timeout handling
  - Automatic connection retry on errors
- **Cleanup**: Added serial connection cleanup in `_cleanup_data_source()` (lines 905-912)
- **Result**: Full COM port functionality for real hardware connections

#### **Configuration State Consistency** ✅ CORRECTED
- **Issue**: Invalid state where "Unassigned" channels had `enabled: true`
- **Fix**: Corrected `connect_config.json` to disable channels 1 and 2 (unassigned sources)
- **Logic**: Only Channel 0 (File source assigned) remains enabled
- **Result**: Consistent state where only properly assigned channels are enabled

### **System Integration Verification**
All critical components now verified working:

- ✅ **Backend Activation**: `Backend activated successfully` - proper activation with config changes
- ✅ **File Source Processing**: `File opened: step_wave.bin (1000 bytes, 1000 samples)` - file data loaded
- ✅ **Data Acquisition Loop**: `Data acquisition loop started` - background processing active
- ✅ **Configuration Persistence**: Changes properly saved to centralized connect_config.json
- ✅ **Channel Management**: Automatic enabling/disabling based on source assignment
- ✅ **COM Port Support**: Complete implementation ready for hardware testing

### **Root Cause Analysis Complete**
The original plotting issues were caused by:
1. **COM port selections not saving** → Fixed with proper event handling
2. **Configuration state inconsistencies** → Fixed with validation logic
3. **Missing COM port implementation** → Fixed with complete serial communication
4. **Data flow interruptions** → Verified architecture is correct

### **Testing Results**
Application successfully:
- Loads and processes file data sources
- Responds to configuration changes immediately  
- Reactivates backend when settings change
- Maintains proper channel states
- Ready for real-world COM port connections

## File Structure Notes
- Main entry points: `virtual_oscilloscope.py`, `enhanced_oscilloscope.py`, **`main.py`** (PRIMARY APPLICATION)
- Shared components: `ab_knob.py` (knob widget)
- Font assets: `Funnel_Display/` directory
- Development files: `temp_file.py` (optimized layout), `copy__.py`, `copy__2.py` (backup versions)
- Configuration system: `configuration_dialog.py`, `config_manager.py`, `connect_config.json`
- Backend system: `Backend_Manager.py`
- Display systems: `pyqtgraph_display.py`, `display.py`
- No dependencies file - manual installation required

## Critical Configuration System Fixes (Updated 2025-01-07)

### **Backend Integration Fixes**
The configuration system has been completely debugged and fixed to ensure proper data flow from configuration dialog to actual plotting:

#### **Primary Application**: `main.py`
- **Backend Activation**: Lines 417-426 and 444-453 now properly activate the backend during display initialization
- **Backend Connection**: `self.scope_display.data_source_manager = self.backend_manager` connects backend to display
- **Backend Enable Flag**: `self.scope_display.backend_enabled = True` enables backend data flow in PyQtGraph display
- **Error Handling**: Comprehensive try/catch blocks for backend activation failures

#### **Configuration Management**: `connect_config.json`
- **Auto-Enable Channels**: Channels with non-"Unassigned" source types are automatically enabled
- **Source Validation**: COMPort and File sources properly trigger channel activation
- **Status Tracking**: `backend_status` section tracks activation state and source

#### **Backend Manager**: `Backend_Manager.py`
- **Channel Auto-Enable**: Lines 1974 auto-enables channels with valid source assignments
- **Config Sync**: `_update_channel_enabled_status()` method (lines 2074-2115) syncs enabled status to JSON
- **Display Data**: `get_display_data()` provides properly formatted data for display rendering

#### **PyQtGraph Display**: `pyqtgraph_display.py`
- **Backend Flag Check**: Line 902 checks `backend_enabled` flag before processing data
- **Comprehensive Logging**: Lines 924-955 provide detailed debugging of data flow
- **Data Processing**: `updateWaveformDataFromBackend()` properly handles backend data and updates curves

#### **Configuration Dialog**: `configuration_dialog.py`
- **Clean Operation**: Removed unwanted success dialog (lines 639-643) for better UX
- **Signal Emission**: Properly emits `backendActivationRequested` signal to trigger backend

### **Data Flow Architecture**
The complete data flow now works as follows:
1. **Configuration Dialog** → saves to `connect_config.json` → emits `backendActivationRequested`
2. **Main Application** → loads config → activates `BackendManager` → sets `backend_enabled = True`
3. **Backend Manager** → reads sources → processes data → provides `get_display_data()`
4. **PyQtGraph Display** → calls backend data → updates curves → renders to screen

### **Debugging Support**
- **Comprehensive Logging**: All critical points now have debug output
- **Error Tracking**: Failed activations and data issues are clearly reported
- **Status Validation**: Backend status is tracked in configuration file

### **Known Working Features**
- ✅ Configuration dialog saves without unwanted popups
- ✅ Backend automatically activates on application start
- ✅ Channels auto-enable when assigned to File or COMPort sources
- ✅ PyQtGraph display receives backend data through proper interface
- ✅ Data flow is validated with comprehensive logging
- ✅ Error conditions are handled gracefully

### **Critical Dependencies**
- `main.py` must be used as the primary entry point (not virtual_oscilloscope.py)
- PyQtGraph display requires `backend_enabled = True` for data flow
- Backend Manager must be activated with valid configuration
- Channels must have `"enabled": true` in JSON for plotting to occur