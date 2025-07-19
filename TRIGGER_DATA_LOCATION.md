# 🔧 Trigger Data Location and System Overview

## **Overview**
This document explains where trigger data is stored and how the trigger system works in the oscilloscope application.

## **🔍 Where Trigger Data Is Located**

### **1. Backend Trigger Data Storage**
**File**: `OSCILOSCOPEV3_Backend.py`

#### **Trigger Buffers**
```python
# Line 280-281: Trigger data storage
self.trigger_buffer = [[] for _ in range(self.num_channels)]  # Pre-trigger buffer for each channel
self.samples_before_trigger = self.data_size // 2  # Number of samples to keep before trigger
```

#### **Trigger Settings**
```python
# Line 273-278: Global trigger configuration
self.global_trigger_enabled = True
self.global_trigger_channel = 0  # Which channel to trigger on (0-3)
self.global_trigger_level = 0.0
self.global_trigger_edge = 'Rising'
self.global_trigger_mode = 'Auto'
```

### **2. Trigger Data Processing**
**File**: `OSCILOSCOPEV3_Backend.py`

#### **Data Collection and Trigger Detection**
```python
# Lines 740-752: Trigger data processing in _update_channel_data()
# Handle trigger processing
self.trigger_buffer[channel_idx].extend(new_data.tolist())

# Check for global trigger
if (self.global_trigger_enabled and 
    channel_idx == self.global_trigger_channel and 
    len(self.trigger_buffer[channel_idx]) >= max_len):
    
    trigger_data = np.array(self.trigger_buffer[channel_idx][-max_len:])
    if self.check_global_trigger_condition(trigger_data):
        self.plot_data[channel_idx] = trigger_data
        self.trigger_buffer[channel_idx] = []
    elif len(self.trigger_buffer[channel_idx]) > max_len * 2:
        self.trigger_buffer[channel_idx] = self.trigger_buffer[channel_idx][-max_len:]
```

#### **Trigger Condition Checking**
```python
# Lines 770-789: Trigger condition detection
def check_global_trigger_condition(self, data):
    """Check if global trigger condition is met."""
    if not self.global_trigger_enabled:
        return True

    if len(data) < 2:
        return False

    trigger_level = self.global_trigger_level
    
    for i in range(1, len(data)):
        if self.global_trigger_edge == 'Rising':
            if data[i-1] <= trigger_level <= data[i]:
                return True
        else:  # Falling edge
            if data[i-1] >= trigger_level >= data[i]:
                return True
    
    # In Auto mode, return True if no trigger found
    return self.global_trigger_mode == 'Auto'
```

### **3. Trigger Data Access Methods**
**File**: `OSCILOSCOPEV3_Backend.py`

#### **Get Display Data (Includes Trigger Data)**
```python
# Lines 951-1072: get_display_data() method
def get_display_data(self):
    """Get current display data including trigger data."""
    data = {
        'channels': {},
        'math': None,
        'trigger_info': {
            'enabled': self.global_trigger_enabled,
            'channel': self.global_trigger_channel,
            'level': self.global_trigger_level,
            'edge': self.global_trigger_edge,
            'mode': self.global_trigger_mode
        }
    }
    
    # Add channel data (includes triggered data)
    for i in range(self.num_channels):
        if self.channel_enabled[i]:
            data['channels'][f'ch{i+1}'] = {
                'data': self.plot_data[i].tolist(),
                'frequency': self.channel_frequencies[i],
                'trigger_buffer_size': len(self.trigger_buffer[i])
            }
    
    return data
```

#### **Trigger Configuration Methods**
```python
# Lines 1088-1099: set_global_trigger() method
def set_global_trigger(self, enabled, channel=None, level=None, edge=None, mode=None):
    """Configure global trigger settings."""
    self.global_trigger_enabled = enabled
    if channel is not None:
        self.global_trigger_channel = channel
    if level is not None:
        self.global_trigger_level = level
    if edge is not None:
        self.global_trigger_edge = edge
    if mode is not None:
        self.global_trigger_mode = mode
```

## **🔄 How Trigger Data Flows**

### **1. Data Acquisition Flow**
```
Raw Data → Trigger Buffer → Trigger Detection → Plot Data → Display
```

