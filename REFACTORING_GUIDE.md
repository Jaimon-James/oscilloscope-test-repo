# Guide: Making layout_generated.py Standalone

This guide outlines the steps needed to make `layout_generated.py` independent from `main.py`.

## Dependencies Analysis

`layout_generated.py` currently depends on `main.py` for:
1. **Inheritance**: `ResponsiveVirtualOscilloscope` class (parent class)
2. **Class Import**: `InfiniteRotationDial` class
3. **Initialization Code**: All `__init__` setup from parent class
4. **Missing Methods**: Methods called but not defined in `layout_generated.py`

---

## Step-by-Step Refactoring Process

### **STEP 1: Copy Required Classes to layout_generated.py**

Add these classes directly to `layout_generated.py`:

#### 1.1 Copy `InfiniteRotationDial` Class
```python
# Add this class before MainWindow definition
class InfiniteRotationDial(QDial):
    """Advanced infinite rotation dial with acceleration and visual feedback"""
    valueChanged = pyqtSignal(float)
    
    def __init__(self, size=60, channel_idx=0, axis='x', parent=None):
        # [Copy entire class implementation from main.py lines 28-234]
```

#### 1.2 Copy `CustomQDialKnob` Class (if used)
```python
# Only if CustomQDialKnob is referenced in layout_generated.py
class CustomQDialKnob(QDial):
    # [Copy from main.py lines 236-292]
```

#### 1.3 Copy `UpdateThrottler` Class (if used)
```python
# Only if UpdateThrottler is referenced
class UpdateThrottler:
    # [Copy from main.py lines 296-318]
```

---

### **STEP 2: Change Inheritance from QMainWindow**

#### 2.1 Remove Parent Class Import
```python
# REMOVE THIS LINE:
# from main import ResponsiveVirtualOscilloscope

# CHANGE THIS:
# class MainWindow(ResponsiveVirtualOscilloscope):

# TO THIS:
class MainWindow(QMainWindow):
```

#### 2.2 Add Missing Import
```python
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QGuiApplication, QKeySequence, QIcon
```

---

### **STEP 3: Copy Initialization Code to __init__**

#### 3.1 Replace `super().__init__()` Call
```python
def __init__(self):
    super().__init__()  # QMainWindow.__init__
    self.setWindowTitle("Oscilloscope - Main Window")
    
    # COPY ALL INITIALIZATION CODE FROM main.py __init__
    # Lines 311-458 from ResponsiveVirtualOscilloscope.__init__
    
    # Critical initialization steps:
    # 1. Font initialization
    # 2. DPI manager initialization
    # 3. Backend manager initialization
    # 4. Config manager initialization
    # 5. Trigger system initialization
    # 6. Channel data storage
    # 7. Measurement data initialization
    # 8. Style sheet setup
    
    # THEN call your custom UI setup:
    self.setup_new_ui()
    self.connect_controls_to_backend()
    self.initialize_discrete_voltage_system()
    self.updateTerminalDisplay()
```

---

### **STEP 4: Copy Required Helper Methods**

Add these methods that are called but not defined in `layout_generated.py`:

#### 4.1 Initialization Methods
- `setupWindowIcon()` - Window icon setup
- `setupResponsiveWindow()` - Window sizing
- `initializeDisplays()` - Display initialization
- `initializeTriggerSystem()` - Trigger initialization
- `getConfigFileModificationTime()` - Config file monitoring

#### 4.2 Display Management Methods
- `createMenuBar()` - Menu bar creation
- `updateTerminalDisplay()` - Terminal update (may already exist)
- `_performTerminalUpdate()` - Terminal update implementation

#### 4.3 Backend Integration Methods
- `openConfigurationDialog()` - Config dialog
- `onConfigurationChanged()` - Config change handler
- `onBackendActivationRequested()` - Backend activation
- `connectBackendToDisplay()` - Backend connection
- `updateDisplayWithBackendData()` - Display updates
- `reloadConfiguration()` - Config reload
- `applyConfigurationToDataSource()` - Config application
- `loadPerChannelConfiguration()` - Channel config

#### 4.4 Signal Handlers (if missing)
- `onChannelToggleButtonChanged()` - Channel toggle (may exist)
- `onCornerControlChanged()` - Corner control handler

#### 4.5 Measurement Methods
- `calculateMeasurementsFromVoltageData()` - Measurement calculation (may exist)
- `updateMultiChannelMeasurements()` - Multi-channel measurements (may exist)
- `_updateSystemDisplay()` - System display update (may exist)

---

### **STEP 5: Add Required Instance Variables**

Ensure these are initialized in `__init__`:

```python
# From ResponsiveVirtualOscilloscope.__init__
self.update_lock = False
self.pending_backend_data = None
self.last_successful_update = 0
self.last_update_time = 0
self.update_batch = {}
self.is_running = True
self.channel_data = [[] for _ in range(4)]
self.channel_enabled = [False, False, False, False]
self.channel_voltage_div = [1.0, 1.0, 1.0, 1.0]
self.time_div_base = 1.0
self.time_div_range = 0
self.voltage_div_base = 1.0
self.voltage_div_range = 0
self.current_measurements = {
    'frequency': 0.0, 'period': 0.0, 'vmax': 0.0, 'vmin': 0.0,
    'vpp': 0.0, 'vrms': 0.0, 'vavg': 0.0, 'amplitude': 0.0
}
self.multi_channel_measurements = {}
self.last_freq_str = "0.0 Hz"
self.config_file_path = "connect_config.json"
```

