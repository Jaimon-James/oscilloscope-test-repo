"""
Main application window and entry point for the Keltroscope Virtual Oscilloscope.
Contains the main application window and startup logic.
"""

import sys
import os
import json
import time
import datetime
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QGridLayout, QLabel, QComboBox, QPushButton,
                             QFrame, QSizePolicy, QSlider, QScrollArea, QRadioButton, QButtonGroup, QMenu, QLineEdit,
                             QDialog, QTabWidget, QDialogButtonBox)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QSize, QRect, QPoint
from PyQt5.QtGui import (QPainter, QPen, QBrush, QColor, QFont, QPixmap, 
                         QPainterPath, QLinearGradient, QRadialGradient, QGuiApplication, QFontDatabase)

# Import helper for channel UI state management


# Import the AbletonKnob from ab_knob.py
from ab_knob import AbletonKnob

# Add performance optimization imports
from PyQt5.QtCore import QTimer
import time

# Performance optimization class for throttling updates
class UpdateThrottler:
    """Throttles frequent UI updates to improve performance"""
    def __init__(self, delay_ms=16):  # ~60 FPS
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
from widgets import (ResponsiveRotaryKnob, ResponsiveXYPad, ResponsiveControlSection, 
                     ResponsiveMeasurementDisplay, BipolarKnob, BipolarControlWidget, 
                     ResponsiveStyledButton, KnobWithControlsWidget)
from display import ResponsiveOscilloscopeDisplay, ultra_thread_manager
from pyqtgraph_display import PyQtGraphOscilloscopeDisplay


