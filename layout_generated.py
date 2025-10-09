#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Main application window and entry point for the Keltroscope Virtual Oscilloscope.
Contains the main application window and startup logic.
This file has been refactored to be standalone without inheriting from main.py
"""

import sys
import os
import json
import time
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QComboBox, QPushButton, QSizePolicy, QScrollArea, QTextEdit, QShortcut, QSplitter,
                             QGridLayout, QFrame, QGraphicsView, QGroupBox, QSpinBox, QDial, QRadioButton, QCheckBox, 
                             QMenuBar, QStatusBar, QMenu, QAction, QProgressBar, QSpacerItem)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import (QGuiApplication, QKeySequence, QIcon, QFont)

# Import the AbletonKnob from ab_knob.py
from ab_knob import AbletonKnob

# Import modular components
from utils import dpi_manager, FONTS, load_fonts, initialize_fonts
from widgets import ( BipolarKnob, BipolarControlWidget, 
                     ResponsiveStyledButton, KnobWithControlsWidget)
from display import ResponsiveOscilloscopeDisplay, ultra_thread_manager
from pyqtgraph_display import PyQtGraphOscilloscopeDisplay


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
        self.original_style = f"""
            QDial {{
                background-color: #2A2A2A;
                border: 2px solid #404040;
                border-radius: {self.width()//2}px;
            }}
            QDial::groove {{
                background: #404040;
                border: 1px solid #2A2A2A;
                border-radius: {self.width()//2}px;
            }}
            QDial::handle {{
                background: #FF6B35;
                border: 2px solid #FFFFFF;
                border-radius: 8px;
                width: 16px;
                height: 16px;
            }}
        """
        self.setStyleSheet(self.original_style)
    
    def mousePressEvent(self, event):
        """Handle mouse press events"""
        if event.button() == Qt.LeftButton:
            self.mouse_pressed = True
            self.mouse_press_time = time.time()
            self.last_mouse_time = self.mouse_press_time
            self.trigger_flash()
        super().mousePressEvent(event)
    
    def mouseMoveEvent(self, event):
        """Handle mouse move events with acceleration"""
        if self.mouse_pressed:
            current_time = time.time()
            time_delta = current_time - self.last_mouse_time
            
            if time_delta > 0:
                # Calculate acceleration based on mouse speed
                mouse_delta = abs(event.pos().x() - self.lastMousePos.x()) if hasattr(self, 'lastMousePos') else 0
                self.rotation_speed = mouse_delta / time_delta if time_delta > 0 else 0
                
                # Apply acceleration (1.0x to 5.0x based on speed)
                self.acceleration = min(5.0, max(1.0, 1.0 + (self.rotation_speed * 0.1)))
                
                # Reset acceleration timer
                self.update_timer.stop()
                self.update_timer.start(100)  # 100ms timeout
                
                self.last_mouse_time = current_time
            
            self.lastMousePos = event.pos()
        super().mouseMoveEvent(event)
    
    def mouseReleaseEvent(self, event):
        """Handle mouse release events"""
        if event.button() == Qt.LeftButton:
            self.mouse_pressed = False
            self.end_flash()
        super().mouseReleaseEvent(event)
    
    def on_value_changed(self, value):
        """Handle value changes with infinite rotation logic"""
        # Calculate delta from last value
        delta = value - self.last_value
        
        # Handle wraparound cases
        if delta > 180:
            delta -= 360
        elif delta < -180:
            delta += 360
        
        # Apply acceleration
        accelerated_delta = delta * self.acceleration
        
        # Update accumulated value
        self.accumulated_value += accelerated_delta
        
        # Emit the accumulated value
        self.valueChanged.emit(self.accumulated_value)
        
        # Update last value
        self.last_value = value
        
        # Visual feedback
        if abs(accelerated_delta) > 5:  # Significant movement
            self.trigger_flash()
    
    def trigger_flash(self):
        """Trigger visual flash feedback"""
        if not self.is_flashing:
            self.is_flashing = True
            flash_style = f"""
                QDial {{
                    background-color: #FF6B35;
                    border: 2px solid #FFFFFF;
                    border-radius: {self.width()//2}px;
                }}
                QDial::groove {{
                    background: #FF8C42;
                    border: 1px solid #FFFFFF;
                    border-radius: {self.width()//2}px;
                }}
                QDial::handle {{
                    background: #FFFFFF;
                    border: 2px solid #FF6B35;
                    border-radius: 8px;
                    width: 16px;
                    height: 16px;
                }}
            """
            self.setStyleSheet(flash_style)
            self.flash_timer.start(50)  # 50ms flash duration
    
    def end_flash(self):
        """End visual flash feedback"""
        self.is_flashing = False
        self.setStyleSheet(self.original_style)
    
    def reset_acceleration(self):
        """Reset acceleration to default"""
        self.acceleration = 1.0
        self.rotation_speed = 0.0
    
    def get_accumulated_value(self):
        """Get the accumulated rotation value"""
        return self.accumulated_value
    
    def reset_accumulated_value(self):
        """Reset the accumulated rotation value"""
        self.accumulated_value = 0.0
        self.last_value = 180
        self.setValue(180)
    
    def set_accumulated_value(self, value):
        """Set the accumulated rotation value"""
        self.accumulated_value = value
    
    def test_dial(self):
        """Test method for debugging"""
        print(f"Dial {self.channel_idx}-{self.axis}: accumulated={self.accumulated_value:.2f}")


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
                background: #FF6B35;
                border: 2px solid #FFFFFF;
                border-radius: 8px;
                width: 12px;
                height: 12px;
            }}
        """)
        
        # Connect value change signal
        self.valueChanged.connect(self._onValueChanged)
    
    def _onValueChanged(self, value):
        """Handle value changes and emit normalized signal"""
        normalized_value = (value - self.min_val) / (self.max_val - self.min_val)
        self.valueChanged.emit(normalized_value)
    
    def set_value(self, value):
        """Set the knob value (maintains AbletonKnob interface)"""
        self.setValue(int(value))
    
    def get_value(self):
        """Get the current knob value (maintains AbletonKnob interface)"""
        return self.value()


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


class MainWindow(QMainWindow):
    def __init__(self):
        # Initialize the parent class (QMainWindow) first
        super().__init__()
        
        # Set window title
        self.setWindowTitle("Keltron Virtual Oscilloscope")
        
        # CRITICAL: Initialize fonts first
        initialize_fonts()
        print("DEBUG: Application initialized with fonts")
        
        # Initialize core attributes
        self.is_running = False
        self.multi_channel_measurements = {}
        self.terminal_batch_buffer = {"terminal": [], "measurements": [], "system": []}
        
        # Initialize measurement attributes
        self.current_measurements = {
            'vmax': 0.0, 'vmin': 0.0, 'vpp': 0.0, 'vrms': 0.0, 'vavg': 0.0,
            'frequency': 0.0, 'amplitude': 0.0
        }
        
        # Initialize FFT and Math states
        self.fft_enabled = False
        self.math_enabled = False
        
        # Initialize throttler for UI updates
        self.update_throttler = UpdateThrottler()
        
        # ANTI-FLICKERING: Synchronized update system for smooth plotting
        self.MASTER_UPDATE_INTERVAL = 33  # 30 FPS - optimal for smooth plotting without overload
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
        
        # Initialize PyQtGraph display
        self.initialize_oscilloscope_display()
        
        # Initialize backend manager
        self.initialize_backend_manager()
        
        # Initialize discrete voltage system
        self.initialize_discrete_voltage_system()
        
        # Setup the new UI
        self.setup_new_ui()
        
        # Create menu bar
        self.create_menu_bar()
        
        # Create status bar
        self.create_status_bar()
        
        # Connect all the controls to the backend functionality
        self.connect_controls_to_backend()
        
        # Initialize terminal display with sample data
        self.updateTerminalDisplay()
        
        # Start data acquisition timer
        self.start_data_acquisition()
    
    def initialize_oscilloscope_display(self):
        """Initialize the PyQtGraph oscilloscope display"""
        try:
            # Initialize PyQtGraph display
            self.scope_display = PyQtGraphOscilloscopeDisplay()
            print("✅ PyQtGraph display initialized successfully")
            
            # Initialize channel states
            self.scope_display.channel_enabled = [True, False, False, False]  # CH1 enabled by default
            
            # Initialize cursors
            self.scope_display.cursors = {}
            
            # Initialize corner controls
            self.scope_display.corner_controls = {}
            
            # Initialize data source manager
            self.scope_display.data_source_manager = self.create_data_source_manager()
            self.scope_display.enableBackendData(self.scope_display.data_source_manager)
            
            # Start data update timer
            self.scope_display.update_timer = QTimer()
            self.scope_display.update_timer.timeout.connect(self.scope_display.updateWaveformData)
            self.scope_display.update_timer.start(100)  # Update every 100ms
            
        except Exception as e:
            print(f"❌ Error initializing PyQtGraph display: {e}")
            # Fallback to basic display
            self.scope_display = None
    
    def create_data_source_manager(self):
        """Create a data source manager for the PyQtGraph display"""
        class DataSourceManager:
            def __init__(self, parent):
                self.parent = parent
                self.is_active = True
                self.last_update_time = 0
                self.file_data = None
                # Noise reduction buffers for each channel
                self.noise_buffer = {0: [], 1: [], 2: [], 3: []}
                self.buffer_size = 10  # Number of samples to average
                
            def apply_noise_reduction(self, channel_idx, voltage_data):
                """Apply noise reduction using moving average filter"""
                if channel_idx not in self.noise_buffer:
                    return voltage_data
                
                # Add current data to buffer
                self.noise_buffer[channel_idx].extend(voltage_data)
                
                # Keep only the last buffer_size samples
                if len(self.noise_buffer[channel_idx]) > self.buffer_size * len(voltage_data):
                    self.noise_buffer[channel_idx] = self.noise_buffer[channel_idx][-self.buffer_size * len(voltage_data):]
                
                # If we don't have enough data yet, return original
                if len(self.noise_buffer[channel_idx]) < len(voltage_data):
                    return voltage_data
                
                # Apply moving average filter
                filtered_data = np.array(voltage_data)
                if len(self.noise_buffer[channel_idx]) >= len(voltage_data):
                    # Simple moving average
                    buffer_array = np.array(self.noise_buffer[channel_idx][-len(voltage_data):])
                    filtered_data = (voltage_data + buffer_array) / 2
                
                return filtered_data
                
            def connect_com_port(self, port, baudrate=115200):
                """Connect to COM port for live data"""
                try:
                    import serial
                    self.com_port = serial.Serial(port, baudrate, timeout=0.1)
                    print(f"✅ COM Port {port} connected at {baudrate} baud")
                    return True
                except Exception as e:
                    print(f"❌ Failed to connect to COM port {port}: {e}")
                    return False
            
            def read_com_data(self):
                """Read data from COM port"""
                if not self.com_port or not self.com_port.is_open:
                    return None
                
                try:
                    # Read raw data from COM port
                    if self.com_port.in_waiting > 0:
                        data = self.com_port.read(self.com_port.in_waiting)
                        # Parse the data (assuming simple format)
                        # TODO: Implement proper data parsing based on your device protocol
                        return data
                except Exception as e:
                    print(f"❌ Error reading COM port: {e}")
                return None
            
            def load_bin_file(self, file_path):
                """Load binary file data"""
                try:
                    with open(file_path, 'rb') as f:
                        data = f.read()
                    # Parse binary data (assuming simple format)
                    # TODO: Implement proper binary parsing based on your file format
                    self.bin_file_data = data
                    print(f"✅ Binary file {file_path} loaded")
                    return True
                except Exception as e:
                    print(f"❌ Error loading binary file {file_path}: {e}")
                    return False
                
            def get_display_data(self):
                """Get display data for plotting"""
                import numpy as np
                import time
                
                # Priority 1: COM port data (live)
                com_data = self.read_com_data()
                if com_data:
                    # TODO: Parse COM port data into channels
                    # For now, return empty data to avoid errors
                    return {
                        'channels': {},
                        'timestamp': time.time(),
                        'sampling_rate': 100000,
                        'source': 'com_port'
                    }
                
                # Priority 2: Binary file data
                if self.bin_file_data:
                    # TODO: Parse binary file data into channels
                    # For now, return empty data to avoid errors
                    return {
                        'channels': {},
                        'timestamp': time.time(),
                        'sampling_rate': 100000,
                        'source': 'bin_file'
                    }
                
                # Priority 3: CSV/TXT file data
                if self.file_data:
                    return {
                        'channels': self.file_data,
                        'timestamp': time.time(),
                        'sampling_rate': 100000,
                        'source': 'file'
                    }
                
                # Generate sample data with smooth, dynamic waveforms
                current_time = time.time()
                time_data = np.linspace(0, 0.01, 1000)  # 10ms window
                
                # Generate sample waveforms for enabled channels
                channels_data = {}
                
                for ch_idx in range(4):
                    # Check if channel is enabled in the scope display
                    channel_enabled = False
                    if hasattr(self.parent, 'scope_display') and self.parent.scope_display:
                        if hasattr(self.parent.scope_display, 'channel_enabled') and len(self.parent.scope_display.channel_enabled) > ch_idx:
                            channel_enabled = self.parent.scope_display.channel_enabled[ch_idx]
                    
                    if channel_enabled:
                        # Generate different waveforms for each channel with smooth variations
                        if ch_idx == 0:
                            # CH1: Smooth sine wave with varying frequency and amplitude
                            base_freq = 50
                            freq_variation = 10 * np.sin(current_time * 0.3)
                            amp_variation = 0.1 * np.sin(current_time * 0.7)
                            freq = base_freq + freq_variation
                            voltage_data = np.sin(2 * np.pi * freq * time_data) * (1 + amp_variation)
                        elif ch_idx == 1:
                            # CH2: Square wave with smooth transitions
                            base_freq = 100
                            freq_variation = 20 * np.sin(current_time * 0.4)
                            freq = base_freq + freq_variation
                            voltage_data = np.sign(np.sin(2 * np.pi * freq * time_data)) * 0.5
                        elif ch_idx == 2:
                            # CH3: Triangle wave with smooth variations
                            base_freq = 200
                            freq_variation = 50 * np.sin(current_time * 0.2)
                            freq = base_freq + freq_variation
                            voltage_data = 2 * np.abs(2 * (time_data * freq - np.floor(time_data * freq + 0.5))) - 1
                        else:
                            # CH4: Low-noise signal with smooth variations
                            base_freq = 80
                            freq_variation = 15 * np.sin(current_time * 0.5)
                            freq = base_freq + freq_variation
                            # Generate smooth signal with minimal noise
                            clean_signal = np.sin(2 * np.pi * freq * time_data) * 0.3
                            # Add very small amount of noise for realism
                            noise_level = 0.02
                            voltage_data = clean_signal + np.random.normal(0, noise_level, len(time_data))
                        
                        # Apply noise reduction for smoother plotting
                        voltage_data = self.apply_noise_reduction(ch_idx, voltage_data)
                        
                        # Use numeric channel keys that PyQtGraph expects (0, 1, 2, 3)
                        # PyQtGraph expects 'voltage_data' and 'time_data' keys
                        channels_data[ch_idx] = {
                            'time_data': time_data,
                            'voltage_data': voltage_data,
                            'enabled': True
                        }
                
                return {
                    'channels': channels_data,
                    'timestamp': current_time,
                    'sampling_rate': 100000,  # 100kHz
                    'source': 'generated'
                }
        
        return DataSourceManager(self)
    
    def initialize_backend_manager(self):
        """Initialize backend manager for data acquisition"""
        try:
            from OSCILOSCOPEV3_Backend import OSCILOSCOPEV3_Backend
            self.backend_manager = OSCILOSCOPEV3_Backend()
            print("✅ Backend manager initialized successfully")
            
            # CRITICAL: Connect backend to display for real-time plotting
            if hasattr(self, 'scope_display') and self.scope_display:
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
                    print("⚠️ WARNING: Signal-slot pipeline not available")
                    print(f"⚠️ backend_manager.data_updated exists: {hasattr(self.backend_manager, 'data_updated')}")
                    print(f"⚠️ scope_display.onBackendDataUpdated exists: {hasattr(self.scope_display, 'onBackendDataUpdated')}")
            
            # Initialize timer for data updates (backup timer)
            self.backend_manager.timer = QTimer()
            self.backend_manager.timer.timeout.connect(self.update_display_data)
            
        except ImportError:
            print("⚠️ Backend manager not available")
            # Create a mock backend manager
            self.backend_manager = type('MockBackend', (), {
                'timer': QTimer(),
                'set_global_tdiv': lambda x: print(f"Mock: set tdiv to {x}"),
                'set_global_trigger_level': lambda x: print(f"Mock: set trigger level to {x}"),
                'toggle_global_trigger': lambda: print("Mock: toggle trigger"),
                'set_trigger_source': lambda x: print(f"Mock: set trigger source to {x}"),
                'set_global_trigger_mode': lambda x: print(f"Mock: set trigger mode to {x}"),
                'set_global_trigger_edge': lambda x: print(f"Mock: set trigger edge to {x}"),
                'set_math_enabled': lambda x: print(f"Mock: set math enabled to {x}")
            })()
    
    def update_display_data(self):
        """Update display with new data from backend (backup timer method)"""
        if hasattr(self, 'scope_display') and self.scope_display:
            # This is now a backup method - real updates come via signals
            print("🔄 BACKUP: Timer-based update (signals should be handling updates)")
            
            # Only update if backend is not active (fallback mode)
            if hasattr(self, 'backend_manager') and not getattr(self.backend_manager, 'is_active', False):
                # Generate sample data for demonstration
                import numpy as np
                time_data = np.linspace(0, 1, 1000)
                voltage_data = np.sin(2 * np.pi * 50 * time_data)  # 50Hz sine wave
                
                # Update measurements with sample data
                self.update_sample_measurements(voltage_data)
    
    def onBackendDataUpdated(self, display_data):
        """FLICKERING FIX: Buffer backend data updates to prevent race conditions"""
        try:
            # Buffer the data instead of processing immediately
            self.pending_backend_data = display_data
            
            # Process measurements immediately (lightweight operation)
            if 'error' not in display_data:
                channels_data = display_data.get('channels', {})
                print(f"📡 MAIN: Buffered {len(channels_data)} channels for synchronized update")
                
                # Update measurements for each channel (lightweight - no plotting)
                for ch_idx, channel_data in channels_data.items():
                    if isinstance(ch_idx, int) and 0 <= ch_idx < 4:
                        voltage_data = channel_data.get('voltage_data', [])
                        time_data = channel_data.get('time_data', [])
                        
                        if len(voltage_data) > 0 and len(time_data) > 0:
                            # Calculate measurements for this channel
                            measurements = self.calculateMeasurementsFromVoltageData(
                                voltage_data, time_data, f"CH{ch_idx+1}"
                            )
                            
                            # Update measurement display
                            self.updateMultiChannelMeasurements({ch_idx: measurements})
            
        except Exception as e:
            print(f"❌ BACKEND DATA ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    def synchronizedUpdate(self):
        """ANTI-FLICKERING: 30 FPS Master synchronized update for smooth plotting"""
        try:
            # Prevent overlapping updates
            if self.update_lock:
                return

            self.update_lock = True
            current_time = time.time()

            # Process pending backend data efficiently
            if self.pending_backend_data:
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
    
    def update_sample_measurements(self, voltage_data):
        """Update measurements with sample data"""
        import numpy as np
        self.current_measurements = {
            'vmax': float(np.max(voltage_data)),
            'vmin': float(np.min(voltage_data)),
            'vpp': float(np.max(voltage_data) - np.min(voltage_data)),
            'vrms': float(np.sqrt(np.mean(voltage_data**2))),
            'vavg': float(np.mean(voltage_data)),
            'frequency': 50.0,  # Sample frequency
            'amplitude': float(np.max(voltage_data) - np.min(voltage_data)) / 2
        }
    
    def start_data_acquisition(self):
        """Start data acquisition timer"""
        if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'timer'):
            self.backend_manager.timer.start(100)  # Update every 100ms
            self.is_running = True
            print("✅ Data acquisition started")
    
    def openConfigurationDialog(self):
        """Open configuration dialog"""
        try:
            from configuration_dialog import ConfigurationDialog
            dialog = ConfigurationDialog(self)
            if dialog.exec_() == dialog.Accepted:
                print("✅ Configuration updated")
                # TODO: Apply configuration changes
        except ImportError:
            print("⚠️ Configuration dialog not available")
            # Simple message box fallback
            from PyQt5.QtWidgets import QMessageBox
            msg = QMessageBox()
            msg.setWindowTitle("Configuration")
            msg.setText("Configuration dialog is not available.\nPlease check if configuration_dialog.py exists.")
            msg.exec_()
    
    def initialize_discrete_voltage_system(self):
        """Initialize the new discrete voltage system"""
        # New discrete voltage division system
        self.voltage_steps = [0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0]  # Discrete voltage steps
        self.voltage_step_index = 3  # Start at 1.0V (index 3)
        self.voltage_range_multipliers = [0.1, 1.0, 10.0, 100.0, 1000.0]  # Range multipliers
        self.voltage_range_index = 1  # Start at 1x multiplier
        
        print("🔧 VOLTAGE: Initialized discrete voltage system")
    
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
        self.create_channel_panel("CH1", "CH1_X", "CH1_Y", "label_5", "label_6", "CH1: X", "CH1: Y", "CH1_Toggle_Button")
        self.create_channel_panel("CH2", "CH2_X", "CH2_Y", "label_7", "label_8", "CH2: X", "CH2: Y", "CH2_Toggle_Button")
        self.create_channel_panel("CH3", "CH3_X", "CH3_Y", "label_9", "label_10", "CH3: X", "CH3: Y", "CH3_Toggle_Button")
        self.create_channel_panel("CH4", "CH4_X", "CH4_Y", "label_11", "label_12", "CH4: X", "CH4: Y", "CH4_Toggle_Button")
        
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
        """Create individual channel panel - matching existing channel button and X/Y position dial behavior"""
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
        
        # X and Y position dials - matching existing X/Y position dial behavior
        # X position dial (infinite rotation for continuous movement)
        from main import InfiniteRotationDial
        channel_idx = int(title.replace("CH", "")) - 1  # Extract channel index (0-3)
        x_dial = InfiniteRotationDial(size=60, channel_idx=channel_idx, axis='x')
        x_dial.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        x_dial.setMaximumSize(60, 60)  # Limit maximum size for channel dials
        setattr(self, x_dial_name, x_dial)
        
        # Y position dial (infinite rotation for continuous movement)
        y_dial = InfiniteRotationDial(size=60, channel_idx=channel_idx, axis='y')
        y_dial.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        y_dial.setMaximumSize(60, 60)  # Limit maximum size for channel dials
        setattr(self, y_dial_name, y_dial)
        
        # Labels with center alignment and white color - matching existing styling
        x_label = QLabel(x_text)
        x_label.setAlignment(Qt.AlignCenter)
        x_label.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        x_label.setStyleSheet("""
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
        setattr(self, x_label_name, x_label)
        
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
        
        # Center the X and Y dials horizontally within their columns
        layout.addWidget(x_dial, 1, 0, Qt.AlignHCenter)
        layout.addWidget(y_dial, 1, 1, Qt.AlignHCenter)
        layout.addWidget(x_label, 2, 0)
        layout.addWidget(y_label, 2, 1)
        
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
        
        # CONFIG Button
        self.Config_Toggle_Button = ResponsiveStyledButton("CONFIG", "config")
        self.Config_Toggle_Button.setToolTip("Configuration Settings (C)")
        
        # Add buttons to layout
        self.controlHorizontalLayout.addWidget(self.Stop_Run_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Clear_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Measure_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Auto_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Default_Toggle_Button)
        self.controlHorizontalLayout.addWidget(self.Config_Toggle_Button)
        
    def create_menu_bar(self):
        """Create menu bar and actions"""
        self.menubar = self.menuBar()
        self.menubar.setGeometry(0, 0, 800, 21)
        
        # File menu
        self.menuFile = self.menubar.addMenu("File")
        self.actionLoad_Waveform = QAction("Load Waveform", self)
        self.actionLoad_Binary = QAction("Load Binary File", self)
        self.actionConnect_COM = QAction("Connect COM Port", self)
        self.actionConfiguration = QAction("Configuration", self)
        self.actionExit = QAction("Exit", self)
        self.menuFile.addAction(self.actionLoad_Waveform)
        self.menuFile.addAction(self.actionLoad_Binary)
        self.menuFile.addAction(self.actionConnect_COM)
        self.menuFile.addSeparator()
        self.menuFile.addAction(self.actionConfiguration)
        self.menuFile.addAction(self.actionExit)
        
        # Edit menu
        self.menuEdit = self.menubar.addMenu("Edit")
        self.actionUndo = QAction("Undo", self)
        self.actionReset_Settings = QAction("Reset Settings", self)
        self.menuEdit.addAction(self.actionUndo)
        self.menuEdit.addAction(self.actionReset_Settings)
        
        # View menu
        self.menuView = self.menubar.addMenu("View")
        self.actionToggle_FFT_Panel = QAction("Toggle FFT Panel", self)
        self.actionToggle_Measurements = QAction("Toggle Measurements", self)
        self.menuView.addAction(self.actionToggle_FFT_Panel)
        self.menuView.addAction(self.actionToggle_Measurements)
        
        # Tools menu
        self.menuTools = self.menubar.addMenu("Tools")
        self.actionAuto_SetUp = QAction("Auto SetUp", self)
        self.actionClear_Display = QAction("Clear Display", self)
        self.menuTools.addAction(self.actionAuto_SetUp)
        self.menuTools.addAction(self.actionClear_Display)
        
        # Help menu
        self.menuHelp = self.menubar.addMenu("Help")
        self.actionAbout = QAction("About", self)
        self.menuHelp.addAction(self.actionAbout)
        
        # Connect menu actions
        self.connect_menu_actions()
        
    def connect_menu_actions(self):
        """Connect menu actions to their handlers"""
        # File menu actions
        self.actionLoad_Waveform.triggered.connect(self.loadWaveformFile)
        self.actionLoad_Binary.triggered.connect(self.loadBinaryFile)
        self.actionConnect_COM.triggered.connect(self.connectCOMPort)
        self.actionConfiguration.triggered.connect(self.openConfigurationDialog)
        self.actionExit.triggered.connect(self.close)
        
        # Edit menu actions
        self.actionUndo.triggered.connect(self.undoAction)
        self.actionReset_Settings.triggered.connect(self.defaultSettings)
        
        # View menu actions
        self.actionToggle_FFT_Panel.triggered.connect(self.toggleFFTPanel)
        self.actionToggle_Measurements.triggered.connect(self.toggleMeasurementsPanel)
        
        # Tools menu actions
        self.actionAuto_SetUp.triggered.connect(self.autoSetup)
        self.actionClear_Display.triggered.connect(self.clearDisplay)
        
        # Help menu actions
        self.actionAbout.triggered.connect(self.showAboutDialog)
        
    def loadWaveformFile(self):
        """Load waveform file and plot it"""
        from PyQt5.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Waveform", "", "Waveform Files (*.csv *.txt *.dat);;All Files (*)"
        )
        if file_path:
            print(f"📁 Loading waveform from: {file_path}")
            self.load_and_plot_file(file_path)
    
    def load_and_plot_file(self, file_path):
        """Load waveform file and plot it on the oscilloscope"""
        try:
            import numpy as np
            import pandas as pd
            
            # Try to load as CSV first
            if file_path.endswith('.csv'):
                data = pd.read_csv(file_path)
                if 'time' in data.columns and 'voltage' in data.columns:
                    time_data = data['time'].values
                    voltage_data = data['voltage'].values
                elif len(data.columns) >= 2:
                    time_data = data.iloc[:, 0].values
                    voltage_data = data.iloc[:, 1].values
                else:
                    raise ValueError("CSV file must have at least 2 columns")
            
            # Try to load as text file
            elif file_path.endswith(('.txt', '.dat')):
                data = np.loadtxt(file_path)
                if data.ndim == 2 and data.shape[1] >= 2:
                    time_data = data[:, 0]
                    voltage_data = data[:, 1]
                else:
                    raise ValueError("Text file must have at least 2 columns")
            
            else:
                raise ValueError("Unsupported file format")
            
            # Plot the loaded data on CH1
            if hasattr(self, 'scope_display') and self.scope_display:
                # Enable CH1 if not already enabled
                self.scope_display.channel_enabled[0] = True
                
                # Update the data source manager with file data
                self.scope_display.data_source_manager.file_data = {
                    0: {  # Use numeric key 0 that PyQtGraph expects
                        'time_data': time_data,
                        'voltage_data': voltage_data,
                        'enabled': True
                    }
                }
                
                print(f"✅ Loaded {len(time_data)} data points from {file_path}")
                print(f"📊 Time range: {time_data[0]:.6f}s to {time_data[-1]:.6f}s")
                print(f"📊 Voltage range: {np.min(voltage_data):.3f}V to {np.max(voltage_data):.3f}V")
                
                # CRITICAL: Force immediate waveform generation and display update
                if hasattr(self.scope_display, 'generateChannelWaveforms'):
                    self.scope_display.generateChannelWaveforms()
                    print("🔄 FORCED: Channel waveforms generated")
                
                # Force display refresh
                self.scope_display.update()
                self.scope_display.repaint()
                print("🔄 FORCED: Display refreshed")
                
        except Exception as e:
            print(f"❌ Error loading file {file_path}: {e}")
            from PyQt5.QtWidgets import QMessageBox
            msg = QMessageBox()
            msg.setWindowTitle("Error")
            msg.setText(f"Failed to load waveform file:\n{str(e)}")
            msg.exec_()
    
    def loadBinaryFile(self):
        """Load binary file and plot it"""
        from PyQt5.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Binary File", "", "Binary Files (*.bin *.dat);;All Files (*)"
        )
        if file_path:
            print(f"📁 Loading binary file from: {file_path}")
            if hasattr(self, 'scope_display') and self.scope_display:
                success = self.scope_display.data_source_manager.load_bin_file(file_path)
                if success:
                    print("✅ Binary file loaded successfully")
                    # Enable CH1 for display
                    self.scope_display.channel_enabled[0] = True
                else:
                    print("❌ Failed to load binary file")
    
    def connectCOMPort(self):
        """Connect to COM port for live data"""
        from PyQt5.QtWidgets import QInputDialog, QMessageBox
        
        # Get COM port from user
        port, ok = QInputDialog.getText(self, "COM Port Connection", 
                                       "Enter COM port (e.g., COM3):")
        if ok and port:
            if hasattr(self, 'scope_display') and self.scope_display:
                success = self.scope_display.data_source_manager.connect_com_port(port)
                if success:
                    # Enable CH1 for live data display
                    self.scope_display.channel_enabled[0] = True
                    msg = QMessageBox()
                    msg.setWindowTitle("Success")
                    msg.setText(f"Connected to {port} successfully!")
                    msg.exec_()
                else:
                    msg = QMessageBox()
                    msg.setWindowTitle("Error")
                    msg.setText(f"Failed to connect to {port}")
                    msg.exec_()
    
    def undoAction(self):
        """Undo last action"""
        print("↩️ Undo action triggered")
        # TODO: Implement undo functionality
    
    def toggleFFTPanel(self):
        """Toggle FFT panel visibility"""
        print("📊 Toggle FFT panel")
        # TODO: Implement FFT panel toggle
    
    def toggleMeasurementsPanel(self):
        """Toggle measurements panel visibility"""
        print("📏 Toggle measurements panel")
        # TODO: Implement measurements panel toggle
    
    def showAboutDialog(self):
        """Show about dialog"""
        from PyQt5.QtWidgets import QMessageBox
        msg = QMessageBox()
        msg.setWindowTitle("About Keltron Virtual Oscilloscope")
        msg.setText("Keltron Virtual Oscilloscope\nVersion 1.0\n\nA professional virtual oscilloscope application.")
        msg.exec_()
        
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
        
        # Connect CONFIG button
        if hasattr(self, 'Config_Toggle_Button'):
            self.Config_Toggle_Button.clicked.connect(self.openConfiguration)
        
        # Setup keyboard shortcuts for control panel buttons
        self.setup_control_button_shortcuts()
        
        # Setup keyboard shortcuts for channel toggle buttons
        self.setup_channel_button_shortcuts()
        
        # Setup keyboard shortcuts for FFT and Math buttons
        self.setup_fft_math_shortcuts()
    
    def setup_control_button_shortcuts(self):
        """Setup keyboard shortcuts for control panel buttons to match existing oscilloscope behavior"""
        from PyQt5.QtWidgets import QShortcut
        from PyQt5.QtGui import QKeySequence
        
        # Override parent class shortcuts to connect to our new buttons
        # S - Run/Stop (trigger button click to maintain state consistency)
        if hasattr(self, 'Stop_Run_Toggle_Button'):
            # Remove parent shortcut if it exists
            if hasattr(self, 'run_stop_shortcut'):
                self.run_stop_shortcut.setEnabled(False)
            self.control_run_stop_shortcut = QShortcut(QKeySequence("S"), self)
            self.control_run_stop_shortcut.activated.connect(self.Stop_Run_Toggle_Button.click)
        
        # R - Clear
        if hasattr(self, 'Clear_Toggle_Button'):
            # Remove parent shortcut if it exists
            if hasattr(self, 'clear_shortcut'):
                self.clear_shortcut.setEnabled(False)
            self.control_clear_shortcut = QShortcut(QKeySequence("R"), self)
            self.control_clear_shortcut.activated.connect(self.Clear_Toggle_Button.click)
        
        # M - Measure
        if hasattr(self, 'Measure_Toggle_Button'):
            # Remove parent shortcut if it exists
            if hasattr(self, 'measure_shortcut'):
                self.measure_shortcut.setEnabled(False)
            self.control_measure_shortcut = QShortcut(QKeySequence("M"), self)
            self.control_measure_shortcut.activated.connect(self.Measure_Toggle_Button.click)
        
        # A - Auto
        if hasattr(self, 'Auto_Toggle_Button'):
            # Remove parent shortcut if it exists
            if hasattr(self, 'auto_shortcut'):
                self.auto_shortcut.setEnabled(False)
            self.control_auto_shortcut = QShortcut(QKeySequence("A"), self)
            self.control_auto_shortcut.activated.connect(self.Auto_Toggle_Button.click)
        
        # D - Default
        if hasattr(self, 'Default_Toggle_Button'):
            # Remove parent shortcut if it exists
            if hasattr(self, 'default_shortcut'):
                self.default_shortcut.setEnabled(False)
            self.control_default_shortcut = QShortcut(QKeySequence("D"), self)
            self.control_default_shortcut.activated.connect(self.Default_Toggle_Button.click)
        
        # C - Config
        if hasattr(self, 'Config_Toggle_Button'):
            # Remove parent shortcut if it exists
            if hasattr(self, 'config_shortcut'):
                self.config_shortcut.setEnabled(False)
            self.control_config_shortcut = QShortcut(QKeySequence("C"), self)
            self.control_config_shortcut.activated.connect(self.Config_Toggle_Button.click)
    
    def setup_channel_button_shortcuts(self):
        """Setup keyboard shortcuts for channel toggle buttons (1-4)"""
        from PyQt5.QtWidgets import QShortcut
        from PyQt5.QtGui import QKeySequence
        
        # Channel toggle button shortcuts (1-4)
        for i in range(4):
            button_name = f"CH{i+1}_Toggle_Button"
            if hasattr(self, button_name):
                button = getattr(self, button_name)
                shortcut_key = str(i+1)  # "1", "2", "3", "4"
                shortcut_name = f"channel_{i+1}_shortcut"
                
                # Create shortcut and connect to button click
                shortcut = QShortcut(QKeySequence(shortcut_key), self)
                shortcut.activated.connect(button.click)
                setattr(self, shortcut_name, shortcut)
                
                print(f"🔗 Channel {i+1} shortcut: {shortcut_key} -> {button_name}")
    
    def setup_fft_math_shortcuts(self):
        """Setup keyboard shortcuts for FFT and Math toggle buttons"""
        from PyQt5.QtWidgets import QShortcut
        from PyQt5.QtGui import QKeySequence
        
        # SHIFT+M - Math toggle button
        if hasattr(self, 'mathFunctionButton'):
            # Remove parent shortcut if it exists
            if hasattr(self, 'math_toggle_shortcut'):
                self.math_toggle_shortcut.setEnabled(False)
            self.math_shortcut = QShortcut(QKeySequence("Shift+M"), self)
            self.math_shortcut.activated.connect(self.mathFunctionButton.click)
            print("🔗 Math shortcut: Shift+M -> mathFunctionButton")
        
        # SHIFT+F - FFT toggle button
        if hasattr(self, 'FFT_Toggle'):
            self.fft_shortcut = QShortcut(QKeySequence("Shift+F"), self)
            self.fft_shortcut.activated.connect(self.FFT_Toggle.click)
            print("🔗 FFT shortcut: Shift+F -> FFT_Toggle")
    
    def setupButtonShortcuts(self, clear_btn, measure_btn, auto_btn, default_btn, config_btn):
        """Override parent setupButtonShortcuts to prevent conflicts with our new shortcuts"""
        # Don't call parent method - we handle shortcuts in our own methods
        print("🔗 SHORTCUTS: Overriding parent setupButtonShortcuts to prevent conflicts")
        pass
    
    def update_xpos(self, channel_idx, dial):
        """Update X position for a channel using infinite dial"""
        print(f"🔍 DEBUG: update_xpos called for CH{channel_idx+1}, accumulated_value={dial.get_accumulated_value()}")
        if hasattr(self, 'scope_display') and self.scope_display:
            # Get accumulated value and apply scaling (0.1 as specified)
            position = dial.get_accumulated_value() * 0.1
            self.scope_display.setChannelXPosition(channel_idx, position)
            self.scope_display.update()
            print(f"🔄 CH{channel_idx+1} X: Position updated to {position:.2f} divisions")
        else:
            print(f"❌ ERROR: scope_display not available for CH{channel_idx+1} X")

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

    def connect_channel_controls(self):
        """Connect channel toggle buttons and controls - matching existing implementation"""
        # Connect channel toggle buttons - matching existing channel button behavior
        for i in range(4):
            button_name = f"CH{i+1}_Toggle_Button"
            if hasattr(self, button_name):
                button = getattr(self, button_name)
                button.toggled.connect(lambda checked, ch=i: self.onChannelToggleButtonChanged(ch, checked))
        
        # Connect channel X/Y position dials - matching existing X/Y position dial behavior
        for i in range(4):
            x_dial_name = f"CH{i+1}_X"
            y_dial_name = f"CH{i+1}_Y"
            
            if hasattr(self, x_dial_name):
                x_dial = getattr(self, x_dial_name)
                # Connect to new infinite dial system with proper closure
                x_dial.valueChanged.connect(lambda value, ch=i, dial=x_dial: self.update_xpos(ch, dial))
                print(f"🔗 Connected X dial for CH{i+1}")
            
            if hasattr(self, y_dial_name):
                y_dial = getattr(self, y_dial_name)
                # Connect to new infinite dial system with proper closure
                y_dial.valueChanged.connect(lambda value, ch=i, dial=y_dial: self.update_ypos(ch, dial))
                print(f"🔗 Connected Y dial for CH{i+1}")
    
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
        
        # Clear file data to return to generated data
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'data_source_manager'):
            self.scope_display.data_source_manager.file_data = None
            print("🔄 CLEAR: Cleared file data, returning to generated waveforms")
        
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
    
    def openConfiguration(self):
        """Open configuration dialog"""
        self.openConfigurationDialog()
        print("⚙️ Configuration dialog opened")
    
    def onChannelToggleButtonChanged(self, channel_idx, checked):
        """Handle channel toggle button changes - matching existing implementation"""
        print(f"🔘 CHANNEL BUTTON: CH{channel_idx+1} toggle button changed to {'ON' if checked else 'OFF'}")

        # Update display channel enabled state
        if hasattr(self, 'scope_display'):
            self.scope_display.setChannelEnabled(channel_idx, checked)

        # Synchronize with corner controls (the channel buttons in the display corner)
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'corner_controls'):
            if 'channel_toggles' not in self.scope_display.corner_controls:
                self.scope_display.corner_controls['channel_toggles'] = [False, False, False, False]
            self.scope_display.corner_controls['channel_toggles'][channel_idx] = checked
            print(f"🔘 CORNER CONTROL: CH{channel_idx+1} corner control synchronized to {'ON' if checked else 'OFF'}")

        # Update terminal display to reflect channel state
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
        """Handle voltage division changes"""
        if hasattr(self, 'voltagadivisondial') and hasattr(self, 'voltageDivisionSpinBox'):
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
                
                print(f"🔧 VOLTAGE: Knob={self.voltagadivisondial.value()}, Step={voltage_step}V, Range={range_multiplier}x, Final={actual_voltage_div:.3f}V/div")
            else:
                # Fallback to old system if new system not available
                voltage_div_base = self.voltagadivisondial.value() / 100.0 * 10.0
                voltage_div_range = self.voltageDivisionSpinBox.value()
                
                if voltage_div_range == 0:
                    actual_voltage_div = voltage_div_base
                else:
                    actual_voltage_div = voltage_div_base * 1000.0
                
                print(f"🔧 VOLTAGE: Using fallback system - {actual_voltage_div:.3f}V/div")
            
            # No need to find closest index with discrete system
            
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

            # Show the FFT window
            if hasattr(self, 'scope_display'):
                self.scope_display.showFFTWindow()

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
    """Main function to run the oscilloscope application"""
    # Enable high DPI support BEFORE QApplication is created
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    
    # Create and show the main window
    window = MainWindow()
    window.showMaximized()
    
    # Run the application
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