#### **Step-by-Step Process**:
1. **Raw data** comes from COM port or file
2. **Data is added** to `trigger_buffer[channel_idx]`
3. **Trigger condition** is checked when buffer is full
4. **If triggered**: Buffer data becomes `plot_data[channel_idx]`
5. **If not triggered**: Buffer continues collecting data
6. **Display** shows the triggered data

### **2. Trigger Data Lifecycle**
```python
# 1. Data arrives
new_data = [1.2, 1.5, 1.8, 2.1, 2.4]  # Raw voltage data

# 2. Added to trigger buffer
self.trigger_buffer[channel_idx].extend(new_data.tolist())

# 3. Buffer grows
# trigger_buffer[0] = [1.2, 1.5, 1.8, 2.1, 2.4, ...]

# 4. Trigger condition checked
if len(trigger_buffer) >= max_len:
    trigger_data = np.array(trigger_buffer[-max_len:])
    if check_global_trigger_condition(trigger_data):
        # 5. Triggered! Move to plot data
        self.plot_data[channel_idx] = trigger_data
        self.trigger_buffer[channel_idx] = []  # Clear buffer
```

## **📊 Trigger Data Structure**

### **1. Trigger Buffer Structure**
```python
# Each channel has its own trigger buffer
trigger_buffer = [
    [1.2, 1.5, 1.8, 2.1, 2.4, ...],  # Channel 0 buffer
    [0.8, 1.1, 1.4, 1.7, 2.0, ...],  # Channel 1 buffer
    [2.1, 2.4, 2.7, 3.0, 3.3, ...],  # Channel 2 buffer
    [1.5, 1.8, 2.1, 2.4, 2.7, ...]   # Channel 3 buffer
]
```

### **2. Trigger Settings Structure**
```python
# Global trigger configuration
trigger_settings = {
    'enabled': True,           # Is trigger active
    'channel': 0,              # Which channel to trigger on (0-3)
    'level': 2.0,              # Trigger voltage level
    'edge': 'Rising',          # 'Rising' or 'Falling'
    'mode': 'Auto'             # 'Auto' or 'Normal'
}
```

### **3. Trigger Data in Display Format**
```python
# Data sent to display includes trigger information
display_data = {
    'channels': {
        'ch1': {
            'data': [1.2, 1.5, 1.8, 2.1, 2.4, ...],  # Triggered data
            'frequency': 1000.0,
            'trigger_buffer_size': 0  # Buffer cleared after trigger
        }
    },
    'trigger_info': {
        'enabled': True,
        'channel': 0,
        'level': 2.0,
        'edge': 'Rising',
        'mode': 'Auto'
    }
}
```

## **🎛️ UI Trigger Controls**

### **1. Trigger Panel Controls**
**File**: `main.py` (Lines 740-878)

```python
# Trigger knob
self.trigger_knob = AbletonKnob(size=45, min_val=0, max_val=100, initial_val=50)

# Trigger edge dropdown
self.edge_combo = QComboBox()
self.edge_combo.addItems(["Rising Edge", "Falling Edge"])

# Trigger mode dropdown  
self.mode_combo = QComboBox()
self.mode_combo.addItems(["Auto", "Normal"])
```

### **2. Trigger Control Handlers**
**File**: `main.py`

#### **Trigger Level Change**
```python
# Lines 2062-2094: onTriggerChanged()
def onTriggerChanged(self, value):
    """Handle trigger level change with backend integration"""
    current_channel_idx = self.getSelectedChannelIndex()
    
    if hasattr(self, 'backend_manager') and self.backend_manager:
        # Convert percentage to voltage
        vdiv = self.backend_manager.channel_vdiv[current_channel_idx]
        voltage = (value / 100.0) * (vdiv * 4)
        
        self.backend_manager.set_global_trigger(
            enabled=True,
            channel=current_channel_idx,
            level=voltage
        )
```

#### **Trigger Edge Change**
```python
# Lines 2095-2109: onTriggerEdgeChanged()
def onTriggerEdgeChanged(self, edge_text):
    """Handle trigger edge selection change"""
    edge = "Rising" if "Rising" in edge_text else "Falling"
    
    if hasattr(self, 'backend_manager') and self.backend_manager:
        self.backend_manager.set_global_trigger(edge=edge)
```