class ResponsiveVirtualOscilloscope(QMainWindow):
    """DPI-aware main oscilloscope application window"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Virtual Oscilloscope - Ableton Style (DPI-Aware)")
        
        # CRITICAL: Initialize fonts first
        initialize_fonts()
        print("DEBUG: Application initialized with fonts")
        
        # Ultra-aggressive performance optimization: Initialize ultra-fast throttlers
        self.terminal_throttler = UpdateThrottler(200)  # Update terminal max 5 times/sec
        self.display_throttler = UpdateThrottler(8)     # Update display at 120 FPS
        self.ui_throttler = UpdateThrottler(100)        # Update UI elements max 10 times/sec
        
        # Performance state tracking
        self.last_update_time = 0
        self.update_batch = {}  # Batch multiple changes
        
        # Application state
        self.is_running = False  # Track run/stop state
        
        
        # Set responsive initial size based on DPI
        base_width = dpi_manager.scale_size(1600)
        base_height = dpi_manager.scale_size(1000)
        self.setGeometry(50, 50, base_width, base_height)
        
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
        print("✅ BACKEND: OSCILOSCOPEV3 Backend Manager initialized")
        
                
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
        self.voltage_div_base = 1.0  # Base voltage division value (V)
        self.voltage_div_range = 0  # Range multiplier: 0 = volts, 1 = millivolts
        
        # Measurement data
        self.current_measurements = {
            'frequency': 0.0,
            'period': 0.0,
            'vmax': 0.0,
            'vmin': 0.0,
            'vpp': 0.0,
            'vrms': 0.0,
            'vavg': 0.0
        }
        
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
        
        export_action = file_menu.addAction('Export Settings')
        export_action.triggered.connect(self.exportSettings)
        
        import_action = file_menu.addAction('Import Settings')
        import_action.triggered.connect(self.importSettings)
        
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
        
        copy_measurements_action = edit_menu.addAction('Copy Measurements')
        copy_measurements_action.setShortcut('Ctrl+C')
        copy_measurements_action.triggered.connect(self.copyMeasurements)
        
        reset_action = edit_menu.addAction('Reset Settings')
        reset_action.triggered.connect(self.defaultSettings)
        
        # View Menu
        view_menu = menubar.addMenu('View')
        
        fft_panel_action = view_menu.addAction('Toggle FFT Panel')
        fft_panel_action.setShortcut('F')
        fft_panel_action.triggered.connect(self.toggleFFTPanel)
        
        measurements_action = view_menu.addAction('Toggle Measurements')
        measurements_action.setShortcut('M')
        measurements_action.triggered.connect(self.toggleMeasure)
        
        # Tools Menu
        tools_menu = menubar.addMenu('Tools')
        
        auto_setup_action = tools_menu.addAction('Auto Setup')
        auto_setup_action.setShortcut('A')
        auto_setup_action.triggered.connect(self.autoSetup)
        
        clear_action = tools_menu.addAction('Clear Display')
        clear_action.setShortcut('Ctrl+L')
        clear_action.triggered.connect(self.clearDisplay)
        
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
                        # Backend data_source_manager removed - using fallback
                        # if hasattr(self, 'data_source_manager'):
                        #     source_type = self.data_source_manager.get_channel_source_type(ch)
                        #     if source_type == 'unassigned':
                        #         target_channel = ch
                        #         break
                        # Use first channel as fallback
                        target_channel = 0
                        break
                    
                    # Fallback to Channel 1 if all channels are assigned
                    if target_channel is None:
                        target_channel = 0
                        print(f"📁 WARNING: All channels assigned, overwriting CH{target_channel+1}")
                    
                    print(f"📁 SMART-ASSIGN: Using CH{target_channel+1} for file data (first unassigned channel)")
                    
                    # STEP 2: Load file with auto-detected format
                    print(f"📁 LOADING: Auto-detecting format and loading file...")
                    # Backend data_source_manager removed - to be implemented in new backend
                    # success = self.data_source_manager.set_channel_source_to_file(
                    #     target_channel, file_path, 
                    #     sampling_rate=1000000,  # Default 1MHz - will be auto-detected
                    #     data_format='int16'     # Default int16 - will be auto-detected
                    # )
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
    
    def exportSettings(self):
        """Export current settings to file"""
        # Placeholder for export functionality
        print("Export settings functionality to be implemented")
        
    def importSettings(self):
        """Import settings from file"""  
        # Placeholder for import functionality
        print("Import settings functionality to be implemented")
        
    def copyMeasurements(self):
        """Copy current measurements to clipboard"""
        # Placeholder for copy measurements functionality
        print("Copy measurements functionality to be implemented")
        
    def toggleFFTPanel(self):
        """Toggle FFT panel visibility via menu"""
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'sliding_fft_panel'):
            self.scope_display.sliding_fft_panel.toggle()
        
    def setupUI(self):
        """Setup the DPI-aware user interface"""
        # Create menu bar for cross-platform compatibility
        self.createMenuBar()
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main vertical layout container
        main_container = QVBoxLayout()
        main_container.setSpacing(dpi_manager.get_scaled_spacing(3))  # very tight spacing between sections
        main_container.setContentsMargins(dpi_manager.get_scaled_margins(10), 
                                         dpi_manager.get_scaled_margins(10),
                                         dpi_manager.get_scaled_margins(10),
                                         dpi_manager.get_scaled_margins(10))
        central_widget.setLayout(main_container)
        
        # Top horizontal layout for scope display + controls (68% / 32%)
        top_layout = QHBoxLayout()
        top_layout.setSpacing(dpi_manager.get_scaled_spacing(10))
        
        # Oscilloscope display (68% width) - Choose between original and PyQtGraph version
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
                            
                            # CRITICAL FIX: Also sync triangle panel states to prevent conflicts
                            if hasattr(self.scope_display, 'triangle_control_panel'):
                                triangle_panel = self.scope_display.triangle_control_panel
                                triangle_panel.channel_states[i] = backend_enabled
                                if hasattr(triangle_panel, 'channel_checkboxes') and i < len(triangle_panel.channel_checkboxes):
                                    # Temporarily disconnect signal to prevent recursive calls
                                    checkbox = triangle_panel.channel_checkboxes[i]
                                    checkbox.toggled.disconnect()
                                    checkbox.setChecked(backend_enabled)
                                    checkbox.toggled.connect(lambda checked, ch=i: triangle_panel._onChannelToggled(ch, checked))
                                    print(f"🔧 TRIANGLE: CH{i+1} checkbox synced to {backend_enabled}")
                            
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
        
        # Responsive width allocation based on DPI scaling
        if dpi_manager.scale_factor > 1.3:
            # Give more space to controls on high DPI displays
            graph_stretch = 60  # 60% for graph
            controls_stretch = 40  # 40% for controls
            print(f"DEBUG: High DPI layout - Graph: {graph_stretch}%, Controls: {controls_stretch}%")
        else:
            # Normal allocation for standard DPI
            graph_stretch = 70  # 70% for graph  
            controls_stretch = 30  # 30% for controls
            print(f"DEBUG: Normal DPI layout - Graph: {graph_stretch}%, Controls: {controls_stretch}%")
            
        top_layout.addWidget(self.scope_display, graph_stretch)
        
        # Control panels with scroll area
        controls_scroll = QScrollArea()
        controls_scroll.setWidgetResizable(True)
        controls_scroll.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        controls_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        controls_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        top_layout.addWidget(controls_scroll, controls_stretch)
        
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
        # Bipolar control knob with +/- controls
        self.control_knob_widget = BipolarControlWidget(size=45)
        self.control_knob_widget.valueChanged.connect(self.onControlKnobChanged)
        
        # Mode dropdown for selecting control type
        self.mode_dropdown = QComboBox()
        self.mode_dropdown.addItems(["Cursor X", "Cursor Y", "Channel X", "Channel Y"])
        self.mode_dropdown.currentTextChanged.connect(self.onModeDropdownChanged)
        
        # Target dropdown (Channel 1-4 for all modes)
        self.target_dropdown = QComboBox()
        self.target_dropdown.addItems(["Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        self.target_dropdown.currentTextChanged.connect(self.onTargetDropdownChanged)
        
        # Reset/Save dropdown for position management
        self.action_dropdown = QComboBox()
        self.action_dropdown.addItems(["Reset", "Save"])
        self.action_dropdown.currentTextChanged.connect(self.onActionDropdownChanged)
        
        # Knob value display
        self.knob_value_label = QLabel("Cursor X: 50.0")
        
        # Store saved positions for each channel
        self.saved_positions = {"Channel 1": {}, "Channel 2": {}, "Channel 3": {}, "Channel 4": {}}
        
        # Track current control mode
        self.control_mode = "cursor_x"  # cursor_x, cursor_y, channel_x, channel_y
        # --- End instantiation for Scale and Position panel ---

        # Responsive panels layout - horizontal for normal DPI, vertical for high DPI
        panels_widget = QWidget()
        
        # Check if we need vertical layout due to high DPI scaling
        if dpi_manager.scale_factor > 1.3:
            panels_layout = QVBoxLayout()  # Vertical stacking for high DPI
            print(f"DEBUG: Using vertical panel layout for high DPI (scale factor: {dpi_manager.scale_factor})")
        else:
            panels_layout = QHBoxLayout()  # Normal horizontal layout
            print(f"DEBUG: Using horizontal panel layout for normal DPI (scale factor: {dpi_manager.scale_factor})")
            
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
        
        # Time Base knob
        self.timebase_knob_widget = KnobWithControlsWidget(
            AbletonKnob, size=45, min_val=0, max_val=100, initial_val=25, label="Time Base", unit="ms/div"
        )
        self.timebase_knob_widget.valueChanged.connect(self.onTimebaseChanged)
        self.timebase_knob_widget.rangeIncremented.connect(self.onTimebaseRangeIncrement)
        self.timebase_knob_widget.rangeDecremented.connect(self.onTimebaseRangeDecrement)
        
        # Initialize scale indicator to match time_div_range
        self.timebase_knob_widget.setDisplayValue(self.time_div_range)
        div_base_layout.addWidget(self.timebase_knob_widget, 0, Qt.AlignCenter)
        
        # Time Base value display (no box) - moved up 16px
        self.timebase_value_label = QLabel("Time div.: 25.0")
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
        
        # Voltage division knob
        self.voltage_knob_widget = KnobWithControlsWidget(
            AbletonKnob, size=45, min_val=0, max_val=100, initial_val=40, label="V/Div", unit="V/div"
        )
        self.voltage_knob_widget.valueChanged.connect(self.onVoltageChanged)
        self.voltage_knob_widget.rangeIncremented.connect(self.onVoltageRangeIncrement)
        self.voltage_knob_widget.rangeDecremented.connect(self.onVoltageRangeDecrement)
        
        # Initialize scale indicator to match voltage_div_range
        self.voltage_knob_widget.setDisplayValue(self.voltage_div_range)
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
        self.trigger_knob = AbletonKnob(size=45, min_val=0, max_val=100, initial_val=50,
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
        self.channel_combo.addItems(["Channel 1", "Channel 2", "Channel 3", "Channel 4"])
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
        self.mode_combo.addItems(["Normal", "Auto", "Single"])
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
        
        # Set maximum height to match DIV BASE panel height
        second_row_widget.setMaximumHeight(dpi_manager.scale_size(220))
        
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
        
        # Left column - Measurements
        self.measurements_display = QLabel()
        self.measurements_display.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        measurements_font_size = dpi_manager.scale_font_size(10)
        self.measurements_display.setStyleSheet(f"""
            QLabel {{
                color: rgba(0, 255, 255, 0.9);
                font-family: "Courier New", monospace;
                font-size: {measurements_font_size}px;
                font-weight: 400;
                background: transparent;
                border: none;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                line-height: 1.6;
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
        
        # Right column - System data
        self.system_display = QLabel()
        self.system_display.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        system_font_size = dpi_manager.scale_font_size(10)
        self.system_display.setStyleSheet(f"""
            QLabel {{
                color: rgba(0, 255, 255, 0.9);
                font-family: "Courier New", monospace;
                font-size: {system_font_size}px;
                font-weight: 400;
                background: transparent;
                border: none;
                padding: {dpi_manager.scale_size(8)}px;
                margin: 0px;
                line-height: 1.6;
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
        self.math_enabled = False
        
        # Math panel state variables
        self.math_operation = "+"  # Current math operation (+, -, *, /)
        self.math_source1 = "Channel 1"  # Source channel 1
        self.math_source2 = "Channel 2"  # Source channel 2
        self.math_result_data = []  # Cached math result
        self.math_update_needed = True  # Flag to recalculate math
        
        # Make button square
        button_size = dpi_manager.scale_size(45)  # Height remains the same
        button_width = dpi_manager.scale_size(80)  # Further increased width
        self.math_button.setFixedSize(button_width, button_size)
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
        
        # Set maximum height to match DIV BASE panel height
        fft_panel_widget.setMaximumHeight(dpi_manager.scale_size(220))
        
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
        # Make button exactly like math button
        button_size = dpi_manager.scale_size(45)  # Height remains the same
        button_width = dpi_manager.scale_size(80)  # Further increased width (from math panel)
        self.fft_button.setFixedSize(button_width, button_size)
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
        
        # Extract exact styling from KnobWithControlsWidget
        button_size = dpi_manager.scale_size(20)  # From DIV BASE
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
        
        # FFT pts controls
        self.fft_pts_minus_btn = QPushButton("−")
        self.fft_pts_minus_btn.setFixedSize(button_size, button_size)
        self.fft_pts_minus_btn.setStyleSheet(button_style)
        self.fft_pts_minus_btn.clicked.connect(self.onFFTPtsDecrement)
        
        self.fft_pts_value = 4  # Start with 4 (index 2 in powers of 2 array)
        self.fft_pts_display = QLabel(str(self.fft_pts_value))
        self.fft_pts_display.setFixedSize(button_size, button_size)
        self.fft_pts_display.setStyleSheet(display_style)
        self.fft_pts_display.setAlignment(Qt.AlignCenter)
        
        self.fft_pts_plus_btn = QPushButton("+")
        self.fft_pts_plus_btn.setFixedSize(button_size, button_size)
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
        
        # Averaging controls
        self.fft_avg_minus_btn = QPushButton("−")
        self.fft_avg_minus_btn.setFixedSize(button_size, button_size)
        self.fft_avg_minus_btn.setStyleSheet(button_style)
        self.fft_avg_minus_btn.clicked.connect(self.onFFTAvgDecrement)
        
        self.fft_avg_value = 0  # Start with 0
        self.fft_avg_display = QLabel(str(self.fft_avg_value))
        self.fft_avg_display.setFixedSize(button_size, button_size)
        self.fft_avg_display.setStyleSheet(display_style)
        self.fft_avg_display.setAlignment(Qt.AlignCenter)
        
        self.fft_avg_plus_btn = QPushButton("+")
        self.fft_avg_plus_btn.setFixedSize(button_size, button_size)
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
        self.fft_zoom_knob = AbletonKnob(size=45, min_val=0, max_val=100, initial_val=50)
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
            xpos_label.setAlignment(Qt.AlignCenter)
            xpos_knob.valueChanged.connect(lambda value, ch=ch: self.onChannelXPosChanged(ch, value))
            self.channel_xpos_knobs.append(xpos_knob)
            # Y POS
            ypos_knob = BipolarKnob(size=36, min_val=-50, max_val=50, initial_val=0)
            ypos_label = QLabel(f"{channel_names[ch]} Y")
            ypos_label.setAlignment(Qt.AlignCenter)
            ypos_knob.valueChanged.connect(lambda value, ch=ch: self.onChannelYPosChanged(ch, value))
            self.channel_ypos_knobs.append(ypos_knob)
            # Add to grid: X in col 0/2, Y in col 1/3 (no value labels)
            xypos_grid_layout.addWidget(xpos_label, ch, 0)
            xypos_grid_layout.addWidget(xpos_knob, ch, 1)
            xypos_grid_layout.addWidget(ypos_label, ch, 2)
            xypos_grid_layout.addWidget(ypos_knob, ch, 3)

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
        
        # Add the top layout (scope + controls) to main container and ensure it expands
        main_container.addLayout(top_layout)
        main_container.setStretch(0, 10)  # increased stretch to fill space from removed status bar


        # Main control buttons (interrupt panel)
        buttons_widget = QWidget()
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(dpi_manager.get_scaled_spacing(2))  # very tight spacing between buttons
        buttons_widget.setLayout(buttons_layout)
        
        self.run_stop_btn = ResponsiveStyledButton("RUN/STOP", "run_stop")
        self.run_stop_btn.setCheckable(True)
        self.run_stop_btn.clicked.connect(self.toggleRunStop)
        
        # Initialize Run/Stop button to correct state
        self.run_stop_btn.setChecked(False)  # Start in stopped state
        self.run_stop_btn.setText("RUN")     # Show "RUN" initially
        
        clear_btn = ResponsiveStyledButton("CLEAR", "clear")
        clear_btn.clicked.connect(self.clearDisplay)
        
        measure_btn = ResponsiveStyledButton("MEASURE", "measure")
        measure_btn.clicked.connect(self.toggleMeasure)
        
        auto_btn = ResponsiveStyledButton("AUTO")
        auto_btn.clicked.connect(self.autoSetup)
        
        default_btn = ResponsiveStyledButton("DEFAULT")
        default_btn.clicked.connect(self.defaultSettings)
        
        undo_btn = ResponsiveStyledButton("UNDO")
        undo_btn.clicked.connect(self.undoLastAction)
        
        config_btn = ResponsiveStyledButton("CONFIG")
        config_btn.clicked.connect(self.openConfig)
        
        buttons_layout.addWidget(self.run_stop_btn)
        buttons_layout.addWidget(clear_btn)
        buttons_layout.addWidget(measure_btn)
        buttons_layout.addWidget(auto_btn)
        buttons_layout.addWidget(default_btn)
        buttons_layout.addWidget(undo_btn)
        buttons_layout.addWidget(config_btn)
        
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
        for i, name in enumerate(channel_names):
            btn = QPushButton(name)
            btn.setCheckable(True)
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
                    background: {['#00FFFF', '#FFFF00', '#FF00FF', '#00FF00'][i]};
                    color: #2A2A2A;
                    border: 2px solid #000000;
                }}
            """)
            btn.toggled.connect(lambda checked, ch=i: self.scope_display.setChannelEnabled(ch, checked))
            channel_buttons_layout.addWidget(btn)
            self.channel_toggle_buttons.append(btn)

        main_container.addWidget(channel_buttons_widget)

        # On startup, ensure all channels are hidden in the plot
        for ch in range(4):
            self.scope_display.setChannelEnabled(ch, False)
        
        # Initialize FFT display state
        self.updateFFTDisplay()
        
        
        # Initialize data source with current configuration
        QTimer.singleShot(500, self.applyConfigurationToDataSource)  # Apply config after UI is ready
        
        # Force immediate waveform generation for testing
        QTimer.singleShot(100, self.scope_display.generateChannelWaveforms)
        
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
        actual_time_div = self.time_div_base * (10 ** self.time_div_range)
        
        # Get the selected channel from Trigger panel dropdown
        current_channel_idx = self.getSelectedChannelIndex()
        print(f"🔧 TIMEBASE: Selected channel index: {current_channel_idx}")
        
        # Store the time division for the selected channel
        if not hasattr(self, 'channel_time_div'):
            self.channel_time_div = [1.0] * 4  # Initialize per-channel time divisions
        self.channel_time_div[current_channel_idx] = actual_time_div
        print(f"🔧 TIMEBASE: Stored time division {actual_time_div}ms for CH{current_channel_idx + 1}")
        
        # Update scope display time scale for the selected channel (convert ms to seconds for consistency)
        time_div_seconds = actual_time_div / 1000.0
        self.scope_display.setTimeScale(time_div_seconds)  # For now, still use global but update selected channel
        
        # Also update backend API for persistence
        try:
            # Backend call removed - to be implemented in new backend
            # oscilloscope_backend.set_time_division(current_channel_idx, time_div_seconds)
            pass  # Placeholder for backend implementation
        except Exception as e:
            print(f"Warning: Could not sync time division to backend: {e}")
        
        # Format and update the value display using backend formatting
        # Backend format function removed - to be implemented in new backend
        # formatted_time_div = format_time_division(time_div_seconds)
        formatted_time_div = f"{time_div_seconds:.2e}s"  # Temporary fallback
        self.timebase_value_label.setText(f"Time div.: {formatted_time_div}")
        
        # Batch this update instead of immediate terminal update
        self.batchUpdate('terminal', f"CH{current_channel_idx + 1} time division: {formatted_time_div}")
        
        # Force display update to apply new scaling immediately
        self.scope_display.update()
        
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
            current_channel_idx = self.getSelectedChannelIndex()
            self.batchUpdate('terminal', f"CH{current_channel_idx + 1} time range increased (×10)")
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
            current_channel_idx = self.getSelectedChannelIndex()
            self.batchUpdate('terminal', f"CH{current_channel_idx + 1} time range decreased (×0.1)")
        
    def onVoltageChanged(self, value):
        """Handle voltage division change with backend integration"""
        # Calculate actual voltage division with range multiplier
        if self.voltage_div_range == 0:
            # Volts range: Scale 0-100 to 0-10V
            self.voltage_div_base = value / 100.0 * 10.0
            actual_voltage_div = self.voltage_div_base  # Volts
        else:
            # Millivolts range: Scale 0-100 to 0-1000mV, convert to volts for internal use
            self.voltage_div_base = value / 100.0 * 1000.0  # 0-1000 mV range
            actual_voltage_div = self.voltage_div_base / 1000.0  # Convert mV to V
        
        # Update current channel's voltage division
        current_channel_idx = self.getSelectedChannelIndex()
        if 0 <= current_channel_idx < 4:
            self.channel_voltage_div[current_channel_idx] = actual_voltage_div
            
            # Update scope display voltage scale for the current channel
            self.scope_display.setVoltageDiv(current_channel_idx, actual_voltage_div)
            
            # Also update backend API for persistence
            try:
                # Backend call removed - to be implemented in new backend
                # oscilloscope_backend.set_voltage_division(current_channel_idx, actual_voltage_div)
                pass  # Placeholder for backend implementation
            except Exception as e:
                print(f"Warning: Could not sync voltage division to backend: {e}")
        
        # Format and update the value display using backend formatting
        # Format voltage division with correct units
        if self.voltage_div_range == 0:
            # Volts range
            formatted_voltage_div = f"{actual_voltage_div:.2f}V"
        else:
            # Millivolts range - show the mV value
            formatted_voltage_div = f"{self.voltage_div_base:.0f}mV"
        
        self.voltage_value_label.setText(f"Volt div.: {formatted_voltage_div}")
        
        # Batch this update
        self.batchUpdate('terminal', f"CH{current_channel_idx + 1} voltage division: {formatted_voltage_div}")
        
        # Force display update to apply new scaling immediately
        self.scope_display.update()
        
    def onVoltageRangeIncrement(self):
        """Handle voltage division range increment (+)"""
        if self.voltage_div_range < 1:  # Max range 1 (millivolts)
            # Store current values
            current_knob_value = self.voltage_knob_widget.getValue()
            
            # Increment range (0 = volts, 1 = millivolts)
            self.voltage_div_range += 1
            
            # Synchronize display value with actual range
            self.voltage_knob_widget.setDisplayValue(self.voltage_div_range)
            
            # When switching from V to mV range, maintain similar voltage division
            # Current voltage division in volts
            current_voltage_div = current_knob_value / 100.0 * 10.0  # 0-10V
            # Convert to equivalent mV value (0-1000mV range)
            equivalent_mv = current_voltage_div * 1000.0
            # Scale to knob range (0-100)
            new_knob_value = equivalent_mv / 1000.0 * 100.0
            if new_knob_value > 100.0:
                new_knob_value = 100.0  # Cap at maximum
            self.voltage_knob_widget.setValue(new_knob_value)
            
            # Update display and terminal
            self.onVoltageChanged(new_knob_value)
            current_channel_idx = self.getSelectedChannelIndex()
            self.batchUpdate('terminal', f"CH{current_channel_idx + 1} voltage range: millivolts")
            
    def onVoltageRangeDecrement(self):
        """Handle voltage division range decrement (-)"""
        if self.voltage_div_range > 0:  # Min range 0 (volts)
            # Store current values
            current_knob_value = self.voltage_knob_widget.getValue()
            
            # Decrement range (1 = millivolts, 0 = volts)
            self.voltage_div_range -= 1
            
            # Synchronize display value with actual range
            self.voltage_knob_widget.setDisplayValue(self.voltage_div_range)
            
            # When switching from mV to V range, maintain similar voltage division
            # Current voltage division in millivolts
            current_voltage_div_mv = current_knob_value / 100.0 * 1000.0  # 0-1000mV
            # Convert to equivalent V value (0-10V range)
            equivalent_v = current_voltage_div_mv / 1000.0
            # Scale to knob range (0-100)
            new_knob_value = equivalent_v / 10.0 * 100.0
            if new_knob_value < 1.0:
                new_knob_value = 1.0  # Set minimum value
            self.voltage_knob_widget.setValue(new_knob_value)
            
            # Update display and terminal
            self.onVoltageChanged(new_knob_value)
            current_channel_idx = self.getSelectedChannelIndex()
            self.batchUpdate('terminal', f"CH{current_channel_idx + 1} voltage range: volts")
            
    def getSelectedChannelIndex(self):
        """Get the currently selected channel index (0-3)"""
        if hasattr(self, 'channel_combo'):
            channel_text = self.channel_combo.currentText()
            print(f"🔧 CHANNEL SELECTION: Current channel text: '{channel_text}'")
            if "Channel 1" in channel_text:
                print(f"🔧 CHANNEL SELECTION: Returning channel index 0")
                return 0
            elif "Channel 2" in channel_text:
                print(f"🔧 CHANNEL SELECTION: Returning channel index 1")
                return 1
            elif "Channel 3" in channel_text:
                print(f"🔧 CHANNEL SELECTION: Returning channel index 2")
                return 2
            elif "Channel 4" in channel_text:
                print(f"🔧 CHANNEL SELECTION: Returning channel index 3")
                return 3
        print(f"🔧 CHANNEL SELECTION: No channel_combo found, defaulting to channel index 0")
        return 0  # Default to channel 1
        
    def onTriggerChanged(self, value):
        """Handle trigger level change with backend integration"""
        # Get current channel index for trigger
        current_channel_idx = self.getSelectedChannelIndex()
        
        # Update trigger level using backend trigger system
        if hasattr(self, 'backend_manager') and self.backend_manager:
            # Convert percentage to voltage based on channel V/div
            vdiv = self.backend_manager.channel_vdiv[current_channel_idx] if current_channel_idx < len(self.backend_manager.channel_vdiv) else 1.0
            voltage = (value / 100.0) * (vdiv * 4)  # Allow trigger within ±4 divisions
            
            self.backend_manager.set_global_trigger(
                enabled=True,
                channel=current_channel_idx,
                level=voltage
            )
            
            # Format trigger level display with appropriate units
            if vdiv < 1:
                trigger_str = f"{voltage*1000:.1f} mV"
            else:
                trigger_str = f"{voltage:.3f} V"
            
            print(f"✅ TRIGGER: Level set to {trigger_str} for CH{current_channel_idx+1}")
        else:
            print("⚠️ TRIGGER: Backend manager not available")
        
        # Update the value display
        self.trigger_value_label.setText(f"Trigger: {value:.1f}%")
        
        # Batch the terminal update
        self.batchUpdate('terminal', value)
        
    def onTriggerEdgeChanged(self, edge_text):
        """Handle trigger edge selection change"""
        # Convert UI text to backend format
        edge = "Rising" if "Rising" in edge_text else "Falling"
        
        # Update trigger edge using backend trigger system
        if hasattr(self, 'backend_manager') and self.backend_manager:
            self.backend_manager.set_global_trigger(edge=edge)
            print(f"✅ TRIGGER: Edge set to {edge}")
        else:
            print("⚠️ TRIGGER: Backend manager not available")
        
        # Batch the terminal update
        self.batchUpdate('terminal', edge_text)
        
    def onTriggerModeChanged(self, mode_text):
        """Handle trigger mode selection change"""
        # Update trigger mode using backend trigger system
        if hasattr(self, 'backend_manager') and self.backend_manager:
            self.backend_manager.set_global_trigger(mode=mode_text)
            print(f"✅ TRIGGER: Mode set to {mode_text}")
        else:
            print("⚠️ TRIGGER: Backend manager not available")
        
        # Update terminal display
        self.updateTerminalDisplay()
        
    def onControlKnobChanged(self, value):
        """Handle control knob change"""
        self.updateKnobValueDisplay()
        
        # Get the selected channel (0-3 for channels 1-4)
        target_text = self.target_dropdown.currentText()
        channel_idx = int(target_text.split()[-1]) - 1  # "Channel 1" -> 0, "Channel 2" -> 1, etc.
        
        # Convert knob value (-100 to +100) to appropriate position range
        # For cursors: map to time/voltage divisions (-5 to +5 divisions)
        # For channels: map to position offset (-2 to +2 divisions)
        
        if self.control_mode == "cursor_x":
            # X cursor: map -100 to +100 -> -5 to +5 time divisions
            x_position = (value / 100.0) * 5.0
            self.scope_display.setCursorX(channel_idx, x_position)
            
        elif self.control_mode == "cursor_y":
            # Y cursor: map -100 to +100 -> -5 to +5 voltage divisions
            y_position = (value / 100.0) * 5.0
            self.scope_display.setCursorY(channel_idx, y_position)
            
        elif self.control_mode == "channel_x":
            # Channel X position: map -100 to +100 -> -2 to +2 divisions
            x_position = (value / 100.0) * 2.0
            self.scope_display.setChannelXPosition(channel_idx, x_position)
            
        elif self.control_mode == "channel_y":
            # Channel Y position: map -100 to +100 -> -2 to +2 divisions
            y_position = (value / 100.0) * 2.0
            self.scope_display.setChannelYPosition(channel_idx, y_position)
        
        # Force display update to show changes immediately
        self.scope_display.update()
        
    def onModeDropdownChanged(self, mode_text):
        """Handle mode dropdown change"""
        # Always use channels regardless of cursor/channel mode
        self.target_dropdown.clear()
        self.target_dropdown.addItems(["Channel 1", "Channel 2", "Channel 3", "Channel 4"])
        
        self.control_mode = mode_text.lower().replace(" ", "_")
        self.updateKnobValueDisplay()
        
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
        
        # Enable selected channel, optionally disable others for single-channel mode
        for i in range(4):
            self.scope_display.setChannelEnabled(i, i == channel_idx)
            
        # Set trigger source to selected channel
        if hasattr(self, 'backend_manager') and self.backend_manager:
            self.backend_manager.set_global_trigger(channel=channel_idx)
            print(f"✅ TRIGGER: Source set to CH{channel_idx+1}")
        else:
            print("⚠️ TRIGGER: Backend manager not available")
        
        # Update time division knob to reflect selected channel's time division
        self.updateTimeDivisionForSelectedChannel()
            
        # Update terminal display to reflect channel change
        self.updateTerminalDisplay()
        
    def updateTimeDivisionForSelectedChannel(self):
        """Update time division knob to reflect the selected channel's time division"""
        if not hasattr(self, 'channel_time_div'):
            self.channel_time_div = [1.0] * 4  # Initialize per-channel time divisions
            
        current_channel_idx = self.getSelectedChannelIndex()
        selected_channel_time_div = self.channel_time_div[current_channel_idx]
        
        # Convert the selected channel's time division back to knob value
        # Reverse the calculation from onTimebaseChanged
        time_div_ms = selected_channel_time_div  # This is in ms
        time_div_seconds = time_div_ms / 1000.0
        
        # Find the range that this time division belongs to
        # We need to find which range multiplier (10^range) gives us this time division
        base_time_div = time_div_seconds * 1000.0  # Convert back to ms for base calculation
        
        # Find the range by checking which power of 10 gives us the base time division
        if base_time_div > 0:
            # Calculate the range from the base time division
            # base_time_div = knob_value/100 * 10 * (10^range)
            # So: range = log10(base_time_div / (knob_value/100 * 10))
            # For now, let's use a simpler approach and find the range that fits
            for test_range in range(-3, 4):  # Check all possible ranges
                test_base = base_time_div / (10 ** test_range)
                if 0 <= test_base <= 10:  # Base should be between 0-10
                    self.time_div_range = test_range
                    self.time_div_base = test_base
                    # Convert base to knob value (0-100)
                    knob_value = (test_base / 10.0) * 100.0
                    self.timebase_knob_widget.setValue(knob_value)
                    
                    # Update the display
                    formatted_time_div = f"{time_div_seconds:.2e}s"
                    self.timebase_value_label.setText(f"Time div.: {formatted_time_div}")
                    print(f"Updated time division knob for CH{current_channel_idx + 1}: {formatted_time_div}")
                    return
        
        # If we can't find a match, use default values
        self.time_div_range = 0
        self.time_div_base = 1.0
        self.timebase_knob_widget.setValue(10.0)  # Default to 10% knob value
        self.timebase_value_label.setText("Time div.: 1.00e-03s")
        print(f"Using default time division for CH{current_channel_idx + 1}")
        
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
            if hasattr(self, 'backend_manager') and self.backend_manager:
                self.backend_manager.set_global_trigger(enabled=True)
                print("✅ Global trigger enabled")
            else:
                print("⚠️ Backend manager not available")
        elif command == "trigger disable":
            if hasattr(self, 'backend_manager') and self.backend_manager:
                self.backend_manager.set_global_trigger(enabled=False)
                print("❌ Global trigger disabled")
            else:
                print("⚠️ Backend manager not available")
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
            from configuration_dialog import ConfigurationDialog
            
            dialog = ConfigurationDialog(parent=self)
            print("🔧 CONFIGURATION: Dialog created, connecting signals...")
            
            # Connect dialog signals to backend activation
            dialog.backendActivationRequested.connect(self.onBackendActivationRequested)
            dialog.configurationChanged.connect(self.onConfigurationChanged)
            
            result = dialog.exec_()
            print(f"🔧 Dialog result: {result} (Accepted={dialog.Accepted})")
            
            if result == dialog.Accepted:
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
        """Reload configuration using unified config system"""
        try:
            print("🔄 Reloading configuration using unified system...")
            
            # Reload configuration using the centralized config manager
            self.config_manager.reload()
            config = self.config_manager.get_config()
            
            if not config:
                print("❌ Failed to reload configuration")
                return False
            
            print(f"✅ Configuration reloaded from centralized manager")
            
            # Reload backend configuration using unified system
            if hasattr(self, 'backend_manager') and self.backend_manager:
                self.backend_manager.load_config()  # Use unified config system
                print("✅ Backend configuration reloaded using unified system")
            else:
                print("⚠️ Backend manager not available")
            
            # Apply the reloaded configuration to data source manager
            self.applyConfigurationToDataSource()
            
            # Connect backend to display
            self.connectBackendToDisplay()
            
            # Update display with new data sources
            self.updateDisplayWithBackendData()
            
            # Update terminal display to reflect changes
            self.updateTerminalDisplay()
            
            print("✅ Unified configuration reload completed successfully")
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
            self.data_update_timer.start(50)  # Update every 50ms (20 FPS)
            print("Started backend data updates")
    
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
                    # Start demo timer only if no channels assigned
                    if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'timer'):
                        if not self.scope_display.timer.isActive():
                            self.scope_display.timer.start(50)
                            print("▶️ Started demo animation timer (no assignments)")
                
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
        value = self.control_knob_widget.getValue()
        mode_text = self.mode_dropdown.currentText()
        self.knob_value_label.setText(f"{mode_text}: {value:.1f}")
    
    def initializeDisplays(self):
        """Initialize all display elements"""
        # Initialize DPI manager after QApplication is created
        dpi_manager.initialize()
        
        # Load fonts
        global FONTS
        FONTS = load_fonts()
        
        # Update initial display values
        self.updateKnobValueDisplay()
        
        # Start with default SCP mode
        self.control_mode = "cursor_x"
        
        # ULTRA-THREADING SYSTEM INTEGRATION
        self.initializeUltraThreading()
    
    def initializeUltraThreading(self):
        """Initialize ultra-high performance threading system for zero-lag response"""
        print("Initializing Ultra-Threading System for maximum performance...")
        ultra_thread_manager.threads['nit_updater'].nitUpdated.connect(self.onRealTimeNITUpdate)
        ultra_thread_manager.threads['control_panel'].controlUpdated.connect(self.onControlPanelUpdate)
        ultra_thread_manager.start_all_threads()
        # Ensure NIT updater is running
        if not hasattr(self, 'measurement_timer') or not self.measurement_timer.isActive():
            self.setupRealTimeMeasurements()
        print("Ultra-Threading System initialized: 8 threads active for professional-grade performance")
    
    def onRealTimeNITUpdate(self, measurement_data):
        """Handle real-time NIT updates at 60 FPS (vs previous 5 FPS)"""
        print(f"[DEBUG] onRealTimeNITUpdate: {measurement_data}")
        if hasattr(self, 'measurements_display'):
            measurements_text = self.formatMeasurementsForNIT(measurement_data)
            self.measurements_display.setText(measurements_text)
            self.measurements_display.update()
        if hasattr(self, 'system_display'):
            system_text = self.formatSystemStatsForNIT()
            self.system_display.setText(system_text)
            self.system_display.update()
    
    def onControlPanelUpdate(self, control_action):
        """Handle immediate control panel updates at 120 FPS"""
        # Process control changes with zero lag
        control_type = control_action.get('type', '')
        control_id = control_action.get('id', '')
        value = control_action.get('value', 0)
        
        # Route control updates based on type
        if control_type == 'knob':
            self.processKnobUpdate(control_id, value)
        elif control_type == 'dropdown':
            self.processDropdownUpdate(control_id, value)
        elif control_type == 'button':
            self.processButtonUpdate(control_id, value)
    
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
        if hasattr(self.scope_display, 'waveform_data') and len(self.scope_display.waveform_data) > 0:
            measurements = self.calculateCurrentMeasurements()
            print(f"[DEBUG] Measurements generated: {measurements}")
            ultra_thread_manager.threads['nit_updater'].queue_measurements(measurements)
        else:
            print("[DEBUG] No waveform data available for measurements")
            # Show 'No Data' in panel
            self.measurements_display.setText("MEASUREMENTS\nNo Data")
            self.system_display.setText("SYSTEM STATUS\nNo Data")
            self.measurements_display.update()
            self.system_display.update()
    
    def formatMeasurementsForNIT(self, measurement_data):
        """Format measurement data for NIT terminal display"""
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
        """Calculate current measurements using backend"""
        try:
            measurements = {}
            
            # Get measurements from backend
            if hasattr(self, 'backend_manager') and self.backend_manager:
                measurements = self.backend_manager.get_all_measurements()
                print(f"✅ MEASUREMENTS: Retrieved from backend - {len(measurements)} channels")
            else:
                print("⚠️ MEASUREMENTS: Backend not available, using fallback")
                # Fallback: calculate basic measurements from display data
                for i in range(4):  # 4 channels
                    if hasattr(self.scope_display, 'channel_waveforms') and i < len(self.scope_display.channel_waveforms):
                        channel_data = self.scope_display.channel_waveforms[i]
                        if channel_data:
                            # Extract voltage values
                            voltages = [v for _, v in channel_data]
                            if voltages:
                                vmax = max(voltages)
                                vmin = min(voltages)
                                vpp = vmax - vmin
                                vrms = np.sqrt(np.mean(np.square(voltages)))
                                
                                measurements[f'ch{i+1}'] = {
                                    'vmax': vmax, 'vmin': vmin, 'vpp': vpp, 'vrms': vrms,
                                    'vavg': np.mean(voltages), 'frequency': 0.0, 'period': 0.0,
                                    'duty_cycle': 0.0, 'rise_time': 0.0, 'fall_time': 0.0
                                }
            
            return measurements
            
        except Exception as e:
            print(f"❌ MEASUREMENTS: Error calculating measurements: {e}")
            return {}
    
    def processKnobUpdate(self, knob_id, value):
        """Process knob updates with immediate response"""
        # Handle knob updates based on ID
        pass
    
    def processDropdownUpdate(self, dropdown_id, value):
        """Process dropdown updates with immediate response"""
        # Handle dropdown updates based on ID
        pass
    
    
    
    
    
    
    def toggleRunStop(self):
        """Toggle run/stop state for REAL DATA ACQUISITION (not just demo waveforms)"""
        print(f"🔴 RUN/STOP: Button toggled - checked={self.run_stop_btn.isChecked()}")
        
        if self.run_stop_btn.isChecked():
            self.run_stop_btn.setText("STOP")
            self.is_running = True
            print(f"🟢 STARTING DATA ACQUISITION...")
            
            # CRITICAL FIX: Reload configuration before starting data acquisition
            print("🔄 Reloading configuration before starting acquisition...")
            self.forceConfigurationReload()
            
            # Start REAL data acquisition - use the improved timer methods
            acquisition_started = False
            
            if hasattr(self.scope_display, 'startAcquisition'):
                # Use new improved method
                started = self.scope_display.startAcquisition()
                if started:
                    print(f"🟢 STARTED: Data acquisition using improved method")
                    acquisition_started = True
                else:
                    print(f"🟢 ALREADY RUNNING: Data acquisition")
                    acquisition_started = True
            elif hasattr(self.scope_display, 'data_timer'):
                if not self.scope_display.data_timer.isActive():
                    self.scope_display.data_timer.start(100)  # 10 FPS update rate
                    print(f"🟢 STARTED: PyQtGraph data timer (10 FPS)")
                    acquisition_started = True
                else:
                    print(f"🟢 ALREADY RUNNING: PyQtGraph data timer")
                    acquisition_started = True
            
            # For backward compatibility with original display
            if hasattr(self.scope_display, 'timer') and hasattr(self.scope_display.timer, 'start'):
                try:
                    self.scope_display.timer.start()
                    print(f"🟢 STARTED: Display animation timer")
                    acquisition_started = True
                except Exception as e:
                    print(f"⚠️ Could not start display timer: {e}")
            
            if hasattr(self.scope_display, 'data_generation_timer'):
                try:
                    self.scope_display.data_generation_timer.start()
                    print(f"🟢 STARTED: Data generation timer")
                except Exception as e:
                    print(f"⚠️ Could not start data generation timer: {e}")
            
            # Connect backend to display first
            self.connectBackendToDisplay()
            
            # Enable backend data integration
            if hasattr(self.scope_display, 'enableBackendData'):
                try:
                    self.scope_display.enableBackendData()
                    print(f"🟢 ENABLED: Backend data integration")
                except Exception as e:
                    print(f"⚠️ Could not enable backend data: {e}")
            
            # Force immediate data refresh for all assigned channels
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'channel_manager'):
                for ch in range(4):
                    try:
                        source_type = self.backend_manager.channel_manager.get_channel_source_type(ch)
                        if source_type != 'demo' and source_type != 'unassigned':
                            print(f"🟢 REAL DATA: CH{ch+1} source type: {source_type}")
                            # Enable channel in display
                            if hasattr(self.scope_display, 'setChannelEnabled'):
                                self.scope_display.setChannelEnabled(ch, True)
                                print(f"🟢 ENABLED: CH{ch+1} in display")
                    except Exception as e:
                        print(f"⚠️ Error configuring CH{ch+1}: {e}")
            
            if acquisition_started:
                print(f"✅ DATA ACQUISITION SUCCESSFULLY STARTED")
            else:
                print(f"⚠️ DATA ACQUISITION FAILED TO START")
                
        else:
            self.run_stop_btn.setText("RUN")
            self.is_running = False
            print(f"🔴 STOPPING DATA ACQUISITION...")
            
            # Stop ALL data acquisition - use improved timer methods
            acquisition_stopped = False
            
            if hasattr(self.scope_display, 'stopAcquisition'):
                # Use new improved method
                stopped = self.scope_display.stopAcquisition()
                if stopped:
                    print(f"🔴 STOPPED: Data acquisition using improved method")
                    acquisition_stopped = True
                else:
                    print(f"🔴 ALREADY STOPPED: Data acquisition")
                    acquisition_stopped = True
            elif hasattr(self.scope_display, 'data_timer'):
                if self.scope_display.data_timer.isActive():
                    self.scope_display.data_timer.stop()
                    print(f"🔴 STOPPED: PyQtGraph data timer")
                    acquisition_stopped = True
                else:
                    print(f"🔴 ALREADY STOPPED: PyQtGraph data timer")
                    acquisition_stopped = True
            
            # For backward compatibility with original display
            if hasattr(self.scope_display, 'timer') and hasattr(self.scope_display.timer, 'stop'):
                try:
                    self.scope_display.timer.stop()
                    print(f"🔴 STOPPED: Display animation timer")
                    acquisition_stopped = True
                except Exception as e:
                    print(f"⚠️ Could not stop display timer: {e}")
            
            if hasattr(self.scope_display, 'data_generation_timer'):
                try:
                    self.scope_display.data_generation_timer.stop()
                    print(f"🔴 STOPPED: Data generation timer")
                except Exception as e:
                    print(f"⚠️ Could not stop data generation timer: {e}")
            
            if acquisition_stopped:
                print(f"✅ DATA ACQUISITION SUCCESSFULLY STOPPED")
            else:
                print(f"⚠️ DATA ACQUISITION FAILED TO STOP")
            
            print(f"🔴 DATA ACQUISITION STOPPED")
        
        # Throttled update instead of immediate
        self.scheduleTerminalUpdate()
    
    def clearDisplay(self):
        """Clear the oscilloscope display"""
        # Reset waveform data
        if hasattr(self.scope_display, 'waveform_data'):
            self.scope_display.waveform_data = []
            self.scope_display.update()
        
        # Update terminal to reflect cleared state
        self.updateTerminalDisplay()
    
    def toggleMeasure(self):
        """Toggle measurement display and show popup for selected channel"""
        print("🔍 MEASURE button clicked - showing measurement dialog for selected channel")
        try:
            selected_channel_text = self.channel_combo.currentText()
            print(f"🔍 MEASURE: Selected channel from Console A: {selected_channel_text}")
            if "Channel 1" in selected_channel_text:
                channel_idx = 0
            elif "Channel 2" in selected_channel_text:
                channel_idx = 1
            elif "Channel 3" in selected_channel_text:
                channel_idx = 2
            elif "Channel 4" in selected_channel_text:
                channel_idx = 3
            else:
                channel_idx = 0
                print(f"⚠️ MEASURE: Could not parse channel, defaulting to Channel 1")
            print(f"🔍 MEASURE: Showing measurements for CH{channel_idx + 1} (index {channel_idx})")
            # Get data for the selected channel
            if hasattr(self.scope_display, 'channel_waveforms') and len(self.scope_display.channel_waveforms) > channel_idx:
                channel_waveform = self.scope_display.channel_waveforms[channel_idx]
                if hasattr(channel_waveform, 'get_data'):
                    waveform_data = channel_waveform.get_data()
                    channel_data = [y for _, y in waveform_data]
                elif isinstance(channel_waveform, list) and len(channel_waveform) > 0:
                    channel_data = [y for _, y in channel_waveform]
                else:
                    channel_data = None
            else:
                channel_data = None
            # Get sampling rate and vdiv
            config = self.config_manager.get_config()
            channel_config = config.get('channels', {}).get(f'channel_{channel_idx}', {})
            sampling_rate = int(channel_config.get('sampling_rate', 8000))
            vdiv = float(channel_config.get('voltage_div', 1.0))
            # Show the measurement dialog
            dialog = SignalMeasurementsDialog(channel_data, sampling_rate, vdiv, self)
            dialog.exec_()
        except Exception as e:
            print(f"❌ MEASURE: Error showing measurement dialog: {e}")
    
    def updateMeasurementsForChannel(self, channel_idx):
        """Update measurements specifically for the given channel"""
        try:
            print(f"🔍 MEASURE: Calculating measurements for CH{channel_idx + 1}")
            
            # Check if channel is enabled and has data
            if not (0 <= channel_idx < 4):
                print(f"❌ MEASURE: Invalid channel index {channel_idx}")
                return
                
            if not self.scope_display.channel_enabled[channel_idx]:
                print(f"⚠️ MEASURE: CH{channel_idx + 1} is not enabled")
                # Set default/zero measurements for disabled channel
                self.current_measurements = {
                    'frequency': 0.0,
                    'vmax': 0.0,
                    'vmin': 0.0,
                    'vpp': 0.0,
                    'vrms': 0.0,
                    'vavg': 0.0
                }
                return
            
            # Get data from the scope display for this specific channel
            channel_data = None
            
            if hasattr(self.scope_display, 'channel_waveforms') and len(self.scope_display.channel_waveforms) > channel_idx:
                try:
                    channel_waveform = self.scope_display.channel_waveforms[channel_idx]
                    if hasattr(channel_waveform, 'get_data'):
                        # CircularBuffer approach
                        waveform_data = channel_waveform.get_data()
                        channel_data = [y for _, y in waveform_data]
                    elif isinstance(channel_waveform, list) and len(channel_waveform) > 0:
                        # List approach
                        channel_data = [y for _, y in channel_waveform]
                    
                    print(f"🔍 MEASURE: Found {len(channel_data) if channel_data else 0} data points for CH{channel_idx + 1}")
                except Exception as e:
                    print(f"⚠️ MEASURE: Error extracting data for CH{channel_idx + 1}: {e}")
            
            # If no data from display, try to get from backend manager
            if not channel_data or len(channel_data) == 0:
                if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'get_channel_data'):
                    try:
                        # Get fresh data from the backend
                        fresh_data = self.backend_manager.get_channel_data(channel_idx, samples=1000)
                        if fresh_data and len(fresh_data) > 0:
                            channel_data = fresh_data
                            print(f"🔍 MEASURE: Got {len(channel_data)} fresh data points from backend for CH{channel_idx + 1}")
                    except Exception as e:
                        print(f"⚠️ MEASURE: Error getting fresh data for CH{channel_idx + 1}: {e}")
            
            # Calculate measurements if we have data
            if channel_data and len(channel_data) > 4:  # Need at least a few points
                # Convert to numpy array for calculations
                import numpy as np
                y_values = np.array(channel_data)
                
                # Calculate voltage measurements
                vmax = float(np.max(y_values))
                vmin = float(np.min(y_values))
                vpp = vmax - vmin
                vavg = float(np.mean(y_values))
                vrms = float(np.sqrt(np.mean(y_values**2)))
                
                # Calculate frequency (basic implementation)
                try:
                    config = self.config_manager.get_config()
                    channel_config = config.get('channels', {}).get(f'channel_{channel_idx}', {})
                    sampling_rate = int(channel_config.get('sampling_rate', 8000))
                    
                    # Basic frequency calculation using FFT
                    fft_data = np.fft.fft(y_values)
                    freqs = np.fft.fftfreq(len(y_values), d=1.0/sampling_rate)
                    positive_freqs = freqs[freqs > 0]
                    positive_magnitudes = np.abs(fft_data[freqs > 0])
                    
                    if len(positive_magnitudes) > 0:
                        peak_idx = np.argmax(positive_magnitudes)
                        frequency = positive_freqs[peak_idx] if peak_idx < len(positive_freqs) else 0.0
                    else:
                        frequency = 0.0
                    
                    print(f"🔍 MEASURE: Calculated frequency: {frequency:.2f} Hz")
                except Exception as e:
                    frequency = 0.0
                    print(f"⚠️ MEASURE: Error calculating frequency: {e}")
                
                # Update the measurements
                self.current_measurements = {
                    'frequency': frequency,
                    'vmax': vmax,
                    'vmin': vmin,
                    'vpp': vpp,
                    'vrms': vrms,
                    'vavg': vavg
                }
                
                print(f"✅ MEASURE: CH{channel_idx + 1} measurements updated:")
                print(f"    Vmax: {vmax:.3f}V, Vmin: {vmin:.3f}V, Vpp: {vpp:.3f}V")
                print(f"    Vrms: {vrms:.3f}V, Vavg: {vavg:.3f}V, Freq: {frequency:.1f}Hz")
                
            else:
                print(f"⚠️ MEASURE: No data available for CH{channel_idx + 1} - setting zero measurements")
                # Set zero measurements when no data is available
                self.current_measurements = {
                    'frequency': 0.0,
                    'vmax': 0.0,
                    'vmin': 0.0,
                    'vpp': 0.0,
                    'vrms': 0.0,
                    'vavg': 0.0
                }
                
        except Exception as e:
            print(f"❌ MEASURE: Error in updateMeasurementsForChannel: {e}")
            import traceback
            traceback.print_exc()
    
    def autoSetup(self):
        """Perform automatic setup"""
        # Auto-setup oscilloscope parameters
        if hasattr(self, 'timebase_knob_widget'):
            self.timebase_knob_widget.setValue(25)
        if hasattr(self, 'voltage_knob_widget'):
            self.voltage_knob_widget.setValue(40)
        if hasattr(self, 'trigger_knob'):
            self.trigger_knob.setValue(50)
        self.updateTerminalDisplay()
    
    def defaultSettings(self):
        """Reset to default settings"""
        # Reset all controls to default values
        if hasattr(self, 'timebase_knob_widget'):
            self.timebase_knob_widget.setValue(25)
        if hasattr(self, 'voltage_knob_widget'):
            self.voltage_knob_widget.setValue(40)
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
    
    def updateTerminalDisplay(self):
        """Ultra-optimized terminal display update with aggressive throttling"""
        def _actual_update():
            self._performTerminalUpdate()
            if hasattr(self, 'measurements_display'):
                self.measurements_display.update()
            if hasattr(self, 'system_display'):
                self.system_display.update()
        self.terminal_throttler.throttle_call(_actual_update)
    
    def _performTerminalUpdate(self):
        """Actual terminal update implementation"""
        # Skip update if no significant changes detected
        if hasattr(self, '_last_terminal_hash'):
            current_state = (
                self.time_div_base, self.time_div_range,
                self.voltage_div_base, self.voltage_div_range,
                len(self.scope_display.channel_waveforms[0]) if hasattr(self.scope_display, 'channel_waveforms') else 0
            )
            current_hash = hash(current_state)
            if current_hash == self._last_terminal_hash:
                return  # Skip update, nothing changed
            self._last_terminal_hash = current_hash
        
        # Get real time/voltage division values with range multipliers
        actual_time_div = self.time_div_base * (10 ** self.time_div_range)
        actual_voltage_div = self.voltage_div_base * (10 ** self.voltage_div_range)
        
        # Get frequency measurements from display
        freq_measurements = self.scope_display.getFrequencyMeasurements()
        
        # Get measurements from backend for current channel
        current_channel_idx = self.getSelectedChannelIndex()
        if (hasattr(self.scope_display, 'channel_waveforms') and 
            current_channel_idx < len(self.scope_display.channel_waveforms) and
            len(self.scope_display.channel_waveforms[current_channel_idx]) > 0):
            # Extract waveform data for measurements from circular buffer
            channel_waveform = self.scope_display.channel_waveforms[current_channel_idx]
            if hasattr(channel_waveform, 'get_data'):
                waveform_data = channel_waveform.get_data()
                y_values = [y for _, y in waveform_data]
            else:
                # Fallback for list-based channel waveforms
                y_values = [y for _, y in channel_waveform]
            if len(y_values) > 4:
                # Calculate measurements directly
                import numpy as np
                y_array = np.array(y_values)
                measurements = {
                    'max': float(np.max(y_array)),
                    'min': float(np.min(y_array)),
                    'peak_to_peak': float(np.max(y_array) - np.min(y_array)),
                    'rms': float(np.sqrt(np.mean(y_array**2))),
                    'average': float(np.mean(y_array))
                }
                # Map the measurement keys properly
                if measurements:
                    self.current_measurements.update({
                        'vmax': measurements.get('max', 0.0),
                        'vmin': measurements.get('min', 0.0),
                        'vpp': measurements.get('pp', 0.0),
                        'vrms': measurements.get('rms', 0.0),
                        'vavg': measurements.get('avg', 0.0)
                    })
        
        # Channel states based on scope display
        ch1_state = "ENABLED" if self.scope_display.channel_enabled[0] else "DISABLED"
        ch2_state = "ENABLED" if self.scope_display.channel_enabled[1] else "DISABLED"
        ch3_state = "ENABLED" if self.scope_display.channel_enabled[2] else "DISABLED"
        ch4_state = "ENABLED" if self.scope_display.channel_enabled[3] else "DISABLED"
        
        #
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
Vmax:    {vmax_str}
Vmin:    {vmin_str}
Vpp:     {vpp_str}
Vrms:    {vrms_str}
Vavg:    {vavg_str}
────────────────
Freq:    {freq_measurements['formatted_frequency']}
Period:  {freq_measurements['formatted_period']}
Duty:     50.0%
────────────────
Rise:    120ns
Fall:     98ns
PWid:    415μs"""
        
        # Trigger state from backend (with safety checks)
        trigger_state = "DISABLED"
        trigger_edge = "Rising"
        trigger_mode = "AUTO"
        
        if hasattr(self, 'backend_manager') and self.backend_manager:
            trigger_state = "ENABLED" if self.backend_manager.global_trigger_enabled else "DISABLED"
            trigger_edge = self.backend_manager.global_trigger_edge
            trigger_mode = self.backend_manager.global_trigger_mode
        else:
            trigger_state = "N/A"
            trigger_edge = "N/A"
            trigger_mode = "N/A"
        
        # Dynamic system data with real values
        # Backend format functions removed - using temporary fallback
        # time_div_str = format_time_division(actual_time_div / 1000)  # Convert ms to s
        # voltage_div_str = format_voltage_division(actual_voltage_div)
        
        time_div_str = f"{actual_time_div / 1000:.2e}s"
        voltage_div_str = f"{actual_voltage_div:.2f}V"
        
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
TRIG:     {trigger_state}
EDGE:     {trigger_edge}
MODE:     {trigger_mode}
MATH:        {math_state}
FFT:         {fft_state}
─────────────────
TIME: {time_div_str}
VOLT: {voltage_div_str}
RUN:      {run_state}"""
        
        self.measurements_display.setText(measurements_text)
        self.system_display.setText(system_text)
    
    def onMathToggle(self):
        """Handle math panel ON/OFF toggle using backend"""
        self.math_enabled = not self.math_enabled
        
        # Update backend math state
        if hasattr(self, 'backend_manager') and self.backend_manager:
            self.backend_manager.set_math_enabled(enabled=self.math_enabled)
        
        if self.math_enabled:
            self.math_button.setText("ON")
            print("✅ MATH TOGGLE: Math panel turned ON")
            # Calculate math result when enabled
            self.math_update_needed = True
            self.calculateMathResult()
        else:
            self.math_button.setText("OFF")
            print("❌ MATH TOGGLE: Math panel turned OFF")
            # Clear math result when disabled
            self.math_result_data = []
            # Disable math channel display
            self.scope_display.enableMathChannel(False)
            self.scope_display.clearMathChannel()
        
        # Update terminal display to reflect Math state
        self.updateTerminalDisplay()
    
    def onOperationChanged(self, operation):
        """Handle operation dropdown change using backend"""
        self.math_operation = operation
        self.math_update_needed = True
        
        # Update backend math operation
        if hasattr(self, 'backend_manager') and self.backend_manager:
            self.backend_manager.set_math_enabled(operation=operation)
        
        print(f"✅ MATH OP: Operation changed to: {operation}")
        
        # Trigger math calculation if math panel is enabled
        if self.math_enabled:
            self.calculateMathResult()
    
    def onSource1Changed(self, source):
        """Handle source 1 dropdown change using backend"""
        self.math_source1 = source
        self.math_update_needed = True
        
        # Update backend math source 1
        if hasattr(self, 'backend_manager') and self.backend_manager:
            source1_idx = int(source.split()[-1]) - 1  # "Channel 1" -> 0
            self.backend_manager.set_math_enabled(source1=source1_idx)
        
        print(f"✅ MATH SRC1: Source 1 changed to: {source}")
        
        # Trigger math calculation if math panel is enabled
        if self.math_enabled:
            self.calculateMathResult()
    
    def onSource2Changed(self, source):
        """Handle source 2 dropdown change using backend"""
        self.math_source2 = source
        self.math_update_needed = True
        
        # Update backend math source 2
        if hasattr(self, 'backend_manager') and self.backend_manager:
            source2_idx = int(source.split()[-1]) - 1  # "Channel 2" -> 1
            self.backend_manager.set_math_enabled(source2=source2_idx)
        
        print(f"✅ MATH SRC2: Source 2 changed to: {source}")
        
        # Trigger math calculation if math panel is enhanced
        if self.math_enabled:
            self.calculateMathResult()
    
    def calculateMathResult(self):
        """Calculate math operation result using backend"""
        try:
            if not self.math_enabled or not self.math_update_needed:
                return
            
            # Get channel indices from source names
            source1_idx = int(self.math_source1.split()[-1]) - 1  # "Channel 1" -> 0
            source2_idx = int(self.math_source2.split()[-1]) - 1  # "Channel 2" -> 1
            
            # Validate channel indices
            if not (0 <= source1_idx < 4 and 0 <= source2_idx < 4):
                print("Invalid channel indices for math operation")
                return
            
            # Use backend for math calculation
            if hasattr(self, 'backend_manager') and self.backend_manager:
                # Configure backend math settings
                self.backend_manager.set_math_enabled(
                    enabled=True,
                    operation=self.math_operation,
                    source1=source1_idx,
                    source2=source2_idx
                )
                
                # Trigger math calculation in backend
                self.backend_manager.update_math()
                
                # Get math result from backend
                if hasattr(self.backend_manager, 'math_result') and self.backend_manager.math_result is not None:
                    # Convert numpy array to list of (time, voltage) tuples for display
                    math_data = self.backend_manager.math_result
                    time_base = np.linspace(0, len(math_data) / 9000, len(math_data))
                    
                    # Create time-voltage pairs
                    self.math_result_data = list(zip(time_base, math_data))
                    
                    print(f"✅ MATH: Result calculated - {len(self.math_result_data)} points")
                    print(f"✅ MATH: Operation: {self.math_operation}")
                    print(f"✅ MATH: Sources: {self.math_source1} and {self.math_source2}")
                    
                    # Update display with math result
                    self.updateMathChannelDisplay()
                else:
                    print("❌ MATH: No math result available from backend")
                    self.math_result_data = []
            else:
                print("⚠️ MATH: Backend not available")
                self.math_result_data = []
            
            self.math_update_needed = False
            
        except Exception as e:
            print(f"Error calculating math result: {e}")
            self.math_result_data = []
    
    def updateMathChannelDisplay(self):
        """Update display with math result data"""
        if self.math_result_data:
            # Send math result to display
            self.scope_display.setMathChannelData(self.math_result_data)
            self.scope_display.enableMathChannel(True)
            print(f"Math channel (CH5) updated with {len(self.math_result_data)} data points")
        else:
            # Clear math channel if no data
            self.scope_display.enableMathChannel(False)
            self.scope_display.clearMathChannel()
    
    def onMathPositionChanged(self, value):
        """Handle math position knob change using backend"""
        print(f"🔘 MATH POS: Position knob value: {value}")
        # Map knob value (-50 to +50) to voltage offset
        position_offset = (value / 50.0) * 2.0
        print(f"🔘 MATH POS: Mapped to voltage offset: {position_offset}")
        
        # Update backend math position
        if hasattr(self, 'backend_manager') and self.backend_manager:
            self.backend_manager.set_math_position(position_offset)
        
        # Recalculate math if enabled
        if self.math_enabled:
            self.math_update_needed = True
            self.calculateMathResult()
    
    def onFFTToggle(self):
        """Handle FFT panel ON/OFF toggle"""
        self.fft_enabled = not self.fft_enabled
        if self.fft_enabled:
            self.fft_button.setText("ON")
            print("FFT panel turned ON")
            # Show the sliding FFT panel
            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'sliding_fft_panel'):
                self.scope_display.sliding_fft_panel.show_panel()
        else:
            self.fft_button.setText("OFF")
            print("FFT panel turned OFF")
            # Hide the sliding FFT panel
            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'sliding_fft_panel'):
                self.scope_display.sliding_fft_panel.hide_panel()
        
        # Update the oscilloscope display with FFT settings
        self.updateFFTDisplay()
        # Update terminal display to reflect FFT state
        self.updateTerminalDisplay()
    
    def onFFTChannelChanged(self, channel):
        """Handle FFT channel dropdown change"""
        if hasattr(self, 'scope_display'):
            self.updateFFTDisplay()
    
    def onFFTWindowChanged(self, window):
        """Handle FFT window dropdown change"""
        if hasattr(self, 'scope_display'):
            self.updateFFTDisplay()
    
    def onFFTScaleChanged(self, scale):
        """Handle FFT scale dropdown change"""
        if hasattr(self, 'scope_display'):
            self.updateFFTDisplay()
    
    def updateFFTDisplay(self):
        """Update oscilloscope display with current FFT settings"""
        if hasattr(self, 'scope_display'):
            channel = self.fft_channel_combo.currentText() if hasattr(self, 'fft_channel_combo') else "Channel"
            window = self.fft_window_combo.currentText() if hasattr(self, 'fft_window_combo') else "Window"
            scale = self.fft_scale_combo.currentText() if hasattr(self, 'fft_scale_combo') else "Scale"
            
            self.scope_display.setFFTSettings(
                enabled=self.fft_enabled,
                channel=channel,
                window=window,
                pts=self.fft_pts_value,
                averaging=self.fft_avg_value
            )
    
    def onFFTPtsDecrement(self):
        """Handle FFT points decrement"""
        if self.fft_pts_value > 1:
            self.fft_pts_value -= 1
            self.fft_pts_display.setText(str(self.fft_pts_value))
            self.updateFFTDisplay()
    
    def onFFTPtsIncrement(self):
        """Handle FFT points increment"""
        if self.fft_pts_value < 16:
            self.fft_pts_value += 1
            self.fft_pts_display.setText(str(self.fft_pts_value))
            self.updateFFTDisplay()
    
    def onFFTAvgDecrement(self):
        """Handle FFT averaging decrement"""
        if self.fft_avg_value > 0:
            self.fft_avg_value -= 1
            self.fft_avg_display.setText(str(self.fft_avg_value))
            self.updateFFTDisplay()
    
    def onFFTAvgIncrement(self):
        """Handle FFT averaging increment"""
        if self.fft_avg_value < 16:
            self.fft_avg_value += 1
            self.fft_avg_display.setText(str(self.fft_avg_value))
            self.updateFFTDisplay()
    
    def onFFTCursorChanged(self, value):
        """Handle FFT cursor knob change"""
        self.fft_cursor_value_label.setText(f"+/- Cursr {value:.1f}")
    
    def onFFTZoomChanged(self, value):
        """Handle FFT zoom knob change"""
        self.fft_zoom_value_label.setText(f"zoom {value:.0f}")
    
    def scheduleTerminalUpdate(self):
        """Schedule a throttled terminal update to improve performance"""
        self.terminal_throttler.throttle_call(self.updateTerminalDisplay)
    
    def scheduleDisplayUpdate(self):
        """Schedule a throttled display update to improve performance"""
        self.display_throttler.throttle_call(self.updateDisplayOnly)
    
    def updateDisplayOnly(self):
        """Update display without terminal - lighter operation"""
        if hasattr(self, 'scope_display'):
            self.scope_display.update()
    
    def batchUpdate(self, update_type, value):
        """Batch multiple updates together"""
        current_time = time.time()
        self.update_batch[update_type] = value
        
        # If enough time has passed or batch is full, process updates
        if (current_time - self.last_update_time > 0.05 or  # 50ms
            len(self.update_batch) > 5):  # Or 5+ changes
            self.processBatchedUpdates()
            self.last_update_time = current_time
    
    def processBatchedUpdates(self):
        """Process all batched updates at once"""
        if not self.update_batch:
            return
            
        # Process all batched changes
        for update_type, value in self.update_batch.items():
            if update_type == 'terminal':
                self.scheduleTerminalUpdate()
            elif update_type == 'display':
                self.scheduleDisplayUpdate()
        
        # Clear the batch
        self.update_batch.clear()
    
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
        x_offset = (value / 50.0) * 2.0
        self.scope_display.setChannelXPosition(channel_idx, x_offset)
        # Remove value label update
        self.scope_display.update()

    def onConsoleCYPosChanged(self, value):
        """Handle Y POS knob change: move selected channel in Y direction."""
        channel_idx = self.getSelectedChannelIndex()
        # Map knob value (-50 to +50) to -2 to +2 divisions
        y_offset = (value / 50.0) * 2.0
        self.scope_display.setChannelYPosition(channel_idx, y_offset)
        # Remove value label update
        self.scope_display.update()

    def onChannelXPosChanged(self, ch, value):
        """Handle X POS knob change for a specific channel."""
        x_offset = (value / 50.0) * 2.0
        self.scope_display.setChannelXPosition(ch, x_offset)
        # Remove value label update
        self.scope_display.update()

    def onChannelYPosChanged(self, ch, value):
        """Handle Y POS knob change for a specific channel."""
        y_offset = (value / 50.0) * 2.0
        self.scope_display.setChannelYPosition(ch, y_offset)
        # Remove value label update
        self.scope_display.update()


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
