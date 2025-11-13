# Code Analysis Report: pyqtgraph_display.py

## 🔍 Analysis Summary

This report identifies unused code, duplicates, and improperly implemented portions in `pyqtgraph_display.py`.

---

## ❌ UNUSED / NOT TRIGGERED CODE

### 1. **Legacy Methods (Empty/Pass Only)**
These methods are marked as legacy or compatibility methods but do nothing:

- **`setupControlButtons()` (line 1070-1073)**
  - Status: Empty method, replaced by triangle control panel
  - Action: Remove or mark with `@deprecated` decorator

- **`onViewRangeChanged()` (line 1265-1267)**
  - Status: Legacy method, kept for compatibility but not used
  - Action: Remove (replaced by `onViewRangeChangedSafe()`)

- **`updateAxisLabelsFromRange()` (line 1491-1493)**
  - Status: Legacy method, kept for compatibility but not used
  - Action: Remove (replaced by `updateAxisLabelsFromRangeSafe()`)

- **`toggleFFT()` (line 2266-2270)**
  - Status: Legacy method, functionality moved to `_onTriangleFFTToggled()`
  - Action: Remove

- **`toggleCursors()` (line 2272-2275)**
  - Status: Legacy method, handled by triangle control panel
  - Action: Remove

- **`generateChannelWaveforms()` (line 2482-2485)**
  - Status: Compatibility method that does nothing
  - Action: Remove or implement if needed

- **`setCursorX()` (line 2464-2466)**
  - Status: Compatibility method, does nothing
  - Action: Remove or implement properly

- **`setCursorY()` (line 2468-2470)**
  - Status: Compatibility method, does nothing
  - Action: Remove or implement properly

### 2. **Unused Properties**
- **`frequency` property (lines 2492-2501)**
  - Status: Returns default value (2.0), setter does nothing
  - Action: Remove if not needed, or implement properly

### 3. **Unused Range Change Handlers**
- **`onYRangeChanged()` (line 1269-1291)**
  - Status: Defined but never connected to any signal
  - Action: Remove or connect to appropriate signal

- **`onXRangeChanged()` (line 1336-1358)**
  - Status: Defined but never connected to any signal
  - Action: Remove or connect to appropriate signal

---

## 🔄 DUPLICATE CODE

### 1. **Duplicate `setFFTSettings()` Method**
- **First definition (line 2503-2511)**
  - Shows/hides FFT panel
  - Basic implementation

- **Second definition (line 2868-2893)**
  - More complete implementation
  - Shows/hides FFT window
  - Triggers FFT calculation

**Issue**: Two methods with same name - Python will use the last one (line 2868)
**Action**: Remove the first definition (line 2503) and keep the second one

---

## ⚠️ IMPROPERLY IMPLEMENTED CODE

### 1. **`_onTriangleCursorToggled()` - Wrong Method Signature (line 2549-2557)**
```python
def _onTriangleCursorToggled(self, channel, cursor_type, enabled):
    # ...
    if hasattr(self, 'setCursorVisibility'):
        self.setCursorVisibility(channel, cursor_type.lower(), enabled)
```

**Problem**: 
- Calls `setCursorVisibility()` with 3 parameters: `(channel, cursor_type, enabled)`
- But `setCursorVisibility()` in this class (line 2277) only takes 1 parameter: `(visible)`
- The method in `display.py` (line 2653) takes 3 parameters: `(channel_idx, cursor_type, visible)`

**Action**: Fix the method call to match the actual signature:
```python
# Option 1: Remove the call if not needed
# Option 2: Implement setCursorVisibility properly with 3 parameters
# Option 3: Use the correct method for PyQtGraph cursors
```

### 2. **`toggleFFTWindow()` - Potential AttributeError (line 2857-2866)**
```python
def toggleFFTWindow(self):
    if not hasattr(self, 'fft_window_widget'):
        from display import FFTWindow
        self.fft_window_widget = FFTWindow(self)
    
    if hasattr(self.fft_window_widget, 'is_visible') and self.fft_window_widget.is_visible:
        self.fft_window_widget.hideWindow()
    else:
        self.fft_window_widget.showWindow()
```

**Problem**: 
- Checks `hasattr(self.fft_window_widget, 'is_visible')` but if `fft_window_widget` is `None`, this will fail
- Should check if `fft_window_widget` exists and is not None first

**Action**: Fix the condition:
```python
if hasattr(self, 'fft_window_widget') and self.fft_window_widget is not None:
    if hasattr(self.fft_window_widget, 'is_visible') and self.fft_window_widget.is_visible:
        self.fft_window_widget.hideWindow()
    else:
        self.fft_window_widget.showWindow()
```

### 3. **`showFFTWindow()` vs `hideFFTWindow()` - Inconsistent Implementation**
- **`showFFTWindow()` (line 2642-2659)**: Shows integrated FFT plot widget
- **`hideFFTWindow()` (line 2664-2678)**: Hides integrated FFT plot widget
- **`setFFTSettings()` (line 2887, 2893)**: Calls `showFFTWindow()` and `hideFFTWindow()`
- **`toggleFFTWindow()` (line 2857)**: Uses `fft_window_widget` (different from integrated plot)

**Problem**: Two different FFT display systems:
1. Integrated FFT plot (`fft_plot_widget`) - used by `showFFTWindow()`
2. Separate FFT window (`fft_window_widget`) - used by `toggleFFTWindow()`

**Action**: Clarify which system should be used, or merge them

### 4. **`setCursorVisibility()` - Wrong Signature (line 2277-2280)**
```python
def setCursorVisibility(self, visible):
    """Set cursor visibility for all cursors"""
    for cursor in self.cursors.values():
        cursor.setVisible(visible)
```

**Problem**: 
- Takes only 1 parameter (`visible`)
- But called from `_onTriangleCursorToggled()` with 3 parameters
- Other code expects signature: `(channel_idx, cursor_type, visible)`

**Action**: Either:
- Update method to accept 3 parameters and handle channel/type filtering
- Or remove the call from `_onTriangleCursorToggled()`

### 5. **`calculateAndDisplayFFT()` - Complex Error Handling**
- Very long method (line 2681-2855) with nested try-except blocks
- Some error paths might not be handled properly
- Multiple fallback mechanisms that could mask real issues

**Action**: Refactor into smaller methods with clearer error handling

---

## 📊 SUMMARY STATISTICS

- **Unused Methods**: 11 methods
- **Duplicate Methods**: 1 method (`setFFTSettings`)
- **Improperly Implemented**: 5 issues
- **Total Issues Found**: 17

---

## 🛠️ RECOMMENDED ACTIONS

### Priority 1 (Critical - Fix Immediately)
1. Remove duplicate `setFFTSettings()` method (line 2503)
2. Fix `_onTriangleCursorToggled()` method call signature
3. Fix `toggleFFTWindow()` None check

### Priority 2 (Important - Fix Soon)
4. Remove unused legacy methods
5. Clarify FFT window vs integrated FFT plot usage
6. Fix `setCursorVisibility()` signature mismatch

### Priority 3 (Cleanup - Do When Time Permits)
7. Remove unused range change handlers
8. Remove unused properties
9. Refactor `calculateAndDisplayFFT()` for better maintainability

---

## 📝 NOTES

- Some methods are kept for "compatibility" but are never actually called
- The codebase appears to be in transition between old and new implementations
- Consider adding deprecation warnings before removing methods
- Test thoroughly after removing unused code to ensure nothing breaks

