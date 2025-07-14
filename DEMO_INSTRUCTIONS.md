
# Oscilloscope Scrolling Demo Instructions

## Overview
This virtual oscilloscope now features a moving/scrolling waveform display that mimics real oscilloscope behavior.

## Demo Steps

### 1. File Source Demo
```bash
# Use the current configuration (already set for file source)
python main.py
```

**Expected Behavior:**
- Waveform appears and starts scrolling from left to right
- Time axis advances continuously
- Debug output shows "COM PORT TIME RANGE" messages indicating scrolling
- Auto-scroll checkbox in triangle control panel is checked

### 2. Key Features to Observe

#### Scrolling Waveform
- The waveform moves continuously across the screen
- Time axis updates in real-time
- Data appears to "flow" like a real oscilloscope

#### Control Panel
- Triangle button on the right opens/closes control panel
- Auto-scroll checkbox controls scrolling behavior
- Channel controls for enabling/disabling channels

#### Performance
- Smooth 20 FPS updates
- Responsive user interface
- Real-time data processing

### 3. Technical Details

#### Backend Processing
- Rolling buffer system for continuous data
- Time offset management for scrolling effect
- Thread-safe data acquisition

#### Display System
- PyQtGraph for high-performance visualization
- Automatic scrolling mode detection
- Dynamic time window management

### 4. Debug Output
When running, you'll see debug messages like:
```
📊 COM PORT TIME RANGE: 0.074s to 0.173s (scrolling)
📊 COM PORT TIME RANGE: 0.148s to 0.247s (scrolling)
```

This indicates the scrolling time window is working correctly.

## Success Criteria
✅ Waveform scrolls continuously
✅ Time axis advances in real-time
✅ Control panel responds to user input
✅ Data flows smoothly without interruption
✅ Debug output confirms scrolling behavior

## Troubleshooting
- If scrolling stops, check the auto-scroll checkbox
- If no data appears, verify file path in configuration
- If performance is poor, reduce update interval in config

## Configuration Files
- `connect_config.json`: Main configuration
- `demo_config.json`: Demo-specific settings
- `channel_ui_state.json`: UI state persistence

The oscilloscope now provides a professional-grade waveform display experience!
