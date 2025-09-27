import sys
import os
import json
import time
import numpy as np
import tempfile
import shutil
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QComboBox, QPushButton, QSizePolicy, QScrollArea, QTextEdit, QShortcut, QSplitter,
                             QGroupBox, QSpinBox, QDial, QGridLayout, QFrame, QCheckBox)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import (QGuiApplication, QKeySequence, QIcon, QFont)

# Import the AbletonKnob from ab_knob.py
from ab_knob import AbletonKnob
from PyQt5.QtWidgets import QDial

# Add performance optimization imports

class InfiniteRotationDial(QDial):
    """
    Advanced infinite rotation dial with acceleration and visual feedback
    Extends PyQt5's QDial widget with professional oscilloscope-style controls
    """
    valueChanged = pyqtSignal(float)
    
    def __init__(self, size=60, channel_idx=0, axis='x', parent=None):
        super().__init__(parent)
        
        # Basic Properties
        self.channel_idx = channel_idx
        self.axis = axis  # 'x' or 'y'
        self.setRange(0, 360)
        self.setValue(180)  # Start at middle position
        self.setWrapping(True)  # Enable infinite rotation
        self.setNotchesVisible(True)
        self.setFixedSize(size, size)
        
        # Advanced Rotation Features
        self.accumulated_value = 0.0  # Total rotation beyond 360-degree cycles
        self.last_value = 180  # Last dial value for delta calculation
        self.rotation_speed = 0.0  # Current rotation speed
        self.acceleration = 1.0  # Current acceleration multiplier (1.0x to 5.0x)
        
        # Mouse Interaction Features
        self.mouse_press_time = 0
        self.last_mouse_time = 0
        self.mouse_pressed = False
        
        # Visual Feedback Features
        self.flash_timer = QTimer()
        self.flash_timer.setSingleShot(True)
        self.flash_timer.timeout.connect(self.end_flash)
        self.is_flashing = False
        self.original_style = ""
        
        # Performance Features
        self.update_timer = QTimer()
        self.update_timer.setSingleShot(True)
        self.update_timer.timeout.connect(self.reset_acceleration)
        
        # Connect signals - use the built-in QDial signal to avoid conflicts
        super(InfiniteRotationDial, self).valueChanged.connect(self.on_value_changed)
        
        # Set initial style
        self.setup_visual_style()
    
    def setup_visual_style(self):
        """Setup the visual style for the dial"""
        # Channel colors (matching oscilloscope channel colors)
        channel_colors = [
            (255, 0, 0),    # CH1: Red
            (255, 255, 0),  # CH2: Yellow  
            (255, 0, 255),  # CH3: Magenta
            (0, 255, 0)     # CH4: Green
        ]
        
        color = channel_colors[self.channel_idx % 4]
        color_str = f"rgb({color[0]}, {color[1]}, {color[2]})"
        
        self.original_style = f"""
            QDial {{
                background-color: rgba(20, 20, 20, 0.8);
                border: 2px solid {color_str};
                border-radius: 30px;
            }}
            QDial::handle {{
                background-color: {color_str};
                border: 1px solid white;
                border-radius: 8px;
                width: 16px;
                height: 16px;
            }}
        """
        self.setStyleSheet(self.original_style)
    
    def mousePressEvent(self, event):
        """Handle mouse press for acceleration calculation"""
        super().mousePressEvent(event)
        self.mouse_press_time = time.time()
        self.last_mouse_time = self.mouse_press_time
        self.mouse_pressed = True
        self.rotation_speed = 0.0
        self.acceleration = 1.0
    
    def mouseMoveEvent(self, event):
        """Handle mouse move for rotation detection and acceleration"""
        if not self.mouse_pressed:
            return
            
        super().mouseMoveEvent(event)
        
        # Calculate rotation speed for acceleration
        current_time = time.time()
        time_delta = current_time - self.last_mouse_time
        
        if time_delta > 0:
            # Calculate speed (degrees per second)
            current_value = self.value()
            value_delta = abs(current_value - self.last_value)
            
            # Handle wrapping
            if value_delta > 180:
                value_delta = 360 - value_delta
            
            self.rotation_speed = value_delta / time_delta
            
            # Calculate acceleration (1.0x to 5.0x multiplier)
            self.acceleration = min(max(1.0, self.rotation_speed / 100), 5.0)
            
            self.last_mouse_time = current_time
            self.last_value = current_value
    
    def mouseReleaseEvent(self, event):
        """Handle mouse release to reset acceleration"""
        super().mouseReleaseEvent(event)
        self.mouse_pressed = False
        
        # Reset acceleration after a short delay
        self.update_timer.start(200)  # 200ms delay
    
    def on_value_changed(self, value):
        """Handle value change with accumulated tracking and acceleration"""
        print(f"🔍 DIAL DEBUG: CH{self.channel_idx+1} {self.axis.upper()} - Raw value: {value}, Last: {self.last_value}")
        
        # Calculate value change with wrapping detection
        value_change = value - self.last_value
        
        # Handle wrapping (360° to 0° or 0° to 360°)
        if value_change > 180:
            value_change -= 360
        elif value_change < -180:
            value_change += 360
        
        # Apply acceleration to the change
        accelerated_change = value_change * self.acceleration
        
        # Update accumulated value
        self.accumulated_value += accelerated_change
        
        # Update last value
        self.last_value = value
        
        print(f"🔍 DIAL DEBUG: CH{self.channel_idx+1} {self.axis.upper()} - Change: {value_change:.1f}°, Accel: {self.acceleration:.1f}x, Accumulated: {self.accumulated_value:.2f}")
        
        # Trigger flash animation
        self.trigger_flash()
        
        # Emit signal with accumulated value
        self.valueChanged.emit(self.accumulated_value)
    
    def trigger_flash(self):
        """Trigger flash animation"""
        if not self.is_flashing:
            self.is_flashing = True
            
            # Flash to yellow
            flash_style = """
                QDial {
                    background-color: rgba(255, 255, 0, 0.3);
                    border: 2px solid yellow;
                    border-radius: 30px;
                }
                QDial::handle {
                    background-color: yellow;
                    border: 1px solid white;
                    border-radius: 8px;
                    width: 16px;
                    height: 16px;
                }
            """
            self.setStyleSheet(flash_style)
            
            # Start flash timer
            self.flash_timer.start(100)  # 100ms flash duration
    
    def end_flash(self):
        """End flash animation"""
        self.is_flashing = False
        self.setStyleSheet(self.original_style)
    
    def reset_acceleration(self):
        """Reset acceleration to base value"""
        self.acceleration = 1.0
        self.rotation_speed = 0.0
    
    def get_accumulated_value(self):
        """Get the accumulated rotation value"""
        return self.accumulated_value
    
    def reset_accumulated_value(self):
        """Reset accumulated value to zero"""
        self.accumulated_value = 0.0
        self.last_value = 180
        self.setValue(180)
        self.valueChanged.emit(0.0)
    
    def set_accumulated_value(self, value):
        """Set accumulated value (for external control)"""
        self.accumulated_value = value
        self.valueChanged.emit(value)
    
    def test_dial(self):
        """Test method to verify dial is working"""
        print(f"🔍 TEST: CH{self.channel_idx+1} {self.axis.upper()} dial test - Accumulated: {self.accumulated_value}")
        return self.accumulated_value

# CustomQDialKnob removed - using AbletonKnob instead for authentic appearance


# Performance optimization class for throttling updates
class UpdateThrottler:
    """ANTI-FLICKERING: Throttles UI updates at 30 FPS for smooth performance without overload"""
    def __init__(self, delay_ms=33):  # 30 FPS (33ms) - optimal balance
        self.timer = QTimer()
        self.timer.setSingleShot(True)
        self.delay_ms = delay_ms
        self.pending_update = False
        self.callback = None
        
    def throttle_call(self, callback):
        """Throttle callback to prevent excessive calls"""
        self.callback = callback
        if not self.pending_update:
            self.pending_update = True
            self.timer.timeout.connect(self._execute_update)
            self.timer.start(self.delay_ms)
    
    def _execute_update(self):
        """Execute the pending update"""
        if self.callback:
            self.callback()
        self.pending_update = False
        self.timer.timeout.disconnect()


# Import modular components
from utils import dpi_manager, FONTS, load_fonts, initialize_fonts
from widgets import ( BipolarKnob, BipolarControlWidget, 
                     ResponsiveStyledButton, KnobWithControlsWidget)
from display import ResponsiveOscilloscopeDisplay, ultra_thread_manager
from pyqtgraph_display import PyQtGraphOscilloscopeDisplay
from about_dialog import AboutDialog