## **🔧 Trigger System Architecture**

### **1. Backend-Only Trigger System**
- **No separate trigger_system.py file** - trigger functionality is built into the backend
- **All trigger data** is stored in `OSCILOSCOPEV3_Backend.py`
- **UI controls** connect directly to backend trigger methods
- **Trigger buffers** maintain pre-trigger data for each channel

### **2. Trigger Data Access Points**
```python
# 1. Direct backend access
backend_manager.trigger_buffer[channel_idx]  # Raw trigger buffer
backend_manager.plot_data[channel_idx]       # Triggered data
backend_manager.global_trigger_enabled       # Trigger state

# 2. Through display data method
display_data = backend_manager.get_display_data()
trigger_info = display_data['trigger_info']
channel_data = display_data['channels']['ch1']['data']

# 3. Through configuration methods
backend_manager.set_global_trigger(enabled=True, level=2.0)
```

### **3. Trigger Data Persistence**
- **Trigger settings** are not currently saved to configuration files
- **Trigger buffers** are cleared when application restarts
- **Trigger state** is maintained in memory during runtime

## **🚨 Common Issues and Solutions**

### **1. Missing Trigger System Error**
**Problem**: `AttributeError: 'ResponsiveVirtualOscilloscope' object has no attribute 'trigger_system'`

**Solution**: ✅ **FIXED** - Updated all trigger controls to use `backend_manager` directly

### **2. Trigger Data Not Updating**
**Problem**: Trigger data not appearing in display

**Solution**: 
- Check if `global_trigger_enabled` is True
- Verify trigger level is within signal range
- Ensure trigger channel is enabled and has data

### **3. Trigger Buffer Overflow**
**Problem**: Memory usage grows due to large trigger buffers

**Solution**: ✅ **IMPLEMENTED** - Buffer is limited to `max_len * 2` samples

## **📈 Trigger Data Performance**

### **1. Memory Usage**
- **Trigger buffers**: ~8KB per channel (1000 samples × 8 bytes)
- **Total trigger memory**: ~32KB for 4 channels
- **Buffer management**: Automatic cleanup prevents memory leaks

### **2. Processing Overhead**
- **Trigger detection**: O(n) where n = buffer size
- **Data copying**: Minimal overhead with numpy arrays
- **Real-time capable**: Designed for 20 FPS updates

## **🔮 Future Enhancements**

### **1. Configuration Persistence**
```python
# Save trigger settings to config file
trigger_config = {
    'enabled': self.global_trigger_enabled,
    'channel': self.global_trigger_channel,
    'level': self.global_trigger_level,
    'edge': self.global_trigger_edge,
    'mode': self.global_trigger_mode
}
```

### **2. Advanced Trigger Modes**
- **Pulse width trigger**
- **Pattern trigger**
- **Video trigger**
- **Logic trigger**

### **3. Trigger Data Export**
```python
# Export trigger data to file
def export_trigger_data(self, filename):
    trigger_data = {
        'timestamp': datetime.now(),
        'settings': self.get_trigger_settings(),
        'data': self.plot_data[self.global_trigger_channel].tolist()
    }
    with open(filename, 'w') as f:
        json.dump(trigger_data, f)
```

## **✅ Summary**

**Trigger data is located in**:
1. **`OSCILOSCOPEV3_Backend.py`** - Main trigger data storage and processing
2. **`trigger_buffer[]`** - Pre-trigger data collection
3. **`plot_data[]`** - Triggered data ready for display
4. **`global_trigger_*`** - Trigger configuration settings

**Trigger system works by**:
1. Collecting data in trigger buffers
2. Checking trigger conditions when buffers are full
3. Moving triggered data to plot buffers
4. Displaying triggered data through UI

**Access trigger data via**:
1. Direct backend access: `backend_manager.trigger_buffer[channel]`
2. Display data method: `backend_manager.get_display_data()`
3. Configuration methods: `backend_manager.set_global_trigger()`

The trigger system is now **fully functional** and **integrated** with the backend, providing real-time trigger detection and data capture capabilities.

---

**Date**: December 2024  
**Status**: ✅ Complete and Functional  
**Next Steps**: Add configuration persistence and advanced trigger modes 