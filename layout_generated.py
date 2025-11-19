#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Generated Python UI file from layout.ui
This file contains the main window layout for the Oscilloscope application.
Updated to match the new vertical/horizontal layout structure.
Integrated with existing main.py functionality.
"""

import sys
import os
import time
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QGridLayout, QFrame, QGraphicsView,
                            QGroupBox, QSpinBox, QDial, QComboBox, QPushButton,
                            QLabel, QRadioButton, QCheckBox, QMenuBar, QStatusBar, QMenu, 
                            QAction, QProgressBar, QSpacerItem, QSizePolicy, QTextEdit)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

# Import modular components
from utils import dpi_manager, FONTS, load_fonts, initialize_fonts
from widgets import ( BipolarKnob, BipolarControlWidget, 
                     ResponsiveStyledButton, KnobWithControlsWidget)
from display import ResponsiveOscilloscopeDisplay, ultra_thread_manager
from pyqtgraph_display import PyQtGraphOscilloscopeDisplay
from about_dialog import AboutDialog


from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QGuiApplication, QKeySequence, QIcon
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

class MainWindow(QMainWindow):
    def __init__(self):
        QMainWindow.__init__(self)
        self.setWindowTitle("Keltron Virtual Oscilloscope")

        # Set custom window icon
        self.setupWindowIcon()


        
        
        
        # CRITICAL: Initialize fonts first
        initialize_fonts()
        print("DEBUG: Application initialized with fonts")
      
        # FLICKERING FIX: Centralized update coordination
        self.update_lock = False  # Prevent overlapping updates
        self.pending_backend_data = None  # Buffer for backend data
        self.last_successful_update = 0  # Track update timing
        
        # ANTI-FLICKERING: Master update interval (30 FPS = 33ms)
        self.MASTER_UPDATE_INTERVAL = 33  # 30 FPS for smooth plotting without flickering

        # Performance state tracking
        self.last_update_time = 0
        self.update_batch = {}  # Batch multiple changes
        
        # ANTI-FLICKERING: Rate limiting for display updates
        self.last_display_update_time = 0
        self.min_display_update_interval = 0.033  # 30 FPS minimum (33ms)
    
        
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
        self.channel_individual_voltage_range = [1, 1, 1, 1]  # Individual voltage range multipliers for each channel (0-4)
        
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
        
        #self.setupUI()
        
        # CRITICAL: Create scope_display BEFORE setup_new_ui() so it's available when graph frame is created
        USE_PYQTGRAPH = True
        
        if USE_PYQTGRAPH:
            self.scope_display = PyQtGraphOscilloscopeDisplay()
            self.scope_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            
            # Connect backend manager to display
            self.scope_display.data_source_manager = self.backend_manager
            
            # CRITICAL: DO NOT auto-enable channels on startup
            # Channels should only plot when user explicitly configures and toggles them
            # Load backend config but don't auto-enable channels
            try:
                # Load configuration but don't auto-enable channels
                config = self.config_manager.get_config()
                self.backend_manager.load_config()
                self.scope_display.backend_enabled = True
                
                # CRITICAL: Keep all channels DISABLED on startup
                # User must configure via CONFIG button and toggle channels manually
                for i in range(4):
                    self.channel_enabled[i] = False
                    self.scope_display.setChannelEnabled(i, False)
                
                print("🔧 STARTUP: All channels disabled - user must configure and toggle channels manually")
                
                # Connect backend data updates with rate limiting to prevent flickering
                # Backend emits at 30 FPS, but we add additional throttling for high-speed COM ports
                # Single throttled connection handles both display and math updates
                self.backend_manager.data_updated.connect(self.onBackendDataUpdatedThrottled)
                
            except Exception as e:
                print(f"❌ BACKEND: Error during activation - {e}")
        else:
            self.scope_display = ResponsiveOscilloscopeDisplay()
        
        # Update knob value display after UI widgets are created
        self.setup_new_ui()
        self.connect_controls_to_backend()
        self.initialize_discrete_voltage_system()
        
        # Initialize individual channel voltage displays
        self.initialize_individual_voltage_displays()
        
        self.updateTerminalDisplay()
    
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
        
        # Create menu bar
        self.create_menu_bar()
        print("✅ Menu bar created successfully") 

##setupresponsivewindow 660-691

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


    def initialize_discrete_voltage_system(self):
        """Initialize the new discrete voltage system"""
        # New discrete voltage division system
        self.voltage_steps = [0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0]  # Discrete voltage steps
        self.voltage_step_index = 3  # Start at 1.0V (index 3)
        self.voltage_range_multipliers = [0.1, 1.0, 10.0, 100.0, 1000.0]  # Range multipliers
        self.voltage_range_index = 1  # Start at 1x multiplier
        
        print("🔧 VOLTAGE: Initialized discrete voltage system")
    
    def initialize_individual_voltage_displays(self):
        """Initialize individual channel voltage display labels with default values"""
        print("🔧 INITIALIZING: Individual channel voltage displays")
        
        for i in range(4):
            voltage_display_name = f"CH{i+1}_Voltage_Display"
            if hasattr(self, voltage_display_name):
                # Set default voltage display (1.0V * 1x = 1.0V)
                voltage_display = getattr(self, voltage_display_name)
                voltage_display.setText("1.0V")
                print(f"🔧 INITIALIZING: CH{i+1} voltage display set to 1.0V")
        
        print("✅ Individual channel voltage displays initialized")

    def setup_new_ui(self):
        """Setup the new UI layout while preserving backend functionality"""
        # Clear the existing central widget
        if hasattr(self, 'centralwidget'):
            self.centralwidget.deleteLater()
        
        # Create new central widget
        self.centralwidget = QWidget()
        self.setCentralWidget(self.centralwidget)
        
        # Create main vertical layout for the central widget
        self.mainVerticalLayout = QVBoxLayout(self.centralwidget)
        self.mainVerticalLayout.setContentsMargins(10, 10, 10, 10)
        self.mainVerticalLayout.setSpacing(0)
        
        # Create single oscilloscope frame containing all widgets
        self.oscilloscopeFrame = QFrame()
        self.oscilloscopeFrame.setFrameShape(QFrame.StyledPanel)
        self.oscilloscopeFrame.setFrameShadow(QFrame.Raised)
        self.oscilloscopeFrame.setStyleSheet("""
            QFrame {
                background-color: #2a2a2a;
                border: 2x solid #555555;
                border-radius: 6x;
                margin: 0px;
            }
        """)
        self.oscilloscopeFrame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.oscilloscopeFrame.setMinimumSize(1000, 700)  # Ensure minimum size for proper graph display
        
        # Create main horizontal layout for left and right sections inside the oscilloscope frame
        self.mainHorizontalLayout = QHBoxLayout(self.oscilloscopeFrame)
        self.mainHorizontalLayout.setContentsMargins(15, 15, 15, 15)
        self.mainHorizontalLayout.setSpacing(15)
        
        # Set size policy for central widget to expand properly
        self.centralwidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Create all panels and widgets
        self.create_left_section()
        self.create_right_section()
        
        # Set stretch factors: left section gets 75%, right section gets 25% for better graph visibility
        self.mainHorizontalLayout.addLayout(self.leftVerticalLayout, 8)  # 75% of space for graph area
        self.mainHorizontalLayout.addLayout(self.rightVerticalLayout, 2)  # 25% of space for controls
        
        # Add the oscilloscope frame to the main layout
        self.mainVerticalLayout.addWidget(self.oscilloscopeFrame)
        
        # Note: scope_display is now created BEFORE setup_new_ui() in __init__
        # so it's available when create_graph_frame() is called
        # Note: Menu bar and status bar are already created by parent class
        
    def create_left_section(self):
        """Create the left section with graph, channel panels, and control panel"""
        self.leftVerticalLayout = QVBoxLayout()
        self.leftVerticalLayout.setContentsMargins(0, 0, 0, 0)
        self.leftVerticalLayout.setSpacing(6)
        
        # Create graph frame
        self.create_graph_frame()
        
        # Create channel section
        self.create_channel_section()
        
        # Create control section
        self.create_control_section()
        
        # Add components to left section - Fixed proportions for proper visibility
        self.leftVerticalLayout.addWidget(self.graphframe, 5)  # Graph gets more space but not overwhelming
        self.leftVerticalLayout.addLayout(self.channelHorizontalLayout, 1)  # Channel panels
        self.leftVerticalLayout.addWidget(self.Control_Button_Panel, 0)  # Control panel (fixed height - ensures AUTO button is visible)
        
    def create_right_section(self):
        """Create the right section with timebase, trigger, cursor, measurement display, and cursor toggle"""
        self.rightVerticalLayout = QVBoxLayout()
        self.rightVerticalLayout.setContentsMargins(0, 0, 0, 0)
        self.rightVerticalLayout.setSpacing(6)
        
        # Create top panels (timebase, trigger, cursor) - keep horizontal stacking
        self.create_top_panels()
        
        # Create measurement display
        self.create_measurement_display()
        
        # Create FFT and Math panels
        self.create_fft_math_panels()
        
        # Create cursor toggle panel
        self.create_cursor_toggle_panel()
        
        # Add components to right section
        self.rightVerticalLayout.addLayout(self.topPanelsHorizontalLayout, 1)  # Top panels
        self.rightVerticalLayout.addWidget(self.measure_display, 2)  # Measurement display
        self.rightVerticalLayout.addLayout(self.fftMathHorizontalLayout, 1)  # FFT/Math panels
        self.rightVerticalLayout.addWidget(self.Cursor_Toggle_Panel, 0)  # Cursor toggle (fixed height)
        
    def create_measurement_display(self):
        """Create measurement display widget - matching existing implementation"""
        self.measure_display = QWidget()
        self.measure_display.setStyleSheet("""
            QWidget {
                background: #2A2A2A;
                border: 2px solid #000000;
                border-radius: 8px;
                margin: 0px;
                padding: 0px;
            }
        """)
        self.measure_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        # Increased height for better measurement display visibility
        self.measure_display.setMinimumHeight(180)
        self.measure_display.setMaximumHeight(220)
        
        # Create terminal layout - matching existing implementation
        terminal_main_layout = QHBoxLayout()
        terminal_main_layout.setContentsMargins(12, 12, 12, 12)
        terminal_main_layout.setSpacing(0)
        self.measure_display.setLayout(terminal_main_layout)
        
        # Left column - Measurements (Scrollable) - matching existing implementation
        self.measurements_display = QTextEdit()
        self.measurements_display.setReadOnly(True)  # Make it read-only
        self.measurements_display.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.measurements_display.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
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
                line-height: 1.6;
            }
            QTextEdit QScrollBar:vertical {
                background: rgba(0, 40, 40, 0.8);
                width: 12px;
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 6px;
            }
            QTextEdit QScrollBar::handle:vertical {
                background: rgba(0, 255, 255, 0.6);
                border-radius: 6px;
                min-height: 20px;
            }
            QTextEdit QScrollBar::handle:vertical:hover {
                background: rgba(0, 255, 255, 0.8);
            }
        """)
        
        # Vertical cyan separator line - matching existing implementation
        separator = QLabel()
        separator.setStyleSheet("""
            QLabel {
                background: rgba(0, 255, 255, 0.6);
                border: none;
                margin: 8px 0px;
            }
        """)
        separator.setFixedWidth(2)
        
        # Right column - System data (Scrollable) - matching existing implementation
        self.system_display = QTextEdit()
        self.system_display.setReadOnly(True)  # Make it read-only
        self.system_display.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.system_display.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.system_display.setStyleSheet("""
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
                line-height: 1.6;
            }
            QTextEdit QScrollBar:vertical {
                background: rgba(0, 40, 40, 0.8);
                width: 12px;
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 6px;
            }
            QTextEdit QScrollBar::handle:vertical {
                background: rgba(0, 255, 255, 0.6);
                border-radius: 6px;
                min-height: 20px;
            }
            QTextEdit QScrollBar::handle:vertical:hover {
                background: rgba(0, 255, 255, 0.8);
            }
        """)
        
        # Add widgets to terminal layout - matching existing implementation
        terminal_main_layout.addWidget(self.measurements_display, 1)
        terminal_main_layout.addWidget(separator, 0)
        terminal_main_layout.addWidget(self.system_display, 1)
        
    def create_upper_section(self):
        """Create the upper section with graph and right panels"""
        self.upperHorizontalLayout = QHBoxLayout()
        self.upperHorizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.upperHorizontalLayout.setSpacing(6)
        
        # Create graph frame
        self.create_graph_frame()
        
        # Create right upper section
        self.create_right_upper_section()
        
        # Set stretch factors: graph frame gets less space, right panels get more (to accommodate larger timebase dials)
        self.upperHorizontalLayout.addWidget(self.graphframe, 2)  # 2/3 of space (67%)
        self.upperHorizontalLayout.addLayout(self.rightUpperVerticalLayout, 1)  # 1/3 of space (33%)
        
        # Set stretch factors for main sections - reduced upper section to move graph down
        self.mainVerticalLayout.addLayout(self.upperHorizontalLayout, 2)  # Upper section gets less space to move graph down
        
    def create_graph_frame(self):
        """Create the main graph display frame using existing PyQtGraph display"""
        self.graphframe = QFrame()
        self.graphframe.setFrameShape(QFrame.StyledPanel)
        self.graphframe.setFrameShadow(QFrame.Raised)
        
        # Add proper styling with border to match the overall design
        self.graphframe.setStyleSheet("""
            QFrame {
                background-color: #1a1a1a;
                border: 1px solid #444444;
                border-radius:1px;
                margin: 0px;
            }
        """)
        
        # Set proper size policy to ensure graph displays fully
        self.graphframe.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.graphframe.setMinimumHeight(100)  # Ensure minimum height for proper display
        self.graphframe.setMinimumWidth(400)   # Ensure minimum width for proper display
        
        self.graphVerticalLayout = QVBoxLayout(self.graphframe)
        self.graphVerticalLayout.setContentsMargins(5, 5, 5, 5)  # Add small margins for better appearance
        self.graphVerticalLayout.setSpacing(0)
        
        # Use the existing PyQtGraph display from parent class
        if hasattr(self, 'scope_display'):
            self.graphView = self.scope_display
            # Ensure the graph view fills the frame properly
            self.graphView.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.graphView.setMinimumHeight(250)  # Ensure minimum height for graph
            self.graphView.setMinimumWidth(100)#ensure minimum width for graph
            self.graphVerticalLayout.addWidget(self.graphView)
        else:
            # Fallback to QGraphicsView if scope_display is not available
            self.graphView = QGraphicsView()
            self.graphView.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.graphView.setMinimumHeight(250)  # Ensure minimum height for graph
            self.graphView.setMinimumWidth(100)   # Ensure minimum width for graph
            self.graphVerticalLayout.addWidget(self.graphView)
        
    def create_right_upper_section(self):
        """Create the right upper section with panels and measure display"""
        self.rightUpperVerticalLayout = QVBoxLayout()
        self.rightUpperVerticalLayout.setContentsMargins(0, 0, 0, 0)
        self.rightUpperVerticalLayout.setSpacing(6)
        
        # Create top panels horizontal layout (Timebase, Trigger, Cursor)
        self.create_top_panels()
        
        # Create terminal display widget - matching existing implementation
        self.measure_display = QWidget()
        self.measure_display.setStyleSheet("""
            QWidget {
                background: #2A2A2A;
                border: 2px solid #000000;
                border-radius: 8px;
                margin: 0px;
                padding: 0px;
            }
        """)
        self.measure_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        # Increased height for better measurement display visibility
        self.measure_display.setMinimumHeight(180)
        self.measure_display.setMaximumHeight(220)
        
        # Create terminal layout - matching existing implementation
        terminal_main_layout = QHBoxLayout()
        terminal_main_layout.setContentsMargins(12, 12, 12, 12)
        terminal_main_layout.setSpacing(0)
        self.measure_display.setLayout(terminal_main_layout)
        
        # Left column - Measurements (Scrollable) - matching existing implementation
        self.measurements_display = QTextEdit()
        self.measurements_display.setReadOnly(True)  # Make it read-only
        self.measurements_display.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.measurements_display.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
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
                line-height: 1.6;
            }
            QTextEdit QScrollBar:vertical {
                background: rgba(0, 40, 40, 0.8);
                width: 12px;
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 6px;
            }
            QTextEdit QScrollBar::handle:vertical {
                background: rgba(0, 255, 255, 0.6);
                border-radius: 6px;
                min-height: 20px;
            }
            QTextEdit QScrollBar::handle:vertical:hover {
                background: rgba(0, 255, 255, 0.8);
            }
        """)
        
        # Vertical cyan separator line - matching existing implementation
        separator = QLabel()
        separator.setStyleSheet("""
            QLabel {
                background: rgba(0, 255, 255, 0.6);
                border: none;
                margin: 8px 0px;
            }
        """)
        separator.setFixedWidth(2)
        
        # Right column - System data (Scrollable) - matching existing implementation
        self.system_display = QTextEdit()
        self.system_display.setReadOnly(True)  # Make it read-only
        self.system_display.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.system_display.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.system_display.setStyleSheet("""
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
                line-height: 1.6;
            }
            QTextEdit QScrollBar:vertical {
                background: rgba(0, 40, 40, 0.8);
                width: 12px;
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 6px;
            }
            QTextEdit QScrollBar::handle:vertical {
                background: rgba(0, 255, 255, 0.6);
                border-radius: 6px;
                min-height: 20px;
            }
            QTextEdit QScrollBar::handle:vertical:hover {
                background: rgba(0, 255, 255, 0.8);
            }
        """)
        
        # Add widgets to terminal layout - matching existing implementation
        terminal_main_layout.addWidget(self.measurements_display, 1)
        terminal_main_layout.addWidget(separator, 0)
        terminal_main_layout.addWidget(self.system_display, 1)
        
        self.rightUpperVerticalLayout.addLayout(self.topPanelsHorizontalLayout)
        self.rightUpperVerticalLayout.addWidget(self.measure_display)
        
    def create_top_panels(self):
        """Create the top panels (Timebase, Trigger) with 70:30 ratio"""
        self.topPanelsHorizontalLayout = QHBoxLayout()
        self.topPanelsHorizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.topPanelsHorizontalLayout.setSpacing(6)
        # Set 70:30 ratio for timebase and trigger panels
        self.topPanelsHorizontalLayout.setStretch(0, 7)  # Timebase panel (70%)
        self.topPanelsHorizontalLayout.setStretch(1, 3)  # Trigger panel (30%)
        
        # Timebase Panel
        self.create_timebase_panel()
        
        # Trigger Panel
        self.create_trigger_panel()
        
        self.topPanelsHorizontalLayout.addWidget(self.Time_Div_Pannel)
        self.topPanelsHorizontalLayout.addWidget(self.TriggerPanel)
        
    def create_fft_math_panels(self):
        """Create FFT, Math, and Console A panels for the right section"""
        self.fftMathHorizontalLayout = QHBoxLayout()
        self.fftMathHorizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.fftMathHorizontalLayout.setSpacing(6)
        # Ensure equal distribution of space among panels
        self.fftMathHorizontalLayout.setStretch(0, 1)  # FFT panel
        self.fftMathHorizontalLayout.setStretch(1, 1)  # Math panel
        self.fftMathHorizontalLayout.setStretch(2, 1)  # Console A panel
        
        # FFT Panel
        self.create_fft_panel()
        
        # Math Panel
        self.create_math_panel()
        
        # Console A Panel (Cursor Panel)
        self.create_cursor_panel()
        
        self.fftMathHorizontalLayout.addWidget(self.FFTpanel)
        self.fftMathHorizontalLayout.addWidget(self.MathPanel)
        self.fftMathHorizontalLayout.addWidget(self.CursorPanel)
        
    def create_timebase_panel(self):
        """Create Timebase Panel"""
        self.Time_Div_Pannel = QGroupBox("Timebase")
        self.Time_Div_Pannel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Set minimum height to accommodate larger dials
        self.Time_Div_Pannel.setMinimumHeight(200)  # Increased height to accommodate larger dials
        # Make timebase panel header white
        self.Time_Div_Pannel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 1px solid #555555;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 5px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
        self.timeDivGridLayout = QGridLayout(self.Time_Div_Pannel)
        self.timeDivGridLayout.setContentsMargins(6, 6, 6, 6)
        self.timeDivGridLayout.setSpacing(4)
        
        # Time base range spinbox (acts as multiplier/scale factor) - LEFT ALIGNED
        self.timebaserange = QSpinBox()
        self.timebaserange.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        self.timebaserange.setRange(-3, 3)  # Range multiplier (-3 to +3, matching existing)
        self.timebaserange.setValue(0)  # Default multiplier (x1)
        self.timebaserange.setSuffix("x")  # Add 'x' suffix to indicate multiplier
        self.timebaserange.setMinimumSize(40, 25)  # Appropriate size for left alignment
        self.timebaserange.setMaximumSize(50, 30)  # Good size for left column
        
        # Time base dial (fine adjustment) - SIZE TO FIT WITHIN WIDGET
        self.timebasedial = QDial()
        self.timebasedial.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.timebasedial.setRange(0, 100)  # Fine adjustment range (matching existing)
        self.timebasedial.setValue(25)  # Default value (matching existing initial_val=25)
        self.timebasedial.setNotchesVisible(True)  # Show notches
        self.timebasedial.setMinimumSize(80, 80)  # Size that fits within widget
        self.timebasedial.setMaximumSize(100, 100)  # Maximum that stays within boundaries
        
        # Time base value label (shows calculated value) - OPTIMIZED LED DISPLAY
        self.timebaseValueLabel = QLabel("2.5ms")  # Initial value matching existing
        self.timebaseValueLabel.setAlignment(Qt.AlignCenter)
        self.timebaseValueLabel.setMaximumSize(60, 25)  # Optimized size for right alignment
        self.timebaseValueLabel.setMinimumSize(50, 20)  # Appropriate size for layout
        self.timebaseValueLabel.setStyleSheet("""
            QLabel { 
                background-color: #000000; 
                color: #00FF00;
                border: 2px solid #333333; 
                border-radius: 4px;
                padding: 2px;
                font-family: 'Courier New', monospace;
                font-size: 10px;
                font-weight: bold;
                text-shadow: 0 0 3px #00FF00;
            }
        """)
        
        # Voltage division spinbox (acts as range multiplier) - LEFT ALIGNED
        self.voltageDivisionSpinBox = QSpinBox()
        self.voltageDivisionSpinBox.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        self.voltageDivisionSpinBox.setRange(0, 4)  # Range multiplier (0-4 for 0.1x to 1000x)
        self.voltageDivisionSpinBox.setValue(1)  # Default multiplier (1x)
        self.voltageDivisionSpinBox.setSuffix("x")  # Add 'x' suffix to indicate multiplier
        self.voltageDivisionSpinBox.setMinimumSize(40, 25)  # Appropriate size for left alignment
        self.voltageDivisionSpinBox.setMaximumSize(50, 30)  # Good size for left column
        
        # Voltage division dial (fine adjustment) - SIZE TO FIT WITHIN WIDGET
        self.voltagadivisondial = QDial()
        self.voltagadivisondial.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.voltagadivisondial.setRange(0, 100)  # Fine adjustment range (matching existing)
        self.voltagadivisondial.setValue(40)  # Default value (matching existing initial_val=40)
        self.voltagadivisondial.setNotchesVisible(True)  # Show notches
        self.voltagadivisondial.setMinimumSize(80, 80)  # Size that fits within widget
        self.voltagadivisondial.setMaximumSize(100, 100)  # Maximum that stays within boundaries
        
        # Voltage division value label (shows calculated value) - OPTIMIZED LED DISPLAY
        self.voltageValueLabel = QLabel("40.0V")  # Initial value matching existing
        self.voltageValueLabel.setAlignment(Qt.AlignCenter)
        self.voltageValueLabel.setMaximumSize(60, 25)  # Optimized size for right alignment
        self.voltageValueLabel.setMinimumSize(50, 20)  # Appropriate size for layout
        self.voltageValueLabel.setStyleSheet("""
            QLabel { 
                background-color: #000000; 
                color: #00FF00;
                border: 2px solid #333333; 
                border-radius: 4px;
                padding: 2px;
                font-family: 'Courier New', monospace;
                font-size: 10px;
                font-weight: bold;
                text-shadow: 0 0 3px #00FF00;
            }
        """)
        
        # Connect value changes to update calculated values
        self.timebasedial.valueChanged.connect(self.update_timebase_label)
        self.timebaserange.valueChanged.connect(self.update_timebase_label)
        self.voltagadivisondial.valueChanged.connect(self.update_voltage_label)
        self.voltageDivisionSpinBox.valueChanged.connect(self.update_voltage_label)
        
        # Add descriptive labels with white color
        timebaseRangeLabel = QLabel("Time/Div:")
        timebaseRangeLabel.setAlignment(Qt.AlignCenter)
        timebaseRangeLabel.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        
        
        
        voltageRangeLabel = QLabel("Volt/Div:")
        voltageRangeLabel.setAlignment(Qt.AlignCenter)
        voltageRangeLabel.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        
        
        
        # Layout: Dials aligned to top equal with their labels
        # Set row stretch for proper alignment
        self.timeDivGridLayout.setRowStretch(0, 1)  # Time base label and dial row
        self.timeDivGridLayout.setRowStretch(1, 1)  # Voltage label and dial row
        
        # Time base row - Dial aligned to top equal with label
        self.timeDivGridLayout.addWidget(timebaseRangeLabel, 0, 0)  # Time/div label
        self.timeDivGridLayout.addWidget(self.timebasedial, 0, 1)  # Time/div dial aligned to top with label
        self.timeDivGridLayout.addWidget(self.timebaserange, 0, 2)  # Time/div spinbox
        self.timeDivGridLayout.addWidget(self.timebaseValueLabel, 0, 3)  # Time/div LED
        
        # Voltage division row - Dial aligned to top equal with label
        self.timeDivGridLayout.addWidget(voltageRangeLabel, 1, 0)  # Volt/div label
        self.timeDivGridLayout.addWidget(self.voltagadivisondial, 1, 1)  # Volt/div dial aligned to top with label
        self.timeDivGridLayout.addWidget(self.voltageDivisionSpinBox, 1, 2)  # Volt/div spinbox
        self.timeDivGridLayout.addWidget(self.voltageValueLabel, 1, 3)  # Volt/div LED
        
        # Set column stretch for proper alignment
        self.timeDivGridLayout.setColumnStretch(0, 1)  # Labels column
        self.timeDivGridLayout.setColumnStretch(1, 4)  # Dials column (maximum space)
        self.timeDivGridLayout.setColumnStretch(2, 1)  # Spinboxes column
        self.timeDivGridLayout.setColumnStretch(3, 1)  # LEDs column
        
        # Set top alignment for dials to match their labels
        self.timeDivGridLayout.setAlignment(timebaseRangeLabel, Qt.AlignTop)
        self.timeDivGridLayout.setAlignment(self.timebasedial, Qt.AlignTop)
        self.timeDivGridLayout.setAlignment(voltageRangeLabel, Qt.AlignTop)
        self.timeDivGridLayout.setAlignment(self.voltagadivisondial, Qt.AlignTop)
        
    def create_trigger_panel(self):
        """Create Trigger Panel"""
        self.TriggerPanel = QGroupBox("Trigger")
        self.TriggerPanel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Match the timebase panel height for perfect top and bottom alignment
        self.TriggerPanel.setMinimumHeight(200)  # Match timebase panel height for perfect alignment
        # Make trigger panel header white
        self.TriggerPanel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 1px solid #555555;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 5px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
        self.triggerVerticalLayout = QVBoxLayout(self.TriggerPanel)
        self.triggerVerticalLayout.setContentsMargins(6, 6, 6, 6)
        self.triggerVerticalLayout.setSpacing(4)
        
        # Trigger dial - matching existing implementation
        self.Trigger_Dial = QDial()
        self.Trigger_Dial.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.Trigger_Dial.setRange(0, 100)  # Matching existing range
        self.Trigger_Dial.setValue(50)  # Matching existing initial value
        self.Trigger_Dial.setNotchesVisible(True)
        self.Trigger_Dial.setMaximumSize(60, 60)  # Reduced size for trigger dial
        
        # Trigger value display label - matching existing implementation
        self.trigger_value_label = QLabel("Trigger: 50.0%")
        self.trigger_value_label.setAlignment(Qt.AlignCenter)
        self.trigger_value_label.setStyleSheet("""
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
        
        # Channel selection combo box - matching existing implementation
        self.Channel_Selection_2 = QComboBox()
        self.Channel_Selection_2.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.Channel_Selection_2.setMaximumHeight(25)
        # Add channel options with None as default (matching existing format)
        self.Channel_Selection_2.addItems(["None", "Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.Channel_Selection_2.setCurrentText("None")  # Set None as default
        # Set white background for better visibility
        self.Channel_Selection_2.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        # Edge selection combo box - matching existing implementation
        self.Edge_Selection = QComboBox()
        self.Edge_Selection.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.Edge_Selection.setMaximumHeight(25)
        # Add edge options (matching existing format)
        self.Edge_Selection.addItems(["Rising Edge", "Falling Edge"])
        self.Edge_Selection.setCurrentText("Rising Edge")  # Set Rising Edge as default
        # Set white background for better visibility
        self.Edge_Selection.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        # Mode selection combo box - matching existing implementation
        self.Mode_Selection_2 = QComboBox()
        self.Mode_Selection_2.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.Mode_Selection_2.setMaximumHeight(25)
        # Add mode options with None as default (matching existing order)
        self.Mode_Selection_2.addItems(["None", "Normal", "Auto", "Single"])
        self.Mode_Selection_2.setCurrentText("None")  # Set None as default
        # Set white background for better visibility
        self.Mode_Selection_2.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        # Center the trigger dial horizontally
        self.triggerVerticalLayout.addWidget(self.Trigger_Dial, 0, Qt.AlignHCenter)
        self.triggerVerticalLayout.addWidget(self.trigger_value_label)
        self.triggerVerticalLayout.addWidget(self.Channel_Selection_2)
        self.triggerVerticalLayout.addWidget(self.Mode_Selection_2)
        self.triggerVerticalLayout.addWidget(self.Edge_Selection)
        
    def create_cursor_panel(self):
        """Create Cursor Panel - matching existing Console A implementation"""
        self.CursorPanel = QGroupBox("Console A")
        self.CursorPanel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Match the timebase panel size by setting minimum height
        self.CursorPanel.setMinimumHeight(150)  # Reduced height for cursor panel
        # Make cursor panel header white
        self.CursorPanel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 1px solid #555555;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 5px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
        self.cursorPanelVerticalLayout = QVBoxLayout(self.CursorPanel)
        self.cursorPanelVerticalLayout.setContentsMargins(6, 6, 6, 6)
        self.cursorPanelVerticalLayout.setSpacing(4)
        
        # Initialize cursor panel attributes - matching existing implementation
        self.control_mode = "none"
        self.saved_positions = {}
        
        # Control knob widget - matching existing implementation
        self.control_knob_widget = QDial()  # Using QDial as fallback for BipolarControlWidget
        self.control_knob_widget.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.control_knob_widget.setRange(-100, 100)  # Bipolar range
        self.control_knob_widget.setValue(0)  # Center position
        self.control_knob_widget.setNotchesVisible(True)
        self.control_knob_widget.setMaximumSize(60, 60)  # Reduced size for cursor control dial
        
        # Knob value display label - matching existing implementation
        self.knob_value_label = QLabel("None: No Control")
        self.knob_value_label.setAlignment(Qt.AlignCenter)
        self.knob_value_label.setStyleSheet("""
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
        
        # Mode dropdown - matching existing implementation
        self.mode_dropdown = QComboBox()
        self.mode_dropdown.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.mode_dropdown.setMaximumHeight(25)
        self.mode_dropdown.addItems([
            "None", "Cursor X1", "Cursor X2", "Cursor Y1", "Cursor Y2", "Cursor FFT"
        ])
        self.mode_dropdown.setCurrentText("None")
        # Set white background for better visibility
        self.mode_dropdown.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        # Action dropdown - matching existing implementation
        self.action_dropdown = QComboBox()
        self.action_dropdown.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.action_dropdown.setMaximumHeight(25)
        self.action_dropdown.addItems(["Reset", "Save"])
        self.action_dropdown.setCurrentText("Reset")
        # Set white background for better visibility
        self.action_dropdown.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        # Add widgets to layout
        # Center the control knob widget horizontally
        self.cursorPanelVerticalLayout.addWidget(self.control_knob_widget, 0, Qt.AlignHCenter)
        self.cursorPanelVerticalLayout.addWidget(self.knob_value_label)
        self.cursorPanelVerticalLayout.addWidget(self.mode_dropdown)
        self.cursorPanelVerticalLayout.addWidget(self.action_dropdown)
        
    def create_middle_section(self):
        """Create the middle section with channels, Cursor Toggle, and FFT/Math panels"""
        self.middleHorizontalLayout = QHBoxLayout()
        self.middleHorizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.middleHorizontalLayout.setSpacing(6)
        
        # Create left side vertical layout for channel panels with spacer
        self.create_middle_left_section()
        
        # Create right side vertical layout for cursor toggle and FFT/Math panels
        self.create_middle_right_section()
        
        # Set stretch factors: left side gets 2/3, right side gets 1/3
        self.middleHorizontalLayout.addLayout(self.middleLeftVerticalLayout, 2)  # 2/3 of space (67%)
        self.middleHorizontalLayout.addLayout(self.middleRightVerticalLayout, 1)  # 1/3 of space (33%)
        
        self.mainVerticalLayout.addLayout(self.middleHorizontalLayout, 1)  # Middle section gets less space
        
    def create_middle_left_section(self):
        """Create the left side of middle section with spacer and channel panels"""
        self.middleLeftVerticalLayout = QVBoxLayout()
        self.middleLeftVerticalLayout.setContentsMargins(0, 0, 0, 0)
        self.middleLeftVerticalLayout.setSpacing(6)
        
        # Create channel horizontal layout
        self.create_channel_section()
        
        # Add vertical spacer to push channel panels down to align with bottom of cursor toggle panel
        vertical_spacer = QSpacerItem(20, 20, QSizePolicy.Minimum, QSizePolicy.Expanding)
        self.middleLeftVerticalLayout.addItem(vertical_spacer)
        
        # Add channel panels at the bottom
        self.middleLeftVerticalLayout.addLayout(self.channelHorizontalLayout)
        
    def create_channel_section(self):
        """Create the channel section with CH1-CH4"""
        self.channelHorizontalLayout = QHBoxLayout()
        self.channelHorizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.channelHorizontalLayout.setSpacing(6)
        
        # Create individual channel panels
        self.create_channel_panel("CH1", "CH1_Voltage", "CH1_Y", "label_5", "label_6", "CH1: V", "CH1: Y", "CH1_Toggle_Button")
        self.create_channel_panel("CH2", "CH2_Voltage", "CH2_Y", "label_7", "label_8", "CH2: V", "CH2: Y", "CH2_Toggle_Button")
        self.create_channel_panel("CH3", "CH3_Voltage", "CH3_Y", "label_9", "label_10", "CH3: V", "CH3: Y", "CH3_Toggle_Button")
        self.create_channel_panel("CH4", "CH4_Voltage", "CH4_Y", "label_11", "label_12", "CH4: V", "CH4: Y", "CH4_Toggle_Button")
        
        self.channelHorizontalLayout.addWidget(self.Channel1XY)
        self.channelHorizontalLayout.addWidget(self.Channel2XY)
        self.channelHorizontalLayout.addWidget(self.Channel3XY)
        self.channelHorizontalLayout.addWidget(self.Channel4XY)
        
    def create_middle_right_section(self):
        """Create the right side of middle section with cursor toggle and FFT/Math panels"""
        self.middleRightVerticalLayout = QVBoxLayout()
        self.middleRightVerticalLayout.setContentsMargins(0, 0, 0, 0)
        self.middleRightVerticalLayout.setSpacing(6)
        
        # Create FFT and Math panels first
        self.create_fft_math_panels()
        
        # Create Cursor Toggle Panel
        self.create_cursor_toggle_panel()
        
        # Add FFT/Math panels at the top
        self.middleRightVerticalLayout.addLayout(self.fftMathHorizontalLayout)
        
        # Add Cursor Toggle panel below
        self.middleRightVerticalLayout.addWidget(self.Cursor_Toggle_Panel)
        
    def create_channel_panel(self, title, x_dial_name, y_dial_name, x_label_name, y_label_name, x_text, y_text, button_name):
        """Create individual channel panel with voltage division and Y position controls"""
        group_box = QGroupBox(title)
        group_box.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Make panel header white
        group_box.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 1px solid #555555;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 5px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
        layout = QGridLayout(group_box)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        
        # Get channel index from title (CH1 -> 0, CH2 -> 1, etc.)
        channel_idx = int(title[-1]) - 1
        
        # Channel toggle button - matching existing implementation
        button = QPushButton(title)
        button.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        button.setCheckable(True)  # Make it toggleable like existing channel buttons
        button.setChecked(False)   # Start with all channels hidden (matching existing behavior)
        
        # Set channel-specific colors - matching existing implementation
        channel_colors = ['#00FFFF', '#FFFF00', '#FF00FF', '#00FF00']  # Cyan, Yellow, Magenta, Green
        channel_color = channel_colors[channel_idx] if channel_idx < len(channel_colors) else '#FFFFFF'
        
        # Apply styling - fluorescent white background with LED glow effect when on
        button.setStyleSheet(f"""
            QPushButton {{
                background: #2A2A2A;
                color: {channel_color};
                border: 2px solid #000000;
                border-radius: 10px;
                font-family: 'Arial';
                font-size: 13px;
                font-weight: 600;
                padding: 8px;
            }}
            QPushButton:checked {{
                background: #FFFFFF;
                color: {channel_color};
                border: 2px solid #000000;
                border-radius: 10px;
                font-weight: 700;
                text-shadow: 0 0 8px {channel_color}, 0 0 12px {channel_color}, 0 0 16px {channel_color};
            }}
        """)
        
        setattr(self, button_name, button)
        layout.addWidget(button, 0, 0, 1, 2)
        
        # Individual Voltage Division dial (infinite rotation for fine voltage adjustment)
        channel_idx = int(title.replace("CH", "")) - 1  # Extract channel index (0-3)
        voltage_dial = InfiniteRotationDial(size=60, channel_idx=channel_idx, axis='voltage')
        voltage_dial.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        voltage_dial.setMaximumSize(60, 60)  # Limit maximum size for channel dials
        setattr(self, x_dial_name, voltage_dial)  # Keep x_dial_name for compatibility but it's now voltage dial
        
        # Y position dial (infinite rotation for vertical movement)
        y_dial = InfiniteRotationDial(size=60, channel_idx=channel_idx, axis='y')
        y_dial.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        y_dial.setMaximumSize(60, 60)  # Limit maximum size for channel dials
        setattr(self, y_dial_name, y_dial)
        
        # Labels with center alignment and white color - updated for voltage division
        voltage_label = QLabel(x_text.replace("X", "V"))  # Change "CH1: X" to "CH1: V"
        voltage_label.setAlignment(Qt.AlignCenter)
        voltage_label.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        voltage_label.setStyleSheet("""
            QLabel {
                color: rgba(240, 240, 240, 0.95);
                font-family: 'Arial';
                font-size: 10px;
                font-weight: 500;
                background: transparent;
                border: none;
                padding: 2px;
                margin: 0px;
            }
        """)
        setattr(self, x_label_name, voltage_label)
        
        y_label = QLabel(y_text)
        y_label.setAlignment(Qt.AlignCenter)
        y_label.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        y_label.setStyleSheet("""
            QLabel {
                color: rgba(240, 240, 240, 0.95);
                font-family: 'Arial';
                font-size: 10px;
                font-weight: 500;
                background: transparent;
                border: none;
                padding: 2px;
                margin: 0px;
            }
        """)
        setattr(self, y_label_name, y_label)
        
        # Individual voltage range spinbox for each channel
        voltage_range_spinbox = QSpinBox()
        voltage_range_spinbox.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        voltage_range_spinbox.setRange(0, 4)  # Range multiplier (0-4 for 0.1x to 1000x)
        voltage_range_spinbox.setValue(1)  # Default multiplier (1x)
        voltage_range_spinbox.setSuffix("x")  # Add 'x' suffix to indicate multiplier
        voltage_range_spinbox.setMinimumSize(35, 20)  # Compact size
        voltage_range_spinbox.setMaximumSize(45, 25)  # Compact size
        setattr(self, f"CH{channel_idx+1}_Voltage_Range", voltage_range_spinbox)
        
        # Voltage division display label for each channel
        voltage_display_label = QLabel("1.0V")
        voltage_display_label.setAlignment(Qt.AlignCenter)
        voltage_display_label.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        voltage_display_label.setStyleSheet("""
            QLabel {
                color: rgba(0, 255, 255, 0.9);
                font-family: 'Courier New', monospace;
                font-size: 9px;
                font-weight: bold;
                background: rgba(0, 20, 20, 0.8);
                border: 1px solid rgba(0, 255, 255, 0.3);
                border-radius: 3px;
                padding: 1px;
                margin: 0px;
            }
        """)
        setattr(self, f"CH{channel_idx+1}_Voltage_Display", voltage_display_label)
        
        # Center the voltage and Y dials horizontally within their columns
        layout.addWidget(voltage_dial, 1, 0, Qt.AlignHCenter)
        layout.addWidget(y_dial, 1, 1, Qt.AlignHCenter)
        layout.addWidget(voltage_label, 2, 0)
        layout.addWidget(y_label, 2, 1)
        
        # Add voltage range spinbox and display label below the dials
        voltage_controls_layout = QHBoxLayout()
        voltage_controls_layout.setSpacing(2)
        voltage_controls_layout.addWidget(voltage_range_spinbox)
        voltage_controls_layout.addWidget(voltage_display_label)
        
        # Add voltage controls layout spanning both columns
        layout.addLayout(voltage_controls_layout, 3, 0, 1, 2, Qt.AlignHCenter)
        
        # Store the group box as an attribute
        setattr(self, f"Channel{title[-1]}XY", group_box)
        
        
    def create_fft_panel(self):
        """Create FFT Panel - matching existing FFT panel behavior"""
        self.FFTpanel = QGroupBox("FFT")
        self.FFTpanel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Match trigger panel size for perfect alignment
        self.FFTpanel.setMinimumHeight(150)  # Match trigger panel size
        self.FFTpanel.setMaximumHeight(150)  # Match trigger panel size for perfect alignment
        # Make FFT panel header white
        self.FFTpanel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 1px solid #555555;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 5px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
        self.fftVerticalLayout = QVBoxLayout(self.FFTpanel)
        self.fftVerticalLayout.setContentsMargins(6, 6, 6, 6)
        self.fftVerticalLayout.setSpacing(4)
        
        # FFT toggle button - matching existing implementation
        self.FFT_Toggle = QPushButton("FFT FUNCTION")
        self.FFT_Toggle.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.FFT_Toggle.setCheckable(True)  # Make it toggleable like existing implementation
        self.FFT_Toggle.setChecked(False)   # Start in OFF state
        self.FFT_Toggle.setText("OFF")      # Initial state is OFF
        
        # Initialize FFT enabled state
        self.fft_enabled = False
        
        # Channel selection combo box - matching existing implementation
        self.Channel_Selection = QComboBox()
        self.Channel_Selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.Channel_Selection.setMaximumHeight(25)
        # Add channel options with "None" as default (matching existing format)
        self.Channel_Selection.addItems(["None", "CH1", "CH2", "CH3", "CH4"])
        self.Channel_Selection.setCurrentText("None")  # Set None as default
        # Set white background for better visibility
        self.Channel_Selection.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        # Mode selection combo box (Window types) - matching existing implementation
        self.Mode_Selection = QComboBox()
        self.Mode_Selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.Mode_Selection.setMaximumHeight(25)
        # Add window mode options (matching existing format)
        self.Mode_Selection.addItems(["Window", "Hann", "Hamm", "Blackman", "Kaiser"])
        self.Mode_Selection.setCurrentText("Window")  # Set Window as default
        # Set white background for better visibility
        self.Mode_Selection.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        # Scaling selection combo box - matching existing implementation
        self.Scaling_Selection = QComboBox()
        self.Scaling_Selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.Scaling_Selection.setMaximumHeight(25)
        # Add scaling options (matching existing format)
        self.Scaling_Selection.addItems(["Scale", "Linear", "Logarithmic"])
        self.Scaling_Selection.setCurrentText("Scale")  # Set Scale as default
        # Set white background for better visibility
        self.Scaling_Selection.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        self.fftVerticalLayout.addWidget(self.FFT_Toggle)
        self.fftVerticalLayout.addWidget(self.Channel_Selection)
        self.fftVerticalLayout.addWidget(self.Mode_Selection)
        self.fftVerticalLayout.addWidget(self.Scaling_Selection)
        
    def create_math_panel(self):
        """Create Math Panel - matching existing Math panel behavior"""
        self.MathPanel = QGroupBox("Math")
        self.MathPanel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Match trigger panel size for perfect alignment
        self.MathPanel.setMinimumHeight(150)  # Match trigger panel size
        self.MathPanel.setMaximumHeight(150)  # Match trigger panel size for perfect alignment
        # Make Math panel header white
        self.MathPanel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 1px solid #555555;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 5px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
        self.mathVerticalLayout = QVBoxLayout(self.MathPanel)
        self.mathVerticalLayout.setContentsMargins(6, 6, 6, 6)
        self.mathVerticalLayout.setSpacing(4)
        
        # Math function button - matching existing implementation
        self.mathFunctionButton = QPushButton("MATH FUNCTION")
        self.mathFunctionButton.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.mathFunctionButton.setCheckable(True)  # Make it toggleable like existing implementation
        self.mathFunctionButton.setChecked(False)   # Start in OFF state
        self.mathFunctionButton.setText("OFF")      # Initial state is OFF
        
        # Initialize Math enabled state and variables - matching existing implementation
        self.math_enabled = False
        self.math_operation = "+"  # Current math operation (+, -, *, /)
        self.math_source1 = "Channel 1"  # Source channel 1
        self.math_source2 = "Channel 2"  # Source channel 2
        self.math_update_needed = True
        self.math_result_data = []
        
        # Operation selection combo box - matching existing implementation
        self.Operation_Selection = QComboBox()
        self.Operation_Selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.Operation_Selection.setMaximumHeight(25)
        # Add operation options (matching existing format)
        self.Operation_Selection.addItems(["+", "-", "*", "/"])
        self.Operation_Selection.setCurrentText("+")  # Set + as default
        # Set white background for better visibility
        self.Operation_Selection.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        # Channel source 1 combo box - matching existing implementation
        self.Channel_Source1 = QComboBox()
        self.Channel_Source1.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.Channel_Source1.setMaximumHeight(25)
        # Add channel options (matching existing format)
        self.Channel_Source1.addItems(["Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.Channel_Source1.setCurrentText("Channel 1")  # Set Channel 1 as default
        # Set white background for better visibility
        self.Channel_Source1.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        # Channel source 2 combo box - matching existing implementation
        self.Channel_Source2 = QComboBox()
        self.Channel_Source2.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.Channel_Source2.setMaximumHeight(25)
        # Add channel options (matching existing format)
        self.Channel_Source2.addItems(["Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.Channel_Source2.setCurrentText("Channel 2")  # Set Channel 2 as default
        # Set white background for better visibility
        self.Channel_Source2.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 8px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: white;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid black;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                selection-background-color: #0078d4;
                selection-color: white;
            }
        """)
        
        self.mathVerticalLayout.addWidget(self.mathFunctionButton)
        self.mathVerticalLayout.addWidget(self.Operation_Selection)
        self.mathVerticalLayout.addWidget(self.Channel_Source1)
        self.mathVerticalLayout.addWidget(self.Channel_Source2)
        
    def create_cursor_toggle_panel(self):
        """Create Cursor Toggle Panel - matching existing triangle cursor behavior"""
        self.Cursor_Toggle_Panel = QGroupBox("Cursor Toggle")
        self.Cursor_Toggle_Panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Reduced height for cursor toggle panel to prevent overlaps
        self.Cursor_Toggle_Panel.setMinimumHeight(80)
        self.Cursor_Toggle_Panel.setMaximumHeight(100)
        # Make cursor toggle panel header white
        self.Cursor_Toggle_Panel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 1px solid #555555;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 5px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
        self.cursorToggleGridLayout = QGridLayout(self.Cursor_Toggle_Panel)
        self.cursorToggleGridLayout.setContentsMargins(6, 6, 6, 6)
        self.cursorToggleGridLayout.setSpacing(4)
        
        # Initialize cursor states - matching existing implementation
        self.cursor_states = {
            'X1': False, 'X2': False, 'Y1': False, 'Y2': False, 
            'FFT_X': False, 'FFT_Y': False
        }
        
        # Create checkboxes instead of radio buttons - matching existing triangle cursor behavior
        self.X1 = QCheckBox("X1 CURSOR")
        self.X1.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.X1.setChecked(False)
        self.X1.setStyleSheet("color: cyan; font-size: 10px; font-weight: bold; background: transparent; padding: 2px;")
        
        self.X2 = QCheckBox("X2 CURSOR")
        self.X2.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.X2.setChecked(False)
        self.X2.setStyleSheet("color: cyan; font-size: 10px; font-weight: bold; background: transparent; padding: 2px;")
        
        self.FFT_X = QCheckBox("FFT X CURSOR")
        self.FFT_X.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.FFT_X.setChecked(False)
        self.FFT_X.setStyleSheet("color: magenta; font-size: 10px; font-weight: bold; background: transparent; padding: 2px;")
        
        self.Y1 = QCheckBox("Y1 CURSOR")
        self.Y1.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.Y1.setChecked(False)
        self.Y1.setStyleSheet("color: yellow; font-size: 10px; font-weight: bold; background: transparent; padding: 2px;")
        
        self.Y2 = QCheckBox("Y2 CURSOR")
        self.Y2.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.Y2.setChecked(False)
        self.Y2.setStyleSheet("color: yellow; font-size: 10px; font-weight: bold; background: transparent; padding: 2px;")
        
        self.FFT_Y = QCheckBox("FFT Y CURSOR")
        self.FFT_Y.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.FFT_Y.setChecked(False)
        self.FFT_Y.setStyleSheet("color: magenta; font-size: 10px; font-weight: bold; background: transparent; padding: 2px;")
        
        self.cursorToggleGridLayout.addWidget(self.X1, 0, 0)
        self.cursorToggleGridLayout.addWidget(self.X2, 0, 1)
        self.cursorToggleGridLayout.addWidget(self.FFT_X, 0, 2)
        self.cursorToggleGridLayout.addWidget(self.Y1, 1, 0)
        self.cursorToggleGridLayout.addWidget(self.Y2, 1, 1)
        self.cursorToggleGridLayout.addWidget(self.FFT_Y, 1, 2)
        
    def create_control_section(self):
        """Create Control Button Panel"""
        self.Control_Button_Panel = QGroupBox("Controls")
        self.Control_Button_Panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.Control_Button_Panel.setFixedHeight(80)  # Fixed height to ensure AUTO button is always visible
        # Make control panel header white
        self.Control_Button_Panel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 1px solid #555555;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 5px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
        self.controlHorizontalLayout = QHBoxLayout(self.Control_Button_Panel)
        self.controlHorizontalLayout.setContentsMargins(6, 6, 6, 6)
        self.controlHorizontalLayout.setSpacing(6)
        
        # Create control buttons using ResponsiveStyledButton to match existing oscilloscope behavior
        from widgets import ResponsiveStyledButton
        
        # RUN/STOP Button - checkable with proper state management
        self.Stop_Run_Toggle_Button = ResponsiveStyledButton("STOP", "run_stop")
        self.Stop_Run_Toggle_Button.setCheckable(True)
        self.Stop_Run_Toggle_Button.setChecked(True)  # Start in running state
        self.Stop_Run_Toggle_Button.setToolTip("Toggle Run/Stop (S)")
        
        # CLEAR Button
        self.Clear_Toggle_Button = ResponsiveStyledButton("CLEAR", "clear")
        self.Clear_Toggle_Button.setToolTip("Clear Display (R)")
        
        # MEASURE Button
        self.Measure_Toggle_Button = ResponsiveStyledButton("MEASURE", "measure")
        self.Measure_Toggle_Button.setToolTip("Toggle Measurements (M)")
        
        # AUTO Button
        self.Auto_Toggle_Button = ResponsiveStyledButton("AUTO", "auto")
        self.Auto_Toggle_Button.setToolTip("Auto Setup (A)")
        
        # DEFAULT Button
        self.Default_Toggle_Button = ResponsiveStyledButton("DEFAULT", "default")
        self.Default_Toggle_Button.setToolTip("Default Settings (D)")
        
        # UNDO Button
        self.Undo_Toggle_Button = ResponsiveStyledButton("UNDO", "undo")
        self.Undo_Toggle_Button.setToolTip("Undo Last Action (U)")
        
        # CONFIG Button
        self.Config_Toggle_Button = ResponsiveStyledButton("CONFIG", "config")
        self.Config_Toggle_Button.setToolTip("Configuration Settings (C)")
        
        # Add buttons to layout
        self.controlHorizontalLayout.addWidget(self.Stop_Run_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Clear_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Measure_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Auto_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Default_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Undo_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Config_Toggle_Button)
        
    def create_menu_bar(self):
        """Create menu bar and actions"""
        self.menubar = self.menuBar()
        self.menubar.setGeometry(0, 0, 800, 21)
        
        # File menu
        self.menuFile = self.menubar.addMenu("File")
        self.actionLoad_Waveform = QAction("Load Waveform", self)
        self.actionConfiguration = QAction("Configuration", self)
        self.actionExit = QAction("Exit", self)
        
        # Connect File menu actions
        self.actionLoad_Waveform.triggered.connect(self.onLoadWaveform)
        self.actionConfiguration.triggered.connect(self.openConfigurationDialog)
        self.actionExit.triggered.connect(self.close)
        
        self.menuFile.addAction(self.actionLoad_Waveform)
        self.menuFile.addAction(self.actionConfiguration)
        self.menuFile.addSeparator()
        self.menuFile.addAction(self.actionExit)
        
        # Edit menu
        self.menuEdit = self.menubar.addMenu("Edit")
        self.actionUndo = QAction("Undo", self)
        self.actionReset_Settings = QAction("Reset Settings", self)
        
        # Connect Edit menu actions
        self.actionUndo.triggered.connect(self.undoLastAction)
        self.actionReset_Settings.triggered.connect(self.defaultSettings)
        
        self.menuEdit.addAction(self.actionUndo)
        self.menuEdit.addAction(self.actionReset_Settings)
        
        # View menu
        self.menuView = self.menubar.addMenu("View")
        self.actionToggle_FFT_Panel = QAction("Toggle FFT Panel", self)
        self.actionToggle_Measurements = QAction("Toggle Measurements", self)
        
        # Connect View menu actions
        self.actionToggle_FFT_Panel.triggered.connect(self.onToggleFFT)
        self.actionToggle_Measurements.triggered.connect(self.onToggleMeasurements)
        
        self.menuView.addAction(self.actionToggle_FFT_Panel)
        self.menuView.addAction(self.actionToggle_Measurements)
        
        # Tools menu
        self.menuTools = self.menubar.addMenu("Tools")
        self.actionAuto_SetUp = QAction("Auto SetUp", self)
        self.actionClear_Display = QAction("Clear Display", self)
        
        # Connect Tools menu actions
        self.actionAuto_SetUp.triggered.connect(self.autoSetup)
        self.actionClear_Display.triggered.connect(self.clearDisplay)
        
        self.menuTools.addAction(self.actionAuto_SetUp)
        self.menuTools.addAction(self.actionClear_Display)
        
        # Help menu
        self.menuHelp = self.menubar.addMenu("Help")
        self.actionAbout = QAction("About", self)
        
        # Connect Help menu actions
        self.actionAbout.triggered.connect(self.onAbout)
        
        self.menuHelp.addAction(self.actionAbout)

    def onLoadWaveform(self):
        """Handle Load Waveform menu action"""
        print("📁 Load Waveform menu action triggered")
        # TODO: Implement waveform loading functionality
        pass
    
    def onToggleFFT(self):
        """Handle Toggle FFT Panel menu action"""
        print("📊 Toggle FFT Panel menu action triggered")
        if hasattr(self, 'FFT_Toggle'):
            # Toggle the FFT button state
            self.FFT_Toggle.setChecked(not self.FFT_Toggle.isChecked())
            self.onFFTToggle()
    
    def onToggleMeasurements(self):
        """Handle Toggle Measurements menu action"""
        print("🔍 Toggle Measurements menu action triggered")
        if hasattr(self, 'Measure_Toggle_Button'):
            # Toggle the Measure button state
            self.Measure_Toggle_Button.setChecked(not self.Measure_Toggle_Button.isChecked())
            self.toggleMeasure()
    
    def onAbout(self):
        """Handle About menu action"""
        print("ℹ️ About menu action triggered")
        # TODO: Show about dialog
        from about_dialog import AboutDialog
        about_dialog = AboutDialog(self)
        about_dialog.exec_()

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
                # ANTI-FLICKERING: Rate limit display updates
                current_time = time.time()
                if current_time - self.last_display_update_time >= self.min_display_update_interval:
                    self.scope_display.onBackendDataUpdated(self.pending_backend_data)
                    self.last_display_update_time = current_time
        except Exception as e:
            print(f"❌ PENDING DATA ERROR: {e}")


        
    def create_status_bar(self):
        """Create status bar"""
        self.statusbar = self.statusBar()
        
    def showMaximized(self):
        """Override to ensure proper maximization"""
        super().showMaximized()
        # Force update of layout when maximized
        self.updateGeometry()
        
    def resizeEvent(self, event):
        """Handle window resize events"""
        super().resizeEvent(event)
        # Ensure all layouts update properly on resize
        self.updateGeometry()
        
    def update_timebase_label(self, value=None):
        """Update the timebase value label when dial or spinbox is changed"""
        # Calculate actual value using existing formula: (dial_value / 100.0 * 10.0) * (10 ** range)
        time_div_base = self.timebasedial.value() / 100.0 * 10.0  # Scale 0-100 to 0-10ms base range
        time_div_range = self.timebaserange.value()  # Range multiplier (-3 to +3)
        actual_time_div_ms = time_div_base * (10 ** time_div_range)
        
        # Format the display value
        if actual_time_div_ms >= 1000:
            formatted_value = f"{actual_time_div_ms/1000:.1f}s"
        else:
            formatted_value = f"{actual_time_div_ms:.1f}ms"
        
        self.timebaseValueLabel.setText(formatted_value)
        
    def update_voltage_label(self, value=None):
        """Update the voltage division value label when dial or spinbox is changed"""
        # Use the new discrete voltage system
        if hasattr(self, 'voltage_steps') and hasattr(self, 'voltage_range_multipliers'):
            # Convert knob value (0-100) to discrete step index (0-9)
            step_index = int((self.voltagadivisondial.value() / 100.0) * (len(self.voltage_steps) - 1))
            step_index = max(0, min(step_index, len(self.voltage_steps) - 1))
            
            # Get range multiplier from spinbox (0-4 for 0.1x to 1000x)
            range_index = self.voltageDivisionSpinBox.value()
            range_index = max(0, min(range_index, len(self.voltage_range_multipliers) - 1))
            
            # Calculate actual voltage division using discrete steps and range multiplier
            voltage_step = self.voltage_steps[step_index]
            range_multiplier = self.voltage_range_multipliers[range_index]
            actual_voltage_div = voltage_step * range_multiplier
            
            # Format the display value
            if actual_voltage_div >= 1000:
                formatted_value = f"{actual_voltage_div/1000:.1f}kV"
            elif actual_voltage_div >= 1:
                formatted_value = f"{actual_voltage_div:.1f}V"
            else:
                formatted_value = f"{actual_voltage_div*1000:.0f}mV"
        else:
            # Fallback to old system
            voltage_div_base = self.voltagadivisondial.value() / 100.0 * 10.0
            voltage_div_range = self.voltageDivisionSpinBox.value()
            
            if voltage_div_range == 0:
                actual_voltage_div = voltage_div_base
                formatted_value = f"{actual_voltage_div:.1f}V"
            else:
                actual_voltage_div = voltage_div_base * 1000.0
                formatted_value = f"{actual_voltage_div:.0f}mV"
        
        self.voltageValueLabel.setText(formatted_value)
    
    def connect_controls_to_backend(self):
        """Connect all UI controls to the existing backend functionality"""
        print("🔧 Connecting UI controls to backend...")
        
        # Connect control buttons to existing functions
        self.connect_control_buttons()
        
        # Connect channel controls
        self.connect_channel_controls()
        
        # Connect timebase and voltage controls
        self.connect_timebase_controls()
        
        # Connect trigger controls
        self.connect_trigger_controls()
        
        # Connect cursor controls
        self.connect_cursor_controls()
        
        # Connect FFT and Math controls
        self.connect_fft_math_controls()
        
        print("✅ All UI controls connected to backend")
    
    def connect_control_buttons(self):
        """Connect the main control buttons to their functions"""
        # Connect control buttons to existing methods from parent class
        if hasattr(self, 'Stop_Run_Toggle_Button'):
            self.Stop_Run_Toggle_Button.clicked.connect(self.toggleRunStop)
        
        if hasattr(self, 'Clear_Toggle_Button'):
            self.Clear_Toggle_Button.clicked.connect(self.clearDisplay)
        
        if hasattr(self, 'Measure_Toggle_Button'):
            self.Measure_Toggle_Button.clicked.connect(self.toggleMeasure)
        
        if hasattr(self, 'Auto_Toggle_Button'):
            self.Auto_Toggle_Button.clicked.connect(self.autoSetup)
        
        if hasattr(self, 'Default_Toggle_Button'):
            self.Default_Toggle_Button.clicked.connect(self.defaultSettings)
        
        if hasattr(self, 'Undo_Toggle_Button'):
            self.Undo_Toggle_Button.clicked.connect(self.undoLastAction)
            
            # Connect CONFIG button
            self.Config_Toggle_Button.clicked.connect(self.openConfigurationDialog)
        
        # Setup keyboard shortcuts for control panel buttons
        self.setup_control_button_shortcuts()
    
    def setup_control_button_shortcuts(self):
        """Setup keyboard shortcuts for control panel buttons to match existing oscilloscope behavior"""
        from PyQt5.QtWidgets import QShortcut
        from PyQt5.QtGui import QKeySequence
        
        # S - Run/Stop (trigger button click to maintain state consistency)
        if hasattr(self, 'Stop_Run_Toggle_Button'):
            self.control_run_stop_shortcut = QShortcut(QKeySequence("S"), self)
            self.control_run_stop_shortcut.activated.connect(self.Stop_Run_Toggle_Button.click)
        
        # R - Clear
        if hasattr(self, 'Clear_Toggle_Button'):
            self.control_clear_shortcut = QShortcut(QKeySequence("R"), self)
            self.control_clear_shortcut.activated.connect(self.Clear_Toggle_Button.click)
        
        # M - Measure
        if hasattr(self, 'Measure_Toggle_Button'):
            self.control_measure_shortcut = QShortcut(QKeySequence("M"), self)
            self.control_measure_shortcut.activated.connect(self.Measure_Toggle_Button.click)
        
        # A - Auto
        if hasattr(self, 'Auto_Toggle_Button'):
            self.control_auto_shortcut = QShortcut(QKeySequence("A"), self)
            self.control_auto_shortcut.activated.connect(self.Auto_Toggle_Button.click)
        
        # D - Default
        if hasattr(self, 'Default_Toggle_Button'):
            self.control_default_shortcut = QShortcut(QKeySequence("D"), self)
            self.control_default_shortcut.activated.connect(self.Default_Toggle_Button.click)
        
        # U - Undo
        if hasattr(self, 'Undo_Toggle_Button'):
            self.control_undo_shortcut = QShortcut(QKeySequence("U"), self)
            self.control_undo_shortcut.activated.connect(self.Undo_Toggle_Button.click)
            
            # CONFIG button shortcut
            self.control_config_shortcut = QShortcut(QKeySequence("C"), self)
            self.control_config_shortcut.activated.connect(self.Config_Toggle_Button.click)
    
    def update_voltage_division(self, channel_idx, dial):
        """Update individual channel voltage division using infinite dial"""
        print(f"🔍 DEBUG: update_voltage_division called for CH{channel_idx+1}, accumulated_value={dial.get_accumulated_value()}")
        
        if hasattr(self, 'scope_display') and self.scope_display:
            # Get the individual channel's voltage range multiplier
            voltage_range_spinbox_name = f"CH{channel_idx+1}_Voltage_Range"
            if hasattr(self, voltage_range_spinbox_name):
                range_index = self.__dict__[voltage_range_spinbox_name].value()
                range_multiplier = self.voltage_range_multipliers[range_index]
            else:
                # Fallback to global voltage range if individual doesn't exist
                range_multiplier = self.voltage_range_multipliers[self.voltageDivisionSpinBox.value()]
            
            # Use the current universal voltage dial position as the base
            # This ensures individual dials work within the same range as the universal dial
            if hasattr(self, 'voltagadivisondial'):
                # Get current position of universal voltage dial
                universal_dial_value = self.voltagadivisondial.value()
                
                # Map to voltage step (same as universal dial)
                step_index = int((universal_dial_value / 100.0) * (len(self.voltage_steps) - 1))
                step_index = max(0, min(step_index, len(self.voltage_steps) - 1))
                base_voltage_step = self.voltage_steps[step_index]
                
                # Use individual dial rotation for fine adjustment (±50% of base step)
                normalized_rotation = (dial.get_accumulated_value() % 360) / 360.0
                fine_adjustment = 0.5 + (normalized_rotation * 1.0)  # 0.5x to 1.5x adjustment
                adjusted_step = base_voltage_step * fine_adjustment
                
                actual_voltage_div = adjusted_step * range_multiplier
                
                print(f"🔧 INDIVIDUAL VOLTAGE: CH{channel_idx+1} - Base step: {base_voltage_step:.3f}V, Fine adj: {fine_adjustment:.2f}x, Range: {range_multiplier}x = {actual_voltage_div:.3f}V")
            else:
                # Fallback: use global voltage division if universal dial doesn't exist
                if hasattr(self, 'channel_voltage_div'):
                    global_voltage_div = self.channel_voltage_div[0]  # Use CH1 as reference
                    actual_voltage_div = global_voltage_div * range_multiplier
                    print(f"🔧 INDIVIDUAL VOLTAGE: CH{channel_idx+1} - Using global voltage div: {global_voltage_div:.3f}V * {range_multiplier}x = {actual_voltage_div:.3f}V")
                else:
                    print(f"❌ ERROR: No voltage reference available for CH{channel_idx+1}")
                    return
            
            # Update the individual channel's voltage division in the display
            if hasattr(self.scope_display, 'setVoltageDiv'):
                self.scope_display.setVoltageDiv(channel_idx, actual_voltage_div)
                print(f"🔧 INDIVIDUAL VOLTAGE: CH{channel_idx+1} voltage division set to {actual_voltage_div:.6f}V")
            else:
                print(f"❌ ERROR: scope_display does not have setVoltageDiv method")
                return
            
            # Update the voltage display label for this channel
            voltage_display_name = f"CH{channel_idx+1}_Voltage_Display"
            if hasattr(self, voltage_display_name):
                # Format the voltage value for display
                if actual_voltage_div >= 1000:
                    display_text = f"{actual_voltage_div/1000:.1f}kV"
                elif actual_voltage_div >= 1:
                    display_text = f"{actual_voltage_div:.1f}V"
                else:
                    display_text = f"{actual_voltage_div*1000:.0f}mV"
                
                self.__dict__[voltage_display_name].setText(display_text)
            
            # Store the current voltage division for this channel
            self.channel_voltage_div[channel_idx] = actual_voltage_div
            
        else:
            print(f"⚠️ No scope display available to update voltage division for CH{channel_idx+1}")

    def update_ypos(self, channel_idx, dial):
        """Update Y position for a channel using infinite dial"""
        print(f"🔍 DEBUG: update_ypos called for CH{channel_idx+1}, accumulated_value={dial.get_accumulated_value()}")
        if hasattr(self, 'scope_display') and self.scope_display:
            # Get accumulated value and apply scaling (0.1 as specified)
            position = dial.get_accumulated_value() * 0.1
            self.scope_display.setChannelYPosition(channel_idx, position)
            self.scope_display.update()
            print(f"🔄 CH{channel_idx+1} Y: Position updated to {position:.2f} divisions")
        else:
            print(f"❌ ERROR: scope_display not available for CH{channel_idx+1} Y")

    def onIndividualVoltageRangeChanged(self, channel_idx, range_value):
        """Handle individual channel voltage range multiplier change"""
        print(f"🔧 INDIVIDUAL VOLTAGE: CH{channel_idx+1} range changed to {range_value}")
        
        # Get the current voltage step from the dial
        voltage_dial_name = f"CH{channel_idx+1}_Voltage"
        if hasattr(self, voltage_dial_name):
            voltage_dial = getattr(self, voltage_dial_name)
            self.update_voltage_division(channel_idx, voltage_dial)
        
        print(f"🔧 INDIVIDUAL VOLTAGE: CH{channel_idx+1} voltage division updated with range {range_value}")

    def connect_channel_controls(self):
        """Connect channel toggle buttons and controls - matching existing implementation"""
        # Connect channel toggle buttons - matching existing channel button behavior
        for i in range(4):
            button_name = f"CH{i+1}_Toggle_Button"
            if hasattr(self, button_name):
                button = getattr(self, button_name)
                button.toggled.connect(lambda checked, ch=i: self.onChannelToggleButtonChanged(ch, checked))
        
        # Connect channel voltage/Y position dials - voltage division and Y position controls
        for i in range(4):
            voltage_dial_name = f"CH{i+1}_Voltage"
            y_dial_name = f"CH{i+1}_Y"
            voltage_range_name = f"CH{i+1}_Voltage_Range"
            
            if hasattr(self, voltage_dial_name):
                voltage_dial = getattr(self, voltage_dial_name)
                # Connect to new voltage division system
                voltage_dial.valueChanged.connect(lambda value, ch=i, dial=voltage_dial: self.update_voltage_division(ch, dial))
                print(f"🔗 Connected voltage dial for CH{i+1}")
            
            if hasattr(self, y_dial_name):
                y_dial = getattr(self, y_dial_name)
                # Connect to Y position system
                y_dial.valueChanged.connect(lambda value, ch=i, dial=y_dial: self.update_ypos(ch, dial))
                print(f"🔗 Connected Y dial for CH{i+1}")
            
            # Connect individual voltage range spinbox
            if hasattr(self, voltage_range_name):
                voltage_range_spinbox = getattr(self, voltage_range_name)
                voltage_range_spinbox.valueChanged.connect(lambda value, ch=i: self.onIndividualVoltageRangeChanged(ch, value))
                print(f"🔗 Connected voltage range spinbox for CH{i+1}")
    
    def connect_timebase_controls(self):
        """Connect timebase and voltage division controls"""
        # Connect timebase dial and spinbox
        if hasattr(self, 'timebasedial'):
            self.timebasedial.valueChanged.connect(self.onTimebaseChanged)
        
        if hasattr(self, 'timebaserange'):
            self.timebaserange.valueChanged.connect(self.onTimebaseChanged)
        
        # Connect voltage division dial and spinbox
        if hasattr(self, 'voltagadivisondial'):
            self.voltagadivisondial.valueChanged.connect(self.onVoltageDivisionChanged)
        
        if hasattr(self, 'voltageDivisionSpinBox'):
            self.voltageDivisionSpinBox.valueChanged.connect(self.onVoltageDivisionChanged)
    
    def connect_trigger_controls(self):
        """Connect trigger controls"""
        # Connect trigger dial
        if hasattr(self, 'Trigger_Dial'):
            self.Trigger_Dial.valueChanged.connect(self.onTriggerLevelChanged)
        
        # Connect trigger combo boxes - matching existing implementation
        if hasattr(self, 'Channel_Selection_2'):
            self.Channel_Selection_2.currentTextChanged.connect(self.onTriggerChannelChanged)
        
        if hasattr(self, 'Mode_Selection_2'):
            self.Mode_Selection_2.currentTextChanged.connect(self.onTriggerModeChanged)
        
        if hasattr(self, 'Edge_Selection'):
            self.Edge_Selection.currentTextChanged.connect(self.onTriggerEdgeChanged)
    
    def connect_cursor_controls(self):
        """Connect cursor controls - matching existing Console A implementation"""
        # Connect control knob widget
        if hasattr(self, 'control_knob_widget'):
            self.control_knob_widget.valueChanged.connect(self.onControlKnobChanged)
        
        # Connect mode dropdown
        if hasattr(self, 'mode_dropdown'):
            self.mode_dropdown.currentTextChanged.connect(self.onModeDropdownChanged)
        
        
        # Connect action dropdown
        if hasattr(self, 'action_dropdown'):
            self.action_dropdown.currentTextChanged.connect(self.onActionDropdownChanged)
        
        # Connect cursor toggle checkboxes - matching existing triangle cursor behavior
        cursor_buttons = ['X1', 'X2', 'FFT_X', 'Y1', 'Y2', 'FFT_Y']
        for button_name in cursor_buttons:
            if hasattr(self, button_name):
                button = getattr(self, button_name)
                button.toggled.connect(lambda checked, name=button_name: self.onCursorToggleChanged(name, checked))
    
    def connect_fft_math_controls(self):
        """Connect FFT and Math controls - matching existing FFT panel behavior"""
        # Connect FFT controls - matching existing implementation
        if hasattr(self, 'FFT_Toggle'):
            self.FFT_Toggle.clicked.connect(self.onFFTToggle)
        
        if hasattr(self, 'Channel_Selection'):
            self.Channel_Selection.currentTextChanged.connect(self.onFFTChannelChanged)
        
        if hasattr(self, 'Mode_Selection'):
            self.Mode_Selection.currentTextChanged.connect(self.onFFTWindowChanged)
        
        if hasattr(self, 'Scaling_Selection'):
            self.Scaling_Selection.currentTextChanged.connect(self.onFFTScaleChanged)
        
        # Connect Math controls - matching existing implementation
        if hasattr(self, 'mathFunctionButton'):
            self.mathFunctionButton.clicked.connect(self.onMathToggle)
        
        if hasattr(self, 'Operation_Selection'):
            self.Operation_Selection.currentTextChanged.connect(self.onOperationChanged)
        
        if hasattr(self, 'Channel_Source1'):
            self.Channel_Source1.currentTextChanged.connect(self.onSource1Changed)
        
        if hasattr(self, 'Channel_Source2'):
            self.Channel_Source2.currentTextChanged.connect(self.onSource2Changed)
    
    # Backend connection methods - these will call the existing backend methods
    def toggleRunStop(self):
        """Toggle run/stop state - matches existing oscilloscope behavior"""
        # Get the current button state
        is_checked = self.Stop_Run_Toggle_Button.isChecked()
        print(f"🔴 RUN/STOP: Control panel button toggled - checked={is_checked}")

        if is_checked:
            # --- RESUME ---
            self.Stop_Run_Toggle_Button.setText("STOP")
            self.is_running = True
            print(f"🟢 RESUMING PLOTTING & DATA ACQUISITION...")

            # Resume backend data acquisition
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'timer') and not self.backend_manager.timer.isActive():
                self.backend_manager.timer.start()
                print("🟢 BACKEND: Data acquisition timer started")

            # Resume display plotting
            if hasattr(self, 'scope_display'):
                if hasattr(self.scope_display, 'startAcquisition'):
                    self.scope_display.startAcquisition()
                    print("🟢 DISPLAY: PyQtGraph acquisition started")
                elif hasattr(self.scope_display, 'is_paused'):
                    self.scope_display.is_paused = False
                    if hasattr(self.scope_display, 'timer') and not self.scope_display.timer.isActive():
                        self.scope_display.timer.start(50)
                        print("🟢 DISPLAY: Responsive display timer started")
        else:
            # --- PAUSE ---
            self.Stop_Run_Toggle_Button.setText("RUN")
            self.is_running = False
            print(f"⏸️ PAUSING PLOTTING & DATA ACQUISITION...")

            # Pause backend data acquisition
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'timer') and self.backend_manager.timer.isActive():
                self.backend_manager.timer.stop()
                print("⏸️ BACKEND: Data acquisition timer stopped")

            # Pause display plotting
            if hasattr(self, 'scope_display'):
                if hasattr(self.scope_display, 'stopAcquisition'):
                    self.scope_display.stopAcquisition()
                    print("⏸️ DISPLAY: PyQtGraph acquisition stopped")
                elif hasattr(self.scope_display, 'is_paused'):
                    self.scope_display.is_paused = True
                    if hasattr(self.scope_display, 'timer') and self.scope_display.timer.isActive():
                        self.scope_display.timer.stop()
                        print("⏸️ DISPLAY: Responsive display timer stopped")
    
    def clearDisplay(self):
        """Clear the display without stopping acquisition"""
        print("🧹 CLEAR: Clear button pressed - clearing display...")
        
        # Clear the display using the display's clearDisplay method
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'clearDisplay'):
            self.scope_display.clearDisplay()
            print("🧹 CLEAR: Display cleared successfully")
        else:
            print("⚠️ CLEAR: Display object not found or missing clearDisplay method")
        
        # Update terminal display to reflect cleared state
        if hasattr(self, 'updateTerminalDisplay'):
            self.updateTerminalDisplay()
            print("🧹 CLEAR: Terminal display updated")
        
        print("✅ CLEAR: Clear operation completed - acquisition continues running")
    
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
                            import numpy as np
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

            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'fft_window_widget'):
        # Trigger FFT calculation and display with peak marker
                if self.scope_display.fft_window_widget:
            # Get the calculated frequency from measurements
                    if all_channel_measurements:
                # Use first channel's frequency for FFT peak marker
                        first_ch = list(all_channel_measurements.keys())[0]
                        peak_freq = all_channel_measurements[first_ch].get('frequency', 0.0)
                        # Update FFT display with peak frequency marker
                        self.scope_display.calculateAndDisplayFFT(peak_frequency=peak_freq)
                                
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
    
    def calculateMeasurementsFromVoltageData(self, voltage_array, time_array, channel_key):
        """Calculate signal measurements from voltage and time data arrays"""
        try:
            if voltage_array is None or len(voltage_array) == 0:
                return {
                    'vmax': 0.0, 'vmin': 0.0, 'vpp': 0.0, 
                    'vrms': 0.0, 'vavg': 0.0, 'frequency': 0.0, 'amplitude': 0.0
                }
            
            # Ensure voltage_array is a numpy array
            import numpy as np
            voltage_data = np.array(voltage_array).flatten()
            
            # Basic voltage measurements
            vmax = float(np.max(voltage_data))
            vmin = float(np.min(voltage_data))
            vpp = vmax - vmin  # Peak-to-peak voltage
            vavg = float(np.mean(voltage_data))  # Average voltage
            vrms = float(np.sqrt(np.mean(voltage_data**2)))  # RMS voltage
            amplitude = vpp / 2.0  # Amplitude (half of peak-to-peak)
            
            # Frequency calculation - USE CONFIGURED SAMPLING RATE
            frequency = 0.0
            try:
                # CRITICAL FIX: Get sampling rate from backend configuration first
                sampling_rate = None
                
                # Convert channel_key to integer index
                try:
                    channel_idx = int(channel_key)
                except (ValueError, TypeError):
                    # If channel_key is not numeric, try to extract from string like "CH1"
                    if isinstance(channel_key, str) and channel_key.upper().startswith('CH'):
                        channel_idx = int(channel_key[2:]) - 1  # Convert CH1 -> 0, CH2 -> 1, etc.
                    else:
                        channel_idx = 0  # Default to channel 0
                
                # Get configured sampling rate from backend
                if hasattr(self, 'backend_manager') and self.backend_manager:
                    if hasattr(self.backend_manager, 'channel_configs'):
                        if channel_idx < len(self.backend_manager.channel_configs):
                            configured_rate = self.backend_manager.channel_configs[channel_idx].get('sampling_rate', None)
                            if configured_rate is not None:
                                # Convert string to int if needed (e.g., "9000" -> 9000)
                                try:
                                    sampling_rate = int(configured_rate)
                                    print(f"📊 FREQ CALC: Using configured sampling rate for CH{channel_idx+1}: {sampling_rate}Hz")
                                except (ValueError, TypeError):
                                    print(f"⚠️ FREQ CALC: Invalid sampling rate format: {configured_rate}")
                
                # Fallback: Calculate from time_array if configured rate not available
                if sampling_rate is None or sampling_rate <= 0:
                    if time_array is not None and len(time_array) > 1:
                        time_data = np.array(time_array).flatten()
                        dt = time_data[1] - time_data[0] if len(time_data) > 1 else None
                        if dt and dt > 0:
                            sampling_rate = 1.0 / dt
                            print(f"📊 FREQ CALC: Calculated sampling rate from time data: {sampling_rate:.1f}Hz")
                    else:
                        sampling_rate = self.getActiveSamplingRate()
                        print(f"📊 FREQ CALC: Using getActiveSamplingRate(): {sampling_rate}Hz")
                
                # Ensure we have a valid sampling rate
                if sampling_rate is None or sampling_rate <= 0:
                    sampling_rate = 8000  # Final fallback default
                    print(f"⚠️ FREQ CALC: Using default sampling rate: {sampling_rate}Hz")
                
                # PREFERRED: Use backend's calculate_frequency method (uses configured sampling rate)
                if hasattr(self, 'backend_manager') and self.backend_manager:
                    if hasattr(self.backend_manager, 'calculate_frequency'):
                        print(f"🔍 FREQ CALC: Calling backend.calculate_frequency with {len(voltage_data)} samples @ {sampling_rate}Hz")
                        frequency = self.backend_manager.calculate_frequency(voltage_data, sampling_rate)
                        if frequency > 0:
                            print(f"✅ FREQ CALC: Backend FFT method returned: {frequency:.2f}Hz")
                        else:
                            print(f"⚠️ FREQ CALC: Backend method returned 0, trying fallback methods")
                
                # Fallback: Zero-crossing method if backend method failed
                if frequency == 0.0:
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
                            if frequency > 0:
                                print(f"✅ FREQ CALC: Zero-crossing method returned: {frequency:.2f}Hz")
                
                # Final fallback: FFT method
                if frequency == 0.0 and len(voltage_data) > 32:
                    try:
                        voltage_ac = voltage_data - vavg
                        
                        # Use FFTProcessor to compute FFT with windowing
                        from display import FFTProcessor
                        window_size = len(voltage_ac)
                        freqs, magnitude = FFTProcessor.compute_fft(
                            voltage_ac,
                            window_size=window_size,
                            window_type=1,  # Hann window
                            sample_rate=sampling_rate
                        )
                        
                        # Find peak frequency (ignore DC component)
                        if len(magnitude) > 1:
                            # Find the frequency with maximum magnitude (excluding DC)
                            peak_idx = np.argmax(magnitude[1:]) + 1
                            frequency = abs(freqs[peak_idx])
                            if frequency > 0:
                                print(f"✅ FREQ CALC: FFT fallback method returned: {frequency:.2f}Hz")
                    except Exception as e:
                        print(f"⚠️ FREQ CALC: FFT fallback error: {e}")
                        
            except Exception as e:
                print(f"⚠️ Error calculating frequency for CH{channel_key}: {e}")
                import traceback
                traceback.print_exc()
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
                        # Ensure it's an integer
                        try:
                            sampling_rate = int(sampling_rate)
                        except (ValueError, TypeError):
                            sampling_rate = 8000  # Fallback if conversion fails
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
                            # Ensure it's an integer
                            try:
                                sampling_rate = int(sampling_rate)
                            except (ValueError, TypeError):
                                sampling_rate = 8000  # Fallback if conversion fails
                            print(f"📊 SAMPLING RATE: From display data CH{channel_idx+1}: {sampling_rate}Hz")
                            return sampling_rate

            # Final fallback: check configuration file
            if hasattr(self, 'config') and self.config:
                for channel_key in ['CH1', 'CH2', 'CH3', 'CH4']:
                    if (channel_key in self.config and
                        self.config[channel_key].get('enabled', False)):
                        sampling_rate = self.config[channel_key].get('sampling_rate', 8000)
                        # Ensure it's an integer
                        try:
                            sampling_rate = int(sampling_rate)
                        except (ValueError, TypeError):
                            sampling_rate = 8000  # Fallback if conversion fails
                        print(f"📊 SAMPLING RATE: From config {channel_key}: {sampling_rate}Hz")
                        return sampling_rate

            print("⚠️ SAMPLING RATE: No active channels found, using default 8kHz")
            return 8000  # Default fallback

        except Exception as e:
            print(f"❌ SAMPLING RATE: Error getting sampling rate: {e}")
            return 8000  # Safe fallback
    

    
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
    
    def autoSetup(self):
        """Auto setup oscilloscope - sets time/div to 4.0 ms and voltage/div to 500 mV"""
        print("⚡ AUTO: Auto setup triggered - setting time/div to 4.0 ms and voltage/div to 500 mV")
        
        # Set timebase to 4.0 ms per division
        if hasattr(self, 'timebasedial') and hasattr(self, 'timebaserange'):
            # For 4.0 ms: dial_value = 40, range = 0 (no multiplier)
            self.timebasedial.setValue(40)  # 4.0 ms base
            self.timebaserange.setValue(0)  # No range multiplier (x1)
            print("⚡ AUTO: Timebase set to 4.0 ms/div")
        
        # Set voltage to 500 mV (0.5V) per division
        if hasattr(self, 'voltagadivisondial') and hasattr(self, 'voltageDivisionSpinBox'):
            # For 0.5V: use voltage_steps[2] = 0.5V with range multiplier 1.0
            # dial_value = (2 / 9) * 100 = 22.22 ≈ 22
            self.voltagadivisondial.setValue(50) #0.5V step
            self.voltageDivisionSpinBox.setValue(0)  # Volts (not millivolts)
            print("⚡ AUTO: Voltage set to 500 mV/div")
        
        # Update the display labels to show the new values
        if hasattr(self, 'update_timebase_label'):
            self.update_timebase_label()
        if hasattr(self, 'update_voltage_label'):
            self.update_voltage_label()
        
        # Update backend if available
        if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_global_tdiv'):
            # Convert 4.0 ms to seconds for backend
            time_div_seconds = 4.0 / 1000.0  # 0.004 seconds
            self.backend_manager.set_global_tdiv(time_div_seconds)
            print(f"⚡ AUTO: Backend time division set to {time_div_seconds:.6f}s")
        
        # Update terminal display
        if hasattr(self, 'updateTerminalDisplay'):
            self.updateTerminalDisplay()
        
        print("✅ AUTO: Auto setup completed - time/div: 4.0 ms, voltage/div: 500 mV")
    
    def defaultSettings(self):
        """Reset all controls to their default/off states"""
        print("🔄 DEFAULT: Resetting all controls to default states...")
        
        # 1. Reset FFT Panel to OFF state
        if hasattr(self, 'FFT_Toggle'):
            self.FFT_Toggle.setChecked(False)
            self.FFT_Toggle.setText("OFF")
            self.fft_enabled = False
            print("🔄 DEFAULT: FFT panel reset to OFF")
            
            # Hide FFT window in display
            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'hideFFTWindow'):
                self.scope_display.hideFFTWindow()
        
        # 2. Reset FFT controls to default values
        if hasattr(self, 'Channel_Selection'):
            self.Channel_Selection.setCurrentText("None")
        if hasattr(self, 'Mode_Selection'):
            self.Mode_Selection.setCurrentText("Window")
        if hasattr(self, 'Scaling_Selection'):
            self.Scaling_Selection.setCurrentText("Scale")
        
        # 3. Reset Math Panel to OFF state
        if hasattr(self, 'mathFunctionButton'):
            self.mathFunctionButton.setChecked(False)
            self.mathFunctionButton.setText("OFF")
            self.math_enabled = False
            self.math_update_needed = True
            self.math_result_data = []
            print("🔄 DEFAULT: Math panel reset to OFF")
            
            # Disable math in backend
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_math_enabled'):
                self.backend_manager.set_math_enabled(enabled=False)
            
            # Clear math channel display
            if hasattr(self, 'scope_display'):
                if hasattr(self.scope_display, 'clearMathChannel'):
                    self.scope_display.clearMathChannel()
        
        # 4. Reset Math controls to default values
        if hasattr(self, 'Operation_Selection'):
            self.Operation_Selection.setCurrentText("+")
        if hasattr(self, 'Channel_Source1'):
            self.Channel_Source1.setCurrentText("Channel 1")
        if hasattr(self, 'Channel_Source2'):
            self.Channel_Source2.setCurrentText("Channel 2")
        
        # 5. Reset all Cursor Toggles to OFF
        cursor_buttons = ['X1', 'X2', 'FFT_X', 'Y1', 'Y2', 'FFT_Y']
        for button_name in cursor_buttons:
            if hasattr(self, button_name):
                button = getattr(self, button_name)
                button.setChecked(False)
                self.cursor_states[button_name] = False
                
                # Hide cursors in display
                if hasattr(self, 'scope_display'):
                    if hasattr(self.scope_display, 'cursors') and button_name in self.scope_display.cursors:
                        cursor = self.scope_display.cursors[button_name]
                        cursor.setVisible(False)
        
        print("🔄 DEFAULT: All cursors reset to OFF")
        
        # 6. Reset Console A (Cursor Panel) to default state
        if hasattr(self, 'mode_dropdown'):
            self.mode_dropdown.setCurrentText("None")
            self.control_mode = "none"
        if hasattr(self, 'action_dropdown'):
            self.action_dropdown.setCurrentText("Reset")
        if hasattr(self, 'control_knob_widget'):
            self.control_knob_widget.setValue(0)
        if hasattr(self, 'knob_value_label'):
            self.knob_value_label.setText("None: No Control")
        
        # 7. Reset Trigger Panel to default state
        if hasattr(self, 'Channel_Selection_2'):
            self.Channel_Selection_2.setCurrentText("None")
        if hasattr(self, 'Mode_Selection_2'):
            self.Mode_Selection_2.setCurrentText("None")
        if hasattr(self, 'Edge_Selection'):
            self.Edge_Selection.setCurrentText("Rising Edge")
        if hasattr(self, 'Trigger_Dial'):
            self.Trigger_Dial.setValue(50)
        if hasattr(self, 'trigger_value_label'):
            self.trigger_value_label.setText("Trigger: 50.0%")
        
        # Disable trigger in backend
        if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'toggle_global_trigger'):
            self.backend_manager.toggle_global_trigger(False)
        
        print("🔄 DEFAULT: Trigger panel reset to default state")
        
        # 8. Reset all Channel Toggle Buttons to OFF
        for i in range(4):
            button_name = f"CH{i+1}_Toggle_Button"
            if hasattr(self, button_name):
                button = getattr(self, button_name)
                button.setChecked(False)
                
                # Update display channel enabled state
                if hasattr(self, 'scope_display'):
                    self.scope_display.setChannelEnabled(i, False)
        
        print("🔄 DEFAULT: All channel buttons reset to OFF")
        
        # 9. Reset Timebase and Voltage to default values
        if hasattr(self, 'timebasedial'):
            self.timebasedial.setValue(25)  # Default 2.5ms
        if hasattr(self, 'timebaserange'):
            self.timebaserange.setValue(0)  # No multiplier
        if hasattr(self, 'voltagadivisondial'):
            self.voltagadivisondial.setValue(40)  # Default voltage
        if hasattr(self, 'voltageDivisionSpinBox'):
            self.voltageDivisionSpinBox.setValue(1)  # Default range
        
        # Update display labels
        if hasattr(self, 'update_timebase_label'):
            self.update_timebase_label()
        if hasattr(self, 'update_voltage_label'):
            self.update_voltage_label()
        
        print("🔄 DEFAULT: Timebase and voltage reset to default values")
        
        # 10. Clear measurements display
        if hasattr(self, 'measurements_display') and self.measurements_display is not None:
            default_measurements_text = """MEASUREMENTS
────────────────
Vmax:    0.000 V
Vmin:    0.000 V
Vpp:     0.000 V
Vrms:    0.000 V
Vavg:    0.000 V
────────────────
Freq:    0.000 Hz
Amplitude: 0.000 V
Duty:     50.0%
────────────────"""
            self.measurements_display.setPlainText(default_measurements_text)
            self.measurements_display.update()
        
        # 11. Update terminal display
        if hasattr(self, 'updateTerminalDisplay'):
            self.updateTerminalDisplay()
        
        # 12. Reset cursor positions in display
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'resetCursors'):
            self.scope_display.resetCursors()
        
        print("✅ DEFAULT: All controls reset to default/off states")
    
    def undoLastAction(self):
        """Undo last action"""
        print("↩️ Undo last action")
    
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
                    
                    # Connect the signal to the slot with throttling to prevent flickering
                    # Use throttled version to prevent high-frequency updates from causing flickering
                    self.backend_manager.data_updated.connect(self.onBackendDataUpdatedThrottled)
                    
                    # Also connect to onBackendDataUpdated for math calculations (if needed)
                    # This will be throttled by the throttled wrapper as well
                    print("📡 SIGNAL PIPELINE: Connected backend dataUpdated signal with throttling (30 FPS) to prevent flickering")
                else:
                    print("⚠️ WARNING: Signal-slot pipeline not available (missing signal or slot methods)")
                    
            else:
                print("⚠️ WARNING: Display does not have data_source_manager attribute")
                
        except Exception as e:
            print(f"❌ CONNECTION ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    def onBackendDataUpdatedThrottled(self, display_data):
        """ANTI-FLICKERING: Throttled wrapper for backend data updates to prevent high-frequency flickering"""
        try:
            current_time = time.time()
            
            # Rate limit display updates to prevent flickering (30 FPS = 33ms minimum interval)
            if current_time - self.last_display_update_time < self.min_display_update_interval:
                return  # Skip this update to prevent flickering
            
            self.last_display_update_time = current_time
            
            # Forward to display with rate limiting
            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'onBackendDataUpdated'):
                # Check if display is already updating
                if hasattr(self.scope_display, 'update_in_progress') and self.scope_display.update_in_progress:
                    return  # Skip if display is busy
                
                self.scope_display.onBackendDataUpdated(display_data)
                
        except Exception as e:
            print(f"❌ THROTTLED UPDATE ERROR: {e}")
    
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
                                # CRITICAL: Assign backend source but keep display DISABLED
                                # User must toggle channel button to enable plotting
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
                                else:
                                    # Backend source assigned successfully, but keep display disabled
                                    # User must toggle channel button to enable plotting
                                    self.channel_enabled[ch] = False
                                    self.scope_display.setChannelEnabled(ch, False)
                                    print(f"🔧 CH{ch+1}: Backend source assigned, but display remains disabled until user toggles channel button")
                                
                                # Update UI state (backend has source, but display is off)
                                self.config_manager.set_channel_enabled(ch, False)
                        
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
                                # CRITICAL: Assign backend source but keep display DISABLED
                                # User must toggle channel button to enable plotting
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
                                else:
                                    # Backend source assigned successfully, but keep display disabled
                                    # User must toggle channel button to enable plotting
                                    self.channel_enabled[ch] = False
                                    self.scope_display.setChannelEnabled(ch, False)
                                    print(f"🔧 CH{ch+1}: Backend source assigned, but display remains disabled until user toggles channel button")
                                
                                # Update UI state (backend has source, but display is off)
                                self.config_manager.set_channel_enabled(ch, False)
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
                
                # CRITICAL: Check if backend has any sources assigned (not display enabled)
                # Backend sources are assigned even if display is disabled
                backend_has_sources = False
                if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'channel_manager'):
                    for ch in range(4):
                        channel_config = self.config_manager.get_channel(ch)
                        if channel_config:
                            source_type = channel_config.get("source_type", "unassigned")
                            if source_type.lower() in ["com_port", "comport", "file"]:
                                backend_has_sources = True
                                break
                
                # Start backend data updates if backend has sources assigned
                # (even if display channels are disabled - data will be ready when user toggles)
                if backend_has_sources:
                    self.startBackendDataUpdates()
                    print("🔧 Started backend data updates for assigned sources (display will be enabled when user toggles channels)")
                    # Stop demo timer when real sources are assigned
                    if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'timer'):
                        if self.scope_display.timer.isActive():
                            self.scope_display.timer.stop()
                            print("🛑 Stopped demo animation timer (real data sources available)")
                else:
                    print("🔧 No backend sources assigned - no waveforms will be available")
                    # ANTI-FLICKERING: Start 30 FPS demo timer only if no backend sources
                    if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'timer'):
                        if not self.scope_display.timer.isActive():
                            self.scope_display.timer.start(33)  # 30 FPS
                            print("▶️ Started 30 FPS demo animation timer (no backend sources)")
                
                return True
            else:
                print("❌ Configuration is not v3.0 format or missing channels section")
            
            return False
            
        except Exception as e:
            print(f"❌ Error loading per-channel configuration: {e}")
            import traceback
            traceback.print_exc()
            return False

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
    
    

    def onChannelToggleButtonChanged(self, channel_idx, checked):
        """Handle channel toggle button changes - matching existing implementation"""
        print(f"🔘 CHANNEL BUTTON: CH{channel_idx+1} toggle button changed to {'ON' if checked else 'OFF'}")

        # Update display channel enabled state
        if hasattr(self, 'scope_display'):
            self.scope_display.setChannelEnabled(channel_idx, checked)
            
            # Check if backend has source assigned for this channel
            if checked:
                # Check if backend has a source assigned
                has_backend_source = False
                if hasattr(self, 'config_manager'):
                    channel_config = self.config_manager.get_channel(channel_idx)
                    if channel_config:
                        source_type = channel_config.get("source_type", "unassigned")
                        if source_type.lower() in ["com_port", "comport", "file"]:
                            has_backend_source = True
                            print(f"✅ CH{channel_idx+1}: Display enabled - backend source assigned, plotting will start")
                        else:
                            print(f"⚠️ CH{channel_idx+1}: Display enabled but no backend source assigned - configure via CONFIG button first")
                else:
                    print(f"⚠️ CH{channel_idx+1}: Display enabled but config manager not available")
            else:
                print(f"🔘 CH{channel_idx+1}: Display disabled - plotting stopped")

        # Synchronize with corner controls (the channel buttons in the display corner)
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'corner_controls'):
            self.scope_display.corner_controls['channel_toggles'][channel_idx] = checked
            print(f"🔘 CORNER CONTROL: CH{channel_idx+1} corner control synchronized to {'ON' if checked else 'OFF'}")

        # Update terminal display to reflect channel state
        self.updateTerminalDisplay()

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
    
    def onChannelXPosChanged(self, channel_idx, value):
        """Handle X POS knob change for a specific channel - improved range and scaling"""
        # Map knob value (-100 to +100) to -4 to +4 divisions for better movement range
        x_offset = (value / 100.0) * 4.0
        if hasattr(self, 'scope_display'):
            self.scope_display.setChannelXPosition(channel_idx, x_offset)
            self.scope_display.update()
        print(f"📡 CH{channel_idx+1} X position: {value} -> {x_offset:.2f} divisions (improved range)")
    
    def onChannelYPosChanged(self, channel_idx, value):
        """Handle Y POS knob change for a specific channel - improved range and no wrapping"""
        # Map knob value (-150 to +150) to -3 to +3 divisions for better movement range
        y_offset = (value / 150.0) * 3.0  # Map to -3 to +3 divisions for better range
        if hasattr(self, 'scope_display'):
            self.scope_display.setChannelYPosition(channel_idx, y_offset)
            self.scope_display.update()
        print(f"📡 CH{channel_idx+1} Y position: {value} -> {y_offset:.2f} divisions (improved range, no wrapping)")
    
    def onTimebaseChanged(self, value=None):
        """Handle timebase changes"""
        if hasattr(self, 'timebasedial') and hasattr(self, 'timebaserange'):
            # Calculate actual time division using existing formula
            time_div_base = self.timebasedial.value() / 100.0 * 10.0  # Scale 0-100 to 0-10ms base range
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
            
            print(f"⏱️ Timebase changed: {actual_time_div_ms:.1f}ms ({actual_time_div_seconds:.6f}s)")
    
    def onVoltageDivisionChanged(self, value=None):
        """Handle voltage division changes - synchronize individual dials with universal dial"""
        if hasattr(self, 'voltagadivisondial') and hasattr(self, 'voltageDivisionSpinBox'):
            # Update the universal voltage label
            self.update_voltage_label()
            
            # Calculate the current universal voltage division for synchronization
            if hasattr(self, 'voltage_steps') and hasattr(self, 'voltage_range_multipliers'):
                # Convert knob value (0-100) to discrete step index (0-9)
                step_index = int((self.voltagadivisondial.value() / 100.0) * (len(self.voltage_steps) - 1))
                step_index = max(0, min(step_index, len(self.voltage_steps) - 1))
                
                # Get range multiplier from spinbox (0-4 for 0.1x to 1000x)
                range_index = self.voltageDivisionSpinBox.value()
                range_index = max(0, min(range_index, len(self.voltage_range_multipliers) - 1))
                
                # Calculate actual voltage division using discrete steps and range multiplier
                voltage_step = self.voltage_steps[step_index]
                range_multiplier = self.voltage_range_multipliers[range_index]
                actual_voltage_div = voltage_step * range_multiplier
                
                print(f"🔧 VOLTAGE: Universal dial changed - Knob={self.voltagadivisondial.value()}, Step={voltage_step}V, Range={range_multiplier}x, Final={actual_voltage_div:.3f}V/div")
                
                # Apply universal voltage division to all enabled channels
                channels_updated = []
                for ch in range(4):
                    if (hasattr(self, 'scope_display') and
                        hasattr(self.scope_display, 'channel_enabled') and
                        ch < len(self.scope_display.channel_enabled) and
                        self.scope_display.channel_enabled[ch]):
                        
                        # Update scope display voltage scale for Y-axis labels
                        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'setVoltageDiv'):
                            self.scope_display.setVoltageDiv(ch, actual_voltage_div)
                            channels_updated.append(ch)
                            print(f"🔧 VOLTAGE: Updated CH{ch} voltage division to {actual_voltage_div:.6f}V")
                
                if channels_updated:
                    print(f"🔧 VOLTAGE: Applied universal voltage division {actual_voltage_div:.6f}V to enabled channels: {channels_updated}")
                else:
                    print("🔧 VOLTAGE: No enabled channels found - voltage division not applied")
                
                # Synchronize all individual channel voltage divisions with the new universal setting
                # This ensures that when the universal dial changes, all individual dials
                # use the new base voltage step for their fine adjustments
                for ch in range(4):
                    voltage_dial_name = f"CH{ch+1}_Voltage"
                    if hasattr(self, voltage_dial_name):
                        voltage_dial = getattr(self, voltage_dial_name)
                        # Trigger update for this channel using the new universal base
                        self.update_voltage_division(ch, voltage_dial)
                
                print(f"🔧 UNIVERSAL VOLTAGE: Synchronized all individual channel voltage divisions")
            
            else:
                # Fallback to old system if new system not available
                voltage_div_base = self.voltagadivisondial.value() / 100.0 * 10.0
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
                    
                    # Backend voltage division handled by discrete system
                    
                    # CRITICAL: Update scope display voltage scale for Y-axis labels
                    if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'setVoltageDiv'):
                        self.scope_display.setVoltageDiv(ch, actual_voltage_div)
                        channels_updated.append(ch)
                        print(f"🔧 VOLTAGE: Updated CH{ch} voltage division to {actual_voltage_div:.6f}V")
            
            if channels_updated:
                print(f"🔧 VOLTAGE: Applied voltage division {actual_voltage_div:.6f}V to enabled channels: {channels_updated}")
            else:
                print("🔧 VOLTAGE: No enabled channels found - voltage division not applied")
            
            print(f"⚡ Voltage division changed: {actual_voltage_div:.3f}V/div")
    
    def update_voltage_display_label(self, actual_voltage_div):
        """Update the voltage display label with the actual voltage division value"""
        if hasattr(self, 'voltageValueLabel'):
            # Format the display value
            if actual_voltage_div >= 1000:
                formatted_value = f"{actual_voltage_div/1000:.1f}kV"
            elif actual_voltage_div >= 1:
                formatted_value = f"{actual_voltage_div:.1f}V"
            else:
                formatted_value = f"{actual_voltage_div*1000:.0f}mV"
            
            self.voltageValueLabel.setText(formatted_value)
    
    def getSelectedChannelIndex(self):
        """Get the currently selected channel index (0-3), returns -1 if None selected - matching existing implementation"""
        if hasattr(self, 'Channel_Selection_2'):
            channel_text = self.Channel_Selection_2.currentText()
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
        print(f"🔧 CHANNEL SELECTION: No Channel_Selection_2 found, defaulting to None (-1)")
        return -1  # Default to None

    def onTriggerLevelChanged(self, value):
        """Handle trigger level change with backend integration - matching existing implementation"""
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

        # Update the value display - matching existing implementation
        if hasattr(self, 'trigger_value_label'):
            self.trigger_value_label.setText(f"Trigger: {value:.1f}%")

        # Print trigger status for debugging
        print(f"Trigger updated: {trigger_message}")
    
    def onTriggerChannelChanged(self, channel_text):
        """Handle channel selection changes - matching existing implementation"""
        print(f"Channel changed to: {channel_text}")

        # Update channel enable states based on selection
        channel_idx = self.getSelectedChannelIndex()

        if channel_idx == -1:  # "None" selected
            print("🔧 TRIGGER: None channel selected - disabling trigger")
            # Disable trigger when no specific channel is selected
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'toggle_global_trigger'):
                self.backend_manager.toggle_global_trigger(False)
            print("🔧 TRIGGER: Disabled due to None channel selection")
        else:
            print(f"🔧 TRIGGER: Channel {channel_idx+1} selected as trigger source")
            # Set trigger source to selected channel
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_trigger_source'):
                trigger_source_message = self.backend_manager.set_trigger_source(channel_idx)
                print(f"Trigger source updated: {trigger_source_message}")

            # Only enable trigger if BOTH channel and mode are selected (not "None")
            current_mode = self.Mode_Selection_2.currentText()
            if current_mode != "None":
                print(f"🔧 TRIGGER: Both channel ({channel_text}) and mode ({current_mode}) selected - enabling trigger")
                if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'toggle_global_trigger'):
                    self.backend_manager.toggle_global_trigger(True)
            else:
                print(f"🔧 TRIGGER: Channel selected but mode is None - trigger remains disabled")

        # IMPORTANT: Trigger channel selection does NOT affect channel visibility
        # Channel visibility is controlled independently by the channel toggle buttons
        print("🔧 DISPLAY: Trigger channel selection does not affect channel visibility - controlled by channel buttons")
    
    def onTriggerModeChanged(self, mode_text):
        """Handle trigger mode selection change - matching existing implementation"""
        if mode_text == "None":
            print("🔧 TRIGGER MODE: None selected - disabling trigger")
            # Disable trigger when "None" is selected
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'toggle_global_trigger'):
                self.backend_manager.toggle_global_trigger(False)
            mode_message = "Trigger disabled (None mode)"
        else:
            print(f"🔧 TRIGGER MODE: {mode_text} selected")
            # Set trigger mode
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_global_trigger_mode'):
                mode_message = self.backend_manager.set_global_trigger_mode(mode_text)
            else:
                mode_message = "Backend not available"

            # Only enable trigger if BOTH channel and mode are selected (not "None")
            current_channel = self.Channel_Selection_2.currentText()
            if current_channel != "None":
                print(f"🔧 TRIGGER: Both channel ({current_channel}) and mode ({mode_text}) selected - enabling trigger")
                if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'toggle_global_trigger'):
                    self.backend_manager.toggle_global_trigger(True)
            else:
                print(f"🔧 TRIGGER: Mode selected but channel is None - trigger remains disabled")

        # Print mode status for debugging
        print(f"Trigger mode updated: {mode_message}")
    
    def onTriggerEdgeChanged(self, edge_text):
        """Handle trigger edge selection change - matching existing implementation"""
        # Convert UI text to backend format
        edge_symbol = "↑" if "Rising" in edge_text else "↓"
        
        # Update trigger edge using backend trigger system
        if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_global_trigger_edge'):
            edge_message = self.backend_manager.set_global_trigger_edge(edge_symbol)
        else:
            edge_message = "Backend not available"
        
        # Print edge status for debugging
        print(f"Trigger edge updated: {edge_message}")
    
    def onModeDropdownChanged(self, mode_text):
        """Handle mode dropdown change - matching existing implementation"""
        # Update control mode
        self.control_mode = mode_text.lower().replace(" ", "_")
        print(f"🎯 CONSOLE A: Mode changed to: {mode_text}")

        self.updateKnobValueDisplay()

        # When selecting a triangle cursor mode, ensure the cursor is visible
        if self.control_mode.startswith("cursor_"):
            cursor_type = self.control_mode.replace("cursor_", "").upper()
            self.ensureTriangleCursorVisible(cursor_type)
    
    
    def onActionDropdownChanged(self, action_text):
        """Handle SCP action dropdown changes with cursor system integration - matching existing implementation"""
        if action_text == "Save":
            # Save current control knob position
            mode_text = self.mode_dropdown.currentText()
            # Use getValue() method for BipolarControlWidget compatibility
            if hasattr(self.control_knob_widget, 'getValue'):
                current_value = self.control_knob_widget.getValue()
            else:
                current_value = self.control_knob_widget.value()
            
            if hasattr(self, 'saved_positions'):
                if mode_text not in self.saved_positions:
                    self.saved_positions[mode_text] = {}
                self.saved_positions[mode_text] = current_value
            
            # Save cursor configuration in display
            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'saveCursorConfiguration'):
                self.scope_display.saveCursorConfiguration()
            print(f"🎯 CONSOLE A: Saved cursor configuration for {mode_text}")
            
        elif action_text == "Reset":
            # Reset control knob to center position
            if hasattr(self.control_knob_widget, 'setValue'):
                self.control_knob_widget.setValue(0)
            else:
                self.control_knob_widget.setValue(0)
            self.updateKnobValueDisplay()
            
            # Reset all cursors in display
            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'resetCursors'):
                self.scope_display.resetCursors()
            print("🎯 CONSOLE A: Reset all cursors and control positions to default")
        
        # Reset dropdown to avoid re-triggering
        self.action_dropdown.setCurrentText("Reset")
    
    def onControlKnobChanged(self, value):
        """Handle control knob change - matching existing implementation"""
        self.updateKnobValueDisplay()

        # Only process if not in "none" mode
        if hasattr(self, 'control_mode') and self.control_mode == "none":
            return  # Do nothing when in "None" mode

        # Convert knob value (-100 to +100) to appropriate position range
        if hasattr(self, 'control_mode') and self.control_mode.startswith("cursor_"):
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
        if hasattr(self, 'scope_display'):
            self.scope_display.update()

    def setTriangleCursorPosition(self, cursor_type, position):
        """Set triangle cursor position and ensure it's visible - matching existing implementation"""
        # Access the triangle cursor system through the PyQtGraph display
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'cursors') and cursor_type in self.scope_display.cursors:
            cursor = self.scope_display.cursors[cursor_type]

            # Set cursor position
            cursor.setPos(position)

            # Ensure cursor is visible
            if not cursor.isVisible():
                cursor.setVisible(True)
                print(f"🎯 CONSOLE A: Made {cursor_type} cursor visible")

            print(f"🎯 CONSOLE A: Set {cursor_type} cursor position to {position:.2f}")

    def ensureTriangleCursorVisible(self, cursor_type):
        """Ensure triangle cursor is visible - matching existing implementation"""
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'cursors') and cursor_type in self.scope_display.cursors:
            cursor = self.scope_display.cursors[cursor_type]
            if not cursor.isVisible():
                cursor.setVisible(True)
                print(f"🎯 CONSOLE A: Made {cursor_type} cursor visible")

    def updateKnobValueDisplay(self):
        """Update knob value display - matching existing implementation"""
        if not hasattr(self, 'control_knob_widget') or not hasattr(self, 'mode_dropdown') or not hasattr(self, 'knob_value_label'):
            return

        # Use getValue() method for BipolarControlWidget compatibility
        if hasattr(self.control_knob_widget, 'getValue'):
            value = self.control_knob_widget.getValue()
        else:
            value = self.control_knob_widget.value()
        
        mode_text = self.mode_dropdown.currentText()

        if mode_text == "None":
            self.knob_value_label.setText("None: No Control")
        elif mode_text.startswith("Cursor"):
            cursor_type = mode_text.replace("Cursor ", "")
            self.knob_value_label.setText(f"{cursor_type}: {value:+.1f}")
        else:
            self.knob_value_label.setText(f"{mode_text}: {value:+.1f}")

    def onCursorPositionChanged(self, value):
        """Handle cursor position changes"""
        print(f"📏 Cursor position: {value}")
    
    def onCursorRangeChanged(self, value):
        """Handle cursor range changes"""
        print(f"📏 Cursor range: {value}")
    
    def updateTerminalDisplay(self):
        """Update terminal display immediately - matching existing implementation"""
        try:
            self._performTerminalUpdate()
        except Exception as e:
            print(f"Error in updateTerminalDisplay: {e}")
    
    def _performTerminalUpdate(self):
        """Actual terminal update implementation - matching existing implementation"""
        
        # Channel states based on scope display
        ch1_state = "ENABLED" if self.scope_display.channel_enabled[0] else "DISABLED"
        ch2_state = "ENABLED" if self.scope_display.channel_enabled[1] else "DISABLED"
        ch3_state = "ENABLED" if self.scope_display.channel_enabled[2] else "DISABLED"
        ch4_state = "ENABLED" if self.scope_display.channel_enabled[3] else "DISABLED"

        math_state = "ON" if (hasattr(self, 'math_enabled') and self.math_enabled) else "OFF"
        fft_state = "ON" if (hasattr(self, 'fft_enabled') and self.fft_enabled) else "OFF"
        
        # Run state
        run_state = "RUNNING" if (hasattr(self, 'is_running') and self.is_running) else "STOPPED"
        
        # Format voltage and frequency measurements - matching existing implementation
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
        
        # Update displays - matching existing implementation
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
    
    def onCursorSelectionChanged(self, selection):
        """Handle cursor selection changes"""
        print(f"📏 Cursor selection: {selection}")
    
    def onCursorToggleChanged(self, cursor_name, checked):
        """Handle cursor toggle changes - matching existing triangle cursor behavior"""
        # Update cursor state
        self.cursor_states[cursor_name] = checked
        
        # Handle cursor visibility in the display - matching existing implementation
        if hasattr(self, 'scope_display'):
            # Use the existing triangle cursor system if available
            if hasattr(self.scope_display, 'cursors') and cursor_name in self.scope_display.cursors:
                cursor = self.scope_display.cursors[cursor_name]
                cursor.setVisible(checked)
                print(f"🎯 CURSOR: {cursor_name} {'enabled' if checked else 'disabled'} in display")
            else:
                # Fallback to general cursor visibility system
                if hasattr(self.scope_display, 'setCursorVisibility'):
                    # Map cursor names to channel indices (X1, X2, Y1, Y2 use channel 0, FFT cursors use -1)
                    channel_idx = 0 if cursor_name in ['X1', 'X2', 'Y1', 'Y2'] else -1
                    self.scope_display.setCursorVisibility(channel_idx, cursor_name.lower(), checked)
                    print(f"🎯 CURSOR: {cursor_name} {'enabled' if checked else 'disabled'} via setCursorVisibility")
                else:
                    print(f"🎯 CURSOR: {cursor_name} {'enabled' if checked else 'disabled'} - display methods not available")
        
        print(f"🎯 CURSOR: {cursor_name} {'enabled' if checked else 'disabled'}")
    
    def onFFTToggle(self):
        """Handle FFT panel ON/OFF toggle - matching existing implementation"""
        self.fft_enabled = not self.fft_enabled
        if self.fft_enabled:
            self.FFT_Toggle.setText("ON")
            print("🔍 FFT: Panel turned ON")

            # Check if a channel is selected - if not, automatically select one
            if hasattr(self, 'Channel_Selection'):
                current_channel = self.Channel_Selection.currentText()
                if current_channel == "None":
                    # Find the first enabled channel, or default to CH1
                    selected_channel = "CH1"  # Default fallback
                    
                    # Check for enabled channels in display
                    if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'channel_enabled'):
                        for ch_idx in range(4):
                            if self.scope_display.channel_enabled[ch_idx]:
                                selected_channel = f"CH{ch_idx + 1}"
                                print(f"🔍 FFT: Auto-selected first enabled channel: {selected_channel}")
                                break
                    else:
                        # If we can't check enabled state, default to CH1
                        selected_channel = "CH1"
                        print(f"🔍 FFT: No channel selected, auto-selecting default: {selected_channel}")
                    
                    # Set the channel selection
                    self.Channel_Selection.setCurrentText(selected_channel)
                    print(f"🔍 FFT: Channel selection automatically set to {selected_channel}")

            # Show the FFT window
            if hasattr(self, 'scope_display'):
                self.scope_display.showFFTWindow()
                
                # Update FFT window title immediately with selected channel
                if hasattr(self, 'Channel_Selection'):
                    current_channel = self.Channel_Selection.currentText()
                    if current_channel != "None" and hasattr(self.scope_display, 'fft_window_widget'):
                        if self.scope_display.fft_window_widget and hasattr(self.scope_display.fft_window_widget, 'updateTitle'):
                            self.scope_display.fft_window_widget.updateTitle(current_channel)

                # Start FFT calculations immediately
                self.triggerFFTCalculation()
        else:
            self.FFT_Toggle.setText("OFF")
            print("🔍 FFT: Panel turned OFF")

            # Hide the FFT window
            if hasattr(self, 'scope_display'):
                self.scope_display.hideFFTWindow()
    
    def onFFTChannelChanged(self, channel_text):
        """Handle FFT channel dropdown change - matching existing implementation"""
        print(f"🔍 FFT: Channel changed to {channel_text}")
        if self.fft_enabled:
            self.triggerFFTCalculation()
    
    def onFFTWindowChanged(self, window_text):
        """Handle FFT window dropdown change - matching existing implementation"""
        print(f"🔍 FFT: Window changed to {window_text}")
        if self.fft_enabled:
            self.triggerFFTCalculation()
    
    def onFFTScaleChanged(self, scale_text):
        """Handle FFT scale dropdown change - matching existing implementation"""
        print(f"🔍 FFT: Scale changed to {scale_text}")
        if self.fft_enabled:
            self.triggerFFTCalculation()
    
    def triggerFFTCalculation(self):
        """Trigger FFT calculation with current settings - matching existing implementation"""
        if not self.fft_enabled or not hasattr(self, 'scope_display'):
            return

        # Get current settings
        channel = self.Channel_Selection.currentText() if hasattr(self, 'Channel_Selection') else "None"
        window = self.Mode_Selection.currentText() if hasattr(self, 'Mode_Selection') else "Window"

        # Convert channel name to index (matching existing logic)
        channel_idx = 0
        if channel == "CH1":
            channel_idx = 0
        elif channel == "CH2":
            channel_idx = 1
        elif channel == "CH3":
            channel_idx = 2
        elif channel == "CH4":
            channel_idx = 3
        else:
            # If "None" or invalid channel selected, don't calculate FFT
            print(f"🔍 FFT: No valid channel selected ({channel}) - skipping FFT calculation")
            return

        print(f"🔍 FFT: Calculating for {channel} (index {channel_idx}) with {window} window")

        # Update FFT window title to show which channel is being analyzed
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'fft_window_widget'):
            if self.scope_display.fft_window_widget and hasattr(self.scope_display.fft_window_widget, 'updateTitle'):
                self.scope_display.fft_window_widget.updateTitle(channel)

        # Use the FFT calculation method that automatically gets data from the channel
        if hasattr(self.scope_display, 'calculateAndDisplayFFT'):
            self.scope_display.calculateAndDisplayFFT(window=window.lower(), channel_idx=channel_idx)
        else:
            print("🔍 FFT: calculateAndDisplayFFT method not available in scope_display")
    
    def onMathToggle(self):
        """Handle math panel ON/OFF toggle - matching existing implementation"""
        self.math_enabled = not self.math_enabled
        if self.math_enabled:
            self.mathFunctionButton.setText("ON")
            print("🧮 MATH: Panel turned ON")
            # Calculate math result when enabled
            self.math_update_needed = True
            self.calculateMathResult()
        else:
            self.mathFunctionButton.setText("OFF")
            print("🧮 MATH: Panel turned OFF")
            # Disable math in backend
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_math_enabled'):
                self.backend_manager.set_math_enabled(enabled=False)
                print("🧮 MATH: Backend math disabled")
            # Clear math result when disabled
            self.math_result_data = []
            # Disable math channel display (check if methods exist for compatibility)
            if hasattr(self, 'scope_display'):
                if hasattr(self.scope_display, 'enableMathChannel'):
                    self.scope_display.enableMathChannel(False)
                if hasattr(self.scope_display, 'clearMathChannel'):
                    self.scope_display.clearMathChannel()

        # Update terminal display to reflect Math state
        self.updateTerminalDisplay()
    
    def onOperationChanged(self, operation):
        """Handle operation dropdown change - matching existing implementation"""
        self.math_operation = operation
        self.math_update_needed = True
        print(f"🧮 MATH: Operation changed to: {operation}")

        # Trigger math calculation if math panel is enabled
        if self.math_enabled:
            self.calculateMathResult()
    
    def onSource1Changed(self, source):
        """Handle source 1 dropdown change - matching existing implementation"""
        self.math_source1 = source
        self.math_update_needed = True
        print(f"🧮 MATH: Source 1 changed to: {source}")

        # Trigger math calculation if math panel is enabled
        if self.math_enabled:
            self.calculateMathResult()
    
    def onSource2Changed(self, source):
        """Handle source 2 dropdown change - matching existing implementation"""
        self.math_source2 = source
        self.math_update_needed = True
        print(f"🧮 MATH: Source 2 changed to: {source}")

        # Trigger math calculation if math panel is enabled
        if self.math_enabled:
            self.calculateMathResult()
    
    def calculateMathResult(self):
        """Calculate math operation result between selected channels - matching existing implementation"""
        try:
            if not self.math_enabled or not self.math_update_needed:
                return

            # Get channel indices from source names (matching existing logic)
            source1_idx = int(self.math_source1.split()[-1]) - 1  # "Channel 1" -> 0
            source2_idx = int(self.math_source2.split()[-1]) - 1  # "Channel 2" -> 1

            # Validate channel indices
            if not (0 <= source1_idx < 4 and 0 <= source2_idx < 4):
                print("Invalid channel indices for math operation")
                return

            # Configure backend math settings
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_math_enabled'):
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
                if hasattr(self.backend_manager, 'get_display_data'):
                    display_data = self.backend_manager.get_display_data()
                    if 'channels' in display_data and 'math' in display_data['channels']:
                        math_channel_data = display_data['channels']['math']
                        if 'voltage_data' in math_channel_data and 'time_data' in math_channel_data:
                            # Convert to the format expected by the display
                            voltage_data = math_channel_data['voltage_data']
                            time_data = math_channel_data['time_data']
                            
                            # Store math result data
                            self.math_result_data = {
                                'voltage_data': voltage_data,
                                'time_data': time_data
                            }
                            
                            # Update math channel display
                            self.updateMathChannelDisplay()
                            print("🧮 MATH: Math result calculated and displayed")
                        else:
                            print("🧮 MATH: Math channel data format not recognized")
                    else:
                        print("🧮 MATH: No math channel data in backend display data")
                else:
                    print("🧮 MATH: Backend get_display_data method not available")
            else:
                print("🧮 MATH: Backend math manager not available")

            # Mark update as completed
            self.math_update_needed = False

        except Exception as e:
            print(f"🧮 MATH: Error calculating math result: {e}")
    
    def updateMathChannelDisplay(self):
        """Update math channel display with calculated result - matching existing implementation"""
        try:
            if not self.math_result_data or not hasattr(self, 'scope_display'):
                return

            # Enable math channel in display
            if hasattr(self.scope_display, 'enableMathChannel'):
                self.scope_display.enableMathChannel(True)
                print("🧮 MATH: Math channel enabled in display")

            # Update math channel data in display
            if hasattr(self.scope_display, 'setMathChannelData'):
                self.scope_display.setMathChannelData(
                    self.math_result_data['voltage_data'],
                    self.math_result_data['time_data']
                )
                print("🧮 MATH: Math channel data updated in display")
            else:
                print("🧮 MATH: setMathChannelData method not available in scope_display")

            # Force display update
            self.scope_display.update()

        except Exception as e:
            print(f"🧮 MATH: Error updating math channel display: {e}")


def main():
    """Main function to run the integrated application"""
    app = QApplication(sys.argv)
    
    # Create the integrated main window
    window = MainWindow()
    
    # Show window maximized by default for better user experience
    window.showMaximized()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