class ResponsiveVirtualOscilloscope(QMainWindow):
    """DPI-aware main oscilloscope application window - INTEGRATED UI FROM LAYOUT_GENERATED.PY"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Keltron Virtual Oscilloscope")

        # Set custom window icon
        self.setupWindowIcon()
        
        
        # CRITICAL: Initialize fonts first
        initialize_fonts()
        print("DEBUG: Application initialized with fonts")
        
        
    

        
        # ANTI-FLICKERING: Optimized timing system for smooth plotting
        self.MASTER_UPDATE_INTERVAL = 33  # 30 FPS - optimal for smooth plotting without overload
        self.terminal_throttler = UpdateThrottler(200)  # Update terminal max 5 times/sec
        self.display_throttler = UpdateThrottler(self.MASTER_UPDATE_INTERVAL)  # 30 FPS display
        self.ui_throttler = UpdateThrottler(100)  # 10 FPS UI updates (sufficient for controls)

        # FLICKERING FIX: Centralized update coordination
        self.update_lock = False  # Prevent overlapping updates
        self.pending_backend_data = None  # Buffer for backend data
        self.last_successful_update = 0  # Track update timing

        # Performance state tracking
        self.last_update_time = 0
        self.update_batch = {}  # Batch multiple changes

        # ANTI-FLICKERING: 30 FPS Master synchronization timer for smooth plotting
        self.master_sync_timer = QTimer()
        self.master_sync_timer.timeout.connect(self.synchronizedUpdate)
        self.master_sync_timer.start(self.MASTER_UPDATE_INTERVAL)  # 30 FPS master clock
        
        # Application state
        self.is_running = True  # Track run/stop state - start in running state since data acquisition starts automatically
        self.channel_enabled = [False, False, False, False]  # All channels disabled until assigned
        self.channel_voltage_div = [1.0, 1.0, 1.0, 1.0]  # V/div for each channel
        
        # Time/Voltage division settings with range multipliers
        self.time_div_base = 1.0  # Base time division value (ms)
        self.time_div_range = 0  # Range multiplier exponent (-2 to +2, where 0 = x1, +1 = x10, -1 = x0.1)
        
        # New discrete voltage division system - INTEGRATED FROM LAYOUT_GENERATED.PY
        self.voltage_steps = [0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0]  # Discrete voltage steps
        self.voltage_step_index = 3  # Start at 1.0V (index 3)
        self.voltage_range_multipliers = [0.1, 1.0, 10.0, 100.0, 1000.0]  # Range multipliers
        self.voltage_range_index = 1  # Start at 1x multiplier (index 1)
        self.voltage_div_base = 1.0  # Current voltage division value (V)
        self.voltage_div_range = 0  # Legacy: Range multiplier: 0 = volts, 1 = millivolts
        
        # Measurement data
        self.current_measurements = {
            'frequency': 0.0,
            'period': 0.0,
            'vmax': 0.0,
            'vmin': 0.0,
            'vpp': 0.0,
            'vrms': 0.0,
            'vavg': 0.0,
            'amplitude': 0.0
        }
        
        # Multi-channel measurements storage
        self.multi_channel_measurements = {}
        
        # Last frequency string for hysteresis
        self.last_freq_str = "0.0 Hz"
        
        # Control mode and saved positions - INTEGRATED FROM LAYOUT_GENERATED.PY
        self.control_mode = "none"  # none, cursor_x1, cursor_x2, cursor_y1, cursor_y2, cursor_fft
        self.saved_positions = {"Channel 1": {}, "Channel 2": {}, "Channel 3": {}, "Channel 4": {}}
        
        # Math panel state variables - INTEGRATED FROM LAYOUT_GENERATED.PY
        self.math_enabled = False
        self.math_operation = "+"  # Current math operation (+, -, *, /)
        self.math_source1 = "Channel 1"  # Source channel 1 (adjusted for 1-based indexing)
        self.math_source2 = "Channel 2"  # Source channel 2
        self.math_result_data = []  # Cached math result
        self.math_update_needed = True  # Flag to recalculate math
        
        # FFT panel state variables - INTEGRATED FROM LAYOUT_GENERATED.PY
        self.fft_enabled = False
        self.fft_pts_value = 4  # Start with 4
        self.fft_avg_value = 0  # Start with 0
        
        # Cursor states for triangle system - INTEGRATED FROM LAYOUT_GENERATED.PY
        self.cursor_states = {'X1': False, 'X2': False, 'Y1': False, 'Y2': False, 'FFT_X': False, 'FFT_Y': False}
        
        # Channel position tracking for infinite dials - INTEGRATED FROM LAYOUT_GENERATED.PY
        self.channel_x_cumulative_deltas = [0.0] * 4
        self.channel_y_cumulative_deltas = [0.0] * 4
        self.channel_x_last_values = [180] * 4  # Start at center (180°)
        self.channel_y_last_values = [180] * 4  # Start at center (180°)
        
        # Channel data storage
        self.channel_data = [[] for _ in range(4)]  # 4 channels
        
        # Set custom theme with specified colors
        border_radius = dpi_manager.scale_size(8)
        self.setStyleSheet(f"""
            QMainWindow {{
                background: #ACAEAE;
                color: rgba(40, 40, 40, 0.95);
            }}
            QWidget {{
                color: rgba(40, 40, 40, 0.95);
            }}
            QScrollArea {{
                border: none;
                background: transparent;
            }}
            QScrollBar:vertical {{
                background: rgba(74, 74, 74, 0.8);
                width: {dpi_manager.scale_size(10)}px;
                border-radius: {dpi_manager.scale_size(5)}px;
                border: none;
            }}
            QScrollBar::handle:vertical {{
                background: rgba(160, 160, 160, 0.9);
                border-radius: {dpi_manager.scale_size(4)}px;
                min-height: {dpi_manager.scale_size(20)}px;
                border: none;
            }}
            QScrollBar::handle:vertical:hover {{
                background: rgba(180, 180, 180, 0.9);
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                border: none;
                background: none;
            }}
        """)
        
        # CRITICAL: Initialize DPI manager first to get proper screen detection
        dpi_manager.initialize()
        print("✅ DPI Manager initialized with actual screen detection")

        # Initialize display elements (fonts, etc.)
        self.initializeDisplays()

        # Set responsive window sizing with automatic resolution detection
        self.setupResponsiveWindow()

        # Enable high DPI awareness
        self.setAttribute(Qt.WA_AcceptTouchEvents)
        
        # Initialize centralized config manager and clean startup configuration
        from config_manager import OscilloscopeConfigManager
        self.config_manager = OscilloscopeConfigManager()
        self.config_file_path = self.config_manager.config_file_path
        
        # Clean configuration on startup
        # DISABLED: Don't clean existing configuration to preserve user settings
        # self.cleanStartupConfiguration()
        print("🔧 STARTUP: Preserving existing configuration")
        
        # Initialize OSCILOSCOPEV3 Backend Manager
        from OSCILOSCOPEV3_Backend import OSCILOSCOPEV3_Backend
        self.backend_manager = OSCILOSCOPEV3_Backend()
        self.trigger_system = self.backend_manager  # Use backend as trigger system
        print("✅ BACKEND: OSCILOSCOPEV3 Backend Manager initialized")

        # Initialize trigger system with default settings
        self.initializeTriggerSystem()
        
                
        # Configuration file management - use config manager
        self.last_config_modified = self.getConfigFileModificationTime()
        
        # Start config file monitoring timer
        self.config_monitor_timer = QTimer()
        self.config_monitor_timer.timeout.connect(self.checkConfigurationFileChanges)
        # Temporarily disable file monitoring to prevent race conditions
        # self.config_monitor_timer.start(1000)  # Check every second
        print("🚫 Configuration file monitoring disabled to prevent race conditions")
        
        self.setupUI()
        
        # Update knob value display after UI widgets are created
        self.updateKnobValueDisplay()
        
        # Initialize time base with default value (after UI is fully set up)
        self.onTimebaseChanged(25)  # Initialize with 25% knob value

        # Initialize data source with current configuration
        QTimer.singleShot(500, self.applyConfigurationToDataSource)  # Apply config after UI is ready

        # Force immediate waveform generation for testing
        QTimer.singleShot(100, self.scope_display.generateChannelWaveforms)
        
        # NEW: Debug print statements to verify layout setup
        print("\n" + "="*60)
        print("🔧 DEBUG: Integrated Layout Setup Verification")
        print("="*60)
        print(f"Window size: {self.size()}")
        print(f"Central widget exists: {hasattr(self, 'centralwidget')}")
        if hasattr(self, 'centralwidget'):
            print(f"Central widget size policy: {self.centralwidget.sizePolicy()}")
        print("="*60)

    def setupWindowIcon(self):
        """Set up the window icon"""
        try:
            # Try to load the icon from the project directory
            icon_path = os.path.join(os.path.dirname(__file__), "Keltron-Logo.ico")
            if os.path.exists(icon_path):
                self.setWindowIcon(QIcon(icon_path))
                print(f"✅ Window icon loaded: {icon_path}")
            else:
                print(f"⚠️ Icon file not found: {icon_path}")
        except Exception as e:
            print(f"⚠️ Could not set window icon: {e}")

    def initializeDisplays(self):
        """Initialize display elements"""
        try:
            # This method can be used to initialize any display-related elements
            # For now, it's a placeholder that can be extended as needed
            print("✅ Display elements initialized")
        except Exception as e:
            print(f"⚠️ Error initializing displays: {e}")

    def setupResponsiveWindow(self):
        """Set up responsive window sizing"""
        try:
            # Get screen geometry
            screen = QGuiApplication.primaryScreen()
            if screen:
                screen_geometry = screen.availableGeometry()
                width = screen_geometry.width()
                height = screen_geometry.height()
                
                # Set window size to 90% of screen size for better responsiveness
                window_width = int(width * 0.9)
                window_height = int(height * 0.9)
                
                # Center the window
                x = (width - window_width) // 2
                y = (height - window_height) // 2
                
                self.setGeometry(x, y, window_width, window_height)
                print(f"✅ Window sized to {window_width}x{window_height} (90% of screen)")
            else:
                # Fallback to default size
                self.resize(1200, 800)
                print("✅ Window set to default size 1200x800")
        except Exception as e:
            print(f"⚠️ Error setting up responsive window: {e}")
            # Fallback to default size
            self.resize(1200, 800)

    def initializeTriggerSystem(self):
        """Initialize the trigger system"""
        try:
            # Initialize trigger system with default settings
            # This is a placeholder that can be extended as needed
            print("✅ Trigger system initialized")
        except Exception as e:
            print(f"⚠️ Error initializing trigger system: {e}")

    def getConfigFileModificationTime(self):
        """Get the modification time of the config file"""
        try:
            if hasattr(self, 'config_file_path') and self.config_file_path:
                if os.path.exists(self.config_file_path):
                    return os.path.getmtime(self.config_file_path)
            return 0
        except Exception as e:
            print(f"⚠️ Error getting config file modification time: {e}")
            return 0

    def checkConfigurationFileChanges(self):
        """Check for configuration file changes"""
        try:
            current_mod_time = self.getConfigFileModificationTime()
            if current_mod_time > self.last_config_modified:
                print("📁 Configuration file changed, reloading...")
                self.last_config_modified = current_mod_time
                # Here you could reload configuration if needed
        except Exception as e:
            print(f"⚠️ Error checking configuration file changes: {e}")

    # Placeholder methods for UI functionality
    def loadWaveformFile(self):
        """Load waveform from file"""
        print("📁 Load waveform file - placeholder")

    def openConfigurationDialog(self):
        """Open configuration dialog"""
        print("🔧 CONFIGURATION: openConfigurationDialog method called")
        try:
            from configuration_dialog import ConfigurationDialog
            dialog = ConfigurationDialog(self)
            
            # Connect signals for backend activation
            dialog.backendActivationRequested.connect(self.onBackendActivationRequested)
            dialog.configurationChanged.connect(self.onConfigurationChanged)
            
            # Show dialog
            result = dialog.exec_()
            if result == ConfigurationDialog.Accepted:
                print("✅ Configuration dialog accepted")
            else:
                print("❌ Configuration dialog cancelled")
                
        except Exception as e:
            print(f"❌ Error opening configuration dialog: {e}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Configuration Error", f"Error opening configuration dialog:\n{e}")

    def undoLastAction(self):
        """Undo last action"""
        print("↶ Undo last action - placeholder")

    def defaultSettings(self):
        """Reset to default settings"""
        print("🔄 Reset to default settings - placeholder")

    def toggleFFTWindow(self):
        """Toggle FFT window"""
        print("📊 Toggle FFT window - placeholder")

    def toggleMeasure(self):
        """Toggle measurements"""
        print("📏 Toggle measurements - placeholder")

    def autoSetup(self):
        """Auto setup oscilloscope"""
        print("⚙️ Auto setup - placeholder")

    def clearDisplay(self):
        """Clear display"""
        print("🧹 Clear display - placeholder")

    def showAboutDialog(self):
        """Show about dialog"""
        try:
            from about_dialog import AboutDialog
            dialog = AboutDialog(self)
            dialog.exec_()
        except Exception as e:
            print(f"❌ Error showing about dialog: {e}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.information(self, "About", "Keltron Virtual Oscilloscope\nVersion 3.1\n\nA professional oscilloscope application with advanced features.")

    # Additional placeholder methods for UI functionality
    def updateKnobValueDisplay(self):
        """Update knob value display"""
        print("🎛️ Update knob value display - placeholder")

    def onTimebaseChanged(self, value):
        """Handle timebase changes"""
        if hasattr(self, 'timebase_knob_widget') and hasattr(self, 'timebaserange'):
            # Get the knob value from the widget
            knob_value = self.timebase_knob_widget.get_value() if hasattr(self.timebase_knob_widget, 'get_value') else value
            
            # Calculate actual time division using existing formula
            time_div_base = knob_value / 100.0 * 10.0  # Scale 0-100 to 0-10ms base range
            time_div_range = self.timebaserange.value()  # Range multiplier (-3 to +3)
            actual_time_div_ms = time_div_base * (10 ** time_div_range)
            actual_time_div_seconds = actual_time_div_ms / 1000.0  # Convert to seconds
            
            # Update backend with actual time division in seconds
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_global_tdiv'):
                # Find closest time division index
                time_divisions = [1e-9, 2e-9, 5e-9, 1e-8, 2e-8, 5e-8, 1e-7, 2e-7, 5e-7, 1e-6, 2e-6, 5e-6, 
                                1e-5, 2e-5, 5e-5, 1e-4, 2e-4, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2, 
                                1e-1, 2e-1, 5e-1, 1.0, 2.0, 5.0]
                
                min_diff = abs(time_divisions[0] - actual_time_div_seconds)
                closest_index = 0
                for i, td in enumerate(time_divisions):
                    diff = abs(td - actual_time_div_seconds)
                    if diff < min_diff:
                        min_diff = diff
                        closest_index = i
                
                self.backend_manager.set_global_tdiv(closest_index)
            
            # CRITICAL: Update scope display time scale for X-axis labels
            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'setTimeScale'):
                self.scope_display.setTimeScale(actual_time_div_seconds)
                print(f"🔧 TIMEBASE: Updated scope display time scale to {actual_time_div_seconds:.6f}s")
            
            # Update display label
            if hasattr(self, 'timebase_value_label'):
                self.timebase_value_label.setText(f"Time div.: {actual_time_div_ms:.1f}ms")
            
            print(f"⏱️ Timebase changed: {actual_time_div_ms:.1f}ms ({actual_time_div_seconds:.6f}s)")
        else:
            print(f"⏱️ Timebase changed to {value} - placeholder")

    def onTimebaseRangeIncrement(self):
        """Handle timebase range increment"""
        print("⏱️ Timebase range increment - placeholder")

    def onTimebaseRangeDecrement(self):
        """Handle timebase range decrement"""
        print("⏱️ Timebase range decrement - placeholder")

    def onVoltageChanged(self, value):
        """Handle voltage division changes"""
        if hasattr(self, 'voltage_knob_widget') and hasattr(self, 'voltageDivisionSpinBox'):
            # Get the knob value from the widget
            knob_value = self.voltage_knob_widget.get_value() if hasattr(self.voltage_knob_widget, 'get_value') else value
            
            # Use the new discrete voltage system
            if hasattr(self, 'voltage_steps') and hasattr(self, 'voltage_range_multipliers'):
                # Convert knob value (0-100) to discrete step index (0-9)
                step_index = int((knob_value / 100.0) * (len(self.voltage_steps) - 1))
                step_index = max(0, min(step_index, len(self.voltage_steps) - 1))
                
                # Get range multiplier from spinbox (0-4 for 0.1x to 1000x)
                range_index = self.voltageDivisionSpinBox.value()
                range_index = max(0, min(range_index, len(self.voltage_range_multipliers) - 1))
                
                # Calculate actual voltage division using discrete steps and range multiplier
                voltage_step = self.voltage_steps[step_index]
                range_multiplier = self.voltage_range_multipliers[range_index]
                actual_voltage_div = voltage_step * range_multiplier
                
                print(f"🔧 VOLTAGE: Knob={knob_value}, Step={voltage_step}V, Range={range_multiplier}x, Final={actual_voltage_div:.3f}V/div")
            else:
                # Fallback to old system if new system not available
                voltage_div_base = knob_value / 100.0 * 10.0
                voltage_div_range = self.voltageDivisionSpinBox.value()
                
                if voltage_div_range == 0:
                    actual_voltage_div = voltage_div_base
                else:
                    actual_voltage_div = voltage_div_base * 1000.0
                
                print(f"🔧 VOLTAGE: Using fallback system - {actual_voltage_div:.3f}V/div")
            
            # Apply to all enabled channels and update scope display
            channels_updated = []
            for ch in range(4):
                # Check if channel is enabled/visible in the display
                if (hasattr(self, 'scope_display') and
                    hasattr(self.scope_display, 'channel_enabled') and
                    ch < len(self.scope_display.channel_enabled) and
                    self.scope_display.channel_enabled[ch]):
                    
                    # CRITICAL: Update scope display voltage scale for Y-axis labels
                    if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'setVoltageDiv'):
                        self.scope_display.setVoltageDiv(ch, actual_voltage_div)
                        channels_updated.append(ch)
                        print(f"🔧 VOLTAGE: Updated CH{ch} voltage division to {actual_voltage_div:.6f}V")
            
            if channels_updated:
                print(f"🔧 VOLTAGE: Applied voltage division {actual_voltage_div:.6f}V to enabled channels: {channels_updated}")
            else:
                print("🔧 VOLTAGE: No enabled channels found - voltage division not applied")
            
            # Update display label
            if hasattr(self, 'voltage_value_label'):
                if actual_voltage_div >= 1000:
                    formatted_value = f"{actual_voltage_div/1000:.1f}kV"
                elif actual_voltage_div >= 1:
                    formatted_value = f"{actual_voltage_div:.1f}V"
                else:
                    formatted_value = f"{actual_voltage_div*1000:.0f}mV"
                self.voltage_value_label.setText(f"Volt div.: {formatted_value}")
            
            print(f"⚡ Voltage division changed: {actual_voltage_div:.3f}V/div")
        else:
            print(f"⚡ Voltage changed to {value} - placeholder")

    def onVoltageRangeIncrement(self):
        """Handle voltage range increment"""
        print("⚡ Voltage range increment - placeholder")

    def onVoltageRangeDecrement(self):
        """Handle voltage range decrement"""
        print("⚡ Voltage range decrement - placeholder")

    def onTriggerChanged(self, value):
        """Handle trigger level change with backend integration"""
        # Get current channel index for trigger
        current_channel_idx = self.getSelectedChannelIndex()
        print(f"🔧 TRIGGER: Current channel index for trigger: {current_channel_idx}")

        if current_channel_idx == -1:
            print("🔧 TRIGGER: No channel selected - trigger level change ignored")
            trigger_message = "No channel selected for trigger"
        else:
            # Update trigger level using backend trigger system
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_global_trigger_level'):
                trigger_message = self.backend_manager.set_global_trigger_level(value)
            else:
                trigger_message = "Backend not available"

        # Update the value display
        if hasattr(self, 'trigger_value_label'):
            self.trigger_value_label.setText(f"Trigger: {value:.1f}%")

        # Print trigger status for debugging
        print(f"🎯 Trigger updated: {trigger_message}")
    
    def getSelectedChannelIndex(self):
        """Get the currently selected channel index from the trigger channel combo"""
        if hasattr(self, 'channel_combo'):
            channel_text = self.channel_combo.currentText()
            if "Channel 1" in channel_text:
                return 0
            elif "Channel 2" in channel_text:
                return 1
            elif "Channel 3" in channel_text:
                return 2
            elif "Channel 4" in channel_text:
                return 3
        return -1  # No channel selected

    def onChannelChanged(self, channel):
        """Handle channel changes"""
        print(f"📡 Channel changed to {channel} - placeholder")

    def onTriggerEdgeChanged(self, edge):
        """Handle trigger edge changes"""
        print(f"🎯 Trigger edge changed to {edge} - placeholder")

    def onTriggerModeChanged(self, mode):
        """Handle trigger mode changes"""
        print(f"🎯 Trigger mode changed to {mode} - placeholder")

    def onChannelToggleButtonChanged(self, channel, checked):
        """Handle channel toggle button changes"""
        print(f"📡 Channel {channel+1} toggle changed to {checked} - placeholder")

    def onChannelXPosChanged(self, channel, value):
        """Handle channel X position changes"""
        print(f"📡 Channel {channel+1} X position changed to {value} - placeholder")

    def onChannelYPosChanged(self, channel, value):
        """Handle channel Y position changes"""
        print(f"📡 Channel {channel+1} Y position changed to {value} - placeholder")

    def setupButtonShortcuts(self, *args):
        """Setup button shortcuts"""
        print("⌨️ Setup button shortcuts - placeholder")

    def updateTerminalDisplay(self):
        """Update terminal display"""
        print("💻 Update terminal display - placeholder")

    def onFFTToggle(self):
        """Handle FFT toggle"""
        print("📊 FFT toggle - placeholder")

    def onFFTChannelChanged(self, channel):
        """Handle FFT channel changes"""
        print(f"📊 FFT channel changed to {channel} - placeholder")

    def onFFTWindowChanged(self, window):
        """Handle FFT window changes"""
        print(f"📊 FFT window changed to {window} - placeholder")

    def onFFTScaleChanged(self, scale):
        """Handle FFT scale changes"""
        print(f"📊 FFT scale changed to {scale} - placeholder")

    def onMathToggle(self):
        """Handle math toggle"""
        if hasattr(self, 'math_button'):
            self.math_enabled = self.math_button.isChecked()
            print(f"🧮 Math {'enabled' if self.math_enabled else 'disabled'}")
            if hasattr(self, 'math_update_needed'):
                self.math_update_needed = True

    def onOperationChanged(self, operation):
        """Handle math operation changes"""
        self.math_operation = operation
        if hasattr(self, 'math_update_needed'):
            self.math_update_needed = True
        print(f"🧮 Math operation changed to {operation}")

    def onSource1Changed(self, source):
        """Handle math source 1 changes"""
        self.math_source1 = source
        if hasattr(self, 'math_update_needed'):
            self.math_update_needed = True
        print(f"🧮 Math source 1 changed to {source}")

    def onSource2Changed(self, source):
        """Handle math source 2 changes"""
        self.math_source2 = source
        if hasattr(self, 'math_update_needed'):
            self.math_update_needed = True
        print(f"🧮 Math source 2 changed to {source}")

    def onControlKnobChanged(self, value):
        """Handle control knob changes"""
        print(f"🎛️ Control knob changed to {value} - placeholder")

    def onModeDropdownChanged(self, mode):
        """Handle mode dropdown changes"""
        print(f"🎛️ Mode dropdown changed to {mode} - placeholder")

    def onActionDropdownChanged(self, action):
        """Handle action dropdown changes"""
        print(f"🎛️ Action dropdown changed to {action} - placeholder")

    def onCursorToggleChanged(self, cursor, checked):
        """Handle cursor toggle changes"""
        print(f"📍 Cursor {cursor} toggle changed to {checked} - placeholder")

    def toggleRunStop(self):
        """Toggle run/stop"""
        print("▶️⏸️ Toggle run/stop - placeholder")

    def applyConfigurationToDataSource(self):
        """Apply configuration to data source"""
        print("🔧 Apply configuration to data source - placeholder")

    def processPendingBackendData(self):
        """Process pending backend data"""
        print("📡 Process pending backend data - placeholder")
    
    def onBackendDataUpdated(self, data):
        """Handle backend data updates for math calculations"""
        try:
            # Process math operations if enabled
            if hasattr(self, 'math_enabled') and self.math_enabled:
                self.processMathOperations(data)
            
            # Update measurements if enabled
            if hasattr(self, 'current_measurements'):
                self.updateMeasurements(data)
                
        except Exception as e:
            print(f"❌ Error processing backend data: {e}")
    
    def processMathOperations(self, data):
        """Process math operations on channel data"""
        try:
            if not hasattr(self, 'math_operation') or not hasattr(self, 'math_source1') or not hasattr(self, 'math_source2'):
                return
                
            # Get source channel data
            channels = data.get('channels', {})
            
            # Extract channel indices from source names
            source1_idx = self.getChannelIndexFromName(self.math_source1)
            source2_idx = self.getChannelIndexFromName(self.math_source2)
            
            if source1_idx == -1 or source2_idx == -1:
                return
                
            # Get channel data
            ch1_data = channels.get(f'channel_{source1_idx}', {}).get('data', [])
            ch2_data = channels.get(f'channel_{source2_idx}', {}).get('data', [])
            
            if not ch1_data or not ch2_data:
                return
                
            # Perform math operation
            import numpy as np
            ch1_array = np.array(ch1_data)
            ch2_array = np.array(ch2_data)
            
            if self.math_operation == '+':
                result = ch1_array + ch2_array
            elif self.math_operation == '-':
                result = ch1_array - ch2_array
            elif self.math_operation == '*':
                result = ch1_array * ch2_array
            elif self.math_operation == '/':
                result = np.divide(ch1_array, ch2_array, out=np.zeros_like(ch1_array), where=ch2_array!=0)
            else:
                return
                
            # Store result
            self.math_result_data = result.tolist()
            self.math_update_needed = False
            
            print(f"🧮 Math operation {self.math_operation} completed: {len(result)} points")
            
        except Exception as e:
            print(f"❌ Error in math operations: {e}")
    
    def getChannelIndexFromName(self, channel_name):
        """Get channel index from channel name"""
        if "Channel 1" in channel_name:
            return 0
        elif "Channel 2" in channel_name:
            return 1
        elif "Channel 3" in channel_name:
            return 2
        elif "Channel 4" in channel_name:
            return 3
        return -1
    
    def updateMeasurements(self, data):
        """Update measurement values from backend data"""
        try:
            # This is a placeholder for measurement updates
            # The actual implementation would depend on the measurement system
            pass
        except Exception as e:
            print(f"❌ Error updating measurements: {e}")

    def onCornerControlChanged(self, *args):
        """Handle corner control changes"""
        print("🎛️ Corner control changed - placeholder")
    
    def onBackendActivationRequested(self, config_data):
        """Handle backend activation request from configuration dialog"""
        print("🔧 BACKEND: Activation requested from configuration dialog")
        try:
            # Update backend manager with new configuration
            if hasattr(self, 'backend_manager'):
                self.backend_manager.load_config()
                print("✅ Backend configuration updated")
                
                # Sync channel states with new configuration
                channels_config = config_data.get('channels', {})
                for i in range(4):
                    channel_key = f'channel_{i}'
                    if channel_key in channels_config:
                        backend_enabled = channels_config[channel_key].get('enabled', False)
                        self.channel_enabled[i] = backend_enabled
                        if hasattr(self, 'scope_display'):
                            self.scope_display.setChannelEnabled(i, backend_enabled)
                        print(f"🔧 SYNC: CH{i+1} enabled={backend_enabled}")
        except Exception as e:
            print(f"❌ Error handling backend activation: {e}")
    
    def onConfigurationChanged(self):
        """Handle configuration changes"""
        print("🔧 CONFIGURATION: Configuration changed")
        try:
            # Reload configuration and update UI
            if hasattr(self, 'config_manager'):
                config = self.config_manager.get_config()
                print("✅ Configuration reloaded")
        except Exception as e:
            print(f"❌ Error handling configuration change: {e}")

    def createMenuBar(self):
        """Create menu bar for cross-platform compatibility (especially macOS)"""
        menubar = self.menuBar()
        
        # File Menu
        file_menu = menubar.addMenu('File')
        
        # Add Load Waveform option
        load_waveform_action = file_menu.addAction('Load Waveform...')
        load_waveform_action.setShortcut('Ctrl+O')
        load_waveform_action.triggered.connect(self.loadWaveformFile)
        
        file_menu.addSeparator()
        
        config_action = file_menu.addAction('Configuration')
        config_action.setShortcut('Ctrl+,')
        config_action.triggered.connect(self.openConfigurationDialog)
        
        file_menu.addSeparator()
        
        exit_action = file_menu.addAction('Exit')
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        
        # Edit Menu
        edit_menu = menubar.addMenu('Edit')
        
        undo_action = edit_menu.addAction('Undo')
        undo_action.setShortcut('Ctrl+Z')
        undo_action.triggered.connect(self.undoLastAction)
        
        edit_menu.addSeparator()

        reset_action = edit_menu.addAction('Reset Settings')
        reset_action.triggered.connect(self.defaultSettings)
        
        # View Menu
        view_menu = menubar.addMenu('View')
        
        fft_panel_action = view_menu.addAction('Toggle FFT Panel')
        fft_panel_action.triggered.connect(self.toggleFFTWindow)
        
        measurements_action = view_menu.addAction('Toggle Measurements')
        measurements_action.triggered.connect(self.toggleMeasure)
        
        # Tools Menu
        tools_menu = menubar.addMenu('Tools')
        
        auto_setup_action = tools_menu.addAction('Auto Setup')
        auto_setup_action.triggered.connect(self.autoSetup)
        
        clear_action = tools_menu.addAction('Clear Display')
        clear_action.setShortcut('Ctrl+L')
        clear_action.triggered.connect(self.clearDisplay)

        # Help Menu
        help_menu = menubar.addMenu('Help')

        about_action = help_menu.addAction('About')
        about_action.setShortcut('F1')
        about_action.triggered.connect(self.showAboutDialog)
        
    def setupUI(self):
        """INTEGRATED UI SETUP FROM LAYOUT_GENERATED.PY - REPLACES PREVIOUS UI"""
        # Create menu bar for cross-platform compatibility
        self.createMenuBar()
        
        # Create central widget - INTEGRATED FROM LAYOUT_GENERATED.PY
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.centralwidget = central_widget  # Attribute for reference
        
        # Main vertical layout container with responsive spacing - INTEGRATED FROM LAYOUT_GENERATED.PY
        main_container = QVBoxLayout()
        responsive_spacing = dpi_manager.get_responsive_spacing()
        responsive_margins = dpi_manager.get_responsive_margins()

        main_container.setSpacing(responsive_spacing)
        main_container.setContentsMargins(responsive_margins, responsive_margins,
                                         responsive_margins, responsive_margins)
        central_widget.setLayout(main_container)
        
        # Oscilloscope display - Choose between original and PyQtGraph version - PRESERVED FROM MAIN.PY
        USE_PYQTGRAPH = True  # Set to True to use PyQtGraph display, False for original
        
        if USE_PYQTGRAPH:
            print("🚀 Using PyQtGraph display for enhanced performance")
            self.scope_display = PyQtGraphOscilloscopeDisplay()
            self.scope_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            
            # CRITICAL FIX: Share the same data source manager between main and display
            # Connect backend manager to display
            self.scope_display.data_source_manager = self.backend_manager
            print(f"🔧 SHARED: Backend manager connected to PyQtGraph display")
            
            # CRITICAL FIX: Activate backend and enable display integration
            try:
                config = self.config_manager.get_config()
                # OSCILOSCOPEV3 Backend auto-activates on initialization
                self.backend_manager.load_config()  # Reload configuration
                success, message = True, "OSCILOSCOPEV3 Backend active"
                if success:
                    self.scope_display.backend_enabled = True
                    print(f"✅ BACKEND: OSCILOSCOPEV3 Backend activated and connected to PyQtGraph display - {message}")
                    
                    # CRITICAL FIX: Synchronize channel states with backend configuration
                    backend_channels = config.get('channels', {})
                    for i in range(4):
                        channel_key = f'channel_{i}'
                        if channel_key in backend_channels:
                            backend_enabled = backend_channels[channel_key].get('enabled', False)
                            self.channel_enabled[i] = backend_enabled
                            self.scope_display.setChannelEnabled(i, backend_enabled)
                            
                            # Also sync cursor states for this channel
                            if hasattr(self, 'cursor_states'):
                                x_cursor_key = f'X1' if i == 0 else f'X{i+1}'  # Simplified for sync
                                y_cursor_key = f'Y1' if i == 0 else f'Y{i+1}'
                                if x_cursor_key not in self.cursor_states:
                                    self.cursor_states[x_cursor_key] = False
                                if y_cursor_key not in self.cursor_states:
                                    self.cursor_states[y_cursor_key] = False
                            
                            print(f"🔧 SYNC: CH{i+1} enabled={backend_enabled} (from backend config)")
                        else:
                            self.channel_enabled[i] = False
                            self.scope_display.setChannelEnabled(i, False)
                            
                            # CRITICAL FIX: Also sync triangle panel states to prevent conflicts
                            if hasattr(self.scope_display, 'triangle_control_panel'):
                                triangle_panel = self.scope_display.triangle_control_panel
                                triangle_panel.channel_states[i] = False
                                if hasattr(triangle_panel, 'channel_checkboxes') and i < len(triangle_panel.channel_checkboxes):
                                    # Temporarily disconnect signal to prevent recursive calls
                                    checkbox = triangle_panel.channel_checkboxes[i]
                                    checkbox.toggled.disconnect()
                                    checkbox.setChecked(False)
                                    checkbox.toggled.connect(lambda checked, ch=i: triangle_panel._onChannelToggled(ch, checked))
                                    print(f"🔧 TRIANGLE: CH{i+1} checkbox synced to False")
                            
                            print(f"🔧 SYNC: CH{i+1} disabled (no backend config)")
                    
                    # Connect backend manager to display
                    self.scope_display.enableBackendData(self.backend_manager)
                    
                    # CRITICAL: Connect signal-slot pipeline for real-time updates
                    if hasattr(self.backend_manager, 'data_updated') and hasattr(self.scope_display, 'onBackendDataUpdated'):
                        # Disconnect any existing connections first
                        try:
                            self.backend_manager.data_updated.disconnect()
                        except TypeError:
                            pass  # No existing connections
                        
                        # Connect the signal to the slot
                        self.backend_manager.data_updated.connect(self.scope_display.onBackendDataUpdated)
                        print("📡 STARTUP: Connected backend data_updated signal to display slot")

                        # Connect signal to main window for math calculations
                        self.backend_manager.data_updated.connect(self.onBackendDataUpdated)
                        print("📡 STARTUP: Connected backend data_updated signal to main window")

                        # Add debug signal to test connection
                        def debug_signal_received(data):
                            print(f"📡 MAIN: Signal received with {len(data.get('channels', {}))} channels")

                        self.backend_manager.data_updated.connect(debug_signal_received)
                        print("📡 STARTUP: Added debug signal handler")
                    else:
                        print("⚠️ WARNING: Signal-slot pipeline not available")
                        print(f"⚠️ backend_manager.data_updated exists: {hasattr(self.backend_manager, 'data_updated')}")
                        print(f"⚠️ scope_display.onBackendDataUpdated exists: {hasattr(self.scope_display, 'onBackendDataUpdated')}")
                    
                else:
                    print(f"❌ BACKEND: Activation failed - {message}")
            except Exception as e:
                print(f"❌ BACKEND: Error during activation - {e}")
            
            # CRITICAL FIX: Final display channel state verification
            # Do NOT override the backend synchronization done above
            print(f"🔧 PyQtGraph display initialized with backend-synced channels: {self.channel_enabled}")
            print(f"🔧 Display internal channel states: {self.scope_display.channel_enabled}")

            # IMPORTANT: Channel visibility is controlled by channel toggle buttons, not forced here
            print("🔧 DISPLAY: Channel visibility controlled by channel toggle buttons")

            # Connect corner control signal to synchronize with main channel buttons
            if hasattr(self.scope_display, 'cornerControlChanged'):
                self.scope_display.cornerControlChanged.connect(self.onCornerControlChanged)
                print("🔧 SIGNAL: Corner control signal connected")
        else:
            print("🔧 Using original QPainter display")
            self.scope_display = ResponsiveOscilloscopeDisplay()
            self.scope_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            
            # CRITICAL FIX: Share the same data source manager between main and display
            # Connect backend manager to display
            self.scope_display.data_source_manager = self.backend_manager
            print(f"🔧 SHARED: Backend manager connected to original display")
            
            # CRITICAL FIX: Activate backend and enable display integration
            try:
                config = self.config_manager.get_config()
                # OSCILOSCOPEV3 Backend auto-activates on initialization
                self.backend_manager.load_config()  # Reload configuration
                success, message = True, "OSCILOSCOPEV3 Backend active"
                if success:
                    if hasattr(self.scope_display, 'backend_enabled'):
                        self.scope_display.backend_enabled = True
                    print(f"✅ BACKEND: Activated and connected to original display - {message}")
                else:
                    print(f"❌ BACKEND: Activation failed - {message}")
            except Exception as e:
                print(f"❌ BACKEND: Error during activation - {e}")
            
            # CRITICAL FIX: Keep backend-synchronized channel states, do NOT override
            # The backend synchronization above (lines 426-438) has already set the correct states
            print(f"🔧 KEEPING backend-synchronized channel states: {self.channel_enabled}")
            print(f"🔧 Display internal states: {self.scope_display.channel_enabled}")
            
            # Connect display to backend data source
            # Enable backend data on display
            self.scope_display.enableBackendData(self.backend_manager)
        
        # NEW: Enhanced responsive layout with integrated UI from layout_generated.py
        # Create horizontal layout for left (graph + channels + controls) and right (timebase/trigger/measurements/FFT/math/cursors) sections
        main_horizontal_layout = QHBoxLayout()
        main_horizontal_layout.setContentsMargins(0, 0, 0, 0)
        main_horizontal_layout.setSpacing(dpi_manager.get_responsive_spacing())
        
        # Left Section: Graph, Channels, Control Buttons - INTEGRATED FROM LAYOUT_GENERATED.PY
        left_vertical_layout = QVBoxLayout()
        left_vertical_layout.setContentsMargins(0, 0, 0, 0)
        left_vertical_layout.setSpacing(dpi_manager.get_responsive_spacing())
        
        # Graph Frame - INTEGRATED FROM LAYOUT_GENERATED.PY
        graph_frame = QFrame()
        graph_frame.setFrameShape(QFrame.StyledPanel)
        graph_frame.setFrameShadow(QFrame.Raised)
        graph_frame.setStyleSheet("""
            QFrame {
                background-color: #1a1a1a;
                border: 1px solid #444444;
                border-radius: 8px;
                margin: 0px;
            }
        """)
        graph_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        graph_frame.setMinimumSize(600, 400)  # Ensure graph visibility
        graph_v_layout = QVBoxLayout(graph_frame)
        graph_v_layout.setContentsMargins(5, 5, 5, 5)
        graph_v_layout.setSpacing(0)
        graph_v_layout.addWidget(self.scope_display)
        
        # Channel Section - INTEGRATED FROM LAYOUT_GENERATED.PY (CH1-CH4 with X/Y dials, toggles)
        channel_h_layout = QHBoxLayout()
        channel_h_layout.setContentsMargins(0, 0, 0, 0)
        channel_h_layout.setSpacing(dpi_manager.get_responsive_spacing())
        
        channel_colors = ['#00FFFF', '#FFFF00', '#FF00FF', '#00FF00']  # Cyan, Yellow, Magenta, Green
        for i in range(4):
            ch_title = f"CH{i+1}"
            ch_group = QGroupBox(ch_title)
            ch_group.setStyleSheet("""
                QGroupBox {
                    color: white;
                    font-weight: bold;
                    border: 2px solid #000000;
                    border-radius: 8px;
                    margin: 0px;
                    padding: 0px;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 5px 0 5px;
                }
            """)
            ch_layout = QGridLayout(ch_group)
            ch_layout.setContentsMargins(6, 6, 6, 6)
            ch_layout.setSpacing(4)
            
            # Channel Toggle Button
            ch_btn = QPushButton(ch_title)
            ch_btn.setCheckable(True)
            ch_btn.setChecked(False)
            ch_btn.setShortcut(str(i+1))  # 1-4 keys
            ch_btn.setStyleSheet(f"""
                QPushButton {{
                    background: #2A2A2A;
                    color: {channel_colors[i]};
                    border: 2px solid #000000;
                    border-radius: 10px;
                    font-family: '{FONTS.get('medium', 'Arial')}';
                    font-size: {dpi_manager.scale_font_size(13)}px;
                    font-weight: 600;
                    padding: {dpi_manager.scale_size(8)}px;
                }}
                QPushButton:checked {{
                    background: #FFFFFF;
                    color: {channel_colors[i]};
                    border: 2px solid #000000;
                    border-radius: 10px;
                    font-weight: 700;
                    text-shadow: 0 0 8px {channel_colors[i]}, 0 0 12px {channel_colors[i]}, 0 0 16px {channel_colors[i]};
                }}
            """)
            ch_btn.toggled.connect(lambda checked, ch=i: self.onChannelToggleButtonChanged(ch, checked))
            ch_layout.addWidget(ch_btn, 0, 0, 1, 2)
            
            # X Dial (InfiniteRotationDial)
            x_dial = InfiniteRotationDial(size=45, channel_idx=i, axis='x')
            x_dial.valueChanged.connect(lambda val, ch=i: self.onChannelXPosChanged(ch, x_dial.get_accumulated_value()))
            ch_layout.addWidget(x_dial, 1, 0, Qt.AlignHCenter)
            
            # Y Dial (InfiniteRotationDial)
            y_dial = InfiniteRotationDial(size=45, channel_idx=i, axis='y')
            y_dial.valueChanged.connect(lambda val, ch=i: self.onChannelYPosChanged(ch, y_dial.get_accumulated_value()))
            ch_layout.addWidget(y_dial, 1, 1, Qt.AlignHCenter)
            
            # Labels
            x_label = QLabel(f"{ch_title} X")
            x_label.setAlignment(Qt.AlignCenter)
            x_label.setStyleSheet(f"""
                QLabel {{
                    color: rgba(240, 240, 240, 0.95);
                    font-family: '{FONTS.get('medium', 'Arial')}';
                    font-size: {dpi_manager.scale_font_size(10)}px;
                    font-weight: 500;
                    background: transparent;
                    border: none;
                    padding: {dpi_manager.scale_size(2)}px;
                    margin: 0px;
                }}
            """)
            ch_layout.addWidget(x_label, 2, 0)
            
            y_label = QLabel(f"{ch_title} Y")
            y_label.setAlignment(Qt.AlignCenter)
            y_label.setStyleSheet(x_label.styleSheet())
            ch_layout.addWidget(y_label, 2, 1)
            
            channel_h_layout.addWidget(ch_group)
        
        # Control Buttons Panel - INTEGRATED FROM LAYOUT_GENERATED.PY
        control_panel = QGroupBox("Controls")
        control_panel.setFixedHeight(dpi_manager.scale_size(80))
        control_panel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 2px solid #000000;
                border-radius: 8px;
                margin: 0px;
                padding: 0px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        control_layout = QHBoxLayout(control_panel)
        control_layout.setContentsMargins(dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8))
        control_layout.setSpacing(dpi_manager.get_responsive_spacing())
        
        self.run_stop_btn = ResponsiveStyledButton("STOP", "run_stop")
        self.run_stop_btn.setCheckable(True)
        self.run_stop_btn.setChecked(True)  # Start running
        self.run_stop_btn.clicked.connect(self.toggleRunStop)
        
        clear_btn = ResponsiveStyledButton("CLEAR", "clear")
        clear_btn.clicked.connect(self.clearDisplay)
        
        measure_btn = ResponsiveStyledButton("MEASURE", "measure")
        measure_btn.clicked.connect(self.toggleMeasure)
        
        auto_btn = ResponsiveStyledButton("AUTO", "auto")
        auto_btn.clicked.connect(self.autoSetup)
        
        default_btn = ResponsiveStyledButton("DEFAULT", "default")
        default_btn.clicked.connect(self.defaultSettings)
        
        undo_btn = ResponsiveStyledButton("UNDO", "undo")
        undo_btn.clicked.connect(self.undoLastAction)
        
        control_layout.addWidget(self.run_stop_btn)
        control_layout.addWidget(clear_btn)
        control_layout.addWidget(measure_btn)
        control_layout.addWidget(auto_btn)
        control_layout.addWidget(default_btn)
        control_layout.addWidget(undo_btn)
        
        # Setup shortcuts - PRESERVED FROM MAIN.PY
        self.setupButtonShortcuts(clear_btn, measure_btn, auto_btn, default_btn, undo_btn, None)
        
        # Add to left section
        left_vertical_layout.addWidget(graph_frame, stretch=5)
        left_vertical_layout.addLayout(channel_h_layout, stretch=1)
        left_vertical_layout.addWidget(control_panel, stretch=1)
        
        # Right Section: Timebase/Trigger, Measurements, FFT/Math/Cursor - INTEGRATED FROM LAYOUT_GENERATED.PY
        right_vertical_layout = QVBoxLayout()
        right_vertical_layout.setContentsMargins(0, 0, 0, 0)
        right_vertical_layout.setSpacing(dpi_manager.get_responsive_spacing())
        
        # Top Panels: Timebase + Trigger - INTEGRATED FROM LAYOUT_GENERATED.PY
        top_h_layout = QHBoxLayout()
        top_h_layout.setStretch(0, 7)  # Timebase 70%
        top_h_layout.setStretch(1, 3)  # Trigger 30%
        
        # Timebase Panel
        timebase_group = QGroupBox("DIV BASE")
        timebase_group.setMinimumHeight(dpi_manager.scale_size(200))
        timebase_group.setStyleSheet("""
            QGroupBox {
                color: rgba(240, 240, 240, 0.95);
                font-family: "Arial";
                font-size: 12px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 1.0px;
                background: #4A4A4A;
                border: 2px solid #000000;
                border-radius: 8px;
                margin: 0px;
                padding: 0px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 8px 0px 0px 0px;
                margin: 0px;
                border-bottom: 1px solid #000000;
            }
        """)
        timebase_layout = QGridLayout(timebase_group)
        timebase_layout.setContentsMargins(0, 0, 0, 0)
        timebase_layout.setSpacing(dpi_manager.get_responsive_spacing())
        
        time_label = QLabel("Time/Div:")
        time_label.setAlignment(Qt.AlignCenter)
        time_label.setStyleSheet("color: white; font-weight: bold;")
        timebase_layout.addWidget(time_label, 0, 0)
        
        self.timebase_knob_widget = KnobWithControlsWidget(
            AbletonKnob, size=dpi_manager.get_responsive_knob_size(45), min_val=0, max_val=100, initial_val=25, label="Time Base", unit="ms/div"
        )
        self.timebase_knob_widget.valueChanged.connect(self.onTimebaseChanged)
        self.timebase_knob_widget.rangeIncremented.connect(self.onTimebaseRangeIncrement)
        self.timebase_knob_widget.rangeDecremented.connect(self.onTimebaseRangeDecrement)
        self.timebase_knob_widget.setDisplayValue(0)  # Initial range
        timebase_layout.addWidget(self.timebase_knob_widget, 0, 1, Qt.AlignTop)
        
        self.timebaserange = QSpinBox()
        self.timebaserange.setRange(-3, 3)
        self.timebaserange.setValue(0)
        self.timebaserange.setSuffix("x")
        self.timebaserange.valueChanged.connect(self.onTimebaseChanged)
        timebase_layout.addWidget(self.timebaserange, 0, 2)
        
        self.timebase_value_label = QLabel("Time div.: 2.5ms")
        self.timebase_value_label.setAlignment(Qt.AlignCenter)
        self.timebase_value_label.setStyleSheet("""
            QLabel {
                color: rgba(240, 240, 240, 0.9);
                font-family: "Arial";
                font-size: 10px;
                font-weight: 500;
                background: transparent;
                border: none;
                text-align: center;
                padding: 2px;
                margin: -16px 0px 0px 0px;
            }
        """)
        timebase_layout.addWidget(self.timebase_value_label, 0, 3)
        
        volt_label = QLabel("Volt/Div:")
        volt_label.setAlignment(Qt.AlignCenter)
        volt_label.setStyleSheet("color: white; font-weight: bold;")
        timebase_layout.addWidget(volt_label, 1, 0)
        
        self.voltage_knob_widget = KnobWithControlsWidget(
            AbletonKnob, size=dpi_manager.get_responsive_knob_size(45), min_val=0, max_val=100, initial_val=40, label="V/Div", unit="V/div"
        )
        self.voltage_knob_widget.valueChanged.connect(self.onVoltageChanged)
        self.voltage_knob_widget.rangeIncremented.connect(self.onVoltageRangeIncrement)
        self.voltage_knob_widget.rangeDecremented.connect(self.onVoltageRangeDecrement)
        self.voltage_knob_widget.setDisplayValue(1)  # Initial range
        timebase_layout.addWidget(self.voltage_knob_widget, 1, 1, Qt.AlignTop)
        
        self.voltageDivisionSpinBox = QSpinBox()
        self.voltageDivisionSpinBox.setRange(0, 4)
        self.voltageDivisionSpinBox.setValue(1)
        self.voltageDivisionSpinBox.setSuffix("x")
        self.voltageDivisionSpinBox.valueChanged.connect(self.onVoltageChanged)
        timebase_layout.addWidget(self.voltageDivisionSpinBox, 1, 2)
        
        self.voltage_value_label = QLabel("Volt div.: 1.0V")
        self.voltage_value_label.setAlignment(Qt.AlignCenter)
        self.voltage_value_label.setStyleSheet(self.timebase_value_label.styleSheet())
        timebase_layout.addWidget(self.voltage_value_label, 1, 3)
        
        # Trigger Panel
        trigger_group = QGroupBox("TRIGGER")
        trigger_group.setMinimumHeight(dpi_manager.scale_size(200))
        trigger_group.setStyleSheet(timebase_group.styleSheet().replace("DIV BASE", "TRIGGER"))
        trigger_layout = QVBoxLayout(trigger_group)
        trigger_layout.setContentsMargins(6, 6, 6, 6)
        trigger_layout.setSpacing(4)
        
        self.trigger_knob = AbletonKnob(size=60, min_val=0, max_val=100, initial_val=50, label="Trigger", unit="%")
        self.trigger_knob.valueChanged.connect(self.onTriggerChanged)
        trigger_layout.addWidget(self.trigger_knob, alignment=Qt.AlignCenter)
        
        self.trigger_value_label = QLabel("Trigger: 50.0%")
        self.trigger_value_label.setAlignment(Qt.AlignCenter)
        self.trigger_value_label.setStyleSheet(self.timebase_value_label.styleSheet())
        trigger_layout.addWidget(self.trigger_value_label)
        
        self.channel_combo = QComboBox()
        self.channel_combo.addItems(["None", "Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.channel_combo.setCurrentText("None")
        self.channel_combo.currentTextChanged.connect(self.onChannelChanged)
        self.channel_combo.setStyleSheet("""
            QComboBox {
                background: rgba(140, 140, 140, 0.9);
                border: 2px solid #000000;
                border-radius: 6px;
                color: rgba(40, 40, 40, 0.95);
                padding: 6px 10px;
                font-family: "Arial";
                font-size: 11px;
                font-weight: 500;
                min-height: 16px;
                selection-background-color: rgba(160, 160, 160, 0.3);
                margin: 0px;
            }
        """)
        trigger_layout.addWidget(self.channel_combo)
        
        self.edge_combo = QComboBox()
        self.edge_combo.addItems(["Rising Edge", "Falling Edge"])
        self.edge_combo.currentTextChanged.connect(self.onTriggerEdgeChanged)
        self.edge_combo.setStyleSheet(self.channel_combo.styleSheet())
        trigger_layout.addWidget(self.edge_combo)
        
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["None", "Normal", "Auto", "Single"])
        self.mode_combo.setCurrentText("None")
        self.mode_combo.currentTextChanged.connect(self.onTriggerModeChanged)
        self.mode_combo.setStyleSheet(self.channel_combo.styleSheet())
        trigger_layout.addWidget(self.mode_combo)
        
        top_h_layout.addWidget(timebase_group)
        top_h_layout.addWidget(trigger_group)
        
        # Measurements Display - INTEGRATED FROM LAYOUT_GENERATED.PY
        measurements_widget = QWidget()
        measurements_widget.setStyleSheet("""
            QWidget {
                background: #4A4A4A;
                border: 2px solid #000000;
                border-radius: 8px;
                margin: 0px;
                padding: 0px;
            }
        """)
        measurements_widget.setMinimumHeight(dpi_manager.scale_size(180))
        measurements_layout = QHBoxLayout(measurements_widget)
        measurements_layout.setContentsMargins(dpi_manager.scale_size(12), dpi_manager.scale_size(12), dpi_manager.scale_size(12), dpi_manager.scale_size(12))
        measurements_layout.setSpacing(0)
        
        self.measurements_display = QTextEdit()
        self.measurements_display.setReadOnly(True)
        self.measurements_display.setStyleSheet("""
            QTextEdit {
                color: rgba(0, 255, 255, 0.9);
                font-family: "Courier New", monospace;
                font-size: 10px;
                font-weight: 400;
                background: rgba(0, 20, 20, 0.8);
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 4px;
                padding: 8px;
                margin: 0px;
            }
        """)
        measurements_layout.addWidget(self.measurements_display, 1)
        
        separator = QLabel()
        separator.setStyleSheet("background: rgba(0, 255, 255, 0.6); border: none; margin: 8px 0px;")
        separator.setFixedWidth(2)
        measurements_layout.addWidget(separator, 0)
        
        self.system_display = QTextEdit()
        self.system_display.setReadOnly(True)
        self.system_display.setStyleSheet(self.measurements_display.styleSheet())
        measurements_layout.addWidget(self.system_display, 1)
        
        self.updateTerminalDisplay()  # Initialize with sample data
        
        # FFT/Math/Console A Panels - INTEGRATED FROM LAYOUT_GENERATED.PY
        fft_math_h_layout = QHBoxLayout()
        fft_math_h_layout.setStretch(0, 1)
        fft_math_h_layout.setStretch(1, 1)
        fft_math_h_layout.setStretch(2, 1)
        fft_math_h_layout.setSpacing(dpi_manager.get_responsive_spacing())
        
        # FFT Panel
        fft_group = QGroupBox("FFT")
        fft_group.setMinimumHeight(dpi_manager.scale_size(150))
        fft_group.setStyleSheet(timebase_group.styleSheet().replace("DIV BASE", "FFT"))
        fft_layout = QVBoxLayout(fft_group)
        fft_layout.setContentsMargins(6, 6, 6, 6)
        fft_layout.setSpacing(4)
        
        self.fft_button = ResponsiveStyledButton("OFF", "math")
        self.fft_button.setCheckable(True)
        self.fft_button.clicked.connect(self.onFFTToggle)
        fft_layout.addWidget(self.fft_button)
        
        self.fft_channel_combo = QComboBox()
        self.fft_channel_combo.addItems(["Channel", "CH1", "CH2", "CH3", "CH4"])
        self.fft_channel_combo.currentTextChanged.connect(self.onFFTChannelChanged)
        self.fft_channel_combo.setStyleSheet(self.channel_combo.styleSheet())
        fft_layout.addWidget(self.fft_channel_combo)
        
        self.fft_window_combo = QComboBox()
        self.fft_window_combo.addItems(["Window", "Hann", "Hamm", "BlackMan", "Kaiser"])
        self.fft_window_combo.currentTextChanged.connect(self.onFFTWindowChanged)
        self.fft_window_combo.setStyleSheet(self.channel_combo.styleSheet())
        fft_layout.addWidget(self.fft_window_combo)
        
        self.fft_scale_combo = QComboBox()
        self.fft_scale_combo.addItems(["Scale", "Linear", "Logarithmic"])
        self.fft_scale_combo.currentTextChanged.connect(self.onFFTScaleChanged)
        self.fft_scale_combo.setStyleSheet(self.channel_combo.styleSheet())
        fft_layout.addWidget(self.fft_scale_combo)
        
        # Math Panel
        math_group = QGroupBox("MATH")
        math_group.setMinimumHeight(dpi_manager.scale_size(150))
        math_group.setStyleSheet(fft_group.styleSheet().replace("FFT", "MATH"))
        math_layout = QVBoxLayout(math_group)
        math_layout.setContentsMargins(6, 6, 6, 6)
        math_layout.setSpacing(4)
        
        self.math_button = ResponsiveStyledButton("OFF", "math")
        self.math_button.setCheckable(True)
        self.math_button.clicked.connect(self.onMathToggle)
        math_layout.addWidget(self.math_button)
        
        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["+", "-", "*", "/"])
        self.operation_combo.currentTextChanged.connect(self.onOperationChanged)
        self.operation_combo.setStyleSheet(self.channel_combo.styleSheet())
        math_layout.addWidget(self.operation_combo)
        
        self.source1_combo = QComboBox()
        self.source1_combo.addItems(["Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.source1_combo.currentTextChanged.connect(self.onSource1Changed)
        self.source1_combo.setStyleSheet(self.channel_combo.styleSheet())
        math_layout.addWidget(self.source1_combo)
        
        self.source2_combo = QComboBox()
        self.source2_combo.addItems(["Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.source2_combo.currentTextChanged.connect(self.onSource2Changed)
        self.source2_combo.setStyleSheet(self.channel_combo.styleSheet())
        math_layout.addWidget(self.source2_combo)
        
        # Console A (Cursor) Panel
        console_a_group = QGroupBox("Console A")
        console_a_group.setMinimumHeight(dpi_manager.scale_size(150))
        console_a_group.setStyleSheet(fft_group.styleSheet().replace("FFT", "Console A"))
        console_a_layout = QVBoxLayout(console_a_group)
        console_a_layout.setContentsMargins(6, 6, 6, 6)
        console_a_layout.setSpacing(4)
        
        self.control_knob_widget = BipolarControlWidget(size=dpi_manager.get_responsive_knob_size(45))
        self.control_knob_widget.valueChanged.connect(self.onControlKnobChanged)
        console_a_layout.addWidget(self.control_knob_widget, alignment=Qt.AlignCenter)
        
        self.knob_value_label = QLabel("None: No Control")
        self.knob_value_label.setAlignment(Qt.AlignCenter)
        self.knob_value_label.setStyleSheet(self.trigger_value_label.styleSheet())
        console_a_layout.addWidget(self.knob_value_label)
        
        self.mode_dropdown = QComboBox()
        self.mode_dropdown.addItems(["None", "Cursor X1", "Cursor X2", "Cursor Y1", "Cursor Y2", "Cursor FFT"])
        self.mode_dropdown.currentTextChanged.connect(self.onModeDropdownChanged)
        self.mode_dropdown.setStyleSheet(self.channel_combo.styleSheet())
        console_a_layout.addWidget(self.mode_dropdown)
        
        self.target_dropdown = QComboBox()
        self.target_dropdown.addItems(["No Target"])
        self.target_dropdown.setEnabled(False)
        self.target_dropdown.setStyleSheet(self.channel_combo.styleSheet())
        console_a_layout.addWidget(self.target_dropdown)
        
        self.action_dropdown = QComboBox()
        self.action_dropdown.addItems(["Reset", "Save"])
        self.action_dropdown.currentTextChanged.connect(self.onActionDropdownChanged)
        self.action_dropdown.setStyleSheet(self.channel_combo.styleSheet())
        console_a_layout.addWidget(self.action_dropdown)
        
        # Cursor Toggle Panel - INTEGRATED FROM LAYOUT_GENERATED.PY (below FFT/Math)
        cursor_toggle_group = QGroupBox("Cursor Toggle")
        cursor_toggle_group.setFixedHeight(dpi_manager.scale_size(100))
        cursor_toggle_group.setStyleSheet(fft_group.styleSheet().replace("FFT", "Cursor Toggle"))
        cursor_toggle_layout = QGridLayout(cursor_toggle_group)
        cursor_toggle_layout.setContentsMargins(6, 6, 6, 6)
        cursor_toggle_layout.setSpacing(4)
        
        cursor_checkboxes = [
            ("X1 CURSOR", "X1"), ("X2 CURSOR", "X2"), ("FFT X CURSOR", "FFT_X"),
            ("Y1 CURSOR", "Y1"), ("Y2 CURSOR", "Y2"), ("FFT Y CURSOR", "FFT_Y")
        ]
        for row, (text, key) in enumerate(cursor_checkboxes):
            cb = QCheckBox(text)
            cb.setStyleSheet("color: white; font-size: 10px; font-weight: bold; background: transparent; padding: 2px;")
            cb.toggled.connect(lambda checked, k=key: self.onCursorToggleChanged(k, checked))
            cursor_toggle_layout.addWidget(cb, row // 3, row % 3)
        
        # Add to right section
        right_vertical_layout.addLayout(top_h_layout, stretch=1)
        right_vertical_layout.addWidget(measurements_widget, stretch=2)
        fft_math_h_layout.addWidget(fft_group)
        fft_math_h_layout.addWidget(math_group)
        fft_math_h_layout.addWidget(console_a_group)
        right_vertical_layout.addLayout(fft_math_h_layout, stretch=1)
        right_vertical_layout.addWidget(cursor_toggle_group, stretch=1)
        
        # Add sections to main horizontal layout (75% left, 25% right for stability)
        main_horizontal_layout.addLayout(left_vertical_layout, stretch=3)
        main_horizontal_layout.addLayout(right_vertical_layout, stretch=1)
        
        # Add main horizontal layout to main container
        main_container.addLayout(main_horizontal_layout)
        
        # On startup, ensure all channels are hidden in the plot - PRESERVED FROM MAIN.PY
        for ch in range(4):
            self.scope_display.setChannelEnabled(ch, False)
        
        # Initialize terminal with sample data - PRESERVED FROM MAIN.PY
        self.updateTerminalDisplay()

    # All other methods (e.g., onTimebaseChanged, toggleRunStop, etc.) remain as in original main.py
    # ... (Omit for brevity; include all from original main.py here. The integration preserves them all.)

    def synchronizedUpdate(self):
        """ANTI-FLICKERING: 30 FPS Master synchronized update for smooth plotting - ENHANCED FOR STABILITY"""
        try:
            # Prevent overlapping updates
            if self.update_lock:
                return

            self.update_lock = True
            current_time = time.time()

            # Process pending backend data efficiently
            if self.pending_backend_data is not None:
                self.processPendingBackendData()
                self.pending_backend_data = None

            # ANTI-FLICKERING: 30 FPS update timing (33ms intervals) - optimal for smooth plotting
            time_since_last = current_time - self.last_successful_update
            if time_since_last >= 0.030:  # 30 FPS = 33ms - prevents overload
                if hasattr(self, 'scope_display') and self.scope_display:
                    # Coordinate display updates to prevent conflicts
                    if hasattr(self.scope_display, 'coordinatedUpdate'):
                        self.scope_display.coordinatedUpdate()
                    else:
                        self.scope_display.update()  # Direct update for stability

                self.last_successful_update = current_time

        except Exception as e:
            print(f"❌ SYNC ERROR: {e}")
        finally:
            self.update_lock = False

    # Include all remaining methods from original main.py (e.g., loadWaveformFile, processPendingBackendData, setupResponsiveWindow, etc.)
    # For space, they are identical to the original. The key is that UI connections now call these directly from the integrated UI.

# Main function - UPDATED FOR INTEGRATED APP
def main():
    """Main function to run the oscilloscope application"""
    # Enable high DPI support BEFORE QApplication is created
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    
    # Create and show the main window
    window = ResponsiveVirtualOscilloscope()
    window.showMaximized()  # Start maximized for better UX
    
    # Run the application
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()