---

### **STEP 6: Initialize Backend Components**

Add backend initialization code:

```python
# In __init__, after DPI manager initialization:

# Config Manager
from config_manager import OscilloscopeConfigManager
self.config_manager = OscilloscopeConfigManager()
self.config_file_path = self.config_manager.config_file_path

# Backend Manager
from OSCILOSCOPEV3_Backend import OSCILOSCOPEV3_Backend
self.backend_manager = OSCILOSCOPEV3_Backend()
self.trigger_system = self.backend_manager

# Initialize trigger system
self.initializeTriggerSystem()

# Config file monitoring
self.last_config_modified = self.getConfigFileModificationTime()
self.config_monitor_timer = QTimer()
self.config_monitor_timer.timeout.connect(self.checkConfigurationFileChanges)
```

---

### **STEP 7: Initialize Display Component**

Add display initialization in `setup_new_ui()` or `__init__`:

```python
# Initialize oscilloscope display
USE_PYQTGRAPH = True

if USE_PYQTGRAPH:
    self.scope_display = PyQtGraphOscilloscopeDisplay()
    self.scope_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    
    # Connect backend manager to display
    self.scope_display.data_source_manager = self.backend_manager
    
    # Activate backend and enable display integration
    try:
        config = self.config_manager.get_config()
        self.backend_manager.load_config()
        self.scope_display.backend_enabled = True
        
        # Synchronize channel states
        backend_channels = config.get('channels', {})
        for i in range(4):
            channel_key = f'channel_{i}'
            if channel_key in backend_channels:
                backend_enabled = backend_channels[channel_key].get('enabled', False)
                self.channel_enabled[i] = backend_enabled
                self.scope_display.setChannelEnabled(i, backend_enabled)
        
        # Connect backend data updates
        self.backend_manager.data_updated.connect(self.scope_display.onBackendDataUpdated)
        self.backend_manager.data_updated.connect(self.onBackendDataUpdated)
        
    except Exception as e:
        print(f"❌ BACKEND: Error during activation - {e}")
else:
    self.scope_display = ResponsiveOscilloscopeDisplay()
    # [Similar setup for original display]
```

---

### **STEP 8: Add Required Imports**

Add these imports at the top of `layout_generated.py`:

```python
import sys
import os
import json
import time
import numpy as np

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QGridLayout, QFrame, QGraphicsView,
    QGroupBox, QSpinBox, QDial, QComboBox, QPushButton,
    QLabel, QRadioButton, QCheckBox, QMenuBar, QStatusBar, 
    QMenu, QAction, QProgressBar, QSpacerItem, QSizePolicy, 
    QTextEdit, QFileDialog, QMessageBox, QShortcut, QSplitter
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QGuiApplication, QKeySequence, QIcon

# Backend and config imports
from config_manager import OscilloscopeConfigManager
from OSCILOSCOPEV3_Backend import OSCILOSCOPEV3_Backend
```

---

### **STEP 9: Replace InfiniteRotationDial Import**

#### 9.1 Remove Import Statement
```python
# REMOVE THIS LINE (around line 1070):
# from main import InfiniteRotationDial
```

#### 9.2 Use Local Class
The class will now be defined in the same file, so no import needed.

---

### **STEP 10: Add Main Function**

Ensure `main()` function exists and initializes properly:

```python
def main():
    """Main function to run the oscilloscope application"""
    # Enable high DPI support BEFORE QApplication is created
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    
    # Create and show the main window
    window = MainWindow()
    window.show()
    
    # Run the application
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
```

---

### **STEP 11: Testing Checklist**

After refactoring, verify:

- [ ] Application starts without import errors
- [ ] Display initializes correctly
- [ ] Backend connects successfully
- [ ] Channel controls work
- [ ] Trigger system functions
- [ ] Measurements calculate correctly
- [ ] Configuration dialog opens
- [ ] All UI controls respond properly
- [ ] Terminal display updates
- [ ] Menu bar functions work

---

## Summary of Changes

1. **Remove**: `from main import ResponsiveVirtualOscilloscope`
2. **Remove**: `from main import InfiniteRotationDial`
3. **Add**: Copy `InfiniteRotationDial` class to file
4. **Change**: Inherit from `QMainWindow` instead of `ResponsiveVirtualOscilloscope`
5. **Add**: Copy all initialization code from parent `__init__`
6. **Add**: Copy all required helper methods
7. **Add**: Initialize all required instance variables
8. **Add**: Set up backend and display components
9. **Add**: Missing imports
10. **Test**: Verify all functionality works

---

## File Structure After Refactoring

```
layout_generated.py
├── Imports
├── InfiniteRotationDial class (copied from main.py)
├── CustomQDialKnob class (if needed)
├── UpdateThrottler class (if needed)
├── MainWindow class (now extends QMainWindow directly)
│   ├── __init__ (includes all initialization)
│   ├── UI setup methods
│   ├── Backend integration methods
│   ├── Signal handlers
│   └── Helper methods
└── main() function
```

---

## Estimated Lines of Code

- Current `layout_generated.py`: ~3,168 lines
- Additional code needed: ~2,000-3,000 lines (initialization + methods)
- Final standalone file: ~5,000-6,000 lines

---

## Alternative: Modular Approach

If file size becomes an issue, consider:
1. Creating a separate `oscilloscope_base.py` module with shared initialization
2. Both `main.py` and `layout_generated.py` can import from it
3. This maintains modularity while removing direct dependency

