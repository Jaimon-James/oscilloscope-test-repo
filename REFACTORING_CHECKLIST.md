# Refactoring Checklist: Making layout_generated.py Standalone

## Quick Reference: What Needs to Be Done

### ✅ STEP 1: Remove Dependencies
- [ ] Remove line 31: `from main import ResponsiveVirtualOscilloscope`
- [ ] Remove line 1070: `from main import InfiniteRotationDial`

### ✅ STEP 2: Add Classes Directly to File
- [ ] Copy `InfiniteRotationDial` class (main.py lines 28-234) → Add before MainWindow class
- [ ] Copy `CustomQDialKnob` class (main.py lines 236-292) → Add if needed
- [ ] Copy `UpdateThrottler` class (main.py lines 296-318) → Add if needed

### ✅ STEP 3: Change Class Definition
- [ ] Change `class MainWindow(ResponsiveVirtualOscilloscope):` → `class MainWindow(QMainWindow):`

### ✅ STEP 4: Copy __init__ Initialization Code
Copy these sections from `ResponsiveVirtualOscilloscope.__init__` (main.py lines 311-458):

- [ ] Font initialization (lines 319-321)
- [ ] Update lock variables (lines 328-335)
- [ ] Application state (line 339)      
- [ ] DPI manager initialization (lines 342-344)
- [ ] Display initialization call (line 347)
- [ ] Responsive window setup call (line 350)
- [ ] High DPI awareness (line 353)
- [ ] Config manager initialization (lines 356-358)
- [ ] Backend manager initialization (lines 365-369)
- [ ] Trigger system initialization (line 372)
- [ ] Config file monitoring (lines 376-383)
- [ ] Channel data storage (lines 385-388)
- [ ] Time/Voltage division settings (lines 390-400)
- [ ] Measurement data initialization (lines 402-418)
- [ ] Style sheet setup (lines 420-453)

### ✅ STEP 5: Add Required Methods
Copy these methods from main.py to layout_generated.py:

#### Initialization Methods:
- [ ] `setupWindowIcon()` (main.py lines 693-716)
- [ ] `setupResponsiveWindow()` (main.py lines 660-691)
- [ ] `initializeDisplays()` (main.py lines 3882-3896)
- [ ] `initializeTriggerSystem()` (main.py lines 3855-3880)
- [ ] `getConfigFileModificationTime()` (main.py lines 3256-3264)

#### Display Management Methods:
- [ ] `createMenuBar()` (main.py lines 460-520) - If menu needed
- [ ] `updateTerminalDisplay()` (main.py lines 4678-4683) - Check if exists
- [ ] `_performTerminalUpdate()` (main.py lines 4685-4767) - Check if exists
- [ ] `resizeEvent()` (main.py lines 753-785) - If needed
- [ ] `updateResponsiveLayout()` (main.py lines 787-808) - If needed

#### Backend Integration Methods:
- [ ] `openConfigurationDialog()` (main.py lines 3104-3129)
- [ ] `onConfigurationChanged()` (main.py lines 3131-3161)
- [ ] `onBackendActivationRequested()` (main.py lines 3163-3188)
- [ ] `connectBackendToDisplay()` (main.py lines 3190-3225)
- [ ] `updateDisplayWithBackendData()` (main.py lines 3227-3254)
- [ ] `reloadConfiguration()` (main.py lines 3280-3314)
- [ ] `applyConfigurationToDataSource()` (main.py lines 3602-3834)
- [ ] `loadPerChannelConfiguration()` (main.py lines 3342-3569)
- [ ] `checkConfigurationFileChanges()` (main.py lines 3266-3278)
- [ ] `forceConfigurationReload()` (main.py lines 3316-3324)
- [ ] `getActiveSamplingRate()` (main.py lines 4038-4085)

#### Channel Management Methods:
- [ ] `onChannelToggleButtonChanged()` - Check if exists in layout_generated.py
- [ ] `onCornerControlChanged()` (main.py lines 3007-3023) - If corner controls used

#### Measurement Methods:
- [ ] `calculateMeasurementsFromVoltageData()` - Check if exists in layout_generated.py
- [ ] `updateMultiChannelMeasurements()` - Check if exists in layout_generated.py
- [ ] `_updateSystemDisplay()` - Check if exists in layout_generated.py

#### Signal/Update Methods:
- [ ] `synchronizedUpdate()` (main.py lines 652-680)
- [ ] `processPendingBackendData()` (main.py lines 682-691)
- [ ] `onBackendDataUpdated()` (main.py lines 4887-4917)
- [ ] `startBackendDataUpdates()` (main.py lines 3326-3334)
- [ ] `stopBackendDataUpdates()` (main.py lines 3336-3340)

#### Window/Display Setup Methods:
- [ ] `setupUI()` - Should NOT copy (already overridden in layout_generated.py)
- [ ] Display initialization code (main.py lines 802-933)

### ✅ STEP 6: Add Required Imports
Add to top of layout_generated.py:

```python
import json
import time
import numpy as np
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QGuiApplication, QKeySequence, QIcon
from config_manager import OscilloscopeConfigManager
from OSCILOSCOPEV3_Backend import OSCILOSCOPEV3_Backend
```

### ✅ STEP 7: Update setup_new_ui()
Ensure display initialization happens:
- [ ] Initialize `self.scope_display` (PyQtGraph or ResponsiveOscilloscopeDisplay)
- [ ] Connect backend manager to display
- [ ] Set up signal-slot connections
- [ ] Sync channel states

### ✅ STEP 8: Verify Method Existence
Check if these methods already exist in layout_generated.py:
- [x] `updateTerminalDisplay()` - EXISTS
- [x] `_performTerminalUpdate()` - EXISTS
- [x] `calculateMeasurementsFromVoltageData()` - EXISTS
- [x] `updateMultiChannelMeasurements()` - EXISTS
- [x] `_updateSystemDisplay()` - EXISTS
- [x] `onChannelToggleButtonChanged()` - EXISTS
- [ ] Others - Check individually

### ✅ STEP 9: Test Application
- [ ] Run application: `python layout_generated.py`
- [ ] Verify no import errors
- [ ] Check display initializes
- [ ] Test backend connection
- [ ] Verify all controls work

---

## Methods Already in layout_generated.py (No Copy Needed)

✅ Already defined in layout_generated.py:
- `updateTerminalDisplay()`
- `_performTerminalUpdate()`
- `calculateMeasurementsFromVoltageData()`
- `updateMultiChannelMeasurements()`
- `_updateSystemDisplay()`
- `onChannelToggleButtonChanged()`
- `toggleRunStop()`
- `clearDisplay()`
- `toggleMeasure()`
- `autoSetup()`
- `defaultSettings()`
- `undoLastAction()`
- `openConfiguration()` - Calls parent's `openConfigurationDialog()`

---

## Critical Code Sections to Copy

### Priority 1: Must Copy
1. `InfiniteRotationDial` class definition
2. Initialization code from `__init__`
3. `setupResponsiveWindow()` method
4. Backend initialization code
5. Display initialization code

### Priority 2: Should Copy
1. `setupWindowIcon()` method
2. `initializeTriggerSystem()` method
3. `initializeDisplays()` method
4. Backend integration methods
5. Configuration management methods

### Priority 3: Optional Copy
1. `synchronizedUpdate()` - Only if needed for updates
2. Menu bar methods - Only if menu needed
3. Resize event handlers - Only if responsive layout needed

---

## Final Verification

After completing all steps:
```bash
# Test import
python -c "from layout_generated import MainWindow; print('✅ Import successful')"

# Test execution
python layout_generated.py
```

Expected result: Application should run independently without `main.py`.

