"""
Main application window and entry point for the Keltroscope Virtual Oscilloscope.
Contains the main application window and startup logic.
"""

import sys
import os
import json
import time
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QComboBox, QPushButton, QSizePolicy, QScrollArea, QTextEdit, QShortcut, QSplitter)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import (QGuiApplication, QKeySequence, QIcon)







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

class CustomQDialKnob(QDial):
    """Custom QDial-based knob that maintains AbletonKnob interface"""
    valueChanged = pyqtSignal(float)
    
    def __init__(self, size=70, min_val=0, max_val=100, initial_val=55, label="", unit=""):
        super().__init__()
        self.min_val = min_val
        self.max_val = max_val
        self.label = label
        self.unit = unit
        
        # Set QDial properties
        self.setRange(int(min_val), int(max_val))
        self.setValue(int(initial_val))
        self.setNotchesVisible(True)
        self.setWrapping(False)
        
        # Set size
        self.setFixedSize(size, size)
        
        # Style the QDial to match Ableton theme
        self.setStyleSheet(f"""
            QDial {{
                background-color: #ACAEAE;
                border: 2px solid #2A2A2A;
                border-radius: {size//2}px;
            }}
            QDial::groove {{
                background: #8C8C8C;
                border: 1px solid #2A2A2A;
                border-radius: {size//2}px;
            }}
            QDial::handle {{
                background: #00CCFF;
                border: 2px solid #2A2A2A;
                border-radius: 8px;
                width: 16px;
                height: 16px;
            }}
        """)
        
        # Connect QDial's built-in valueChanged signal to our custom handler
        # Use super() to access QDial's valueChanged signal, not our custom one
        super(CustomQDialKnob, self).valueChanged.connect(self._onValueChanged)
    
    def _onValueChanged(self, value):
        """Convert QDial's int value to float and emit our custom signal"""
        # Emit our custom valueChanged signal with float value
        self.valueChanged.emit(float(value))
    
    def set_value(self, value):
        """Set the knob value (maintains AbletonKnob interface)"""
        self.setValue(int(value))
    
    def get_value(self):
        """Get the knob value (maintains AbletonKnob interface)"""
        return float(self.value())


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
    """DPI-aware main oscilloscope application window"""
    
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
        
        # Channel data storage for multi-channel support
        self.channel_data = [[] for _ in range(4)]  # 4 channels
        self.channel_enabled = [False, False, False, False]  # All channels disabled until assigned
        self.channel_voltage_div = [1.0, 1.0, 1.0, 1.0]  # V/div for each channel
        
        # Time/Voltage division settings with range multipliers
        self.time_div_base = 1.0  # Base time division value (ms)
        self.time_div_range = 0  # Range multiplier exponent (-2 to +2, where 0 = x1, +1 = x10, -1 = x0.1)
        
        # New discrete voltage division system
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
        
        self.setupUI()
        
        # Update knob value display after UI widgets are created
        self.updateKnobValueDisplay()
        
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
        
    def loadWaveformFile(self):
        """SIMPLIFIED FILE LOADING: Browse → Load → Plot directly"""
        try:
            from PyQt5.QtWidgets import QFileDialog, QMessageBox
            
            print(f"📁 DIRECT FILE LOADING: Starting simplified file browser...")
            
            # Open file dialog for DIRECT file loading
            file_dialog = QFileDialog()
            file_dialog.setFileMode(QFileDialog.ExistingFile)
            file_dialog.setNameFilter("Binary files (*.bin *.dat *.raw);;All files (*.*)")
            file_dialog.setWindowTitle("Load Binary Waveform File - Direct Plot")
            
            if file_dialog.exec_():
                selected_files = file_dialog.selectedFiles()
                if selected_files:
                    file_path = selected_files[0]
                    print(f"📁 SELECTED FILE: {file_path}")
                    
                    # STEP 1: Smart target channel detection (first unassigned channel)
                    target_channel = None
                    for ch in range(4):
                        target_channel = 0
                        break
                    
                    # Fallback to Channel 1 if all channels are assigned
                    if target_channel is None:
                        target_channel = 0
                        print(f"📁 WARNING: All channels assigned, overwriting CH{target_channel+1}")
                    
                    print(f"📁 SMART-ASSIGN: Using CH{target_channel+1} for file data (first unassigned channel)")
                    
                    # STEP 2: Load file with auto-detected format
                    print(f"📁 LOADING: Auto-detecting format and loading file...")
                    
                    success = False  # Temporary fallback
                    
                    if success:
                        print(f"✅ FILE LOADED: Data successfully loaded into CH{target_channel+1}")
                        
                        # Update channel_ui_state.json with the new file source
                        
                        # STEP 3: FORCE CHANNEL ENABLEMENT
                        print(f"📁 ENABLING: Forcing CH{target_channel+1} enablement...")
                        if hasattr(self, 'scope_display'):
                            # Enable channel in display
                            self.scope_display.setChannelEnabled(target_channel, True)
                            print(f"✅ ENABLED: CH{target_channel+1} in display system")
                            
                            # Enable corner control
                            if hasattr(self.scope_display, 'corner_controls'):
                                self.scope_display.corner_controls['channel_toggles'][target_channel] = True
                                print(f"✅ ENABLED: Corner control for CH{target_channel+1}")
                            
                            # STEP 4: FORCE BACKEND DATA MODE
                            print(f"📁 BACKEND: Enabling backend data integration...")
                            self.scope_display.enableBackendData()
                            
                            # STEP 5: START DATA ACQUISITION AUTOMATICALLY
                            print(f"📁 AUTO-START: Starting data acquisition...")
                            if not self.is_running:
                                self.run_stop_btn.setChecked(True)
                                self.toggleRunStop()  # This will start data acquisition
                            
                            # STEP 6: FORCE IMMEDIATE REFRESH
                            print(f"📁 REFRESH: Forcing immediate display update...")
                            self.scope_display.generateChannelWaveforms()
                            self.scope_display.update()
                            self.scope_display.repaint()
                            
                        print(f"🎯 SUCCESS: File plotting complete!")
                        
                        # Show success message
                        QMessageBox.information(
                            self, 
                            "File Plotted Successfully", 
                            f"Binary file loaded and plotted on Channel {target_channel+1}:\n\n{file_path}\n\nData acquisition started automatically."
                        )
                        
                    else:
                        print(f"❌ LOAD FAILED: Could not load file data")
                        QMessageBox.warning(
                            self, 
                            "File Load Failed", 
                            f"Failed to load binary file:\n{file_path}\n\nPlease check file format and try again."
                        )
                        
        except Exception as e:
            print(f"❌ FILE LOADING ERROR: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self, 
                "File Loading Error", 
                f"Error during file loading:\n{str(e)}\n\nPlease check the file and try again."
            )

    def synchronizedUpdate(self):
        """ANTI-FLICKERING: 30 FPS Master synchronized update for smooth plotting"""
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

                self.last_successful_update = current_time

        except Exception as e:
            print(f"❌ SYNC ERROR: {e}")
        finally:
            self.update_lock = False

    def processPendingBackendData(self):
        """Process buffered backend data to prevent race conditions"""
        try:
            if self.pending_backend_data and hasattr(self, 'scope_display'):
                # Use throttled display update to prevent flickering
                self.display_throttler.throttle_call(
                    lambda: self.scope_display.onBackendDataUpdated(self.pending_backend_data)
                )
        except Exception as e:
            print(f"❌ PENDING DATA ERROR: {e}")

    def setupResponsiveWindow(self):
        """Setup responsive window sizing based on screen resolution and DPI"""
        # Get optimal window dimensions
        optimal_width, optimal_height = dpi_manager.get_optimal_window_size()
        min_width, min_height = dpi_manager.get_minimum_window_size()

        # FIXED: Ensure splitter minimums (graph 600 + controls 350 + margins 50 = 1000 min)
        min_width = max(min_width, 1000)  # Graph 600 + Controls 350 + Handle/Margins 50
        min_height = max(min_height, 600)

        # Set minimum size to ensure all controls are always visible
        self.setMinimumSize(min_width, min_height)

        # NEW: Set initial size to ensure full visibility
        initial_width = max(optimal_width, 1200)  # Ensure enough space for both panels
        initial_height = max(optimal_height, 800)
        self.resize(initial_width, initial_height)

        # Center window on screen
        screen = QGuiApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            x = (screen_geometry.width() - initial_width) // 2
            y = (screen_geometry.height() - initial_height) // 2
            self.move(max(0, x), max(0, y))

        print(f"DEBUG: Responsive Window Setup:")
        print(f"  Minimum size: {min_width}x{min_height}")
        print(f"  Initial size: {initial_width}x{initial_height}")
        print(f"  Screen breakpoint: {dpi_manager.get_current_breakpoint()}")
        print(f"  Compact layout: {dpi_manager.should_use_compact_layout()}")
        print(f"  Vertical layout: {dpi_manager.should_use_vertical_layout()}")

    def setupWindowIcon(self):
        """Setup custom window icon with multiple format support and fallback"""
        try:
            # List of possible icon files to try (in order of preference)
            icon_files = [
                "Keltron-Logo.ico",
            ]

            # Try to load icon from files
            icon_loaded = False
            for icon_file in icon_files:
                if os.path.exists(icon_file):
                    try:
                        icon = QIcon(icon_file)
                        if not icon.isNull():
                            self.setWindowIcon(icon)
                            print(f"✅ Window icon loaded: {icon_file}")
                            icon_loaded = True
                            break
                    
                    except Exception as e:
                        print(f"⚠️ Failed to load icon {icon_file}: {e}")
        except Exception as e:
            print(f"❌ Window icon setup error: {e}")              

    

    def resizeEvent(self, event):
        """Handle window resize events to maintain responsive layout"""
        super().resizeEvent(event)

        # Update layout responsiveness based on new window size
        new_size = event.size()

        # FIXED: Rebalance splitter on resize - ensure controls don't squeeze below min
        if hasattr(self, 'main_splitter'):
            current_sizes = self.main_splitter.sizes()
            total_width = new_size.width()
            # Ensure controls get at least 350px, graph fills rest
            min_controls = 350
            if current_sizes[1] < min_controls:
                new_sizes = [max(0, total_width - min_controls - 8), min_controls]  # 8px for handle
                self.main_splitter.setSizes(new_sizes)
                print(f"DEBUG: Auto-resized splitter to {new_sizes}")

        # Check if we need to switch layout modes
        current_compact = dpi_manager.should_use_compact_layout()
        current_vertical = dpi_manager.should_use_vertical_layout()

        # Update available space for calculations
        dpi_manager.available_width = new_size.width()
        dpi_manager.available_height = new_size.height()

        # Log resize information
        print(f"DEBUG: Window resized to {new_size.width()}x{new_size.height()}")
        print(f"  Compact layout needed: {current_compact}")
        print(f"  Vertical layout needed: {current_vertical}")

        # Trigger layout update if needed
        self.updateResponsiveLayout()

    def updateResponsiveLayout(self):
        """Update layout based on current window size and DPI settings"""
        try:
            # Update spacing and margins for all layouts
            responsive_spacing = dpi_manager.get_responsive_spacing()
            responsive_margins = dpi_manager.get_responsive_margins()

            # Update main container spacing
            if hasattr(self, 'centralWidget') and self.centralWidget():
                main_layout = self.centralWidget().layout()
                if main_layout:
                    main_layout.setSpacing(responsive_spacing)
                    main_layout.setContentsMargins(responsive_margins, responsive_margins,
                                                 responsive_margins, responsive_margins)

            # Force layout update
            if hasattr(self, 'centralWidget') and self.centralWidget():
                self.centralWidget().updateGeometry()
                self.centralWidget().update()

        except Exception as e:
            print(f"DEBUG: Error updating responsive layout: {e}")

    def setupUI(self):
        """Setup the DPI-aware user interface"""
        # Create menu bar for cross-platform compatibility
        self.createMenuBar()
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main vertical layout container with responsive spacing
        main_container = QVBoxLayout()
        responsive_spacing = dpi_manager.get_responsive_spacing()
        responsive_margins = dpi_manager.get_responsive_margins()

        main_container.setSpacing(responsive_spacing)
        main_container.setContentsMargins(responsive_margins, responsive_margins,
                                         responsive_margins, responsive_margins)
        central_widget.setLayout(main_container)
        
        # NEW: Create horizontal splitter for scope display + controls with user-draggable divider
        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Oscilloscope display - Choose between original and PyQtGraph version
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
                            if hasattr(triangle_panel, 'cursor_states'):
                                # Initialize cursor states for this channel if not exists
                                x_cursor_key = f'CH{i+1}_X'
                                y_cursor_key = f'CH{i+1}_Y'
                                if x_cursor_key not in triangle_panel.cursor_states:
                                    triangle_panel.cursor_states[x_cursor_key] = False
                                if y_cursor_key not in triangle_panel.cursor_states:
                                    triangle_panel.cursor_states[y_cursor_key] = False
                            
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
        
        # Timer will be started conditionally based on channel assignments
        # Only start demo timer if NO channels are assigned
        print("⏸️ Animation timer will start conditionally based on channel assignments")
        
        # Add rounded corners to the graph console
        self.scope_display.setStyleSheet(f"""
            ResponsiveOscilloscopeDisplay {{
                border-radius: {dpi_manager.scale_size(12)}px;
                background: transparent;
            }}
        """)
        
        # NEW: Enhanced responsive width allocation for splitter
        breakpoint = dpi_manager.get_current_breakpoint()
        compact_layout = dpi_manager.should_use_compact_layout()

        if compact_layout or breakpoint == 'small':
            # Compact layout: give more space to controls
            graph_width = 600  # Fixed minimum for graph
            controls_width = 400  # Fixed minimum for controls
            print(f"DEBUG: Compact layout - Graph: {graph_width}px, Controls: {controls_width}px")
        elif breakpoint == 'medium':
            # Standard layout
            graph_width = 800  # Fixed minimum for graph
            controls_width = 350  # Fixed minimum for controls
            print(f"DEBUG: Standard layout - Graph: {graph_width}px, Controls: {controls_width}px")
        else:
            # Large screens: more space for graph
            graph_width = 900  # Fixed minimum for graph
            controls_width = 300  # Fixed minimum for controls
            print(f"DEBUG: Large screen layout - Graph: {graph_width}px, Controls: {controls_width}px")
            
        # NEW: Add scope display to splitter (index 0)
        self.main_splitter.addWidget(self.scope_display)
        
        # Control panels with scroll area - FIXED: Change size policy
        controls_scroll = QScrollArea()
        controls_scroll.setWidgetResizable(True)
        controls_scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)  # FIXED: Expanding horizontal too
        controls_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        controls_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        controls_scroll.setMinimumWidth(350)  # FIXED: Ensure minimum width for visibility
        
        # NEW: Add controls to splitter (index 1)
        self.main_splitter.addWidget(controls_scroll)
        
        controls_widget = QWidget()
        controls_widget.setStyleSheet(f"""
            QWidget {{
                background: #4A4A4A;
                border: none;
                border-radius: {dpi_manager.scale_size(10)}px;
                padding: {dpi_manager.get_scaled_margins(16)}px;
            }}
        """)
        
        controls_layout = QVBoxLayout()
        controls_layout.setSpacing(dpi_manager.get_scaled_spacing(8))  # Reduced for better fit
        controls_widget.setLayout(controls_layout)
        
        # --- Instantiate widgets for Scale and Position panel ---
        # Bipolar control knob with +/- controls (responsive sizing)
        responsive_knob_size = dpi_manager.get_responsive_knob_size(45)
        self.control_knob_widget = BipolarControlWidget(size=responsive_knob_size)
        self.control_knob_widget.valueChanged.connect(self.onControlKnobChanged)
        
        # Mode dropdown for selecting control type - triangle cursors only
        self.mode_dropdown = QComboBox()
        self.mode_dropdown.addItems([
            "None", "Cursor X1", "Cursor X2", "Cursor Y1", "Cursor Y2", "Cursor FFT"
        ])
        self.mode_dropdown.currentTextChanged.connect(self.onModeDropdownChanged)
        
        # Target dropdown (not used for triangle cursors, disabled by default)
        self.target_dropdown = QComboBox()
        self.target_dropdown.addItems(["No Target"])
        self.target_dropdown.setEnabled(False)  # Disabled by default for "None" mode
        self.target_dropdown.currentTextChanged.connect(self.onTargetDropdownChanged)
        
        # Reset/Save dropdown for position management
        self.action_dropdown = QComboBox()
        self.action_dropdown.addItems(["Reset", "Save"])
        self.action_dropdown.currentTextChanged.connect(self.onActionDropdownChanged)
        
        # Knob value display
        self.knob_value_label = QLabel("None: No Control")
        
        # Store saved positions for each channel
        self.saved_positions = {"Channel 1": {}, "Channel 2": {}, "Channel 3": {}, "Channel 4": {}}
        
        # Track current control mode
        self.control_mode = "none"  # none, cursor_x1, cursor_x2, cursor_y1, cursor_y2, cursor_fft
        # --- End instantiation for Scale and Position panel ---

        # Responsive panels layout - horizontal for normal DPI, vertical for high DPI
        panels_widget = QWidget()
        
        # Enhanced responsive panel layout
        use_vertical = dpi_manager.should_use_vertical_layout()

        if use_vertical:
            panels_layout = QVBoxLayout()  # Vertical stacking for small screens/high DPI
            print(f"DEBUG: Using vertical panel layout (breakpoint: {dpi_manager.get_current_breakpoint()}, compact: {dpi_manager.should_use_compact_layout()})")
        else:
            panels_layout = QHBoxLayout()  # Normal horizontal layout
            print(f"DEBUG: Using horizontal panel layout (breakpoint: {dpi_manager.get_current_breakpoint()})")
            
        panels_layout.setSpacing(dpi_manager.get_scaled_spacing(8))  # Space between panels
        panels_layout.setContentsMargins(0, 0, 0, 0)
        panels_widget.setLayout(panels_layout)
        
        # DIV BASE Panel
        div_base_panel = QWidget()
        div_base_panel.setStyleSheet(f"""
            QWidget {{
                background: #4A4A4A;
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                padding: 0px;
            }}
        """)
        div_base_layout = QVBoxLayout()
        div_base_layout.setContentsMargins(0, 0, 0, 0)
        div_base_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        div_base_panel.setLayout(div_base_layout)
        
        # DIV BASE Header
        div_base_header = QLabel("DIV BASE")
        div_base_header.setAlignment(Qt.AlignCenter)
        div_base_header_font_size = dpi_manager.scale_font_size(12)
        div_base_header.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {div_base_header_font_size}px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 1.0px;
                background: transparent;
                border: none;
                border-bottom: 1px solid #000000;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
            }}
        """)
        div_base_layout.addWidget(div_base_header)
        
        # Time Base knob with responsive sizing
        responsive_knob_size = dpi_manager.get_responsive_knob_size(45)
        self.timebase_knob_widget = KnobWithControlsWidget(
            CustomQDialKnob, size=responsive_knob_size, min_val=0, max_val=100, initial_val=25, label="Time Base", unit="ms/div"
        )
        self.timebase_knob_widget.valueChanged.connect(self.onTimebaseChanged)
        self.timebase_knob_widget.rangeIncremented.connect(self.onTimebaseRangeIncrement)
        self.timebase_knob_widget.rangeDecremented.connect(self.onTimebaseRangeDecrement)
        
        # Initialize scale indicator to match time_div_range
        self.timebase_knob_widget.setDisplayValue(self.time_div_range)
        div_base_layout.addWidget(self.timebase_knob_widget, 0, Qt.AlignCenter)

        # Time Base value display (no box) - moved up 16px
        self.timebase_value_label = QLabel("Time div.: 2.5ms")
        timebase_value_font_size = dpi_manager.scale_font_size(10)
        self.timebase_value_label.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.9);
                font-family: "{FONTS['medium']}";
                font-size: {timebase_value_font_size}px;
                font-weight: 500;
                background: transparent;
                border: none;
                text-align: center;
                padding: {dpi_manager.scale_size(2)}px;
                margin: -{dpi_manager.scale_size(16)}px 0px 0px 0px;
            }}
        """)
        self.timebase_value_label.setAlignment(Qt.AlignCenter)
        div_base_layout.addWidget(self.timebase_value_label)
        
        # Voltage division knob with responsive sizing
        self.voltage_knob_widget = KnobWithControlsWidget(
            CustomQDialKnob, size=responsive_knob_size, min_val=0, max_val=100, initial_val=40, label="V/Div", unit="V/div"
        )
        self.voltage_knob_widget.valueChanged.connect(self.onVoltageChanged)
        self.voltage_knob_widget.rangeIncremented.connect(self.onVoltageRangeIncrement)
        self.voltage_knob_widget.rangeDecremented.connect(self.onVoltageRangeDecrement)
        
        # Initialize scale indicator to match voltage_range_index
        self.voltage_knob_widget.setDisplayValue(self.voltage_range_index)
        div_base_layout.addWidget(self.voltage_knob_widget, 0, Qt.AlignCenter)
        
        # Voltage division value display (no box) - moved up 16px
        self.voltage_value_label = QLabel("Volt div.: 40.0")
        voltage_value_font_size = dpi_manager.scale_font_size(10)
        self.voltage_value_label.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.9);
                font-family: "{FONTS['medium']}";
                font-size: {voltage_value_font_size}px;
                font-weight: 500;
                background: transparent;
                border: none;
                text-align: center;
                padding: {dpi_manager.scale_size(2)}px;
                margin: -{dpi_manager.scale_size(16)}px 0px 0px 0px;
            }}
        """)
        self.voltage_value_label.setAlignment(Qt.AlignCenter)
        div_base_layout.addWidget(self.voltage_value_label)
        
        # Add to panels layout
        panels_layout.addWidget(div_base_panel)
        
        # TRIGGER Panel
        trigger_panel = QWidget()
        trigger_panel.setStyleSheet(f"""
            QWidget {{
                background: #4A4A4A;
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                padding: 0px;
            }}
        """)
        trigger_layout = QVBoxLayout()
        trigger_layout.setContentsMargins(0, 0, 0, 0)
        trigger_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        trigger_panel.setLayout(trigger_layout)
        
        # TRIGGER Header
        trigger_header = QLabel("TRIGGER")
        trigger_header.setAlignment(Qt.AlignCenter)
        trigger_header_font_size = dpi_manager.scale_font_size(12)
        trigger_header.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {trigger_header_font_size}px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 1.0px;
                background: transparent;
                border: none;
                border-bottom: 1px solid #000000;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
            }}
        """)
        trigger_layout.addWidget(trigger_header)
        
        # Trigger knob
        self.trigger_knob = CustomQDialKnob(size=45, min_val=0, max_val=100, initial_val=50,
                                      label="Trigger", unit="%")
        self.trigger_knob.valueChanged.connect(self.onTriggerChanged)
        trigger_layout.addWidget(self.trigger_knob, 0, Qt.AlignCenter)
        
        # Trigger value display
        self.trigger_value_label = QLabel("Trigger: 50.0%")
        trigger_value_font_size = dpi_manager.scale_font_size(10)
        self.trigger_value_label.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.9);
                font-family: "{FONTS['medium']}";
                font-size: {trigger_value_font_size}px;
                font-weight: 500;
                background: transparent;
                border: none;
                text-align: center;
                padding: {dpi_manager.scale_size(2)}px;
                margin: -{dpi_manager.scale_size(16)}px 0px 0px 0px;
            }}
        """)
        self.trigger_value_label.setAlignment(Qt.AlignCenter)
        trigger_layout.addWidget(self.trigger_value_label)
        
        # Channel controls with reduced spacing
        dropdown_spacing = dpi_manager.get_scaled_spacing(6)
        
        # Create a container for dropdowns with custom spacing
        dropdowns_container = QWidget()
        dropdowns_layout = QVBoxLayout()
        dropdowns_layout.setSpacing(dropdown_spacing)
        dropdowns_layout.setContentsMargins(dpi_manager.scale_size(8), dropdown_spacing, dpi_manager.scale_size(8), dpi_manager.scale_size(8))
        dropdowns_container.setLayout(dropdowns_layout)
        
        self.channel_combo = QComboBox()
        self.channel_combo.addItems(["None", "Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.channel_combo.setCurrentText("None")  # Set None as default
        self.channel_combo.currentTextChanged.connect(self.onChannelChanged)
        self.channel_combo.setStyleSheet(f"""
            QComboBox {{
                background: rgba(140, 140, 140, 0.9);
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(6)}px;
                color: rgba(40, 40, 40, 0.95);
                padding: {dpi_manager.scale_size(6)}px {dpi_manager.scale_size(10)}px;
                font-family: "{FONTS['semibold']}";
                font-size: {dpi_manager.scale_font_size(11)}px;
                font-weight: 500;
                min-height: {dpi_manager.scale_size(16)}px;
                selection-background-color: rgba(160, 160, 160, 0.3);
                margin: 0px;
            }}
            QComboBox::drop-down {{
                border: none;
                width: {dpi_manager.scale_size(16)}px;
                background: transparent;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: {dpi_manager.scale_size(3)}px solid transparent;
                border-right: {dpi_manager.scale_size(3)}px solid transparent;
                border-top: {dpi_manager.scale_size(3)}px solid rgba(60, 60, 60, 0.8);
                margin-right: {dpi_manager.scale_size(4)}px;
            }}
            QComboBox:focus {{
                border: 2px solid #000000;
                background: rgba(160, 160, 160, 0.9);
            }}
            QComboBox:hover {{
                border: 2px solid #000000;
                background: rgba(160, 160, 160, 0.9);
            }}
            QComboBox QAbstractItemView {{
                background: rgba(140, 140, 140, 0.95);
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(4)}px;
                color: rgba(40, 40, 40, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {dpi_manager.scale_font_size(11)}px;
                selection-background-color: rgba(160, 160, 160, 0.4);
                outline: none;
                show-decoration-selected: 0;
            }}
        """)
        dropdowns_layout.addWidget(self.channel_combo)
        
        self.edge_combo = QComboBox()
        self.edge_combo.addItems(["Rising Edge", "Falling Edge"])
        self.edge_combo.setStyleSheet(self.channel_combo.styleSheet())
        self.edge_combo.currentTextChanged.connect(self.onTriggerEdgeChanged)
        dropdowns_layout.addWidget(self.edge_combo)
        
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["None", "Normal", "Auto", "Single"])
        self.mode_combo.setCurrentText("None")  # Set None as default
        self.mode_combo.setStyleSheet(self.channel_combo.styleSheet())
        self.mode_combo.currentTextChanged.connect(self.onTriggerModeChanged)
        dropdowns_layout.addWidget(self.mode_combo)
        
        trigger_layout.addWidget(dropdowns_container)
        
        # Add to panels layout
        panels_layout.addWidget(trigger_panel)
        
        # Console A Panel - matching other panels style
        scale_position_panel = QWidget()
        scale_position_panel.setStyleSheet(f"""
            QWidget {{
                background: #4A4A4A;
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                padding: 0px;
            }}
        """)
        scale_position_layout = QVBoxLayout()
        scale_position_layout.setContentsMargins(0, 0, 0, 0)
        scale_position_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        scale_position_panel.setLayout(scale_position_layout)
        
        # Console A Header - matching other panels
        scale_position_header = QLabel("Console A")
        scale_position_header.setAlignment(Qt.AlignCenter)
        scale_position_header_font_size = dpi_manager.scale_font_size(12)
        scale_position_header.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {scale_position_header_font_size}px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 1.0px;
                background: transparent;
                border: none;
                border-bottom: 1px solid #000000;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
            }}
        """)
        scale_position_layout.addWidget(scale_position_header)
        
        # Bipolar control widget - replaces regular knob
        scale_position_layout.addWidget(self.control_knob_widget, 0, Qt.AlignCenter)
        
        # Knob value display - matching trigger panel value display
        knob_value_font_size = dpi_manager.scale_font_size(10)
        self.knob_value_label.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.9);
                font-family: "{FONTS['medium']}";
                font-size: {knob_value_font_size}px;
                font-weight: 500;
                background: transparent;
                border: none;
                text-align: center;
                padding: {dpi_manager.scale_size(2)}px;
                margin: -{dpi_manager.scale_size(16)}px 0px 0px 0px;
            }}
        """)
        self.knob_value_label.setAlignment(Qt.AlignCenter)
        scale_position_layout.addWidget(self.knob_value_label)
        
        # Dropdown controls with reduced spacing - matching trigger panel exactly
        dropdown_spacing = dpi_manager.get_scaled_spacing(6)
        
        # Create a container for dropdowns with custom spacing
        dropdowns_container = QWidget()
        dropdowns_layout = QVBoxLayout()
        dropdowns_layout.setSpacing(dropdown_spacing)
        dropdowns_layout.setContentsMargins(dpi_manager.scale_size(8), dropdown_spacing, dpi_manager.scale_size(8), dpi_manager.scale_size(8))
        dropdowns_container.setLayout(dropdowns_layout)
        
        # Apply trigger panel dropdown styling to all SCP dropdowns
        scp_dropdown_style = f"""
            QComboBox {{
                background: rgba(140, 140, 140, 0.9);
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(6)}px;
                color: rgba(40, 40, 40, 0.95);
                padding: {dpi_manager.scale_size(6)}px {dpi_manager.scale_size(10)}px;
                font-family: "{FONTS['semibold']}";
                font-size: {dpi_manager.scale_font_size(11)}px;
                font-weight: 500;
                min-height: {dpi_manager.scale_size(16)}px;
                selection-background-color: rgba(160, 160, 160, 0.3);
                margin: 0px;
            }}
            QComboBox::drop-down {{
                border: none;
                width: {dpi_manager.scale_size(16)}px;
                background: transparent;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: {dpi_manager.scale_size(3)}px solid transparent;
                border-right: {dpi_manager.scale_size(3)}px solid transparent;
                border-top: {dpi_manager.scale_size(3)}px solid rgba(60, 60, 60, 0.8);
                margin-right: {dpi_manager.scale_size(4)}px;
            }}
            QComboBox:focus {{
                border: 2px solid #000000;
                background: rgba(160, 160, 160, 0.9);
            }}
            QComboBox:hover {{
                border: 2px solid #000000;
                background: rgba(160, 160, 160, 0.9);
            }}
            QComboBox QAbstractItemView {{
                background: rgba(140, 140, 140, 0.95);
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(4)}px;
                color: rgba(40, 40, 40, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {dpi_manager.scale_font_size(11)}px;
                selection-background-color: rgba(160, 160, 160, 0.4);
                outline: none;
                show-decoration-selected: 0;
            }}
        """
        
        self.mode_dropdown.setStyleSheet(scp_dropdown_style)
        self.target_dropdown.setStyleSheet(scp_dropdown_style)
        self.action_dropdown.setStyleSheet(scp_dropdown_style)
        
        dropdowns_layout.addWidget(self.mode_dropdown)
        dropdowns_layout.addWidget(self.target_dropdown)
        dropdowns_layout.addWidget(self.action_dropdown)
        
        scale_position_layout.addWidget(dropdowns_container)
        
        # Add the Console A panel to horizontal panels layout
        panels_layout.addWidget(scale_position_panel)
        
        # Add the horizontal panels widget to controls layout (first row)
        controls_layout.addWidget(panels_widget)
        
        # Second Row Layout - NIT spans 2/3, Math panel spans 1/3 (aligned under Console A)
        second_row_widget = QWidget()
        second_row_layout = QHBoxLayout()
        second_row_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        second_row_layout.setContentsMargins(0, 0, 0, 0)
        second_row_widget.setLayout(second_row_layout)
        
        # Remove fixed height to allow vertical expansion
        # second_row_widget.setMaximumHeight(dpi_manager.scale_size(220))
        
        # NIT (Non-Interactive Terminal) - Spans 2/3 width (DIV BASE + TRIGGER width)
        terminal_widget = QWidget()
        terminal_widget.setStyleSheet(f"""
            QWidget {{
                background: #2A2A2A;
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                padding: 0px;
            }}
        """)
        
        # Two-column layout for measurements and system data
        terminal_main_layout = QHBoxLayout()
        terminal_main_layout.setContentsMargins(
            dpi_manager.scale_size(12),
            dpi_manager.scale_size(12),
            dpi_manager.scale_size(12),
            dpi_manager.scale_size(12)
        )
        terminal_main_layout.setSpacing(0)
        terminal_widget.setLayout(terminal_main_layout)
        
        # Left column - Measurements (Scrollable)
        self.measurements_display = QTextEdit()
        self.measurements_display.setReadOnly(True)  # Make it read-only
        self.measurements_display.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.measurements_display.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        measurements_font_size = dpi_manager.scale_font_size(10)
        self.measurements_display.setStyleSheet(f"""
            QTextEdit {{
                color: rgba(0, 255, 255, 0.9);
                font-family: "Courier New", monospace;
                font-size: {measurements_font_size}px;
                font-weight: 400;
                background: rgba(0, 20, 20, 0.8);
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 4px;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                line-height: 1.6;
            }}
            QTextEdit QScrollBar:vertical {{
                background: rgba(0, 40, 40, 0.8);
                width: 12px;
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 6px;
            }}
            QTextEdit QScrollBar::handle:vertical {{
                background: rgba(0, 255, 255, 0.6);
                border-radius: 6px;
                min-height: 20px;
            }}
            QTextEdit QScrollBar::handle:vertical:hover {{
                background: rgba(0, 255, 255, 0.8);
            }}
        """)
        
        # Vertical cyan separator line
        separator = QLabel()
        separator.setStyleSheet(f"""
            QLabel {{
                background: rgba(0, 255, 255, 0.6);
                border: none;
                margin: {dpi_manager.scale_size(8)}px 0px;
            }}
        """)
        separator.setFixedWidth(dpi_manager.scale_size(2))
        
        # Right column - System data (Scrollable)
        self.system_display = QTextEdit()
        self.system_display.setReadOnly(True)  # Make it read-only
        self.system_display.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.system_display.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        system_font_size = dpi_manager.scale_font_size(10)
        self.system_display.setStyleSheet(f"""
            QTextEdit {{
                color: rgba(0, 255, 255, 0.9);
                font-family: "Courier New", monospace;
                font-size: {system_font_size}px;
                font-weight: 400;
                background: rgba(0, 20, 20, 0.8);
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 4px;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                line-height: 1.6;
            }}
            QTextEdit QScrollBar:vertical {{
                background: rgba(0, 40, 40, 0.8);
                width: 12px;
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 6px;
            }}
            QTextEdit QScrollBar::handle:vertical {{
                background: rgba(0, 255, 255, 0.6);
                border-radius: 6px;
                min-height: 20px;
            }}
            QTextEdit QScrollBar::handle:vertical:hover {{
                background: rgba(0, 255, 255, 0.8);
            }}
        """)
        
        terminal_main_layout.addWidget(self.measurements_display, 1)
        terminal_main_layout.addWidget(separator, 0)
        terminal_main_layout.addWidget(self.system_display, 1)
        
        # Initialize terminal with sample data
        self.updateTerminalDisplay()
        
        # Add terminal to second row layout (2/3 width)
        second_row_layout.addWidget(terminal_widget, 2)  # 2/3 stretch
        
        # MATH Panel - Right third (aligned under Console A)
        math_panel = QWidget()
        math_panel.setStyleSheet(f"""
            QWidget {{
                background: #4A4A4A;
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                padding: 0px;
            }}
        """)
        math_layout = QVBoxLayout()
        math_layout.setContentsMargins(0, 0, 0, 0)
        math_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        math_panel.setLayout(math_layout)
        
        # MATH Header
        math_header = QLabel("MATH")
        math_header.setAlignment(Qt.AlignCenter)
        math_header_font_size = dpi_manager.scale_font_size(12)
        math_header.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {math_header_font_size}px;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 1.0px;
                background: transparent;
                border: none;
                border-bottom: 1px solid #000000;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
            }}
        """)
        math_layout.addWidget(math_header)
        
        # Math ON/OFF Button (Wider for full text visibility)
        self.math_button = ResponsiveStyledButton("OFF", "math")
        self.math_button.setCheckable(True)
        self.math_button.clicked.connect(self.onMathToggle)
        self.math_button.setToolTip("Toggle Math Panel (Shift+M)")
        self.math_enabled = False
        
        # Math panel state variables
        self.math_operation = "+"  # Current math operation (+, -, *, /)
        self.math_source1 = "Channel 0"  # Source channel 0
        self.math_source2 = "Channel 1"  # Source channel 1
        self.math_result_data = []  # Cached math result
        self.math_update_needed = True  # Flag to recalculate math
        
        # Make button responsive to screen size
        responsive_button_width, responsive_button_height = dpi_manager.get_responsive_button_size(80, 45)
        self.math_button.setFixedSize(responsive_button_width, responsive_button_height)
        math_layout.addWidget(self.math_button, 0, Qt.AlignCenter)
        
        # Math Panel Dropdowns
        math_dropdown_spacing = dpi_manager.get_scaled_spacing(6)
        
        # Create a container for dropdowns with custom spacing
        math_dropdowns_container = QWidget()
        math_dropdowns_layout = QVBoxLayout()
        math_dropdowns_layout.setSpacing(math_dropdown_spacing)
        math_dropdowns_layout.setContentsMargins(dpi_manager.scale_size(8), math_dropdown_spacing, dpi_manager.scale_size(8), dpi_manager.scale_size(8))
        math_dropdowns_container.setLayout(math_dropdowns_layout)
        
        # Math panel dropdown styling (same as other panels)
        math_dropdown_style = f"""
            QComboBox {{
                background: rgba(140, 140, 140, 0.9);
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(6)}px;
                color: rgba(40, 40, 40, 0.95);
                padding: {dpi_manager.scale_size(6)}px {dpi_manager.scale_size(10)}px;
                font-family: "{FONTS['semibold']}";
                font-size: {dpi_manager.scale_font_size(11)}px;
                font-weight: 500;
                min-height: {dpi_manager.scale_size(16)}px;
                selection-background-color: rgba(160, 160, 160, 0.3);
                margin: 0px;
            }}
            QComboBox::drop-down {{
                border: none;
                width: {dpi_manager.scale_size(16)}px;
                background: transparent;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: {dpi_manager.scale_size(3)}px solid transparent;
                border-right: {dpi_manager.scale_size(3)}px solid transparent;
                border-top: {dpi_manager.scale_size(3)}px solid rgba(60, 60, 60, 0.8);
                margin-right: {dpi_manager.scale_size(4)}px;
            }}
            QComboBox:focus {{
                border: 2px solid #000000;
                background: rgba(160, 160, 160, 0.9);
            }}
            QComboBox:hover {{
                border: 2px solid #000000;
                background: rgba(160, 160, 160, 0.9);
            }}
            QComboBox QAbstractItemView {{
                background: rgba(140, 140, 140, 0.95);
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(4)}px;
                color: rgba(40, 40, 40, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {dpi_manager.scale_font_size(11)}px;
                selection-background-color: rgba(160, 160, 160, 0.4);
                outline: none;
                show-decoration-selected: 0;
            }}
        """
        
        # Operation dropdown
        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["+", "-", "*", "/"])
        self.operation_combo.setStyleSheet(math_dropdown_style)
        self.operation_combo.currentTextChanged.connect(self.onOperationChanged)
        math_dropdowns_layout.addWidget(self.operation_combo)
        
        # Source 1 dropdown
        self.source1_combo = QComboBox()
        self.source1_combo.addItems(["Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.source1_combo.setStyleSheet(math_dropdown_style)
        self.source1_combo.currentTextChanged.connect(self.onSource1Changed)
        math_dropdowns_layout.addWidget(self.source1_combo)

        # Source 2 dropdown
        self.source2_combo = QComboBox()
        self.source2_combo.addItems(["Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.source2_combo.setStyleSheet(math_dropdown_style)
        self.source2_combo.currentTextChanged.connect(self.onSource2Changed)
        math_dropdowns_layout.addWidget(self.source2_combo)
        
        math_layout.addWidget(math_dropdowns_container)
        
        # Add math panel to second row layout (1/3 width)
        second_row_layout.addWidget(math_panel, 1)  # 1/3 stretch
        
        # Add the combined second row widget to controls layout
        controls_layout.addWidget(second_row_widget)
        
        # ===== FFT PANEL (Row 2.5) =====
        fft_panel_widget = QWidget()
        fft_panel_layout = QHBoxLayout()
        fft_panel_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        fft_panel_layout.setContentsMargins(0, 0, 0, 0)
        fft_panel_widget.setLayout(fft_panel_layout)
        
        # Remove fixed height to allow vertical expansion
        # fft_panel_widget.setMaximumHeight(dpi_manager.scale_size(220))
        
        # FFT Panel - Same width as NIT terminal (2/3 width)
        fft_panel = QWidget()
        fft_panel.setStyleSheet(f"""
            QWidget {{
                background: #4A4A4A;
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                padding: 0px;
            }}
        """)
        fft_layout = QVBoxLayout()
        fft_layout.setContentsMargins(0, 0, 0, 0)
        fft_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        fft_panel.setLayout(fft_layout)
        
        # FFT Header (TRIGGER style)
        fft_header = QLabel("FFT")
        fft_header.setAlignment(Qt.AlignCenter)
        fft_header_font_size = dpi_manager.scale_font_size(12)
        fft_header.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {fft_header_font_size}px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 1.0px;
                background: transparent;
                border: none;
                border-bottom: 1px solid #000000;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
            }}
        """)
        fft_layout.addWidget(fft_header)
        
        # Imaginary partition - Split FFT panel into left and right sections
        fft_content_widget = QWidget()
        fft_content_layout = QHBoxLayout()
        fft_content_layout.setContentsMargins(0, 0, 0, 0)
        fft_content_layout.setSpacing(0)  # No spacing between sections
        fft_content_widget.setLayout(fft_content_layout)
        
        # Left Section - Contains all controls (center-aligned)
        fft_left_section = QWidget()
        fft_left_layout = QVBoxLayout()
        fft_left_layout.setContentsMargins(dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8))
        fft_left_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        fft_left_section.setLayout(fft_left_layout)
        
        # FFT ON/OFF Button (exact copy from MATH panel)
        self.fft_button = ResponsiveStyledButton("OFF", "math")  # Using "math" style like MATH panel
        self.fft_button.setCheckable(True)
        self.fft_button.clicked.connect(self.onFFTToggle)
        self.fft_enabled = False
        # Make button exactly like math button (responsive)
        responsive_button_width, responsive_button_height = dpi_manager.get_responsive_button_size(80, 45)
        self.fft_button.setFixedSize(responsive_button_width, responsive_button_height)
        fft_left_layout.addWidget(self.fft_button, 0, Qt.AlignCenter)
        
        # FFT Panel Dropdowns (exact match to MATH panel)
        fft_dropdown_spacing = dpi_manager.get_scaled_spacing(6)
        
        # Create a container for dropdowns with custom spacing (no borders)
        fft_dropdowns_container = QWidget()
        fft_dropdowns_container.setStyleSheet("QWidget { border: none; background: transparent; }")
        fft_dropdowns_layout = QVBoxLayout()
        fft_dropdowns_layout.setSpacing(fft_dropdown_spacing)
        fft_dropdowns_layout.setContentsMargins(dpi_manager.scale_size(8), fft_dropdown_spacing, dpi_manager.scale_size(8), dpi_manager.scale_size(8))
        fft_dropdowns_container.setLayout(fft_dropdowns_layout)
        
        # FFT panel dropdown styling (exact copy from math panel)
        fft_dropdown_style = f"""
            QComboBox {{
                background: rgba(140, 140, 140, 0.9);
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(6)}px;
                color: rgba(40, 40, 40, 0.95);
                padding: {dpi_manager.scale_size(6)}px {dpi_manager.scale_size(10)}px;
                font-family: "{FONTS['semibold']}";
                font-size: {dpi_manager.scale_font_size(11)}px;
                font-weight: 500;
                min-height: {dpi_manager.scale_size(16)}px;
                selection-background-color: rgba(160, 160, 160, 0.3);
                margin: 0px;
            }}
            QComboBox::drop-down {{
                border: none;
                width: {dpi_manager.scale_size(16)}px;
                background: transparent;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: {dpi_manager.scale_size(3)}px solid transparent;
                border-right: {dpi_manager.scale_size(3)}px solid transparent;
                border-top: {dpi_manager.scale_size(3)}px solid rgba(60, 60, 60, 0.8);
                margin-right: {dpi_manager.scale_size(4)}px;
            }}
            QComboBox:focus {{
                border: 2px solid #000000;
                background: rgba(160, 160, 160, 0.9);
            }}
            QComboBox:hover {{
                border: 2px solid #000000;
                background: rgba(160, 160, 160, 0.9);
            }}
            QComboBox QAbstractItemView {{
                background: rgba(120, 120, 120, 0.95);
                border: 2px solid #000000;
                selection-background-color: rgba(0, 180, 200, 0.3);
                color: rgba(40, 40, 40, 0.95);
                font-family: "{FONTS['semibold']}";
                padding: {dpi_manager.scale_size(4)}px;
            }}
        """
        
        # Channel Selection dropdown
        self.fft_channel_combo = QComboBox()
        self.fft_channel_combo.addItems(["Channel", "CH1", "CH2", "CH3", "CH4"])
        self.fft_channel_combo.setCurrentText("Channel")
        self.fft_channel_combo.setStyleSheet(fft_dropdown_style)
        self.fft_channel_combo.currentTextChanged.connect(self.onFFTChannelChanged)
        fft_dropdowns_layout.addWidget(self.fft_channel_combo)
        
        # FFT Window dropdown
        self.fft_window_combo = QComboBox()
        self.fft_window_combo.addItems(["Window", "Hann", "Hamm", "BlackMan", "Kaiser"])
        self.fft_window_combo.setCurrentText("Window")
        self.fft_window_combo.setStyleSheet(fft_dropdown_style)
        self.fft_window_combo.currentTextChanged.connect(self.onFFTWindowChanged)
        fft_dropdowns_layout.addWidget(self.fft_window_combo)
        
        # Scale dropdown
        self.fft_scale_combo = QComboBox()
        self.fft_scale_combo.addItems(["Scale", "Linear", "Logarithmic"])
        self.fft_scale_combo.setCurrentText("Scale")
        self.fft_scale_combo.setStyleSheet(fft_dropdown_style)
        self.fft_scale_combo.currentTextChanged.connect(self.onFFTScaleChanged)
        fft_dropdowns_layout.addWidget(self.fft_scale_combo)
        
        # Add dropdowns container to left section
        fft_left_layout.addWidget(fft_dropdowns_container)
        
        # Right Section - Contains DIV BASE style horizontal controls
        fft_right_section = QWidget()
        fft_right_layout = QVBoxLayout()
        fft_right_layout.setContentsMargins(dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8))
        fft_right_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        fft_right_section.setLayout(fft_right_layout)
        
        # Extract exact styling from KnobWithControlsWidget (responsive)
        responsive_control_size = dpi_manager.get_responsive_knob_size(35)  # Smaller than main knobs
        button_style = f"""
            QPushButton {{
                background: #2A2A2A;
                color: rgba(240, 240, 240, 0.9);
                border: 1px solid #000000;
                border-radius: 0px;
                font-family: "{FONTS['semibold']}";
                font-size: {dpi_manager.scale_font_size(14)}px;
                font-weight: 600;
            }}
            QPushButton:pressed {{
                background: #1A1A1A;
            }}
        """
        display_style = f"""
            QLabel {{
                background: rgba(0, 255, 255, 0.9);
                color: #2A2A2A;
                border: 1px solid #000000;
                border-radius: 0px;
                font-family: "{FONTS['medium']}";
                font-size: {dpi_manager.scale_font_size(10)}px;
                font-weight: 500;
                text-align: center;
                padding: {dpi_manager.scale_size(2)}px;
            }}
        """
        
        # FFT pts Control (Top) - Horizontal layout
        fft_pts_container = QWidget()
        fft_pts_layout = QVBoxLayout()
        fft_pts_layout.setContentsMargins(dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8))
        fft_pts_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        fft_pts_container.setLayout(fft_pts_layout)
        
        # FFT pts horizontal control stack: [-] [cyan] [+]
        fft_pts_controls = QWidget()
        fft_pts_controls_layout = QHBoxLayout()
        fft_pts_controls_layout.setContentsMargins(0, 0, 0, 0)
        fft_pts_controls_layout.setSpacing(0)  # No spacing between elements
        fft_pts_controls.setLayout(fft_pts_controls_layout)
        
        # FFT pts controls (responsive sizing)
        self.fft_pts_minus_btn = QPushButton("−")
        self.fft_pts_minus_btn.setFixedSize(responsive_control_size, responsive_control_size)
        self.fft_pts_minus_btn.setStyleSheet(button_style)
        self.fft_pts_minus_btn.clicked.connect(self.onFFTPtsDecrement)

        self.fft_pts_value = 4  # Start with 4 (index 2 in powers of 2 array)
        self.fft_pts_display = QLabel(str(self.fft_pts_value))
        self.fft_pts_display.setFixedSize(responsive_control_size, responsive_control_size)
        self.fft_pts_display.setStyleSheet(display_style)
        self.fft_pts_display.setAlignment(Qt.AlignCenter)

        self.fft_pts_plus_btn = QPushButton("+")
        self.fft_pts_plus_btn.setFixedSize(responsive_control_size, responsive_control_size)
        self.fft_pts_plus_btn.setStyleSheet(button_style)
        self.fft_pts_plus_btn.clicked.connect(self.onFFTPtsIncrement)
        
        fft_pts_controls_layout.addWidget(self.fft_pts_minus_btn)
        fft_pts_controls_layout.addWidget(self.fft_pts_display)
        fft_pts_controls_layout.addWidget(self.fft_pts_plus_btn)
        
        fft_pts_layout.addWidget(fft_pts_controls, 0, Qt.AlignCenter)
        
        # FFT pts label below control
        fft_pts_label = QLabel("FFT pts")
        fft_pts_label.setAlignment(Qt.AlignCenter)
        fft_pts_label.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['medium']}";
                font-size: {dpi_manager.scale_font_size(10)}px;
                font-weight: 500;
                background: transparent;
                border: none;
                padding: {dpi_manager.scale_size(4)}px;
                margin: 0px;
            }}
        """)
        fft_pts_layout.addWidget(fft_pts_label, 0, Qt.AlignCenter)
        
        # Averaging Control (Bottom) - Horizontal layout
        fft_avg_container = QWidget()
        fft_avg_layout = QVBoxLayout()
        fft_avg_layout.setContentsMargins(dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8), dpi_manager.scale_size(8))
        fft_avg_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        fft_avg_container.setLayout(fft_avg_layout)
        
        # Averaging horizontal control stack: [-] [cyan] [+]
        fft_avg_controls = QWidget()
        fft_avg_controls_layout = QHBoxLayout()
        fft_avg_controls_layout.setContentsMargins(0, 0, 0, 0)
        fft_avg_controls_layout.setSpacing(0)  # No spacing between elements
        fft_avg_controls.setLayout(fft_avg_controls_layout)
        
        # Averaging controls (responsive sizing)
        self.fft_avg_minus_btn = QPushButton("−")
        self.fft_avg_minus_btn.setFixedSize(responsive_control_size, responsive_control_size)
        self.fft_avg_minus_btn.setStyleSheet(button_style)
        self.fft_avg_minus_btn.clicked.connect(self.onFFTAvgDecrement)

        self.fft_avg_value = 0  # Start with 0
        self.fft_avg_display = QLabel(str(self.fft_avg_value))
        self.fft_avg_display.setFixedSize(responsive_control_size, responsive_control_size)
        self.fft_avg_display.setStyleSheet(display_style)
        self.fft_avg_display.setAlignment(Qt.AlignCenter)

        self.fft_avg_plus_btn = QPushButton("+")
        self.fft_avg_plus_btn.setFixedSize(responsive_control_size, responsive_control_size)
        self.fft_avg_plus_btn.setStyleSheet(button_style)
        self.fft_avg_plus_btn.clicked.connect(self.onFFTAvgIncrement)
        
        fft_avg_controls_layout.addWidget(self.fft_avg_minus_btn)
        fft_avg_controls_layout.addWidget(self.fft_avg_display)
        fft_avg_controls_layout.addWidget(self.fft_avg_plus_btn)
        
        fft_avg_layout.addWidget(fft_avg_controls, 0, Qt.AlignCenter)
        
        # Averaging label below control
        fft_avg_label = QLabel("Averaging")
        fft_avg_label.setAlignment(Qt.AlignCenter)
        fft_avg_label.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['medium']}";
                font-size: {dpi_manager.scale_font_size(10)}px;
                font-weight: 500;
                background: transparent;
                border: none;
                padding: {dpi_manager.scale_size(4)}px;
                margin: 0px;
            }}
        """)
        fft_avg_layout.addWidget(fft_avg_label, 0, Qt.AlignCenter)
        
        # Add all components to right section - controls on top with individual labels below
        fft_right_layout.addWidget(fft_avg_container, 0, Qt.AlignCenter)  # Averaging control and label on top
        fft_right_layout.addWidget(fft_pts_container, 0, Qt.AlignCenter)  # FFT pts control and label on bottom
        
        # Add both sections to content layout with equal stretch
        fft_content_layout.addWidget(fft_left_section, 1)  # Left section (controls)
        fft_content_layout.addWidget(fft_right_section, 1)  # Right section (knobs)
        
        # Add content widget to main layout
        fft_layout.addWidget(fft_content_widget)
        
        # Add FFT panel to layout (2/3 width like NIT terminal)
        fft_panel_layout.addWidget(fft_panel, 2)
        
        # Console B Panel (DIV BASE style) - 1/3 width
        console_a_panel = QWidget()
        console_a_panel.setStyleSheet(f"""
            QWidget {{
                background: #4A4A4A;
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                padding: 0px;
            }}
        """)
        console_a_layout = QVBoxLayout()
        console_a_layout.setContentsMargins(0, 0, 0, 0)
        console_a_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        console_a_panel.setLayout(console_a_layout)
        
        # Console B Header (TRIGGER style)
        console_a_header = QLabel("Console B")
        console_a_header.setAlignment(Qt.AlignCenter)
        console_a_header_font_size = dpi_manager.scale_font_size(12)
        console_a_header.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {console_a_header_font_size}px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 1.0px;
                background: transparent;
                border: none;
                border-bottom: 1px solid #000000;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
            }}
        """)
        console_a_layout.addWidget(console_a_header)
        
        # Bipolar Cursor Knob (Top)
        self.fft_cursor_knob = BipolarKnob(size=45, min_val=-50, max_val=50, initial_val=0)
        self.fft_cursor_knob.valueChanged.connect(self.onFFTCursorChanged)
        
        self.fft_cursor_value_label = QLabel("+/- Cursr 0.0")
        self.fft_cursor_value_label.setAlignment(Qt.AlignCenter)
        knob_value_font_size = dpi_manager.scale_font_size(9)
        self.fft_cursor_value_label.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['medium']}";
                font-size: {knob_value_font_size}px;
                font-weight: 500;
                background: transparent;
                border: none;
                padding: {dpi_manager.scale_size(2)}px;
                margin: 0px;
            }}
        """)
        
        console_a_layout.addWidget(self.fft_cursor_knob, 0, Qt.AlignCenter)
        console_a_layout.addWidget(self.fft_cursor_value_label, 0, Qt.AlignCenter)
        
        # Zoom Knob (Bottom)
        self.fft_zoom_knob = CustomQDialKnob(size=45, min_val=0, max_val=100, initial_val=50)
        self.fft_zoom_knob.valueChanged.connect(self.onFFTZoomChanged)
        
        self.fft_zoom_value_label = QLabel("zoom 50")
        self.fft_zoom_value_label.setAlignment(Qt.AlignCenter)
        self.fft_zoom_value_label.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['medium']}";
                font-size: {knob_value_font_size}px;
                font-weight: 500;
                background: transparent;
                border: none;
                padding: {dpi_manager.scale_size(2)}px;
                margin: 0px;
            }}
        """)
        
        console_a_layout.addWidget(self.fft_zoom_knob, 0, Qt.AlignCenter)
        console_a_layout.addWidget(self.fft_zoom_value_label, 0, Qt.AlignCenter)
        
        # Add Console B panel to layout (1/3 width like Console A)
        fft_panel_layout.addWidget(console_a_panel, 1)

        # --- Add Console C panel (copy of Console B) below Console B ---
        console_c_panel = QWidget()
        console_c_panel.setStyleSheet(f"""
            QWidget {{
                background: #4A4A4A;
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                padding: 0px;
            }}
        """)
        console_c_layout = QVBoxLayout()
        console_c_layout.setContentsMargins(0, 0, 0, 0)
        console_c_layout.setSpacing(dpi_manager.get_scaled_spacing(8))
        console_c_panel.setLayout(console_c_layout)

        # Console C Header
        console_c_header = QLabel("X/Y POS")
        console_c_header.setAlignment(Qt.AlignCenter)
        console_c_header_font_size = dpi_manager.scale_font_size(12)
        console_c_header.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['semibold']}";
                font-size: {console_c_header_font_size}px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 1.0px;
                background: transparent;
                border: none;
                border-bottom: 1px solid #000000;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
            }}
        """)
        console_c_layout.addWidget(console_c_header)

        # --- Replace X/Y POS panel with per-channel X/Y knobs ---
        # Remove previous single-knob code and create a grid of knobs for each channel
        from PyQt5.QtWidgets import QGridLayout
        xypos_grid_container = QWidget()
        xypos_grid_layout = QGridLayout()
        xypos_grid_layout.setContentsMargins(0, 0, 0, 0)
        xypos_grid_layout.setSpacing(dpi_manager.get_scaled_spacing(6))
        xypos_grid_container.setLayout(xypos_grid_layout)

        self.channel_xpos_knobs = []
        self.channel_ypos_knobs = []
        channel_names = ["CH1", "CH2", "CH3", "CH4"]
        for ch in range(4):
            # X POS
            xpos_knob = BipolarKnob(size=36, min_val=-50, max_val=50, initial_val=0)
            xpos_label = QLabel(f"{channel_names[ch]} X")
            xpos_label.setStyleSheet(f"""
                QLabel {{
                    color: rgba(240, 240, 240, 0.95);
                    font-family: "{FONTS['medium']}";
                    font-size: {dpi_manager.scale_font_size(10)}px;
                    font-weight: 500;
                    background: transparent;
                    border: none;
                    padding: {dpi_manager.scale_size(2)}px;
                    margin: 0px;
                }}
            """)
            xpos_label.setAlignment(Qt.AlignCenter)
            xpos_knob.valueChanged.connect(lambda value, ch=ch: self.onChannelXPosChanged(ch, value))
            self.channel_xpos_knobs.append(xpos_knob)
            # Y POS
            ypos_knob = BipolarKnob(size=36, min_val=-100, max_val=100, initial_val=0)
            ypos_label = QLabel(f"{channel_names[ch]} Y")
            ypos_label.setStyleSheet(f"""
                QLabel {{
                    color: rgba(240, 240, 240, 0.95);   
                    font-family: "{FONTS['medium']}";
                    font-size: {dpi_manager.scale_font_size(10)}px;
                    font-weight: 500;
                    background: transparent;
                    border: none;
                    padding: {dpi_manager.scale_size(2)}px;
                    margin: 0px;
                }}
            """)
            ypos_label.setAlignment(Qt.AlignCenter)
            ypos_knob.valueChanged.connect(lambda value, ch=ch: self.onChannelYPosChanged(ch, value))
            self.channel_ypos_knobs.append(ypos_knob)
            # Add to grid: X in col 0/2, Y in col 1/3 (no value labels)
            xypos_grid_layout.addWidget(xpos_label, ch, 0)
            xypos_grid_layout.addWidget(xpos_knob, ch, 1)
            xypos_grid_layout.addWidget(ypos_label, ch, 2)
            xypos_grid_layout.addWidget(ypos_knob, ch, 3)

        # Add MATH channel position knob (row 4)
        # MATH Y POS (no X position needed for math channel)
        self.math_ypos_knob = BipolarKnob(size=36, min_val=-50, max_val=50, initial_val=0)
        math_ypos_label = QLabel("MATH Y")
        math_ypos_label.setAlignment(Qt.AlignCenter)
        math_ypos_label.setStyleSheet(f"""
            QLabel {{
                color: rgba(240, 240, 240, 0.95);
                font-family: "{FONTS['medium']}";
                font-size: {dpi_manager.scale_font_size(10)}px;
                font-weight: 500;
                background: transparent;
                border: none;
                padding: {dpi_manager.scale_size(2)}px;
                margin: 0px;
            }}
        """)
        self.math_ypos_knob.valueChanged.connect(self.onMathYPosChanged)

        # Add MATH knob to grid: span across columns 1-2 (centered)
        xypos_grid_layout.addWidget(math_ypos_label, 4, 1)
        xypos_grid_layout.addWidget(self.math_ypos_knob, 4, 2)

        # Remove previous single-knob widgets from console_c_layout
        for i in reversed(range(console_c_layout.count())):
            widget = console_c_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)
        # Add header back
        console_c_layout.addWidget(console_c_header)
        # Add the new grid
        console_c_layout.addWidget(xypos_grid_container)

        # Add Console C panel to the right section of the FFT panel area, below Console B
        fft_panel_layout.addWidget(console_c_panel, 1)
        
        # Add FFT Panel to controls layout
        controls_layout.addWidget(fft_panel_widget)
        
        # Add stretch to push everything to top
        controls_layout.addStretch()
        controls_scroll.setWidget(controls_widget)
        
        # NEW: Configure splitter properties - ENHANCED
        self.main_splitter.setSizes([graph_width, controls_width])
        self.main_splitter.setCollapsible(0, False)  # Prevent scope display from collapsing
        self.main_splitter.setCollapsible(1, False)  # Prevent controls from collapsing
        self.main_splitter.setStretchFactor(0, 3)    # FIXED: Graph takes 75% extra space
        self.main_splitter.setStretchFactor(1, 1)    # FIXED: Controls take 25% extra space
        self.main_splitter.setHandleWidth(8)         # FIXED: Wider handle for easier dragging

        # NEW: Debug splitter movement (add signal for logging)
        self.main_splitter.splitterMoved.connect(self.onSplitterMoved)
        
        # NEW: Add the splitter (scope + controls) to main container and ensure it expands
        main_container.addWidget(self.main_splitter)
        main_container.setStretch(0, 10)  # increased stretch to fill space from removed status bar


        # Main control buttons (interrupt panel)
        buttons_widget = QWidget()
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(dpi_manager.get_scaled_spacing(2))  # very tight spacing between buttons
        buttons_widget.setLayout(buttons_layout)
        
        self.run_stop_btn = ResponsiveStyledButton("RUN/STOP", "run_stop")
        self.run_stop_btn.setCheckable(True)
        self.run_stop_btn.clicked.connect(self.toggleRunStop)
        
        # Initialize Run/Stop button to correct state - start in running state
        self.run_stop_btn.setChecked(True)   # Start in running state (checked = running)
        self.run_stop_btn.setText("STOP")    # Show "STOP" initially since we're running
        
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

        config_btn = ResponsiveStyledButton("CONFIG", "config")
        config_btn.clicked.connect(self.openConfig)
        
        buttons_layout.addWidget(self.run_stop_btn)
        buttons_layout.addWidget(clear_btn)
        buttons_layout.addWidget(measure_btn)
        buttons_layout.addWidget(auto_btn)
        buttons_layout.addWidget(default_btn)
        buttons_layout.addWidget(undo_btn)
        buttons_layout.addWidget(config_btn)

        # Add keyboard shortcuts for buttons (Q to U)
        self.setupButtonShortcuts(clear_btn, measure_btn, auto_btn, default_btn, undo_btn, config_btn)
        
        button_padding = dpi_manager.get_scaled_margins(8)
        buttons_widget.setStyleSheet(f"""
            QWidget {{
                background: #4A4A4A;
                border: none;
                border-radius: {dpi_manager.scale_size(10)}px;
                padding: {button_padding}px;
            }}
        """)
        main_container.addWidget(buttons_widget)

    

        
        # Interactive Command Terminal (Row 4)
        # Remove the command terminal widget and replace with channel toggle buttons
        channel_buttons_widget = QWidget()
        channel_buttons_layout = QHBoxLayout()
        channel_buttons_layout.setContentsMargins(0, 0, 0, 0)
        channel_buttons_layout.setSpacing(dpi_manager.get_scaled_spacing(4))
        channel_buttons_widget.setLayout(channel_buttons_layout)

        self.channel_toggle_buttons = []
        channel_names = ["CH1", "CH2", "CH3", "CH4"]
        shortcuts = [ "1", "2", "3", "4" ]  # Shortcuts for toggling channels
        for i, name in enumerate(channel_names):
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn.setShortcut(shortcuts[i])  # Set shortcut for each button
            btn.setChecked(False)  # Start with all channels hidden
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: #2A2A2A;
                    color: {['#00FFFF', '#FFFF00', '#FF00FF', '#00FF00'][i]};
                    border: 2px solid #000000;
                    border-radius: {dpi_manager.scale_size(10)}px;
                    font-family: '{FONTS['medium']}';
                    font-size: {dpi_manager.scale_font_size(13)}px;
                    font-weight: 600;
                    padding: {dpi_manager.scale_size(8)}px;
                }}
                QPushButton:checked {{
                    background: #FFFFFF;
                    color: {['#00FFFF', '#FFFF00', '#FF00FF', '#00FF00'][i]};
                    border: 2px solid #000000;
                    border-radius: {dpi_manager.scale_size(10)}px;
                    font-weight: 700;
                    text-shadow: 0 0 8px {['#00FFFF', '#FFFF00', '#FF00FF', '#00FF00'][i]}, 0 0 12px {['#00FFFF', '#FFFF00', '#FF00FF', '#00FF00'][i]}, 0 0 16px {['#00FFFF', '#FFFF00', '#FF00FF', '#00FF00'][i]};
                }}
            """)
            btn.toggled.connect(lambda checked, ch=i: self.onChannelToggleButtonChanged(ch, checked))
            channel_buttons_layout.addWidget(btn)
            self.channel_toggle_buttons.append(btn)

        main_container.addWidget(channel_buttons_widget)

        # On startup, ensure all channels are hidden in the plot
        for ch in range(4):
            self.scope_display.setChannelEnabled(ch, False)
        
        # Initialize FFT display state
        # self.updateFFTDisplay()  # Will be called later when FFT is enabled
        
        
        #the ui functions being defined here
        
        
        
        # Initialize time base with default value (after UI is fully set up)
        self.onTimebaseChanged(25)  # Initialize with 25% knob value

        # Initialize data source with current configuration
        QTimer.singleShot(500, self.applyConfigurationToDataSource)  # Apply config after UI is ready

        # Force immediate waveform generation for testing
        QTimer.singleShot(100, self.scope_display.generateChannelWaveforms)
        
        # NEW: Debug print statements to verify splitter setup
        print("\n" + "="*60)
        print("🔧 DEBUG: Layout Setup Verification")
        print("="*60)
        print(f"Window size: {self.size()}")
        print(f"Splitter exists: {hasattr(self, 'main_splitter')}")
        if hasattr(self, 'main_splitter'):
            print(f"Splitter sizes: {self.main_splitter.sizes()}")
            print(f"Splitter widget count: {self.main_splitter.count()}")
            print(f"Splitter collapsible (0): {self.main_splitter.isCollapsible(0)}")
            print(f"Splitter collapsible (1): {self.main_splitter.isCollapsible(1)}")
        else:
            print("❌ ERROR: No splitter found!")
        print("="*60)
        
        # NEW: Debug widget hierarchy
        self.debug_hierarchy()

    def onSplitterMoved(self, pos, index):
        """Debug splitter resize events"""
        sizes = self.main_splitter.sizes()
        print(f"DEBUG: Splitter moved - Index: {index}, Position: {pos}, New Sizes: {sizes}")

    def debug_splitter(self):
        """Debug method to print splitter info (call from button or console)"""
        if hasattr(self, 'main_splitter'):
            print(f"SPLITTER DEBUG:")
            print(f"  Sizes: {self.main_splitter.sizes()}")
            print(f"  Count: {self.main_splitter.count()}")
            print(f"  Collapsible (0/graph): {self.main_splitter.isCollapsible(0)}")
            print(f"  Collapsible (1/controls): {self.main_splitter.isCollapsible(1)}")
            print(f"  Handle Width: {self.main_splitter.handleWidth()}")
            print(f"  Window Size: {self.size()}")
            # Note: controls_scroll is local to setupUI, so we can't access it here
            print(f"  Controls scroll area minimum width should be 350px")
        else:
            print("ERROR: No splitter found!")

    def debug_hierarchy(self):
        """Debug method to print widget hierarchy"""
        print("\n=== Widget Tree ===")
        self.dumpObjectTree()  # Prints full hierarchy to console
        print("==================\n")

    def setupButtonShortcuts(self, clear_btn, measure_btn, auto_btn, default_btn, undo_btn, config_btn):
        """Setup keyboard shortcuts for main control buttons"""
        # Q - Run/Stop (trigger button click to maintain state consistency)
        self.run_stop_shortcut = QShortcut(QKeySequence("S"), self)
        self.run_stop_shortcut.activated.connect(self.run_stop_btn.click)

        # W - Clear
        self.clear_shortcut = QShortcut(QKeySequence("R"), self)
        self.clear_shortcut.activated.connect(self.clearDisplay)

        # E - Measure
        self.measure_shortcut = QShortcut(QKeySequence("M"), self)
        self.measure_shortcut.activated.connect(self.toggleMeasure)

        # R - Auto
        self.auto_shortcut = QShortcut(QKeySequence("A"), self)
        self.auto_shortcut.activated.connect(self.autoSetup)

        # T - Default
        self.default_shortcut = QShortcut(QKeySequence("D"), self)
        self.default_shortcut.activated.connect(self.defaultSettings)

        # Y - Undo
        self.undo_shortcut = QShortcut(QKeySequence("U"), self)
        self.undo_shortcut.activated.connect(self.undoLastAction)

        # U - Config
        self.config_shortcut = QShortcut(QKeySequence("C"), self)
        self.config_shortcut.activated.connect(self.openConfig)

        # Shift+M - Math Toggle
        self.math_toggle_shortcut = QShortcut(QKeySequence("Shift+M"), self)
        self.math_toggle_shortcut.activated.connect(self.onMathToggle)

        # Update button tooltips to show shortcuts
        self.run_stop_btn.setToolTip("Run/Stop (S)")
        clear_btn.setToolTip("Clear Display (R)")
        measure_btn.setToolTip("Toggle Measurements (M)")
        auto_btn.setToolTip("Auto Setup (A)")
        default_btn.setToolTip("Default Settings (D)")
        undo_btn.setToolTip("Undo Last Action (U)")
        config_btn.setToolTip("Configuration (C)")

        print("🎹 SHORTCUTS: Button keyboard shortcuts initialized (including Shift+M for Math)")

    def showAboutDialog(self):
        """Show the About dialog"""
        try:
            about_dialog = AboutDialog(self)
            about_dialog.exec_()
        except Exception as e:
            print(f"❌ ERROR: Failed to open About dialog: {e}")
            import traceback
            traceback.print_exc()

    def resizeEvent(self, event):
        """Handle window resize events"""
        super().resizeEvent(event)
        # Update DPI manager if screen changes
        new_dpi = QGuiApplication.primaryScreen().logicalDotsPerInch()
        if abs(new_dpi - dpi_manager.current_dpi) > 5:  # Threshold to avoid constant updates
            dpi_manager.current_dpi = new_dpi
            dpi_manager.scale_factor = new_dpi / dpi_manager.base_dpi
        
    def onTimebaseChanged(self, value):
        """Handle timebase knob change with backend integration"""
        print(f"🔧 TIMEBASE: Knob value changed to {value}")
        
        # Update base time division value
        self.time_div_base = value / 100.0 * 10.0  # Scale 0-100 to 0-10ms base range
        
        # Calculate actual time division with range multiplier
        actual_time_div_ms = self.time_div_base * (10 ** self.time_div_range)
        actual_time_div_seconds = actual_time_div_ms / 1000.0  # Convert to seconds

        print(f"🔧 TIMEBASE: Calculated time division: {actual_time_div_ms}ms ({actual_time_div_seconds:.6f}s)")

        # Find the closest time division in the backend's time_divisions array
        if hasattr(self.backend_manager, 'time_divisions'):
            time_divisions = self.backend_manager.time_divisions
            # Find the closest match
            closest_index = 0
            min_diff = abs(time_divisions[0] - actual_time_div_seconds)

            for i, td in enumerate(time_divisions):
                diff = abs(td - actual_time_div_seconds)
                if diff < min_diff:
                    min_diff = diff
                    closest_index = i

            # Update backend global time division
            self.backend_manager.set_global_tdiv(closest_index)
            actual_backend_tdiv = time_divisions[closest_index]

            print(f"🔧 TIMEBASE: Set backend global_tdiv to index {closest_index} = {actual_backend_tdiv:.6f}s")

            # Update scope display time scale
            self.scope_display.setTimeScale(actual_backend_tdiv)

            # Format and update the value display
            formatted_time_div = self.format_time_division(actual_backend_tdiv)
            self.timebase_value_label.setText(f"Time div.: {formatted_time_div}")

            # Batch this update instead of immediate terminal update
            self.batchUpdate('terminal', f"Global time division: {formatted_time_div}")

        else:
            # Fallback if backend doesn't have time_divisions
            self.scope_display.setTimeScale(actual_time_div_seconds)
            formatted_time_div = f"{actual_time_div_seconds:.2e}s"
            self.timebase_value_label.setText(f"Time div.: {formatted_time_div}")
            self.batchUpdate('terminal', f"Time division: {formatted_time_div}")
        
        # Force display update to apply new scaling immediately
        self.scope_display.update()

    def format_time_division(self, time_div_seconds):
        """Format time division value with appropriate units"""
        if time_div_seconds >= 1.0:
            return f"{time_div_seconds:.3f}s"
        elif time_div_seconds >= 1e-3:
            return f"{time_div_seconds*1e3:.1f}ms"
        elif time_div_seconds >= 1e-6:
            return f"{time_div_seconds*1e6:.1f}µs"
        else:
            return f"{time_div_seconds*1e9:.1f}ns"

    def onTimebaseRangeIncrement(self):
        """Handle time division range increment (+)"""
        print(f"🔧 TIMEBASE RANGE: Increment button pressed, current range: {self.time_div_range}")
        if self.time_div_range < 3:  # Max range +3 (x1000)
            # Store current actual time division
            current_knob_value = self.timebase_knob_widget.getValue()
            
            # Increment range
            self.time_div_range += 1
            print(f"🔧 TIMEBASE RANGE: Range increased to {self.time_div_range}")
            
            # Synchronize display value with actual range
            self.timebase_knob_widget.setDisplayValue(self.time_div_range)
            
            # Reset knob to 0 to make max of previous range = min of new range
            # Since we're increasing range by 10x, the current value becomes 10% of max
            new_knob_value = current_knob_value / 10.0
            self.timebase_knob_widget.setValue(new_knob_value)
            
            # Update display and terminal
            self.onTimebaseChanged(new_knob_value)
            self.batchUpdate('terminal', f"Time range increased (×10)")
        else:
            print(f"🔧 TIMEBASE RANGE: Cannot increment - already at max range {self.time_div_range}")
            
    def onTimebaseRangeDecrement(self):
        """Handle time division range decrement (-)"""
        if self.time_div_range > -3:  # Min range -3 (x0.001)
            # Store current values
            current_knob_value = self.timebase_knob_widget.getValue()
            
            # Decrement range
            self.time_div_range -= 1
            
            # Synchronize display value with actual range
            self.timebase_knob_widget.setDisplayValue(self.time_div_range)
            
            # Set knob to max to make min of previous range = max of new range
            # Since we're decreasing range by 10x, the current value becomes 10x larger
            new_knob_value = min(100.0, current_knob_value * 10.0)
            self.timebase_knob_widget.setValue(new_knob_value)
            
            # Update display and terminal
            self.onTimebaseChanged(new_knob_value)
            self.batchUpdate('terminal', f"Time range decreased (×0.1)")
        
    def onVoltageChanged(self, value):
        """Handle voltage division change with new discrete system"""
        # LOOP PREVENTION: Check if we're updating the knob programmatically
        if hasattr(self, '_updating_voltage_knob') and self._updating_voltage_knob:
            print("🔧 VOLTAGE: Skipping onVoltageChanged - programmatic knob update in progress")
            return

        # Convert knob value (0-100) to discrete step index (0-9)
        step_index = int((value / 100.0) * (len(self.voltage_steps) - 1))
        step_index = max(0, min(step_index, len(self.voltage_steps) - 1))
        
        # Update voltage step index
        self.voltage_step_index = step_index
        
        # Calculate actual voltage division using discrete steps and range multiplier
        voltage_step = self.voltage_steps[self.voltage_step_index]
        range_multiplier = self.voltage_range_multipliers[self.voltage_range_index]
        actual_voltage_div = voltage_step * range_multiplier
        
        # Update voltage_div_base for compatibility
        self.voltage_div_base = actual_voltage_div

        print(f"🔧 VOLTAGE: Knob={value}, Step={voltage_step}V, Range={range_multiplier}x, Final={actual_voltage_div:.3f}V/div")

        # Update voltage division for ALL ENABLED/VISIBLE channels, not just trigger-selected channel
        channels_updated = []
        for ch_idx in range(4):
            # Check if channel is enabled/visible in the display
            if (hasattr(self, 'scope_display') and
                hasattr(self.scope_display, 'channel_enabled') and
                ch_idx < len(self.scope_display.channel_enabled) and
                self.scope_display.channel_enabled[ch_idx]):

                # Update this channel's voltage division
                self.channel_voltage_div[ch_idx] = actual_voltage_div

                # Update scope display voltage scale for this channel
                self.scope_display.setVoltageDiv(ch_idx, actual_voltage_div)
                channels_updated.append(ch_idx)
                print(f"🔧 VOLTAGE: Updated CH{ch_idx} voltage division to {actual_voltage_div:.6f}V")

        if channels_updated:
            print(f"🔧 VOLTAGE: Applied voltage division {actual_voltage_div:.6f}V to enabled channels: {channels_updated}")
        else:
            print("🔧 VOLTAGE: No enabled channels found - voltage division not applied")
            
        
        # Update voltage display using new formatting system
        self.updateVoltageDisplay()
        
        # Batch this update - show which channels were affected
        if channels_updated:
            channels_str = ", ".join([f"CH{ch}" for ch in channels_updated])
            self.batchUpdate('terminal', f"{channels_str} voltage division: {actual_voltage_div:.3f}V/div")
        else:
            self.batchUpdate('terminal', f"Voltage division: {actual_voltage_div:.3f}V/div (no enabled channels)")
        
        # Force display update to apply new scaling immediately
        self.scope_display.update()
        
    def onVoltageRangeIncrement(self):
        """Handle voltage division range increment (+)"""
        if self.voltage_range_index < len(self.voltage_range_multipliers) - 1:  # Max range index
            # Increment range multiplier
            self.voltage_range_index += 1
            
            # Synchronize display value with actual range
            self.voltage_knob_widget.setDisplayValue(self.voltage_range_index)
            
            # Calculate new voltage division with new range multiplier
            voltage_step = self.voltage_steps[self.voltage_step_index]
            range_multiplier = self.voltage_range_multipliers[self.voltage_range_index]
            actual_voltage_div = voltage_step * range_multiplier
            
            # Update voltage_div_base for compatibility
            self.voltage_div_base = actual_voltage_div
            
            # Update voltage division for all enabled channels
            self.updateAllChannelVoltageDivisions(actual_voltage_div)
            
            # Update display and terminal
            self.updateVoltageDisplay()
            self.batchUpdate('terminal', f"Voltage range increased (×{range_multiplier})")
            
    def onVoltageRangeDecrement(self):
        """Handle voltage division range decrement (-)"""
        if self.voltage_range_index > 0:  # Min range index 0
            # Decrement range multiplier
            self.voltage_range_index -= 1
            
            # Synchronize display value with actual range
            self.voltage_knob_widget.setDisplayValue(self.voltage_range_index)
            
            # Calculate new voltage division with new range multiplier
            voltage_step = self.voltage_steps[self.voltage_step_index]
            range_multiplier = self.voltage_range_multipliers[self.voltage_range_index]
            actual_voltage_div = voltage_step * range_multiplier
            
            # Update voltage_div_base for compatibility
            self.voltage_div_base = actual_voltage_div
            
            # Update voltage division for all enabled channels
            self.updateAllChannelVoltageDivisions(actual_voltage_div)
            
            # Update display and terminal
            self.updateVoltageDisplay()
            self.batchUpdate('terminal', f"Voltage range decreased (×{range_multiplier})")
    
    def updateAllChannelVoltageDivisions(self, voltage_div):
        """Update voltage division for all enabled channels"""
        channels_updated = []
        for ch_idx in range(4):
            # Check if channel is enabled/visible in the display
            if (hasattr(self, 'scope_display') and
                hasattr(self.scope_display, 'channel_enabled') and
                ch_idx < len(self.scope_display.channel_enabled) and
                self.scope_display.channel_enabled[ch_idx]):

                # Update this channel's voltage division
                self.channel_voltage_div[ch_idx] = voltage_div

                # Update scope display voltage scale for this channel
                self.scope_display.setVoltageDiv(ch_idx, voltage_div)
                channels_updated.append(ch_idx)
                print(f"🔧 VOLTAGE: Updated CH{ch_idx} voltage division to {voltage_div:.6f}V")

        return channels_updated
    
    def updateVoltageDisplay(self):
        """Update the voltage display label with current values"""
        voltage_step = self.voltage_steps[self.voltage_step_index]
        range_multiplier = self.voltage_range_multipliers[self.voltage_range_index]
        actual_voltage_div = voltage_step * range_multiplier
        
        # Format voltage division with appropriate units
        if actual_voltage_div >= 1.0:
            formatted_voltage_div = f"{actual_voltage_div:.1f}V"
        elif actual_voltage_div >= 0.001:
            formatted_voltage_div = f"{actual_voltage_div*1000:.0f}mV"
        else:
            formatted_voltage_div = f"{actual_voltage_div*1000000:.0f}μV"
        
        if hasattr(self, 'voltage_value_label'):
            self.voltage_value_label.setText(f"Volt div.: {formatted_voltage_div}")
            
    def getSelectedChannelIndex(self):
        """Get the currently selected channel index (0-3), returns -1 if None selected"""
        if hasattr(self, 'channel_combo'):
            channel_text = self.channel_combo.currentText()
            print(f"🔧 CHANNEL SELECTION: Current channel text: '{channel_text}'")
            if channel_text == "None":
                print(f"🔧 CHANNEL SELECTION: None selected, returning -1")
                return -1
            elif "Channel 1" in channel_text:  # UI "Channel 1" → Backend index 0 (CH1)
                print(f"🔧 CHANNEL SELECTION: UI 'Channel 1' → Backend index 0 (CH1)")
                return 0
            elif "Channel 2" in channel_text:  # UI "Channel 2" → Backend index 1 (CH2)
                print(f"🔧 CHANNEL SELECTION: UI 'Channel 2' → Backend index 1 (CH2)")
                return 1
            elif "Channel 3" in channel_text:  # UI "Channel 3" → Backend index 2 (CH3)
                print(f"🔧 CHANNEL SELECTION: UI 'Channel 3' → Backend index 2 (CH3)")
                return 2
            elif "Channel 4" in channel_text:  # UI "Channel 4" → Backend index 3 (CH4)
                print(f"🔧 CHANNEL SELECTION: UI 'Channel 4' → Backend index 3 (CH4)")
                return 3
        print(f"🔧 CHANNEL SELECTION: No channel_combo found, defaulting to None (-1)")
        return -1  # Default to None
        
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
            trigger_message = self.trigger_system.set_global_trigger_level(value)

        # Update the value display
        self.trigger_value_label.setText(f"Trigger: {value:.1f}%")

        # Batch the terminal update
        self.batchUpdate('terminal', value)

        # Print trigger status for debugging
        print(f"Trigger updated: {trigger_message}")
        
    def onTriggerEdgeChanged(self, edge_text):
        """Handle trigger edge selection change"""
        # Convert UI text to backend format
        edge_symbol = "↑" if "Rising" in edge_text else "↓"
        
        # Update trigger edge using backend trigger system
        edge_message = self.trigger_system.set_global_trigger_edge(edge_symbol)
        
        # Batch the terminal update
        self.batchUpdate('terminal', edge_text)
        
        # Print edge status for debugging
        print(f"Trigger edge updated: {edge_message}")
        
    def onTriggerModeChanged(self, mode_text):
        """Handle trigger mode selection change"""
        if mode_text == "None":
            print("🔧 TRIGGER MODE: None selected - disabling trigger")
            # Disable trigger when "None" is selected
            self.trigger_system.toggle_global_trigger(False)
            mode_message = "Trigger disabled (None mode)"
        else:
            print(f"🔧 TRIGGER MODE: {mode_text} selected")
            # Set trigger mode
            mode_message = self.trigger_system.set_global_trigger_mode(mode_text)

            # Only enable trigger if BOTH channel and mode are selected (not "None")
            current_channel = self.channel_combo.currentText()
            if current_channel != "None":
                print(f"🔧 TRIGGER: Both channel ({current_channel}) and mode ({mode_text}) selected - enabling trigger")
                self.trigger_system.toggle_global_trigger(True)
            else:
                print(f"🔧 TRIGGER: Mode selected but channel is None - trigger remains disabled")

        # Update terminal display
        self.updateTerminalDisplay()

        # Print mode status for debugging
        print(f"Trigger mode updated: {mode_message}")
        
    def onControlKnobChanged(self, value):
        """Handle control knob change"""
        self.updateKnobValueDisplay()

        # Only process if not in "none" mode
        if self.control_mode == "none":
            return  # Do nothing when in "None" mode

        # Convert knob value (-100 to +100) to appropriate position range
        if self.control_mode.startswith("cursor_"):
            # Triangle cursor modes: X1, X2, Y1, Y2, FFT
            cursor_type = self.control_mode.replace("cursor_", "").upper()

            # Map -100 to +100 to appropriate cursor position
            if cursor_type in ["X1", "X2", "FFT"]:
                # Vertical cursors (time): map to time divisions
                position = (value / 100.0) * 5.0  # -5 to +5 time divisions
                self.setTriangleCursorPosition(cursor_type, position)

            elif cursor_type in ["Y1", "Y2"]:
                # Horizontal cursors (voltage): map to voltage divisions
                position = (value / 100.0) * 5.0  # -5 to +5 voltage divisions
                self.setTriangleCursorPosition(cursor_type, position)

        # Force display update to show changes immediately
        self.scope_display.update()

    def setTriangleCursorPosition(self, cursor_type, position):
        """Set triangle cursor position and ensure it's visible"""
        # Access the triangle cursor system through the PyQtGraph display
        if hasattr(self.scope_display, 'cursors') and cursor_type in self.scope_display.cursors:
            cursor = self.scope_display.cursors[cursor_type]

            # Set cursor position
            cursor.setPos(position)

            # Ensure cursor is visible
            if not cursor.isVisible():
                cursor.setVisible(True)
                # Also update the triangle control panel checkbox
                if hasattr(self.scope_display, 'triangle_control_panel'):
                    triangle_panel = self.scope_display.triangle_control_panel
                    if hasattr(triangle_panel, 'cursor_checkboxes') and cursor_type in triangle_panel.cursor_checkboxes:
                        checkbox = triangle_panel.cursor_checkboxes[cursor_type]
                        checkbox.blockSignals(True)
                        checkbox.setChecked(True)
                        checkbox.blockSignals(False)
                        triangle_panel.cursor_states[cursor_type] = True
                        print(f"🎯 CONSOLE A: Enabled {cursor_type} cursor via knob control")

            print(f"🎯 CONSOLE A: Set {cursor_type} cursor position to {position:.2f}")
        else:
            print(f"⚠️ CONSOLE A: Cursor {cursor_type} not found in triangle system")

    def ensureTriangleCursorVisible(self, cursor_type):
        """Ensure the selected triangle cursor is visible when selected in Console A"""
        if hasattr(self.scope_display, 'cursors') and cursor_type in self.scope_display.cursors:
            cursor = self.scope_display.cursors[cursor_type]

            # Make cursor visible if it's not already
            if not cursor.isVisible():
                cursor.setVisible(True)

                # Update the triangle control panel checkbox
                if hasattr(self.scope_display, 'triangle_control_panel'):
                    triangle_panel = self.scope_display.triangle_control_panel
                    if hasattr(triangle_panel, 'cursor_checkboxes') and cursor_type in triangle_panel.cursor_checkboxes:
                        checkbox = triangle_panel.cursor_checkboxes[cursor_type]
                        checkbox.blockSignals(True)
                        checkbox.setChecked(True)
                        checkbox.blockSignals(False)
                        triangle_panel.cursor_states[cursor_type] = True
                        print(f"🎯 CONSOLE A: Auto-enabled {cursor_type} cursor when selected")

            print(f"🎯 CONSOLE A: Selected {cursor_type} cursor for control")
        else:
            print(f"⚠️ CONSOLE A: Cursor {cursor_type} not found in triangle system")
        
    def onModeDropdownChanged(self, mode_text):
        """Handle mode dropdown change"""
        # Update control mode
        self.control_mode = mode_text.lower().replace(" ", "_")

        # Update target dropdown based on mode
        if self.control_mode == "none":
            # None mode - no target needed
            self.target_dropdown.clear()
            self.target_dropdown.addItems(["No Target"])
            self.target_dropdown.setEnabled(False)
        elif self.control_mode.startswith("cursor_"):
            # Triangle cursor modes don't need target channel selection
            self.target_dropdown.clear()
            self.target_dropdown.addItems(["Triangle Cursors"])
            self.target_dropdown.setEnabled(False)  # Disable since not needed

        self.updateKnobValueDisplay()

        # When selecting a triangle cursor mode, ensure the cursor is visible
        if self.control_mode.startswith("cursor_"):
            cursor_type = self.control_mode.replace("cursor_", "").upper()
            self.ensureTriangleCursorVisible(cursor_type)
        
    def onTargetDropdownChanged(self, target_text):
        """Handle SCP target dropdown changes"""
        # Load saved position for this target if available
        mode_text = self.mode_dropdown.currentText()
        if hasattr(self, 'saved_positions') and target_text in self.saved_positions:
            if mode_text in self.saved_positions[target_text]:
                saved_value = self.saved_positions[target_text][mode_text]
                self.control_knob_widget.setValue(saved_value)
        
        self.updateKnobValueDisplay()
        
    def onChannelChanged(self, channel):
        """Handle channel selection changes"""
        print(f"Channel changed to: {channel}")

        # Update channel enable states based on selection
        channel_idx = self.getSelectedChannelIndex()

        if channel_idx == -1:  # "None" selected
            print("🔧 TRIGGER: None channel selected - disabling trigger")
            # Disable trigger when no specific channel is selected
            self.trigger_system.toggle_global_trigger(False)
            print("🔧 TRIGGER: Disabled due to None channel selection")
        else:
            print(f"🔧 TRIGGER: Channel {channel_idx+1} selected as trigger source")
            # Set trigger source to selected channel
            trigger_source_message = self.trigger_system.set_trigger_source(channel_idx)
            print(f"Trigger source updated: {trigger_source_message}")

            # Only enable trigger if BOTH channel and mode are selected (not "None")
            current_mode = self.mode_combo.currentText()
            if current_mode != "None":
                print(f"🔧 TRIGGER: Both channel ({channel}) and mode ({current_mode}) selected - enabling trigger")
                self.trigger_system.toggle_global_trigger(True)
            else:
                print(f"🔧 TRIGGER: Channel selected but mode is None - trigger remains disabled")

        # IMPORTANT: Trigger channel selection does NOT affect channel visibility
        # Channel visibility is controlled independently by the channel toggle buttons
        print("🔧 DISPLAY: Trigger channel selection does not affect channel visibility - controlled by channel buttons")

    def onChannelToggleButtonChanged(self, channel_idx, checked):
        """Handle channel toggle button changes and synchronize with corner controls"""
        print(f"🔘 CHANNEL BUTTON: CH{channel_idx+1} toggle button changed to {'ON' if checked else 'OFF'}")

        # Update display channel enabled state
        self.scope_display.setChannelEnabled(channel_idx, checked)

        # Synchronize with corner controls (the channel buttons in the display corner)
        if hasattr(self.scope_display, 'corner_controls'):
            self.scope_display.corner_controls['channel_toggles'][channel_idx] = checked
            print(f"🔘 CORNER CONTROL: CH{channel_idx+1} corner control synchronized to {'ON' if checked else 'OFF'}")

        # Force display update to reflect the change
        self.scope_display.update()

        print(f"🔘 CHANNEL: CH{channel_idx+1} is now {'visible' if checked else 'hidden'} in the plot")

    def onCornerControlChanged(self, channel_idx, enabled):
        """Handle corner control changes and synchronize with main channel toggle buttons"""
        print(f"🔘 CORNER CONTROL: CH{channel_idx+1} corner control changed to {'ON' if enabled else 'OFF'}")

        # Synchronize with main channel toggle buttons
        if hasattr(self, 'channel_toggle_buttons') and channel_idx < len(self.channel_toggle_buttons):
            # Temporarily disconnect the signal to prevent loops
            button = self.channel_toggle_buttons[channel_idx]
            button.blockSignals(True)
            button.setChecked(enabled)
            button.blockSignals(False)
            print(f"🔘 MAIN BUTTON: CH{channel_idx+1} main toggle button synchronized to {'ON' if enabled else 'OFF'}")

        print(f"🔘 SYNC: CH{channel_idx+1} corner control and main button are now synchronized")

        # Update terminal display to reflect channel change
        self.updateTerminalDisplay()
        


    def enableMultiChannelView(self, enable_all=True):
        """Enable multi-channel view mode"""
        if enable_all:
            # Enable all channels for multi-channel view
            for i in range(4):
                self.scope_display.setChannelEnabled(i, True)
        else:
            # Single channel mode based on current selection
            channel_idx = self.getSelectedChannelIndex()
            for i in range(4):
                self.scope_display.setChannelEnabled(i, i == channel_idx)
        
    def onActionDropdownChanged(self, action_text):
        """Handle SCP action dropdown changes with cursor system integration"""
        if action_text == "Save":
            # Save current control knob position
            mode_text = self.mode_dropdown.currentText()
            target_text = self.target_dropdown.currentText()
            current_value = self.control_knob_widget.getValue()
            
            if hasattr(self, 'saved_positions'):
                if target_text not in self.saved_positions:
                    self.saved_positions[target_text] = {}
                self.saved_positions[target_text][mode_text] = current_value
            
            # Save cursor configuration in display
            self.scope_display.saveCursorConfiguration()
            print(f"Saved cursor configuration for {target_text} - {mode_text}")
            
        elif action_text == "Reset":
            # Reset control knob to center position
            self.control_knob_widget.setValue(0)
            self.updateKnobValueDisplay()
            
            # Reset all cursors in display
            self.scope_display.resetCursors()
            print("Reset all cursors and control positions to default")
        
        # Reset dropdown to avoid re-triggering
        self.action_dropdown.setCurrentText("Reset")
        
    def processCommand(self):
        """Process command from terminal input"""
        command = self.command_input.text().strip().lower()
        if command:
            print(f"Command entered: {command}")
            
            # Process special commands
            if command == "config":
                self.openConfigurationDialog()
            elif command == "reload" or command == "reload config":
                print("🔄 Manual configuration reload requested...")
                success = self.forceConfigurationReload()
                if success:
                    print("✅ Configuration reloaded successfully")
                else:
                    print("❌ Configuration reload failed")
            elif command == "multichannel":
                self.enableMultiChannelView(enable_all=True)
                print("Multi-channel view enabled")
            elif command == "singlechannel":
                self.enableMultiChannelView(enable_all=False)
                print("Single-channel view enabled")
            elif command == "trigger enable":
                self.trigger_system.toggle_global_trigger(True)
                print("Global trigger enabled")
            elif command == "trigger disable":
                self.trigger_system.toggle_global_trigger(False)
                print("Global trigger disabled")
            elif command == "help":
                print("Available commands: config, reload, multichannel, singlechannel, trigger enable, trigger disable, help")
            else:
                print(f"Unknown command: {command}")
                
            self.command_input.clear()
            self.updateTerminalDisplay()
            
    def openConfigurationDialog(self):
        """Open the configuration dialog"""
        print("🔧 CONFIGURATION: openConfigurationDialog method called")
        try:
            print("🔧 CONFIGURATION: Creating ConfigurationDialog instance...")
            from channel_config_dialog import ConfigurationDialog
            from PyQt5.QtWidgets import QDialog
            
            dialog = ConfigurationDialog(parent=self)
            print("🔧 CONFIGURATION: Dialog created, connecting signals...")
            
            # Connect dialog signals to backend activation
            dialog.backendActivationRequested.connect(self.onBackendActivationRequested)
            dialog.configurationChanged.connect(self.onConfigurationChanged)
            
            result = dialog.exec_()
            print(f"🔧 Dialog result: {result} (Accepted={QDialog.Accepted})")
            
            if result == QDialog.Accepted:
                print("✅ Configuration dialog completed - backend activation may have been triggered")
            else:
                print("❌ Configuration dialog was cancelled")
                
        except Exception as e:
            import traceback
            print(f"❌ Error in configuration dialog: {e}")
            traceback.print_exc()
    
    def onConfigurationChanged(self):
        """Handle configuration changes from the dialog (immediate reload)"""
        print("🔄 Configuration changed signal received - reloading immediately...")
        print("🔧 BACKEND UPDATE: Configuration change detected, applying to backend...")
        try:
            # Reload configuration from config manager
            self.config_manager.reload()
            
            # CRITICAL FIX: Reactivate backend with new configuration
            config = self.config_manager.get_config()
            # OSCILOSCOPEV3 Backend auto-activates on initialization
            self.backend_manager.reload_config()  # Reload configuration
            success, message = True, "OSCILOSCOPEV3 Backend active"
            if success:
                print(f"✅ Backend reactivated with new configuration: {message}")
                
                # Connect backend to display
                self.connectBackendToDisplay()
                
                # Update terminal display
                self.updateTerminalDisplay()
                
                # Force immediate display update
                QTimer.singleShot(100, self.updateDisplayWithBackendData)
                print("🔧 BACKEND UPDATE: Backend reactivated and display refreshed")
            else:
                print(f"❌ Failed to reactivate backend: {message}")
        except Exception as e:
            import traceback
            print(f"❌ Error auto-reloading configuration: {e}")
            traceback.print_exc()
    
    def onBackendActivationRequested(self, config_data):
        """Handle backend activation request from configuration dialog"""
        print("🚀 BACKEND ACTIVATION: Request received from configuration dialog")
        try:
            # Activate backend with the provided configuration
            # OSCILOSCOPEV3 Backend auto-activates on initialization
            self.backend_manager.reload_config()  # Reload configuration
            success, message = True, "OSCILOSCOPEV3 Backend active"
            
            if success:
                print(f"✅ BACKEND ACTIVATION: {message}")
                
                # Update display to show backend data
                self.connectBackendToDisplay()
                
                # Force immediate update
                QTimer.singleShot(100, self.updateDisplayWithBackendData)
                print("🔧 DISPLAY: Connected to backend data source")
                
            else:
                print(f"❌ BACKEND ACTIVATION FAILED: {message}")
                
        except Exception as e:
            print(f"❌ BACKEND ACTIVATION ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    def connectBackendToDisplay(self):
        """Connect backend data source to PyQtGraph display with signal-slot pipeline"""
        try:
            print("🔗 CONNECTING: Backend data to PyQtGraph display")
            
            if hasattr(self.scope_display, 'data_source_manager'):
                # Replace the demo data source with backend data source
                self.scope_display.data_source_manager = self.backend_manager
                self.scope_display.backend_enabled = True
                print("✅ CONNECTED: Backend data source linked to display")
                
                # CRITICAL: Connect signal-slot pipeline for real-time updates
                if hasattr(self.backend_manager, 'data_updated') and hasattr(self.scope_display, 'onBackendDataUpdated'):
                    # Disconnect any existing connections first
                    try:
                        self.backend_manager.data_updated.disconnect()
                    except TypeError:
                        pass  # No existing connections
                    
                    # Connect the signal to the slot
                    self.backend_manager.data_updated.connect(self.scope_display.onBackendDataUpdated)
                    print("📡 SIGNAL PIPELINE: Connected backend dataUpdated signal to display slot")

                    # Connect signal to main window for math calculations
                    self.backend_manager.data_updated.connect(self.onBackendDataUpdated)
                    print("📡 SIGNAL PIPELINE: Connected backend dataUpdated signal to main window")
                else:
                    print("⚠️ WARNING: Signal-slot pipeline not available (missing signal or slot methods)")
                    
            else:
                print("⚠️ WARNING: Display does not have data_source_manager attribute")
                
        except Exception as e:
            print(f"❌ CONNECTION ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    def updateDisplayWithBackendData(self):
        """Force immediate display update using backend data with manual trigger"""
        try:
            print("🔄 UPDATING: Display with backend data via manual trigger")
            
            # Use the new manual trigger method for immediate update
            if hasattr(self.backend_manager, 'trigger_immediate_update'):
                self.backend_manager.trigger_immediate_update()
                print("✅ MANUAL TRIGGER: Backend forced immediate data update and signal emission")
            else:
                # Fallback to old method
                print("🔄 FALLBACK: Using legacy update method")
                display_data = self.backend_manager.get_display_data()
                
                if 'error' not in display_data:
                    print(f"✅ BACKEND DATA: Retrieved data for {len(display_data.get('channels', {}))} channels")
                    
                    # Update display with backend data
                    if hasattr(self.scope_display, 'updateWaveformData'):
                        self.scope_display.updateWaveformData()
                        print("✅ DISPLAY: Waveform data updated")
                else:
                    print(f"⚠️ BACKEND DATA ERROR: {display_data['error']}")
                
        except Exception as e:
            print(f"❌ DISPLAY UPDATE ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    def getConfigFileModificationTime(self):
        """Get the modification time of the configuration file"""
        try:
            if os.path.exists(self.config_file_path):
                return os.path.getmtime(self.config_file_path)
            return 0
        except Exception as e:
            print(f"Error getting config file modification time: {e}")
            return 0
    
    def checkConfigurationFileChanges(self):
        """Check if configuration file has been modified and reload if needed"""
        try:
            current_modified = self.getConfigFileModificationTime()
            
            # If file has been modified since last check
            if current_modified > self.last_config_modified and current_modified > 0:
                print("� Configuration file has been modified - reloading...")
                self.reloadConfiguration()
                self.last_config_modified = current_modified
                
        except Exception as e:
            print(f"Error checking configuration file changes: {e}")
    
    def reloadConfiguration(self):
        """Reload configuration from file and apply changes"""
        try:
            print("🔄 Reloading configuration from file...")
            
            # Reload configuration using the config manager
            self.config_manager.reload()
            config = self.config_manager.get_config()
            
            if not config:
                print("❌ Failed to reload configuration")
                return False
            
            print(f"✅ Configuration reloaded")
            
            # Apply the reloaded configuration to data source manager
            self.applyConfigurationToDataSource()
            
            # Connect backend to display
            self.connectBackendToDisplay()
            
            # Update display with new data sources
            self.updateDisplayWithBackendData()
            
            # Update terminal display to reflect changes
            self.updateTerminalDisplay()
            
            print("✅ Configuration reload completed successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error reloading configuration: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def forceConfigurationReload(self):
        """Force an immediate configuration reload (for manual triggers)"""
        print("🔄 Force reloading configuration...")
        success = self.reloadConfiguration()
        if success:
            print("✅ Force reload successful")
        else:
            print("❌ Force reload failed")
        return success
    
    def startBackendDataUpdates(self):
        """Start timer for backend data updates"""
        if not hasattr(self, 'data_update_timer'):
            self.data_update_timer = QTimer()
            print("Created data_update_timer")
        if not self.data_update_timer.isActive():
            # ANTI-FLICKERING: 30 FPS synchronized with master timer
            self.data_update_timer.start(self.MASTER_UPDATE_INTERVAL)  # 30 FPS to match master
            print(f"Started synchronized backend data updates at 30 FPS ({self.MASTER_UPDATE_INTERVAL}ms)")
    
    def stopBackendDataUpdates(self):
        """Stop timer for backend data updates"""
        if hasattr(self, 'data_update_timer') and self.data_update_timer.isActive():
            self.data_update_timer.stop()
            print("Stopped backend data updates")
    
    def loadPerChannelConfiguration(self):
        """Load and apply per-channel configuration (v3.0 format)"""
        try:
            print("🔄 Loading per-channel configuration from config manager...")
            
            # Use config manager for authoritative config data
            config = self.config_manager.get_config()
            
            # Check if this is v3.0 per-channel configuration
            if config.get("version") == "3.0" and "channels" in config:
                print("Loading per-channel configuration (v3.0)")
                
                # Initialize channel_enabled if it doesn't exist
                if not hasattr(self, 'channel_enabled'):
                    self.channel_enabled = [False, False, False, False]
                
                # CRITICAL FIX: Check if backend is already configured and channels synchronized
                backend_already_configured = (hasattr(self, 'backend_manager') and 
                                            self.backend_manager and 
                                            hasattr(self.backend_manager, 'file_readers') and 
                                            len(self.backend_manager.file_readers) > 0)
                
                # Additional checks for backend activity
                backend_has_data_sources = (backend_already_configured and 
                                          any(reader.is_open for reader in self.backend_manager.file_readers.values()))
                
                print(f"🔧 BACKEND CHECK: backend_manager exists: {hasattr(self, 'backend_manager')}")
                print(f"🔧 BACKEND CHECK: has file_readers: {hasattr(self.backend_manager, 'file_readers') if hasattr(self, 'backend_manager') else False}")
                print(f"🔧 BACKEND CHECK: file_readers count: {len(self.backend_manager.file_readers) if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'file_readers') else 0}")
                print(f"🔧 BACKEND CHECK: backend_already_configured: {backend_already_configured}")
                print(f"🔧 BACKEND CHECK: backend_has_data_sources: {backend_has_data_sources}")
                
                # Use the more comprehensive check
                backend_already_configured = backend_has_data_sources
                
                if backend_already_configured:
                    print("🔧 Backend already configured, preserving existing channel states")
                    # Don't reset channels - backend sync already set them correctly
                else:
                    print("🔧 Backend not configured, checking current channel states...")
                    # CRITICAL FIX: Check if any channels are currently enabled before resetting
                    currently_enabled_channels = [i for i in range(4) if self.channel_enabled[i]]
                    print(f"🔧 Currently enabled channels: {currently_enabled_channels}")
                    
                    if currently_enabled_channels:
                        print("🔧 Channels are currently enabled, checking if they have active data...")
                        # Check if channels have active data flow
                        active_channels = []
                        for ch in currently_enabled_channels:
                            if (hasattr(self, 'scope_display') and 
                                hasattr(self.scope_display, 'channel_enabled') and 
                                self.scope_display.channel_enabled[ch]):
                                active_channels.append(ch)
                        
                        print(f"🔧 Active channels with data: {active_channels}")
                        
                        if active_channels:
                            print("🔧 PRESERVING active channels - skipping reset")
                            # Skip the reset if we have active channels
                        else:
                            print("🔧 No active data found, proceeding with reset")
                            # Disable all channels initially
                            for ch in range(4):
                                self.channel_enabled[ch] = False
                                self.scope_display.setChannelEnabled(ch, False)
                    else:
                        print("🔧 No channels currently enabled, proceeding with reset")
                        # Disable all channels initially
                        for ch in range(4):
                            self.channel_enabled[ch] = False
                            self.scope_display.setChannelEnabled(ch, False)
                
                # Process each channel configuration
                for ch in range(4):
                    # CRITICAL FIX: Skip processing if backend is already configured
                    if backend_already_configured:
                        print(f"🔧 CH{ch+1}: Backend already configured, skipping redundant processing")
                        continue
                        
                    channel_config = self.config_manager.get_channel(ch)
                    if channel_config:
                        source_type = channel_config.get("source_type", "unassigned")
                        
                        print(f"🔧 Processing CH{ch+1}: source_type={source_type}")
                        
                        if source_type.lower() == "com_port" or source_type.lower() == "comport":
                            com_port = channel_config.get("com_port")
                            if com_port:
                                print(f"CH{ch+1}: Assigned to COM port {com_port}")
                                self.channel_enabled[ch] = True
                                self.scope_display.setChannelEnabled(ch, True)
                                # Set data source manager for this channel
                                # Connect COM port to backend channel manager
                                if self.backend_manager and hasattr(self.backend_manager, 'channel_manager'):
                                    success = self.backend_manager.channel_manager.assign_source_to_channel(ch, 'COMPort', com_port)
                                else:
                                    success = False
                                print(f"🔧 COM assignment result for CH{ch+1}: {success}")
                                if not success:
                                    print(f"❌ Failed to assign COM port {com_port} to CH{ch+1}")
                                    self.channel_enabled[ch] = False
                                    self.scope_display.setChannelEnabled(ch, False)
                                # else:
                                #     print(f"⚠️ No data source manager available for CH{ch+1}")
                                
                                # Update UI state
                                self.config_manager.set_channel_enabled(ch, True)
                                
                                # Force data refresh
                                if self.channel_enabled[ch]:
                                    QTimer.singleShot(200, lambda ch_idx=ch: self.force_channel_data_refresh(ch_idx))
                        
                        elif source_type.lower() == "file":
                            file_path = channel_config.get("file_path")
                            if file_path and os.path.exists(file_path):
                                sampling_rate = int(channel_config.get("sampling_rate", 1000000))
                                data_format = channel_config.get("data_format", "int16")
                                bit_depth = channel_config.get("bit_depth", "8-bit")
                                
                                # Convert UI data format to backend format based on bit depth
                                backend_format = "int16"  # Default
                                
                                if "8" in bit_depth:
                                    if data_format == "Offset Binary":
                                        backend_format = "uint8"  # 8-bit offset binary is unsigned
                                    elif data_format == "2's Complement":
                                        backend_format = "int8"
                                    elif data_format == "Unsigned":
                                        backend_format = "uint8"
                                    else:
                                        backend_format = "uint8"  # Default for 8-bit
                                elif "16" in bit_depth:
                                    if data_format == "Offset Binary":
                                        backend_format = "int16"
                                    elif data_format == "2's Complement":
                                        backend_format = "int16"
                                    elif data_format == "Unsigned":
                                        backend_format = "uint16"
                                    else:
                                        backend_format = "int16"  # Default for 16-bit
                                else:
                                    backend_format = "int16"  # Default fallback
                                
                                print(f"CH{ch+1}: Assigned to file {file_path} (format: {data_format} -> {backend_format}, rate: {sampling_rate})")
                                self.channel_enabled[ch] = True
                                self.scope_display.setChannelEnabled(ch, True)
                                # Set data source manager for this channel
                                # Connect file source to backend channel manager
                                if self.backend_manager and hasattr(self.backend_manager, 'channel_manager'):
                                    success = self.backend_manager.channel_manager.assign_source_to_channel(ch, 'File', file_path, sampling_rate, backend_format)
                                else:
                                    success = False
                                print(f"🔧 File assignment result for CH{ch+1}: {success}")
                                if not success:
                                    print(f"❌ Failed to assign file {file_path} to CH{ch+1}")
                                    self.channel_enabled[ch] = False
                                    self.scope_display.setChannelEnabled(ch, False)
                                # else:
                                #     print(f"⚠️ No data source manager available for CH{ch+1}")
                                
                                # Update UI state
                                self.config_manager.set_channel_enabled(ch, True)
                                
                                # Force data refresh
                                if self.channel_enabled[ch]:
                                    QTimer.singleShot(200, lambda ch_idx=ch: self.force_channel_data_refresh(ch_idx))
                            else:
                                if file_path:
                                    print(f"❌ CH{ch+1}: File source specified but file not found: {file_path}")
                                else:
                                    print(f"❌ CH{ch+1}: File source specified but no file path found")
                        
                        else:  # unassigned
                            print(f"CH{ch+1}: Unassigned")
                            self.channel_enabled[ch] = False
                            self.scope_display.setChannelEnabled(ch, False)
                            # Set data source manager to unassigned for this channel
                            # Unassign channel from backend
                            if self.backend_manager and hasattr(self.backend_manager, 'channel_manager'):
                                self.backend_manager.channel_manager.assign_source_to_channel(ch, 'Unassigned')
                            print(f"🔧 Channel {ch+1} set to unassigned (backend removed)")
                            # print(f"🔧 CH{ch+1} set to unassigned in data source manager")
                    else:
                        print(f"CH{ch+1}: No configuration found, defaulting to unassigned")
                        self.channel_enabled[ch] = False
                        self.scope_display.setChannelEnabled(ch, False)
                        # Set data source manager to unassigned for this channel
                        # Backend data_source_manager removed
                        # if self.data_source_manager:
                        #     self.data_source_manager.set_channel_source_to_unassigned(ch)
                        print(f"🔧 Channel {ch+1} set to unassigned (backend removed)")
                        # print(f"🔧 CH{ch+1} defaulted to unassigned in data source manager")
                
                # Save updated configuration
                self.config_manager.save()
                
                # Start backend data updates if any channels are assigned
                any_assigned = any(self.channel_enabled)
                if any_assigned:
                    self.startBackendDataUpdates()
                    print("Started backend data updates for assigned channels")
                    # Stop demo timer when real channels are assigned
                    if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'timer'):
                        if self.scope_display.timer.isActive():
                            self.scope_display.timer.stop()
                            print("🛑 Stopped demo animation timer (real data active)")
                    
                    # Force immediate display update
                    QTimer.singleShot(500, self.updateDisplayWithBackendData)
                else:
                    print("No channels assigned - no waveforms will be displayed")
                    # ANTI-FLICKERING: Start 30 FPS demo timer only if no channels assigned
                    if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'timer'):
                        if not self.scope_display.timer.isActive():
                            self.scope_display.timer.start(33)  # 30 FPS
                            print("▶️ Started 30 FPS demo animation timer (no assignments)")
                
                return True
            else:
                print("❌ Configuration is not v3.0 format or missing channels section")
            
            return False
            
        except Exception as e:
            print(f"❌ Error loading per-channel configuration: {e}")
            import traceback
            traceback.print_exc()
            return False

    def force_channel_data_refresh(self, channel_idx):
        """Force immediate data refresh for a specific channel"""
        try:
            print(f"🔄 FORCING data refresh for CH{channel_idx+1}")
            if hasattr(self, 'scope_display'):
                # Check display type and use appropriate refresh method
                display_type = type(self.scope_display).__name__
                print(f"🖥️ Display type: {display_type}")
                
                if hasattr(self.scope_display, 'updateWaveformData'):
                    # PyQtGraph display - use updateWaveformData()
                    print(f"🚀 Using updateWaveformData() for PyQtGraph display")
                    self.scope_display.updateWaveformData()
                elif hasattr(self.scope_display, 'generateChannelWaveformsFromBackend'):
                    # Regular display with backend method
                    print(f"🔧 Using generateChannelWaveformsFromBackend() for regular display")
                    self.scope_display.generateChannelWaveformsFromBackend()
                elif hasattr(self.scope_display, 'generateChannelWaveforms'):
                    # Fallback to general waveform generation
                    print(f"📊 Using generateChannelWaveforms() as fallback")
                    self.scope_display.generateChannelWaveforms()
                else:
                    print(f"⚠️ No waveform generation method available on display object")
                    return
                    
                # Force display update
                self.scope_display.update()
                print(f"✅ Forced refresh completed for CH{channel_idx+1}")
        except Exception as e:
            print(f"❌ Error forcing data refresh for CH{channel_idx+1}: {e}")

    def applyConfigurationToDataSource(self):
        """Apply current configuration to data source manager"""
        try:
            print("🔧 Applying configuration to data source...")
            
            # First try to load per-channel configuration (v2.0)
            if self.loadPerChannelConfiguration():
                print("✅ Per-channel configuration (v2.0) applied successfully")
                return
            
            # Fallback to legacy configuration format
            config = self.config_manager.get_config()
            if not config:
                print("⚠️ No configuration found, using demo mode")
                return
            
            print(f"📋 Configuration: {config}")
            
            # Check if this is the new per-channel format
            if config.get("version") == "3.0" and "channels" in config:
                print("🔄 Processing v3.0 per-channel configuration...")
                
                # Stop any existing data updates
                self.stopBackendDataUpdates()
                
                # Apply configuration for each channel
                for ch in range(4):
                    channel_key = f"channel_{ch}"
                    if channel_key in config["channels"]:
                        channel_config = config["channels"][channel_key]
                        source_type = channel_config.get("source_type", "unassigned")
                        
                        print(f"📡 CH{ch+1}: {source_type}")
                        
                        if source_type == "file":
                            file_path = channel_config.get("file_path", "")
                            if file_path:
                                sampling_rate = channel_config.get("sampling_rate", 1000000)
                                data_format = channel_config.get("data_format", "int16")
                                
                                print(f"📁 Loading file for CH{ch+1}: {file_path}")
                                # Convert UI data format to backend format based on bit depth
                                bit_depth = channel_config.get("bit_depth", "8-bit")
                                backend_format = "int16"  # Default
                                
                                if "8" in bit_depth:
                                    if data_format == "Offset Binary":
                                        backend_format = "uint8"  # 8-bit offset binary is unsigned
                                    elif data_format == "2's Complement":
                                        backend_format = "int8"
                                    elif data_format == "Unsigned":
                                        backend_format = "uint8"
                                    else:
                                        backend_format = "uint8"  # Default for 8-bit
                                elif "16" in bit_depth:
                                    if data_format == "Offset Binary":
                                        backend_format = "int16"
                                    elif data_format == "2's Complement":
                                        backend_format = "int16"
                                    elif data_format == "Unsigned":
                                        backend_format = "uint16"
                                    else:
                                        backend_format = "int16"  # Default for 16-bit
                                else:
                                    backend_format = "int16"  # Default fallback
                                
                                # Backend data_source_manager removed
                                # success = self.data_source_manager.set_channel_source_to_file(
                                #     ch, file_path, sampling_rate, backend_format
                                # )
                                success = False  # Temporary fallback
                                
                                if success:
                                    print(f"✅ CH{ch+1} file loaded successfully")
                                    self.channel_enabled[ch] = True  # Enable channel in UI
                                else:
                                    print(f"❌ CH{ch+1} file loading failed")
                                    self.channel_enabled[ch] = False
                        
                        elif source_type == "com_port":
                            com_port = channel_config.get("com_port", "")
                            if com_port:
                                print(f"🔌 Setting up COM port for CH{ch+1}: {com_port}")
                                # Backend data_source_manager removed
                                # success = self.data_source_manager.set_channel_source_to_comport(ch, com_port)
                                success = False  # Temporary fallback
                                
                                if success:
                                    print(f"✅ CH{ch+1} COM port connected successfully")
                                    self.channel_enabled[ch] = True  # Enable channel in UI
                                else:
                                    print(f"❌ CH{ch+1} COM port connection failed")
                                    self.channel_enabled[ch] = False
                        
                        else:  # unassigned
                            print(f"⚪ CH{ch+1} has no data source assigned")
                            # Backend data_source_manager removed
                            # self.data_source_manager.set_channel_source_to_unassigned(ch)
                            self.channel_enabled[ch] = False  # Disable channel in UI
                
                # Start backend data updates if any channels have real data sources
                self.startBackendDataUpdates()
                
                # Force immediate display update
                QTimer.singleShot(100, self.updateDisplayWithBackendData)
                return
            
            # Legacy configuration format handling
            source_mode = self.config.get('source_mode', 'demo')
            
            # Stop any existing data updates
            self.stopBackendDataUpdates()
            
            if source_mode == 'file':
                # File source mode
                file_path = self.config.get('file_path', '')
                if file_path and len(file_path) > 0:
                    sampling_rate = int(self.config.get('sampling_rate', 1000))
                    bit_depth = self.config.get('bit_depth', '16-bit')
                    data_format = self.config.get('data_format', 'Signed')
                    
                    # Convert bit depth to format - FIXED for your config
                    if '8' in bit_depth:
                        format_type = 'int8'  # Your config: 8-bit Offset Binary
                    elif '16' in bit_depth:
                        format_type = 'int16'  # Your config: 16-bit Offset Binary
                    elif '32' in bit_depth:
                        format_type = 'int32'
                    else:
                        format_type = 'int16'  # Default
                    
                    print(f"📁 LOADING FILE: {file_path} with {format_type} at {sampling_rate}Hz")
                    # For legacy config, set file to all 4 channels
                    success = True
                    for ch in range(4):
                        # Backend data_source_manager removed
                        # ch_success = self.data_source_manager.set_channel_source_to_file(
                        #     ch, file_path, sampling_rate, format_type
                        # )
                        ch_success = False  # Temporary fallback
                        if ch_success:
                            self.channel_enabled[ch] = True
                        else:
                            self.channel_enabled[ch] = False
                            success = False
                    
                    if success:
                        print(f"✅ SUCCESS: File loaded - {file_path}")
                        print(f"🔄 Starting data updates...")
                        self.startBackendDataUpdates()
                        # FORCE immediate display update
                        QTimer.singleShot(100, self.updateDisplayWithBackendData)
                    else:
                        print(f"❌ FAILED to load file: {file_path}")
                        # Fallback to test waveforms
                        self.scope_display.generateChannelWaveforms()
                        
            elif source_mode == 'com_port':
                # COM port source mode with file fallback
                com_port = self.config.get('com_port', '')
                com_port_available = com_port and com_port != 'COM PORT NOT SELECTED'
                
                if com_port_available:
                    baud_rate = 115200  # Default baud rate
                    # For legacy config, assign COM port to all 4 channels  
                    success = True
                    for ch in range(4):
                        ch_success = self.backend_manager.channel_manager.assign_source_to_channel(ch, 'COMPort', com_port, baud_rate)
                        if ch_success:
                            self.channel_enabled[ch] = True
                        else:
                            self.channel_enabled[ch] = False
                            success = False
                    
                    if success:
                        print(f"✅ Connected to COM port: {com_port}")
                        self.startBackendDataUpdates()
                        return  # Successfully using COM port
                    else:
                        print(f"❌ Failed to connect to COM port: {com_port}")
                
                # COM port not selected or failed - try file fallback
                file_path = self.config.get('file_path', '')
                if file_path and len(file_path) > 0:
                    print(f"🔄 COM port not available, falling back to file: {file_path}")
                    sampling_rate = int(self.config.get('sampling_rate', 1000))
                    bit_depth = self.config.get('bit_depth', '16-bit')
                    
                    # Fix bit depth format mapping - check for exact match first
                    if bit_depth == '8-bit':
                        format_type = 'int8'
                    elif bit_depth == '16-bit':
                        format_type = 'int16'
                    elif bit_depth == '32-bit':
                        format_type = 'int32'
                    else:
                        format_type = 'int16'  # Default
                    
                    print(f"LOADING FILE: {file_path} with {format_type} at {sampling_rate}Hz")
                    # For legacy config fallback, set file to all 4 channels
                    success = True
                    for ch in range(4):
                        # Backend data_source_manager removed
                        # ch_success = self.data_source_manager.set_channel_source_to_file(
                        #     ch, file_path, sampling_rate, format_type
                        # )
                        ch_success = False  # Temporary fallback
                        if ch_success:
                            self.channel_enabled[ch] = True
                        else:
                            self.channel_enabled[ch] = False
                            success = False
                    
                    if success:
                        print(f"✅ SUCCESS: File loaded as fallback - {file_path}")
                        self.startBackendDataUpdates()
                        # FORCE immediate display update
                        QTimer.singleShot(100, self.updateDisplayWithBackendData)
                        return  # Successfully using file
                    else:
                        print(f"❌ FAILED to load fallback file: {file_path}")
                
                # Both COM port and file failed - no real data available
                print("❌ No COM port or file available - cannot load real data")
                print("📋 Please configure a valid COM port or file path in settings")
                    
            else:
                # Demo mode (no real data)
                print("⚠️  Warning: No real data source configured - check your settings")
                print("📋 Use 'config' command to set up COM port or file data source")
                
        except Exception as e:
            print(f"Error applying configuration to data source: {e}")
        
    def updateKnobValueDisplay(self):
        """Update the knob value display"""
        # Safety check: ensure UI widgets exist before accessing them
        if not hasattr(self, 'control_knob_widget') or not hasattr(self, 'mode_dropdown') or not hasattr(self, 'knob_value_label'):
            return
            
        value = self.control_knob_widget.getValue()
        mode_text = self.mode_dropdown.currentText()

        # Handle different control modes
        if self.control_mode == "none":
            self.knob_value_label.setText("None: No Control")
        elif self.control_mode.startswith("cursor_"):
            # Show position in divisions for cursor modes
            position = (value / 100.0) * 5.0  # Convert to divisions
            self.knob_value_label.setText(f"{mode_text}: {position:.2f} div")
        else:
            self.knob_value_label.setText(f"{mode_text}: {value:.1f}")
    
    def initializeTriggerSystem(self):
        """Initialize trigger system with proper default settings"""
        try:
            print("🔧 TRIGGER: Initializing trigger system...")

            # Set trigger to Auto mode by default (but don't enable yet)
            self.trigger_system.set_global_trigger_mode('Auto')

            # Start with trigger DISABLED to match UI "None" defaults
            self.trigger_system.toggle_global_trigger(False)

            # Set trigger source to channel 0 (CH1) for when it gets enabled
            self.trigger_system.set_trigger_source(0)

            # Set trigger level to 50% (center)
            self.trigger_system.set_global_trigger_level(50)

            # Set trigger edge to Rising
            self.trigger_system.set_global_trigger_edge('↑')

            print("✅ TRIGGER: System initialized - Auto mode ready, trigger disabled (matches UI None defaults)")

        except Exception as e:
            print(f"❌ TRIGGER: Error initializing trigger system: {e}")
            import traceback
            traceback.print_exc()

    def initializeDisplays(self):
        """Initialize all display elements"""
        # DPI manager is now initialized in __init__ before setupResponsiveWindow()
        # This method is kept for compatibility but DPI initialization is handled earlier

        # Load fonts
        global FONTS
        FONTS = load_fonts()

        # NOTE: updateKnobValueDisplay() will be called after UI widgets are created
        # to avoid AttributeError when control_knob_widget doesn't exist yet

        # Start with default SCP mode
        self.control_mode = "none"


    

    
    def setupRealTimeMeasurements(self):
        """Setup real-time measurement generation for NIT thread"""
        if not hasattr(self, 'measurement_timer'):
            self.measurement_timer = QTimer()
        self.measurement_timer.timeout.connect(self.generateMeasurementData)
        if not self.measurement_timer.isActive():
            self.measurement_timer.start(16)  # 60 FPS measurement generation
        print("Measurement timer started for NIT updates")
    
    def generateMeasurementData(self):
        """Generate measurement data for real-time NIT updates"""
        print("[DEBUG] generateMeasurementData called")
        if hasattr(self.scope_display, 'waveform_data') and self.scope_display.waveform_data:
            self.measurement_manager.calculate_measurements(self.scope_display.waveform_data)
        else:
            print("[DEBUG] No waveform data available for measurements")
            # Show 'No Data' in panel
            self.measurements_display.setText("MEASUREMENTS\nNo Data")
            self.system_display.setPlainText("SYSTEM STATUS\nNo Data")
            self.measurements_display.update()
            self.system_display.update()
    
    def formatMeasurementsForNIT(self):
        """Format measurement data for NIT terminal display"""
        if hasattr(self,"data") and len(self.data) > 4:
            measurement_data = self.calculateCurrentMeasurements
        frequency = measurement_data.get('frequency', 0.0)
        vmax = measurement_data.get('vmax', 0.0)
        vmin = measurement_data.get('vmin', 0.0)
        vpp = measurement_data.get('vpp', 0.0)
        vrms = measurement_data.get('vrms', 0.0)
        vavg = measurement_data.get('vavg', 0.0)
        
        # Format with precise values
        measurements_text = f"""MEASUREMENTS
Frequency: {frequency:.1f} Hz
Vmax: {vmax:.3f} V
Vmin: {vmin:.3f} V
Vpp: {vpp:.3f} V
Vrms: {vrms:.3f} V
Vavg: {vavg:.3f} V"""
        
        return measurements_text
    
    def formatSystemStatsForNIT(self):
        """Format system performance stats for NIT terminal display"""
        stats = ultra_thread_manager.get_performance_stats()
        
        system_text = f"""SYSTEM STATUS
CPU Usage: {stats.get('system_cpu', 0):.1f}%
Memory: {stats.get('system_memory', 0):.1f}%
Threads: {stats.get('total_threads', 0)} Active
Render FPS: {stats.get('renderer_frames', 0)}
NIT FPS: {stats.get('nit_updater_frames', 0)}
Uptime: {stats.get('uptime', 0):.1f}s"""
        
        return system_text
    
    def calculateCurrentMeasurements(self):
        """Calculate measurements from current waveform data with dynamic sampling rate detection"""
        if not hasattr(self.scope_display, 'waveform_data') or not self.scope_display.waveform_data:
            return self.current_measurements

        # Extract Y values from waveform data
        y_values = [y for _, y in self.scope_display.waveform_data]

        if len(y_values) == 0:
            return self.current_measurements

        # FREQUENCY FIX: Get actual sampling rate from active channel
        actual_sampling_rate = self.getActiveSamplingRate()

        # Calculate basic measurements
        if hasattr(self, "data") and len(self.data) > 4:
            y_values = np.array(self.data)
            vmax = float(np.max(y_values))
            vmin = float(np.min(y_values))
            vpp = vmax - vmin
            vavg = float(np.mean(y_values))
            vrms = float(np.sqrt(np.mean(y_values**2)))

            self.current_measurements.update({
                'vmax': vmax,
                'vmin': vmin,
                'vpp': vpp,
                'vrms': vrms,
                'vavg': vavg
            })
        else:
            #no valid data
            self.current_measurements.update({
                'vmax': 0.0,
                'vmin': 0.0,
                'vpp': 0.0,
                'vrms': 0.0,
                'vavg': 0.0
            })

        # FREQUENCY FIX: Calculate frequency using actual sampling rate
        try:
            if actual_sampling_rate > 0 and len(y_values) > 1:
                # Use actual sampling rate for accurate frequency calculation
                sample_interval = 1.0 / actual_sampling_rate
                fft_data = np.fft.fft(y_values)
                freqs = np.fft.fftfreq(len(y_values), d=sample_interval)
                positive_freqs = freqs[freqs > 0]
                positive_magnitudes = np.abs(fft_data[freqs > 0])

                if len(positive_magnitudes) > 0:
                    # Find the peak frequency (fundamental)
                    peak_idx = np.argmax(positive_magnitudes)
                    frequency = positive_freqs[peak_idx] if peak_idx < len(positive_freqs) else 0.0

                    # Validate frequency is within Nyquist limit
                    nyquist_freq = actual_sampling_rate / 2
                    if frequency > nyquist_freq:
                        frequency = 0.0  # Invalid frequency due to aliasing

                    print(f"📊 FREQ: Calculated {frequency:.1f}Hz using {actual_sampling_rate}Hz sampling rate")
                else:
                    frequency = 0.0
            else:
                frequency = 0.0
                print("⚠️ FREQ: No valid sampling rate or insufficient data")
        except Exception as e:
            frequency = 0.0
            print(f"❌ FREQ: Calculation error: {e}")

        return {
            'frequency': frequency,
            'vmax': vmax,
            'vmin': vmin,
            'vpp': vpp,
            'vrms': vrms,
            'vavg': vavg
        }

    def getActiveSamplingRate(self):
        """Get the sampling rate of the currently active channel for accurate frequency calculation"""
        try:
            # Check if backend manager exists and has configuration
            if not hasattr(self, 'backend_manager') or not self.backend_manager:
                print("⚠️ SAMPLING RATE: No backend manager available, using default 8kHz")
                return 8000  # Default fallback

            # Get the first enabled channel's sampling rate
            for channel_idx in range(4):  # CH1-CH4
                if hasattr(self.backend_manager, 'channel_configs') and channel_idx < len(self.backend_manager.channel_configs):
                    channel_config = self.backend_manager.channel_configs[channel_idx]

                    # Check if channel is enabled and has sampling rate
                    if (channel_config.get('enabled', False) and
                        'sampling_rate' in channel_config):
                        sampling_rate = channel_config['sampling_rate']
                        print(f"📊 SAMPLING RATE: Using CH{channel_idx+1} rate: {sampling_rate}Hz")
                        return sampling_rate

            # If no enabled channels found, try to get from backend data
            if hasattr(self.backend_manager, 'get_display_data'):
                display_data = self.backend_manager.get_display_data()
                for channel_idx in range(4):
                    if channel_idx in display_data:
                        channel_data = display_data[channel_idx]
                        if (channel_data.get('enabled', False) and
                            'frequency' in channel_data):
                            # Use the channel's configured sampling rate if available
                            sampling_rate = channel_data.get('sampling_rate', 8000)
                            print(f"📊 SAMPLING RATE: From display data CH{channel_idx+1}: {sampling_rate}Hz")
                            return sampling_rate

            # Final fallback: check configuration file
            if hasattr(self, 'config') and self.config:
                for channel_key in ['CH1', 'CH2', 'CH3', 'CH4']:
                    if (channel_key in self.config and
                        self.config[channel_key].get('enabled', False)):
                        sampling_rate = self.config[channel_key].get('sampling_rate', 8000)
                        print(f"📊 SAMPLING RATE: From config {channel_key}: {sampling_rate}Hz")
                        return sampling_rate

            print("⚠️ SAMPLING RATE: No active channels found, using default 8kHz")
            return 8000  # Default fallback

        except Exception as e:
            print(f"❌ SAMPLING RATE: Error getting sampling rate: {e}")
            return 8000  # Safe fallback
    

    
    
    
    
    
    
    def toggleRunStop(self):
        """Pause/resume both plotting and data acquisition."""
        is_checked = self.run_stop_btn.isChecked()
        print(f"🔴 RUN/STOP: Button toggled - checked={is_checked}")

        if is_checked:
            # --- RESUME ---
            self.run_stop_btn.setText("STOP")
            self.is_running = True
            print(f"🟢 RESUMING PLOTTING & DATA ACQUISITION...")

            # Resume backend data acquisition
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'timer') and not self.backend_manager.timer.isActive():
                self.backend_manager.timer.start()

            # Resume display plotting
            if isinstance(self.scope_display, PyQtGraphOscilloscopeDisplay):
                self.scope_display.startAcquisition()
            elif isinstance(self.scope_display, ResponsiveOscilloscopeDisplay):
                self.scope_display.is_paused = False
                if not self.scope_display.timer.isActive():
                    self.scope_display.timer.start(50)
        else:
            # --- PAUSE ---
            self.run_stop_btn.setText("RUN")
            self.is_running = False
            print(f"⏸️ PAUSING PLOTTING & DATA ACQUISITION...")

            # Pause backend data acquisition
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'timer') and self.backend_manager.timer.isActive():
                self.backend_manager.timer.stop()

            # Pause display plotting
            if isinstance(self.scope_display, PyQtGraphOscilloscopeDisplay):
                self.scope_display.stopAcquisition()
            elif isinstance(self.scope_display, ResponsiveOscilloscopeDisplay):
                self.scope_display.is_paused = True
                if self.scope_display.timer.isActive():
                    self.scope_display.timer.stop()

    
    def clearDisplay(self):
        """Clear the oscilloscope display"""
        # Reset waveform data
        if hasattr(self.scope_display, 'waveform_data'):
            self.scope_display.waveform_data = []
            self.scope_display.update()
        
        # Update terminal to reflect cleared state
        self.updateTerminalDisplay()

    
    def calculateMeasurements(self, channel_data, channel_idx):
        """Calculate signal measurements from waveform data"""
        try:
            if channel_data is None or len(channel_data) == 0:
                return {
                    'vmax': 0.0, 'vmin': 0.0, 'vpp': 0.0, 
                    'vrms': 0.0, 'vavg': 0.0, 'frequency': 0.0, 'amplitude': 0.0
                }
            
            # Convert to numpy array and ensure it's 1D
            data = np.array(channel_data).flatten()
            
            # Basic voltage measurements
            vmax = float(np.max(data))
            vmin = float(np.min(data))
            vpp = vmax - vmin  # Peak-to-peak voltage
            vavg = float(np.mean(data))  # Average voltage
            vrms = float(np.sqrt(np.mean(data**2)))  # RMS voltage
            amplitude = vpp / 2.0  # Amplitude (half of peak-to-peak)
            
            # Frequency calculation using zero crossings
            frequency = 0.0
            try:
                # Get sampling rate
                sampling_rate = getattr(self, 'sampling_rate', 1000000)  # Default 1MHz
                if sampling_rate <= 0:
                    sampling_rate = 1000000
                
                # Remove DC component for better frequency detection
                data_ac = data - vavg
                
                # Find zero crossings (positive going)
                zero_crossings = []
                for i in range(1, len(data_ac)):
                    if data_ac[i-1] <= 0 and data_ac[i] > 0:
                        zero_crossings.append(i)
                
                # Calculate frequency from zero crossings
                if len(zero_crossings) >= 2:
                    # Calculate average period between zero crossings
                    periods = []
                    for i in range(1, len(zero_crossings)):
                        period_samples = zero_crossings[i] - zero_crossings[i-1]
                        period_time = period_samples / sampling_rate
                        periods.append(period_time)
                    
                    if periods:
                        avg_period = np.mean(periods)
                        frequency = 1.0 / avg_period if avg_period > 0 else 0.0
                
                # Alternative frequency calculation using FFT for better accuracy
                if frequency == 0.0 and len(data) > 32:
                    try:
                        # Apply window function to reduce spectral leakage
                        windowed_data = data_ac * np.hanning(len(data_ac))
                        
                        # Compute FFT
                        fft = np.fft.fft(windowed_data)
                        freqs = np.fft.fftfreq(len(windowed_data), 1/sampling_rate)
                        
                        # Find peak frequency (ignore DC component)
                        magnitude = np.abs(fft)
                        positive_freqs = freqs[:len(freqs)//2]
                        positive_magnitude = magnitude[:len(magnitude)//2]
                        
                        if len(positive_magnitude) > 1:
                            # Find the frequency with maximum magnitude (excluding DC)
                            peak_idx = np.argmax(positive_magnitude[1:]) + 1
                            frequency = abs(positive_freqs[peak_idx])
                    except:
                        pass  # Fall back to zero crossing method
                        
            except Exception as e:
                print(f"⚠️ Error calculating frequency: {e}")
                frequency = 0.0
            
            measurements = {
                'vmax': vmax,
                'vmin': vmin,
                'vpp': vpp,
                'vrms': vrms,
                'vavg': vavg,
                'frequency': frequency,
                'amplitude': amplitude
            }
            
            return measurements
            
        except Exception as e:
            print(f"❌ Error in calculateMeasurements: {e}")
            return {
                'vmax': 0.0, 'vmin': 0.0, 'vpp': 0.0, 
                'vrms': 0.0, 'vavg': 0.0, 'frequency': 0.0, 'amplitude': 0.0
            }

    def calculateMeasurementsFromVoltageData(self, voltage_array, time_array, channel_key):
        """Calculate signal measurements from voltage and time data arrays"""
        try:
            if voltage_array is None or len(voltage_array) == 0:
                return {
                    'vmax': 0.0, 'vmin': 0.0, 'vpp': 0.0, 
                    'vrms': 0.0, 'vavg': 0.0, 'frequency': 0.0, 'amplitude': 0.0
                }
            
            # Ensure voltage_array is a numpy array
            voltage_data = np.array(voltage_array).flatten()
            
            # Basic voltage measurements
            vmax = float(np.max(voltage_data))
            vmin = float(np.min(voltage_data))
            vpp = vmax - vmin  # Peak-to-peak voltage
            vavg = float(np.mean(voltage_data))  # Average voltage
            vrms = float(np.sqrt(np.mean(voltage_data**2)))  # RMS voltage
            amplitude = vpp / 2.0  # Amplitude (half of peak-to-peak)
            
            # Frequency calculation
            frequency = 0.0
            try:
                if time_array is not None and len(time_array) > 1:
                    # Use time array for accurate frequency calculation
                    time_data = np.array(time_array).flatten()
                    sampling_rate = 1.0 / (time_data[1] - time_data[0]) if len(time_data) > 1 else 1000000
                else:
                    # Default sampling rate if no time data
                    sampling_rate = 1000000  # 1MHz default
                
                # Remove DC component for better frequency detection
                voltage_ac = voltage_data - vavg
                
                # Find zero crossings (positive going)
                zero_crossings = []
                for i in range(1, len(voltage_ac)):
                    if voltage_ac[i-1] <= 0 and voltage_ac[i] > 0:
                        zero_crossings.append(i)
                
                # Calculate frequency from zero crossings
                if len(zero_crossings) >= 2:
                    # Calculate average period between zero crossings
                    periods = []
                    for i in range(1, len(zero_crossings)):
                        period_samples = zero_crossings[i] - zero_crossings[i-1]
                        period_time = period_samples / sampling_rate
                        periods.append(period_time)
                    
                    if periods:
                        avg_period = np.mean(periods)
                        frequency = 1.0 / avg_period if avg_period > 0 else 0.0
                
                # Alternative frequency calculation using FFT for better accuracy
                if frequency == 0.0 and len(voltage_data) > 32:
                    try:
                        # Apply window function to reduce spectral leakage
                        windowed_data = voltage_ac * np.hanning(len(voltage_ac))
                        
                        # Compute FFT
                        fft = np.fft.fft(windowed_data)
                        freqs = np.fft.fftfreq(len(windowed_data), 1/sampling_rate)
                        
                        # Find peak frequency (ignore DC component)
                        magnitude = np.abs(fft)
                        positive_freqs = freqs[:len(freqs)//2]
                        positive_magnitude = magnitude[:len(magnitude)//2]
                        
                        if len(positive_magnitude) > 1:
                            # Find the frequency with maximum magnitude (excluding DC)
                            peak_idx = np.argmax(positive_magnitude[1:]) + 1
                            frequency = abs(positive_freqs[peak_idx])
                    except:
                        pass  # Fall back to zero crossing method
                        
            except Exception as e:
                print(f"⚠️ Error calculating frequency for CH{channel_key}: {e}")
                frequency = 0.0
            
            measurements = {
                'vmax': vmax,
                'vmin': vmin,
                'vpp': vpp,
                'vrms': vrms,
                'vavg': vavg,
                'frequency': frequency,
                'amplitude': amplitude
            }
            
            return measurements
            
        except Exception as e:
            print(f"❌ Error in calculateMeasurementsFromVoltageData for CH{channel_key}: {e}")
            return {
                'vmax': 0.0, 'vmin': 0.0, 'vpp': 0.0, 
                'vrms': 0.0, 'vavg': 0.0, 'frequency': 0.0, 'amplitude': 0.0
            }

    def toggleMeasure(self):
        """Calculate and display measurements for all currently plotted channels"""
        print("🔍 MEASURE button clicked - calculating measurements for all plotted channels")
        
        try:
            # Get data directly from the display system (scope_display)
            all_channel_measurements = {}
            
            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'data_source_manager'):
                # Get the current display data from the backend
                try:
                    display_data = self.scope_display.data_source_manager.get_display_data()
                    channels_data = display_data.get('channels', {})
                    
                    print(f"🔍 Found {len(channels_data)} channels in display data")
                    print(f"🔍 Available channels: {list(channels_data.keys())}")
                    
                    # Process each channel that has data
                    for ch_key, channel_data in channels_data.items():
                        if ch_key == 'math':  # Skip math channel for now
                            continue

                        # Convert channel key to index for display visibility check
                        try:
                            ch_idx = int(ch_key)  # ch_key should be 0, 1, 2, 3
                        except (ValueError, TypeError):
                            print(f"⚠️ Invalid channel key: {ch_key}")
                            continue

                        # CRITICAL FIX: Check if channel is visible in the plotting window
                        is_visible_in_plot = False
                        if hasattr(self.scope_display, 'channel_enabled') and ch_idx < len(self.scope_display.channel_enabled):
                            is_visible_in_plot = self.scope_display.channel_enabled[ch_idx]

                        # Get voltage and time data
                        voltage_data = channel_data.get('voltage_data', [])
                        time_data = channel_data.get('time_data', [])
                        backend_enabled = channel_data.get('enabled', False)

                        # Only measure channels that are BOTH backend-enabled AND visible in plot
                        if backend_enabled and is_visible_in_plot and len(voltage_data) > 0:
                            print(f"🔍 MEASURE: Processing CH{ch_idx+1} (visible in plot): {len(voltage_data)} voltage points")

                            # Convert to numpy array for calculations
                            voltage_array = np.array(voltage_data)
                            time_array = np.array(time_data) if len(time_data) > 0 else None

                            # Calculate measurements using the voltage data
                            measurements = self.calculateMeasurementsFromVoltageData(voltage_array, time_array, ch_key)
                            # CHANNEL DISPLAY FIX: Store with CH1-CH4 naming for user display
                            all_channel_measurements[f'CH{ch_idx+1}'] = measurements

                            print(f"✅ MEASURE: Measurements calculated for CH{ch_idx+1} (plotted channel):")
                            print(f"   Vmax: {measurements['vmax']:.3f}V, Vmin: {measurements['vmin']:.3f}V")
                            print(f"   Vpp: {measurements['vpp']:.3f}V, Vrms: {measurements['vrms']:.3f}V")
                            print(f"   Frequency: {measurements['frequency']:.1f}Hz")
                        else:
                            # Provide detailed feedback about why channel was skipped
                            if not backend_enabled:
                                print(f"⚠️ MEASURE: CH{ch_idx+1} skipped - no data source assigned")
                            elif not is_visible_in_plot:
                                print(f"⚠️ MEASURE: CH{ch_idx+1} skipped - not visible in plot (use channel toggle button)")
                            elif len(voltage_data) == 0:
                                print(f"⚠️ MEASURE: CH{ch_idx+1} skipped - no voltage data available")
                            else:
                                print(f"⚠️ MEASURE: CH{ch_idx+1} skipped - unknown reason")
                    
                except Exception as e:
                    print(f"❌ Error accessing display data: {e}")
                    
            # Update the terminal display with measurements
            if all_channel_measurements:
                self.updateMultiChannelMeasurements(all_channel_measurements)
                print(f"✅ Multi-channel measurements displayed for {len(all_channel_measurements)} channels")
            else:
                print("⚠️ No plotted channels found - showing default measurements")
                # Show message in terminal that no data is available
                if hasattr(self, 'measurements_display') and self.measurements_display is not None:
                    no_data_text = """MEASUREMENTS
────────────────
No channels with data
found for measurement.

Enable channels and
ensure data is being
plotted before clicking
the measure button.
────────────────"""
                    self.measurements_display.setPlainText(no_data_text)  # Use setPlainText for QTextEdit
                    self.measurements_display.update()
                
        except Exception as e:
            print(f"❌ Error calculating measurements: {e}")
            import traceback
            traceback.print_exc()
    
    def updateMeasurementsForChannel(self, channel_idx):
        """Update measurements specifically for the given channel"""
        try:
            print(f"🔍 MEASURE: Calculating measurements for CH{channel_idx + 1}")
            
            # Check if channel is enabled and has data
            if not (0 <= channel_idx < 4):
                print(f"❌ MEASURE: Invalid channel index {channel_idx}")
                return
                
            if not hasattr(self, "data") or len(self.data) < 5:
                print(f"⚠️ MEASURE: No data available for CH{channel_idx + 1}")
                # Set default/zero measurements when no data is available
                self.current_measurements = { k: 0.0 for k in self.current_measurements}
                return
            import numpy as np
            y_values = np.array(self.data)
            
            #voltage measurements
            vmax = float(np.max(y_values))
            vmin = float(np.min(y_values))
            vpp = vmax - vmin
            vavg = float(np.mean(y_values))
            vrms = float(np.sqrt(np.mean(y_values**2)))
            
            #frequency calculation using FFT
            try:
                config = self.config_manager.get_config()
                channel_config = config.get('channels', {}).get(f'channel_{channel_idx}', {})
                sampling_rate = int(channel_config.get('sampling_rate', 8000))
                fft_data = np.fft.fft(y_values)
                freqs = np.fft.fftfreq(len(y_values), d=1.0/sampling_rate)
                positive_freqs = freqs[freqs > 0]
                positive_magnitudes = np.abs(fft_data[freqs > 0])
                
                if len(positive_magnitudes) > 0:
                    peak_idx = np.argmax(positive_magnitudes)
                    frequency = positive_freqs[peak_idx] if peak_idx < len(positive_freqs) else 0.0
                else:
                    frequency = 0.0
                    print(f"measure: calculated frequency: {frequency:.2f} Hz")
            except Exception as e:
                frequency = 0.0
                print(f"⚠️ MEASURE: Error calculating frequency: {e}")
                
                #save measurements
            self.current_measurements = {
                'frequency': frequency,
                'vmax': vmax,
                'vmin': vmin,
                'vpp': vpp,
                'vrms': vrms,
                'vavg': vavg
            }
            print(f"✅ MEASURE: CH{channel_idx + 1} measurements updated:")
        except Exception as e:
            print(f"❌ MEASURE: Error updating measurements for CH{channel_idx + 1}: {e}")
            
    
    def autoSetup(self):
        """Perform automatic setup"""
        # Auto-setup oscilloscope parameters
        if hasattr(self, 'timebase_knob_widget'):
            self.timebase_knob_widget.setValue(100)
        if hasattr(self, 'voltage_knob_widget'):
            # Set to 1.0V/div (index 3 in voltage_steps)
            self.voltage_step_index = 3
            self.voltage_range_index = 1  # 1x multiplier
            knob_value = int((self.voltage_step_index / (len(self.voltage_steps) - 1)) * 100)
            self.voltage_knob_widget.setValue(knob_value)
            self.voltage_knob_widget.setDisplayValue(self.voltage_range_index)
        if hasattr(self, 'trigger_knob'):
            self.trigger_knob.setValue(50)
        self.updateTerminalDisplay()
    
    def defaultSettings(self):
        """Reset to default settings"""
        # Reset all controls to default values
        if hasattr(self, 'timebase_knob_widget'):
            self.timebase_knob_widget.setValue(50)
        if hasattr(self, 'voltage_knob_widget'):
            # Set to 1.0V/div (index 3 in voltage_steps)
            self.voltage_step_index = 3
            self.voltage_range_index = 1  # 1x multiplier
            knob_value = int((self.voltage_step_index / (len(self.voltage_steps) - 1)) * 100)
            self.voltage_knob_widget.setValue(knob_value)
            self.voltage_knob_widget.setDisplayValue(self.voltage_range_index)
        if hasattr(self, 'trigger_knob'):
            self.trigger_knob.setValue(50)
        if hasattr(self, 'control_knob_widget'):
            self.control_knob_widget.setValue(0)  # Center position for bipolar knob
        
        # Reset SCP panel to default mode
        self.mode_dropdown.setCurrentIndex(0)
        self.target_dropdown.setCurrentIndex(0)
        self.action_dropdown.setCurrentIndex(0)
        
        # Reset Math panel to default state
        if hasattr(self, 'math_button'):
            self.math_button.setChecked(False)
            self.math_enabled = False
            self.math_button.setText("OFF")
        if hasattr(self, 'operation_combo'):
            self.operation_combo.setCurrentIndex(0)
        if hasattr(self, 'source1_combo'):
            self.source1_combo.setCurrentIndex(0)
        if hasattr(self, 'source2_combo'):
            self.source2_combo.setCurrentIndex(0)
        
        # Reset FFT panel to default state
        if hasattr(self, 'fft_button'):
            self.fft_button.setChecked(False)
            self.fft_enabled = False
            self.fft_button.setText("OFF")
            
        self.updateTerminalDisplay()
    
    def undoLastAction(self):
        """Undo the last action"""
        # Implement undo functionality
        pass
    
    def openConfig(self):
        """Open configuration dialog"""
        print("🔧 CONFIG BUTTON: openConfig method called")
        self.openConfigurationDialog()
    
    def batchUpdate(self, target, message):
        """
        Queue a quick terminal update for either the measurements or system column.
        `target` should be 'terminal', 'measurements', or 'system'.
        """
        if not hasattr(self, "terminal_batch_buffer"):
            self.terminal_batch_buffer = {
                "measrements": [],
                "system": [],
                "terminal": []
            }
        #store the message in the appropriate buffer
        if target in self.terminal_batch_buffer:
            self.terminal_batch_buffer[target].append(str(message))
        else:
            #default to terminal
            self.terminal_batch_buffer["terminal"].append(str(message))
            
        #apply the buffered update immediately in lightweight way
        if target == "measurements":
            if hasattr(self, 'measurements_display'):
                current_text = self.measurements_display.text()
                new_text = current_text + "\n" + str(message)
                self.measurements_display.setText(new_text)
                self.measurements_display.update()
        
        elif target == "system":
            if hasattr(self, 'system_display'):
                current_text = self.system_display.text()
                new_text = current_text + "\n" + str(message)
                self.system_display.setPlainText(new_text)
                self.system_display.update()
        
        elif target == "terminal":
            if hasattr(self, 'terminal_display'):
                current_text = self.terminal_display.text()
                new_text = current_text + "\n" + str(message)
                self.terminal_display.setText(new_text)
                self.terminal_display.update()
                
        #optionally, also trigger the throttled full terminal refresh
        if hasattr(self, 'updateterminal_display'):
            self.updateTerminalDisplay()
    
    def updateMultiChannelMeasurements(self, all_channel_measurements):
        """Update terminal display with measurements from multiple channels"""
        try:
            # Store multi-channel measurements
            self.multi_channel_measurements = all_channel_measurements
            
            # Create multi-channel measurements text
            measurements_text = "MEASUREMENTS\n────────────────\n"
            
            # Add measurements for each channel (already using CH1-CH4 naming)
            for channel_name, measurements in all_channel_measurements.items():
                measurements_text += f"{channel_name}:\n"
                measurements_text += f"  Vmax: {measurements['vmax']:.3f}V\n"
                measurements_text += f"  Vmin: {measurements['vmin']:.3f}V\n"
                measurements_text += f"  Vpp:  {measurements['vpp']:.3f}V\n"
                measurements_text += f"  Vrms: {measurements['vrms']:.3f}V\n"
                measurements_text += f"  Vavg: {measurements['vavg']:.3f}V\n"
                measurements_text += f"  Amp:  {measurements['amplitude']:.3f}V\n"
                measurements_text += f"  Freq: {measurements['frequency']:.1f}Hz\n"
                measurements_text += "────────────────\n"
            
            # Update the measurements display directly
            if hasattr(self, 'measurements_display') and self.measurements_display is not None:
                self.measurements_display.setPlainText(measurements_text)  # Use setPlainText for QTextEdit
                self.measurements_display.update()
                # Auto-scroll to top to show latest measurements
                cursor = self.measurements_display.textCursor()
                cursor.movePosition(cursor.Start)
                self.measurements_display.setTextCursor(cursor)
                print(f"✅ Multi-channel measurements display updated (scrollable)")
            
            # Also update system display
            self._updateSystemDisplay()
            
        except Exception as e:
            print(f"❌ Error updating multi-channel measurements: {e}")

    def _updateSystemDisplay(self):
        """Update the system display panel"""
        try:
            # Channel states based on scope display
            ch1_state = "ENABLED" if (hasattr(self, 'scope_display') and self.scope_display.channel_enabled[0]) else "DISABLED"
            ch2_state = "ENABLED" if (hasattr(self, 'scope_display') and self.scope_display.channel_enabled[1]) else "DISABLED"
            ch3_state = "ENABLED" if (hasattr(self, 'scope_display') and self.scope_display.channel_enabled[2]) else "DISABLED"
            ch4_state = "ENABLED" if (hasattr(self, 'scope_display') and self.scope_display.channel_enabled[3]) else "DISABLED"
            
            # Run state
            run_state = "RUNNING" if (hasattr(self, 'is_running') and self.is_running) else "STOPPED"
            
            system_text = f"""SYSTEM STATUS
─────────────────
CPU:      45.2%
MEM:      782MB
TEMP:     42.3°C
─────────────────
CH1:      {ch1_state}
CH2:      {ch2_state}
CH3:      {ch3_state}
CH4:      {ch4_state}
─────────────────
SAMP:   100MS/s
BUFF:      1024
─────────────────
RUN:      {run_state}"""
            
            if hasattr(self, 'system_display') and self.system_display is not None:
                self.system_display.setPlainText(system_text)
                self.system_display.update()
                
        except Exception as e:
            print(f"❌ Error updating system display: {e}")

    def updateTerminalDisplay(self):
        """Update terminal display immediately"""
        try:
            self._performTerminalUpdate()
        except Exception as e:
            print(f"Error in updateTerminalDisplay: {e}")
    
    def _performTerminalUpdate(self):
        """Actual terminal update implementation"""
        
        # Channel states based on scope display
        ch1_state = "ENABLED" if self.scope_display.channel_enabled[0] else "DISABLED"
        ch2_state = "ENABLED" if self.scope_display.channel_enabled[1] else "DISABLED"
        ch3_state = "ENABLED" if self.scope_display.channel_enabled[2] else "DISABLED"
        ch4_state = "ENABLED" if self.scope_display.channel_enabled[3] else "DISABLED"

        # Update the channel states display
        if hasattr(self, 'channel_states_display'):
            channel_states_text = f"""CHANNEL STATES
────────────────
CH1: {ch1_state}
CH2: {ch2_state}
CH3: {ch3_state}
CH4: {ch4_state}
────────────────"""
            self.channel_states_display.setText(channel_states_text)
            self.channel_states_display.update()
        math_state = "ON" if (hasattr(self, 'math_enabled') and self.math_enabled) else "OFF"
        fft_state = "ON" if (hasattr(self, 'fft_enabled') and self.fft_enabled) else "OFF"
        
        # Run state
        run_state = "RUNNING" if (hasattr(self, 'is_running') and self.is_running) else "STOPPED"
        
        # Format voltage and frequency measurements
        # Backend format_voltage removed - using temporary fallback
        # vmax_str = format_voltage(self.current_measurements.get('vmax', 0.0))
        # vmin_str = format_voltage(self.current_measurements.get('vmin', 0.0))
        # vpp_str = format_voltage(self.current_measurements.get('vpp', 0.0))
        # vrms_str = format_voltage(self.current_measurements.get('vrms', 0.0))
        # vavg_str = format_voltage(self.current_measurements.get('vavg', 0.0))
        
        vmax_str = f"{self.current_measurements.get('vmax', 0.0):.3f}V"
        vmin_str = f"{self.current_measurements.get('vmin', 0.0):.3f}V"
        vpp_str = f"{self.current_measurements.get('vpp', 0.0):.3f}V"
        vrms_str = f"{self.current_measurements.get('vrms', 0.0):.3f}V"
        vavg_str = f"{self.current_measurements.get('vavg', 0.0):.3f}V"
        
        measurements_text = f"""MEASUREMENTS
────────────────
Vmax:    {self.current_measurements.get('vmax', 0.0):.3f} V
Vmin:    {self.current_measurements.get('vmin', 0.0):.3f} V
Vpp:     {self.current_measurements.get('vpp', 0.0):.3f} V
Vrms:    {self.current_measurements.get('vrms', 0.0):.3f} V
Vavg:    {self.current_measurements.get('vavg', 0.0):.3f} V
────────────────
Freq:    {self.current_measurements.get('frequency', 0.0):.3f} Hz
Amplitude: {self.current_measurements.get('amplitude', 0.0):.3f} V
Duty:     50.0%
────────────────"""
        
        
        system_text = f"""SYSTEM STATUS
─────────────────
CPU:      45.2%
MEM:      782MB
TEMP:     42.3°C
─────────────────
CH1:      {ch1_state}
CH2:      {ch2_state}
CH3:      {ch3_state}
CH4:      {ch4_state}
─────────────────
SAMP:   100MS/s
BUFF:      1024
─────────────────
RUN:      {run_state}"""
        
        # Update displays
        try:
            if hasattr(self, 'measurements_display') and self.measurements_display is not None:
                self.measurements_display.setText(measurements_text)
                self.measurements_display.update()
                print(f"✅ Measurements display updated with: Vmax={self.current_measurements.get('vmax', 0.0):.3f}V")
            
            if hasattr(self, 'system_display') and self.system_display is not None:
                self.system_display.setPlainText(system_text)
                self.system_display.update()
                
        except Exception as e:
            print(f"❌ Error updating terminal display: {e}")
    
    def onMathToggle(self):
        """Handle math panel ON/OFF toggle"""
        self.math_enabled = not self.math_enabled
        if self.math_enabled:
            self.math_button.setText("ON")
            print("🧮 MATH: Panel turned ON")
            # Calculate math result when enabled
            self.math_update_needed = True
            self.calculateMathResult()
        else:
            self.math_button.setText("OFF")
            print("🧮 MATH: Panel turned OFF")
            # Disable math in backend
            if hasattr(self.backend_manager, 'set_math_enabled'):
                self.backend_manager.set_math_enabled(enabled=False)
                print("🧮 MATH: Backend math disabled")
            # Clear math result when disabled
            self.math_result_data = []
            # Disable math channel display (check if methods exist for compatibility)
            if hasattr(self.scope_display, 'enableMathChannel'):
                self.scope_display.enableMathChannel(False)
            if hasattr(self.scope_display, 'clearMathChannel'):
                self.scope_display.clearMathChannel()

        # Update terminal display to reflect Math state
        self.updateTerminalDisplay()
    
    def onOperationChanged(self, operation):
        """Handle operation dropdown change"""
        self.math_operation = operation
        self.math_update_needed = True
        print(f"🧮 MATH: Operation changed to: {operation}")

        # Trigger math calculation if math panel is enabled
        if self.math_enabled:
            self.calculateMathResult()

    def onSource1Changed(self, source):
        """Handle source 1 dropdown change"""
        self.math_source1 = source
        self.math_update_needed = True
        print(f"🧮 MATH: Source 1 changed to: {source}")

        # Trigger math calculation if math panel is enabled
        if self.math_enabled:
            self.calculateMathResult()

    def onSource2Changed(self, source):
        """Handle source 2 dropdown change"""
        self.math_source2 = source
        self.math_update_needed = True
        print(f"🧮 MATH: Source 2 changed to: {source}")

        # Trigger math calculation if math panel is enabled
        if self.math_enabled:
            self.calculateMathResult()
    
    def calculateMathResult(self):
        """Calculate math operation result between selected channels"""
        try:
            if not self.math_enabled or not self.math_update_needed:
                return

            # Get channel indices from source names
            source1_idx = int(self.math_source1.split()[-1])  # "Channel 0" -> 0
            source2_idx = int(self.math_source2.split()[-1])  # "Channel 1" -> 1

            # Validate channel indices
            if not (0 <= source1_idx < 4 and 0 <= source2_idx < 4):
                print("Invalid channel indices for math operation")
                return

            # Configure backend math settings
            if hasattr(self.backend_manager, 'set_math_enabled'):
                self.backend_manager.set_math_enabled(
                    enabled=True,
                    operation=self.math_operation,
                    source1=source1_idx,
                    source2=source2_idx
                )
                print(f"🧮 MATH: Configured backend - operation={self.math_operation}, source1=CH{source1_idx+1}, source2=CH{source2_idx+1}")

                # Trigger backend math calculation
                if hasattr(self.backend_manager, 'update_math'):
                    self.backend_manager.update_math()
                    print("🧮 MATH: Backend calculation triggered")

                # Get math result from backend display data
                display_data = self.backend_manager.get_display_data()
                if 'channels' in display_data and 'math' in display_data['channels']:
                    math_channel_data = display_data['channels']['math']
                    if 'voltage_data' in math_channel_data and 'time_data' in math_channel_data:
                        # Convert to the format expected by the display
                        voltage_data = math_channel_data['voltage_data']
                        time_data = math_channel_data['time_data']

                        # Create time-voltage pairs for display
                        self.math_result_data = list(zip(time_data, voltage_data))

                        print(f"🧮 MATH: Result calculated with {len(self.math_result_data)} points")
                        self.updateMathChannelDisplay()
                    else:
                        print("🧮 MATH: No voltage/time data in math channel")
                        self.math_result_data = []
                else:
                    print("🧮 MATH: No math channel data in backend response")
                    self.math_result_data = []
            else:
                print("❌ MATH: Backend math functionality not available")
                self.math_result_data = []

            self.math_update_needed = False

        except Exception as e:
            print(f"❌ MATH: Error calculating math result: {e}")
            import traceback
            traceback.print_exc()

    def onBackendDataUpdated(self, display_data):
        """FLICKERING FIX: Buffer backend data updates to prevent race conditions"""
        try:
            # Buffer the data instead of processing immediately
            self.pending_backend_data = display_data

            # Original math calculation logic (preserved)
            if self.math_enabled:
                # Check if we have channel data that could be used for math
                channels_data = display_data.get('channels', {})
                source1_idx = int(self.math_source1.split()[-1]) - 1
                source2_idx = int(self.math_source2.split()[-1]) - 1

                # Check if both source channels have data
                if (source1_idx in channels_data and source2_idx in channels_data and
                    channels_data[source1_idx].get('enabled', False) and
                    channels_data[source2_idx].get('enabled', False)):

                    # Check if math channel data is already in the display data
                    if 'math' in channels_data:
                        math_channel_data = channels_data['math']
                        if 'voltage_data' in math_channel_data and 'time_data' in math_channel_data:
                            # Store math result data for potential future use
                            voltage_data = math_channel_data['voltage_data']
                            time_data = math_channel_data['time_data']
                            self.math_result_data = list(zip(time_data, voltage_data))
                            print(f"🧮 MATH: Received backend data with {len(self.math_result_data)} points")
                            # Note: PyQtGraph display will handle the math channel display automatically

        except Exception as e:
            print(f"❌ MATH: Error in backend data update handler: {e}")

    def updateMathChannelDisplay(self):
        """Update display with math result data"""
        if self.math_result_data:
            # Send math result to display (check if methods exist for compatibility)
            if hasattr(self.scope_display, 'setMathChannelData'):
                self.scope_display.setMathChannelData(self.math_result_data)
                self.scope_display.enableMathChannel(True)
                print(f"🧮 MATH: Updated display with {len(self.math_result_data)} data points")
            else:
                print(f"🧮 MATH: Display doesn't support setMathChannelData, using backend data flow")
        else:
            # Clear math channel if no data
            if hasattr(self.scope_display, 'enableMathChannel'):
                self.scope_display.enableMathChannel(False)
            if hasattr(self.scope_display, 'clearMathChannel'):
                self.scope_display.clearMathChannel()
            print("🧮 MATH: Cleared math channel")
    
    def onFFTToggle(self):
        """Handle FFT panel ON/OFF toggle - NEW IMPLEMENTATION"""
        self.fft_enabled = not self.fft_enabled
        if self.fft_enabled:
            self.fft_button.setText("ON")
            print("🔍 FFT: Panel turned ON")

            # Show the new FFT window
            if hasattr(self, 'scope_display'):
                self.scope_display.showFFTWindow()

                # Start FFT calculations immediately
                self.triggerFFTCalculation()
        else:
            self.fft_button.setText("OFF")
            print("🔍 FFT: Panel turned OFF")

            # Hide the FFT window
            if hasattr(self, 'scope_display'):
                self.scope_display.hideFFTWindow()

    def onFFTChannelChanged(self, channel):
        """Handle FFT channel dropdown change"""
        print(f"🔍 FFT: Channel changed to {channel}")
        if self.fft_enabled:
            self.triggerFFTCalculation()

    def onFFTWindowChanged(self, window):
        """Handle FFT window dropdown change"""
        print(f"🔍 FFT: Window changed to {window}")
        if self.fft_enabled:
            self.triggerFFTCalculation()

    def onFFTScaleChanged(self, scale):
        """Handle FFT scale dropdown change"""
        print(f"🔍 FFT: Scale changed to {scale}")
        if self.fft_enabled:
            self.triggerFFTCalculation()

    def triggerFFTCalculation(self):
        """Trigger FFT calculation with current settings"""
        if not self.fft_enabled or not hasattr(self, 'scope_display'):
            return

        # Get current settings
        channel = self.fft_channel_combo.currentText() if hasattr(self, 'fft_channel_combo') else "CH1"
        window = self.fft_window_combo.currentText() if hasattr(self, 'fft_window_combo') else "hann"

        # Convert channel name to index
        channel_idx = 0
        if channel == "CH2":
            channel_idx = 1
        elif channel == "CH3":
            channel_idx = 2
        elif channel == "CH4":
            channel_idx = 3

        print(f"🔍 FFT: Calculating for {channel} (index {channel_idx}) with {window} window")

        # Use the new FFT calculation method that automatically gets data from the channel
        self.scope_display.calculateAndDisplayFFT(window=window, channel_idx=channel_idx)

    def toggleFFTWindow(self):
        """Toggle FFT window visibility via menu"""
        if hasattr(self, 'scope_display'):
            self.scope_display.toggleFFTWindow()

    def onFFTPtsDecrement(self):
        """Handle FFT points decrement - simplified for new implementation"""
        if self.fft_pts_value > 1:
            self.fft_pts_value -= 1
            self.fft_pts_display.setText(str(self.fft_pts_value))

    def onFFTPtsIncrement(self):
        """Handle FFT points increment - simplified for new implementation"""
        if self.fft_pts_value < 16:
            self.fft_pts_value += 1
            self.fft_pts_display.setText(str(self.fft_pts_value))

    def onFFTAvgDecrement(self):
        """Handle FFT averaging decrement - simplified for new implementation"""
        if self.fft_avg_value > 0:
            self.fft_avg_value -= 1
            self.fft_avg_display.setText(str(self.fft_avg_value))

    def onFFTAvgIncrement(self):
        """Handle FFT averaging increment - simplified for new implementation"""
        if self.fft_avg_value < 16:
            self.fft_avg_value += 1
            self.fft_avg_display.setText(str(self.fft_avg_value))

    def onFFTCursorChanged(self, value):
        """Handle FFT cursor knob change - simplified for new implementation"""
        self.fft_cursor_value_label.setText(f"+/- Cursr {value:.1f}")

    def onFFTZoomChanged(self, value):
        """Handle FFT zoom knob change - simplified for new implementation"""
        self.fft_zoom_value_label.setText(f"zoom {value:.0f}")

    def updateFFTDisplay(self):
        """Update FFT display with current settings - simplified for new implementation"""
        if hasattr(self, 'scope_display'):
            channel = self.fft_channel_combo.currentText() if hasattr(self, 'fft_channel_combo') else "CH1"
            window = self.fft_window_combo.currentText() if hasattr(self, 'fft_window_combo') else "hann"

            print(f"🔍 FFT: Updating display settings - enabled={self.fft_enabled}, window={window}")

            # Set FFT settings in the display
            self.scope_display.setFFTSettings(
                enabled=self.fft_enabled,
                channel=channel,
                window=window,
                pts=self.fft_pts_value,
                averaging=self.fft_avg_value
            )

    
    
    
    
    def cleanStartupConfiguration(self):
        """Clean configuration on application startup for fresh state"""
        try:
            print("🧹 STARTUP: Creating fresh configuration")
            
            # Create a completely fresh configuration
            config_data = {
                "version": "3.0",
                "channels": {},
                "backend_status": {
                    "is_active": False,
                    "last_activation": None,
                    "activation_source": "startup_clean"
                },
                "display_settings": {
                    "auto_scale": True,
                    "grid_enabled": True,
                    "cursors_enabled": True,
                    "max_points_per_channel": 2000,
                    "update_interval": 0.05
                }
            }
            
            # Create default unassigned channels
            for ch in range(4):
                channel_key = f"channel_{ch}"
                config_data["channels"][channel_key] = {
                    "source_type": "Unassigned",
                    "com_port": None,
                    "file_path": "",
                    "sampling_rate": "9000",
                    "bit_depth": "int8",
                    "data_format": "Offset Binary",
                    "endianness": "Little Endian",
                    "enabled": False,
                    "color": ["#FF0000", "#00FF00", "#0000FF", "#FFFF00"][ch]
                }
                print(f"🔧 STARTUP: Created clean {channel_key}: Unassigned, enabled=False")
            
            # Save fresh configuration atomically
            import tempfile
            import shutil
            import os
            
            temp_dir = os.path.dirname(os.path.abspath(self.config_file_path))
            with tempfile.NamedTemporaryFile(mode='w', dir=temp_dir, delete=False, suffix='.tmp') as tf:
                json.dump(config_data, tf, indent=4)
                temp_file = tf.name
            
            shutil.move(temp_file, self.config_file_path)
            print(f"✅ STARTUP: Fresh configuration created and saved to {self.config_file_path}")
            print(f"   - Backend status: inactive")
            print(f"   - All channels: Unassigned and disabled")
            print(f"   - Display settings: default values")
            
        except Exception as e:
            print(f"❌ STARTUP: Error creating fresh configuration: {e}")
    
    def onConsoleCXPosChanged(self, value):
        """Handle X POS knob change: move selected channel in X direction."""
        channel_idx = self.getSelectedChannelIndex()
        # Map knob value (-50 to +50) to -2 to +2 divisions
        x_offset = (value / 25) * 2.0
        self.scope_display.setChannelXPosition(channel_idx, x_offset)
        # Remove value label update
        self.scope_display.update()

    def onConsoleCYPosChanged(self, value):
        """Handle Y POS knob change: move selected channel in Y direction."""
        channel_idx = self.getSelectedChannelIndex()
        # Map knob value (-50 to +50) to -2 to +2 divisions
        y_offset = (value / 25) * 2.0
        self.scope_display.setChannelYPosition(channel_idx, y_offset)
        # Remove value label update
        self.scope_display.update()

    def onChannelXPosChanged(self, ch, value):
        """Handle X POS knob change for a specific channel with infinite rotation."""
        # Initialize position tracking if not exists
        if not hasattr(self, 'channel_x_positions'):
            self.channel_x_positions = [0.0] * 4
        if not hasattr(self, 'channel_x_last_values'):
            self.channel_x_last_values = [180] * 4  # Start at center (180°)
        if not hasattr(self, 'channel_x_cumulative_deltas'):
            self.channel_x_cumulative_deltas = [0.0] * 4  # Track cumulative deltas
        
        # Calculate position change based on dial rotation
        last_value = self.channel_x_last_values[ch]
        value_change = value - last_value
        
        # Handle wrapping (360° to 0° or 0° to 360°) with improved logic
        if value_change > 180:
            value_change -= 360
        elif value_change < -180:
            value_change += 360
        
        # Additional check for large jumps that might indicate initialization or reset
        if abs(value_change) > 90:  # If change is more than 90 degrees, likely a reset
            print(f"🔄 CH{ch+1} X: Large value change detected ({value_change:.1f}°), treating as reset")
            value_change = 0  # Ignore large jumps to prevent position resets
        
        # Convert rotation to position offset (1 degree = 0.05 divisions for better sensitivity)
        position_change = value_change * 0.05
        self.channel_x_cumulative_deltas[ch] += position_change
        
        # Clamp position to extended range (±50 divisions for better positioning)
        self.channel_x_cumulative_deltas[ch] = max(-50.0, min(50.0, self.channel_x_cumulative_deltas[ch]))
        
        # Update display
        self.scope_display.setChannelXPosition(ch, self.channel_x_cumulative_deltas[ch])
        self.channel_x_last_values[ch] = value
        
        # Debug information
        print(f"🔄 CH{ch+1} X: Dial={value}°, Change={value_change:.1f}°, Position={self.channel_x_cumulative_deltas[ch]:.2f} div")
        
        self.scope_display.update()

    def onChannelYPosChanged(self, ch, value):
        """Handle Y POS knob change for a specific channel with infinite rotation."""
        # Initialize position tracking if not exists
        if not hasattr(self, 'channel_y_positions'):
            self.channel_y_positions = [0.0] * 4
        if not hasattr(self, 'channel_y_last_values'):
            self.channel_y_last_values = [180] * 4  # Start at center (180°)
        if not hasattr(self, 'channel_y_cumulative_deltas'):
            self.channel_y_cumulative_deltas = [0.0] * 4  # Track cumulative deltas
        
        # Calculate position change based on dial rotation
        last_value = self.channel_y_last_values[ch]
        value_change = value - last_value
        
        # Handle wrapping (360° to 0° or 0° to 360°) with improved logic
        if value_change > 180:
            value_change -= 360
        elif value_change < -180:
            value_change += 360
        
        # Additional check for large jumps that might indicate initialization or reset
        if abs(value_change) > 90:  # If change is more than 90 degrees, likely a reset
            print(f"🔄 CH{ch+1} Y: Large value change detected ({value_change:.1f}°), treating as reset")
            value_change = 0  # Ignore large jumps to prevent position resets
        
        # Convert rotation to position offset (1 degree = 0.05 divisions for better sensitivity)
        position_change = value_change * 0.05
        self.channel_y_cumulative_deltas[ch] += position_change
        
        # Clamp position to extended range (±50 divisions for better positioning)
        self.channel_y_cumulative_deltas[ch] = max(-50.0, min(50.0, self.channel_y_cumulative_deltas[ch]))
        
        # Update display
        self.scope_display.setChannelYPosition(ch, self.channel_y_cumulative_deltas[ch])
        self.channel_y_last_values[ch] = value
        
        # Debug information
        print(f"🔄 CH{ch+1} Y: Dial={value}°, Change={value_change:.1f}°, Position={self.channel_y_cumulative_deltas[ch]:.2f} div")
        
        self.scope_display.update()

    def update_xpos(self, channel_idx, dial):
        """Update X position for a channel using infinite dial"""
        if hasattr(self, 'scope_display') and self.scope_display:
            # Get accumulated value and apply scaling (0.1 as specified)
            position = dial.get_accumulated_value() * 0.1
            self.scope_display.setChannelXPosition(channel_idx, position)
            self.scope_display.update()
            print(f"🔄 CH{channel_idx+1} X: Position updated to {position:.2f} divisions")

    def update_ypos(self, channel_idx, dial):
        """Update Y position for a channel using infinite dial"""
        if hasattr(self, 'scope_display') and self.scope_display:
            # Get accumulated value and apply scaling (0.1 as specified)
            position = dial.get_accumulated_value() * 0.1
            self.scope_display.setChannelYPosition(channel_idx, position)
            self.scope_display.update()
            print(f"🔄 CH{channel_idx+1} Y: Position updated to {position:.2f} divisions")

    def resetChannelPosition(self, ch, axis='both'):
        """Reset channel position to center (0 divisions)"""
        if axis in ['x', 'both']:
            if hasattr(self, 'channel_x_cumulative_deltas'):
                self.channel_x_cumulative_deltas[ch] = 0.0
                self.scope_display.setChannelXPosition(ch, 0.0)
                print(f"🔄 CH{ch+1} X: Position reset to 0 divisions")
        
        if axis in ['y', 'both']:
            if hasattr(self, 'channel_y_cumulative_deltas'):
                self.channel_y_cumulative_deltas[ch] = 0.0
                self.scope_display.setChannelYPosition(ch, 0.0)
                print(f"🔄 CH{ch+1} Y: Position reset to 0 divisions")
        
        self.scope_display.update()

    def onMathYPosChanged(self, value):
        """Handle MATH Y POS knob change."""
        # Map knob value (-50 to +50) to -2 to +2 divisions
        y_offset = (value / 25) * 2.0

        # Update backend math position
        if hasattr(self.backend_manager, 'set_math_position'):
            self.backend_manager.set_math_position(y_offset)
            print(f"🧮 MATH: Position changed to {y_offset:.2f} divisions")
        else:
            print("❌ MATH: Backend math position control not available")

        # Update display if math channel position method exists
        if hasattr(self.scope_display, 'setMathChannelPosition'):
            self.scope_display.setMathChannelPosition(y_offset)
            self.scope_display.update()
        else:
            print("🧮 MATH: Display position will be updated via backend data flow")


def main():
    """Main function to run the oscilloscope application"""
    # Enable high DPI support BEFORE QApplication is created
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    
    # Create and show the main window
    window = ResponsiveVirtualOscilloscope()
    window.show()
    
    # Run the application
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
