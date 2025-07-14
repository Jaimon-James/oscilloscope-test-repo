import sys
import numpy as np
import wave
import struct
import serial
import serial.tools.list_ports
import json
import os
import time
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QPushButton, 
    QComboBox, QFileDialog, QLabel, QLineEdit, QGroupBox, QDial, QGridLayout, QCheckBox,
    QSplitter, QScrollArea, QSizePolicy, QFormLayout, QMenuBar, QAction, QDialog, QDialogButtonBox,
    QMessageBox
)
from PyQt5.QtCore import QTimer, Qt, QPoint
from PyQt5.QtGui import QMouseEvent
from pyqtgraph import PlotWidget
import pyqtgraph as pg
from scipy.signal.windows import hann

class InfiniteKnob(QDial):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWrapping(True)  # Enable wrapping for continuous rotation
        self.setMinimum(0)
        self.setMaximum(360)  # One full rotation
        self.setValue(180)  # Start at middle
        
        self.accumulated_value = 0.0  # Track total rotation
        self.last_value = 180  # Track last position
        self.last_time = time.time()  # For acceleration
        self.acceleration = 1.0  # Base acceleration factor
        
    def mousePressEvent(self, event: QMouseEvent):
        super().mousePressEvent(event)
        self.last_time = time.time()
        
    def mouseReleaseEvent(self, event: QMouseEvent):
        super().mouseReleaseEvent(event)
        self.acceleration = 1.0  # Reset acceleration
        
    def mouseMoveEvent(self, event: QMouseEvent):
        super().mouseMoveEvent(event)
        current_value = self.value()
        
        # Calculate rotation direction and amount
        diff = current_value - self.last_value
        if diff > 180:  # Wrapping clockwise
            diff -= 360
        elif diff < -180:  # Wrapping counter-clockwise
            diff += 360
            
        # Calculate acceleration based on speed of rotation
        current_time = time.time()
        time_diff = current_time - self.last_time
        if time_diff > 0:
            rotation_speed = abs(diff) / time_diff
            self.acceleration = min(max(1.0, rotation_speed / 100), 5.0)  # Limit acceleration between 1x and 5x
        
        # Update accumulated value with acceleration
        self.accumulated_value += diff * self.acceleration * 0.01  # Scale factor for smoother movement
        
        self.last_value = current_value
        self.last_time = current_time

    def get_accumulated_value(self):
        return self.accumulated_value

    def reset_accumulated_value(self):
        self.accumulated_value = 0.0
        self.setValue(180)  # Reset to middle position

class FFTWindow(QMainWindow):
    def __init__(self, frequency, spectrum, parent=None):
        super().__init__(parent)
        self.setWindowTitle("FFT Spectrum")
        self.setGeometry(150, 150, 800, 600)

        self.plot_widget = PlotWidget(self)
        self.plot_widget.setBackground("w")
        self.plot_widget.showGrid(x=True, y=True, alpha=0.7)
        self.plot_widget.plot(frequency, 20 * np.log10(spectrum), pen=pg.mkPen(color="b", width=2))

        layout = QVBoxLayout()
        layout.addWidget(self.plot_widget)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)




class ConfigurationDialog(QDialog):
    def __init__(self, current_config, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Oscilloscope Configuration")
        self.setFixedSize(500, 400)
        self.current_config = current_config
        self.config_file_path = os.path.join(os.getcwd(),"oscilloscope_config.json")
        
        self.init_ui()
        self.load_current_config()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Configuration file path display
        path_group = QGroupBox("Configuration File")
        path_layout = QVBoxLayout(path_group)
        
        self.path_label = QLabel(self.config_file_path)
        self.path_label.setStyleSheet("font-family: monospace; background-color: #f0f0f0; padding: 5px; border: 1px solid #ccc;")
        self.path_label.setWordWrap(True)
        path_layout.addWidget(self.path_label)
        
        layout.addWidget(path_group)
        
        # Configuration settings
        settings_group = QGroupBox("System Configuration")
        settings_layout = QFormLayout(settings_group)
        
        # COM Port
        self.com_port_combo = QComboBox()
        self.refresh_com_ports()
        settings_layout.addRow("COM Port:", self.com_port_combo)
        
        # Sampling Rate
        self.sampling_rate_combo = QComboBox()
        self.sampling_rate_combo.addItems(["8000", "9000", "16000", "32000", "64000"])
        self.sampling_rate_combo.setEditable(True)
        settings_layout.addRow("Sampling Rate (Hz):", self.sampling_rate_combo)
        
        # Bit Depth
        self.bit_depth_combo = QComboBox()
        self.bit_depth_combo.addItems(["8-bit", "16-bit"])
        settings_layout.addRow("Bit Depth:", self.bit_depth_combo)
        
        # Data Format
        self.data_format_combo = QComboBox()
        self.data_format_combo.addItems(["Offset Binary", "2's Complement", "Unsigned"])
        settings_layout.addRow("Data Format:", self.data_format_combo)
        
        # Endianness
        self.endianness_combo = QComboBox()
        self.endianness_combo.addItems(["Little Endian", "Big Endian"])
        settings_layout.addRow("Endianness:", self.endianness_combo)
        
        layout.addWidget(settings_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.refresh_ports_btn = QPushButton("Refresh Ports")
        self.refresh_ports_btn.clicked.connect(self.refresh_com_ports)
        button_layout.addWidget(self.refresh_ports_btn)
        
        button_layout.addStretch()
        
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.save_configuration)
        self.button_box.rejected.connect(self.reject)
        button_layout.addWidget(self.button_box)
        
        layout.addLayout(button_layout)
    
    def refresh_com_ports(self):
        """Refresh the list of available COM ports."""
        current_selection = self.com_port_combo.currentText()
        self.com_port_combo.clear()
        
        # Add default option
        self.com_port_combo.addItem("COM PORT NOT SELECTED")
        
        # Add available ports
        available_ports = [port.device for port in serial.tools.list_ports.comports()]
        for port in available_ports:
            self.com_port_combo.addItem(port)
        
        # Restore previous selection if still available
        index = self.com_port_combo.findText(current_selection)
        if index >= 0:
            self.com_port_combo.setCurrentIndex(index)
    
    def load_current_config(self):
        """Load current configuration values into the dialog."""
        # Set COM port
        com_port = self.current_config.get("com_port", "COM PORT NOT SELECTED")
        index = self.com_port_combo.findText(com_port)
        if index >= 0:
            self.com_port_combo.setCurrentIndex(index)
        else:
            # If port not found, add it as an option (might be disconnected)
            self.com_port_combo.addItem(com_port)
            self.com_port_combo.setCurrentText(com_port)
        
        # Set sampling rate
        sampling_rate = str(self.current_config.get("sampling_rate", "9000"))
        self.sampling_rate_combo.setCurrentText(sampling_rate)
        
        # Set bit depth
        bit_depth = self.current_config.get("bit_depth", "8-bit")
        index = self.bit_depth_combo.findText(bit_depth)
        if index >= 0:
            self.bit_depth_combo.setCurrentIndex(index)
        
        # Set data format
        data_format = self.current_config.get("data_format", "Offset Binary")
        index = self.data_format_combo.findText(data_format)
        if index >= 0:
            self.data_format_combo.setCurrentIndex(index)
        
        # Set endianness
        endianness = self.current_config.get("endianness", "Little Endian")
        index = self.endianness_combo.findText(endianness)
        if index >= 0:
            self.endianness_combo.setCurrentIndex(index)
    
    def save_configuration(self):
        """Save the updated configuration to JSON file."""
        try:
            # Create new configuration dictionary
            new_config = {
                "com_port": self.com_port_combo.currentText(),
                "sampling_rate": self.sampling_rate_combo.currentText(),
                "bit_depth": self.bit_depth_combo.currentText(),
                "data_format": self.data_format_combo.currentText(),
                "endianness": self.endianness_combo.currentText()
            }
            
            # Save to JSON file
            with open(self.config_file_path, 'w') as f:
                json.dump(new_config, f, indent=4)
            
            print(f"Configuration saved to {self.config_file_path}")
            
            # Update current config for parent to access
            self.current_config.update(new_config)
            
            self.accept()
            
        except Exception as e:
            print(f"Error saving configuration: {e}")
            # Show error dialog if needed
            from PyQt5.QtWidgets import QMessageBox            
            QMessageBox.critical(self, "Error", f"Failed to save configuration:\n{str(e)}")


class MeasurementDialog(QDialog):    
    def __init__(self, channel_name, channel_data, sampling_rate, vdiv, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Measurements - {channel_name}")
        self.setFixedSize(400, 380)
        self.channel_name = channel_name
        self.channel_data = channel_data
        self.sampling_rate = sampling_rate
        self.vdiv = vdiv
        
        self.init_ui()
        self.calculate_measurements()
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
          # Set dialog background color and ensure good contrast
        self.setStyleSheet("""
            QDialog { 
                background-color: #FFFFFF; 
                color: #000000;
            }
            QLabel {
                color: #000000;
            }
        """)
          # Title
        title = QLabel(f"Channel: {self.channel_name}")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #1976D2; margin-bottom: 15px;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Measurements group
        measurements_group = QGroupBox("Measurements")        
        measurements_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 15px;
                color: #000000;
                border: 4px solid #1976D2;
                border-radius: 8px;
                margin-top: 12px;
                padding: 12px;
                background-color: #F5F5F5;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                color: #1976D2;
                background-color: #FFFFFF;
            }
        """)
        measurements_layout = QGridLayout(measurements_group)
        measurements_layout.setSpacing(12)
        measurements_layout.setContentsMargins(15, 20, 15, 15)
        
        # Create measurement labels
        self.freq_value = QLabel("Calculating...")
        self.max_value = QLabel("Calculating...")
        self.min_value = QLabel("Calculating...")
        self.pp_value = QLabel("Calculating...")
        self.rms_value = QLabel("Calculating...")
        self.avg_value = QLabel("Calculating...")
          # Style the value labels for better readability
        value_style = """
            font-size: 14px; 
            font-weight: bold; 
            color: #000000; 
            padding: 10px; 
            border: 10px solid #2196F3; 
            border-radius: 6px; 
            background-color: #E3F2FD;
            min-width: 140px;
        """
        self.freq_value.setStyleSheet(value_style)
        self.max_value.setStyleSheet(value_style)
        self.min_value.setStyleSheet(value_style)
        self.pp_value.setStyleSheet(value_style)
        self.rms_value.setStyleSheet(value_style)
        self.avg_value.setStyleSheet(value_style)
          # Style the label text for better readability
        label_style = "font-size: 15px; font-weight: bold; color: #000000; padding: 1px;"
        
        # Create and style labels
        freq_label = QLabel("Frequency:")
        max_label = QLabel("Maximum:")
        min_label = QLabel("Minimum:")
        pp_label = QLabel("Peak-to-Peak:")
        rms_label = QLabel("RMS:")
        avg_label = QLabel("Average:")
        
        freq_label.setStyleSheet(label_style)
        max_label.setStyleSheet(label_style)
        min_label.setStyleSheet(label_style)
        pp_label.setStyleSheet(label_style)
        rms_label.setStyleSheet(label_style)
        avg_label.setStyleSheet(label_style)
        
        # Add to grid
        measurements_layout.addWidget(freq_label, 0, 0)
        measurements_layout.addWidget(self.freq_value, 0, 1)
        measurements_layout.addWidget(max_label, 1, 0)
        measurements_layout.addWidget(self.max_value, 1, 1)
        measurements_layout.addWidget(min_label, 2, 0)
        measurements_layout.addWidget(self.min_value, 2, 1)
        measurements_layout.addWidget(pp_label, 3, 0)
        measurements_layout.addWidget(self.pp_value, 3, 1)
        measurements_layout.addWidget(rms_label, 4, 0)
        measurements_layout.addWidget(self.rms_value, 4, 1)
        measurements_layout.addWidget(avg_label, 5, 0)
        measurements_layout.addWidget(self.avg_value, 5, 1)        
        layout.addWidget(measurements_group)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #1976D2;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 30px;
                font-weight: bold;
                font-size: 13px;
                margin-top: 15px;
            }
            QPushButton:hover {
                background-color: #1565C0;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
        """)
        layout.addWidget(close_btn)
    
    def calculate_measurements(self):
        """Calculate and display measurements for the channel data."""
        try:
            if self.channel_data is None or len(self.channel_data) == 0:
                self.show_no_data()
                return
            
            # Calculate frequency
            freq = self.calculate_frequency(self.channel_data)
            
            # Calculate voltage measurements (scale by vdiv)
            scaled_data = self.channel_data * self.vdiv
            vmax = np.max(scaled_data)
            vmin = np.min(scaled_data)
            vpp = vmax - vmin
            vrms = np.sqrt(np.mean(np.square(scaled_data)))
            vavg = np.mean(scaled_data)
            
            # Update labels
            self.freq_value.setText(self.format_frequency(freq))
            self.max_value.setText(self.format_voltage(vmax))
            self.min_value.setText(self.format_voltage(vmin))
            self.pp_value.setText(self.format_voltage(vpp))
            self.rms_value.setText(self.format_voltage(vrms))
            self.avg_value.setText(self.format_voltage(vavg))
            
        except Exception as e:
            print(f"Error calculating measurements: {e}")
            self.show_error()
    
    def show_no_data(self):
        """Show 'No Data' message."""
        no_data_text = "No Data"
        self.freq_value.setText(no_data_text)
        self.max_value.setText(no_data_text)
        self.min_value.setText(no_data_text)
        self.pp_value.setText(no_data_text)
        self.rms_value.setText(no_data_text)
        self.avg_value.setText(no_data_text)
    
    def show_error(self):
        """Show 'Error' message."""
        error_text = "Error"
        self.freq_value.setText(error_text)
        self.max_value.setText(error_text)
        self.min_value.setText(error_text)
        self.pp_value.setText(error_text)
        self.rms_value.setText(error_text)
        self.avg_value.setText(error_text)
    
    def calculate_frequency(self, data):
        """Calculate frequency using zero-crossing method."""
        if len(data) < 3:
            return 0.0
        
        # Find zero crossings
        crossings = []
        for i in range(1, len(data)):
            if (data[i-1] <= 0 and data[i] > 0) or (data[i-1] > 0 and data[i] <= 0):
                crossings.append(i)
        
        if len(crossings) < 2:
            return 0.0
        
        # Calculate period from crossings
        periods = []
        for i in range(2, len(crossings), 2):  # Every second crossing for full period
            period_samples = crossings[i] - crossings[i-2]
            if period_samples > 0:
                periods.append(period_samples)
        
        if not periods:
            return 0.0
        
        avg_period_samples = np.mean(periods)
        period_seconds = avg_period_samples / self.sampling_rate
        
        if period_seconds > 0:
            return 1.0 / period_seconds
        return 0.0
    
    def format_frequency(self, freq):
        """Format frequency value with appropriate units."""
        if freq == 0:
            return "0 Hz"
        elif freq < 1000:
            return f"{freq:.2f} Hz"
        elif freq < 1000000:
            return f"{freq/1000:.2f} kHz"
        else:
            return f"{freq/1000000:.2f} MHz"
    
    def format_voltage(self, voltage):
        """Format voltage value with appropriate units."""
        if abs(voltage) < 0.001:
            return f"{voltage*1000000:.2f} µV"
        elif abs(voltage) < 1.0:
            return f"{voltage*1000:.2f} mV"
        else:
            return f"{voltage:.3f} V"


class LivePlotter(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KELTRON Oscilloscope")
        self.setGeometry(100, 100, 1200, 800)        # Initialize variables first
        self.data_size = 20000
        self.timer_interval = 50
        self.serial_port = None
        self.is_capturing = False
        self.is_paused = False
        self.sampling_rate = 9000
        self.leftover_byte = b''
        
        # Configuration variables (will be loaded from JSON)
        self.configured_port = None
        self.bit_depth = "8-bit"
        self.data_format = "Offset Binary"
        self.endianness = "Little Endian"
        
        # Store current list of COM ports
        self.current_ports = set()
        
        # Create a timer for periodic COM port refresh
        self.port_refresh_timer = QTimer(self)
        self.port_refresh_timer.timeout.connect(self.check_com_ports)
        self.port_refresh_timer.start(1000)  # Check every second

        # Voltage/Division settings (in volts)
        self.voltage_divisions = [
            0.001,  # 1 mV/div
            0.002,  # 2 mV/div
            0.005,  # 5 mV/div
            0.01,   # 10 mV/div
            0.02,   # 20 mV/div
            0.05,   # 50 mV/div
            0.1,    # 100 mV/div
            0.2,    # 200 mV/div
            0.5,    # 500 mV/div
            1.0,    # 1 V/div
            2.0,    # 2 V/div
            5.0,    # 5 V/div
            10.0,   # 10 V/div
            20.0,   # 20 V/div
            50.0    # 50 V/div
        ]
        self.default_vdiv_index = 9  # Start at 1 V/div

        # Time/Division settings (in seconds)
        self.time_divisions = [
            1e-9,   # 1 ns/div
            2e-9,   # 2 ns/div
            5e-9,   # 5 ns/div
            10e-9,  # 10 ns/div
            20e-9,  # 20 ns/div
            50e-9,  # 50 ns/div
            100e-9, # 100 ns/div
            200e-9, # 200 ns/div
            500e-9, # 500 ns/div
            1e-6,   # 1 µs/div
            2e-6,   # 2 µs/div
            5e-6,   # 5 µs/div
            10e-6,  # 10 µs/div
            20e-6,  # 20 µs/div
            50e-6,  # 50 µs/div
            100e-6, # 100 µs/div
            200e-6, # 200 µs/div
            500e-6, # 500 µs/div
            1e-3,   # 1 ms/div
            2e-3,   # 2 ms/div
            5e-3,   # 5 ms/div
            10e-3,  # 10 ms/div
            20e-3,  # 20 ms/div
            50e-3,  # 50 ms/div
            100e-3, # 100 ms/div
            200e-3, # 200 ms/div
            500e-3, # 500 ms/div
            1.0,    # 1 s/div
            2.0,    # 2 s/div
            5.0,    # 5 s/div
            10.0,   # 10 s/div
            20.0,   # 20 s/div
            50.0    # 50 s/div
        ]
        self.default_tdiv_index = 18  # Start at 1 ms/div

        # Range groups for V/div and T/div
        self.vdiv_ranges = [
            "1-10 mV/div",
            "20-100 mV/div",
            "200-900 mV/div",
            "1-10 V/div",
            "20-100 V/div",
            "200-500 V/div"
        ]

        self.tdiv_ranges = [
            "1-10 ns/div",
            "20-100 ns/div",
            "200-900 ns/div",
            "1-10 µs/div",
            "20-100 µs/div",
            "200-900 µs/div",
            "1-10 ms/div",
            "20-100 ms/div",
            "200-900 ms/div",
            "1-10 s/div",
            "20-50 s/div"
        ]        # Channel settings
        self.num_channels = 4
        self.channel_colors = ["yellow", "cyan", "magenta", "lime"]
        self.channel_names = ["CH1", "CH2", "CH3", "CH4"]
        self.channel_enabled = [True] * self.num_channels
        self.channel_vdiv = [self.voltage_divisions[self.default_vdiv_index]] * self.num_channels
        self.channel_tdiv = [1.0] * self.num_channels
        self.channel_running = [True] * self.num_channels
        self.channel_last_data = [None] * self.num_channels
        self.channel_frequencies = [0.0] * self.num_channels  # Store current frequencies

        # Global Time/Trigger settings (shared across all channels)
        self.global_tdiv = self.time_divisions[self.default_tdiv_index]
        self.global_trigger_enabled = False
        self.global_trigger_channel = 0  # Which channel to trigger on (0-3)
        self.global_trigger_level = 0.0
        self.global_trigger_edge = 'Rising'
        self.global_trigger_mode = 'Auto'

        # Trigger settings
        self.trigger_enabled = [False] * self.num_channels
        self.trigger_level = [0.0] * self.num_channels  # Trigger level in volts
        self.trigger_edge = ['Rising'] * self.num_channels  # 'Rising' or 'Falling'
        self.trigger_mode = ['Auto'] * self.num_channels  # 'Auto' or 'Normal'
        self.trigger_buffer = [[] for _ in range(self.num_channels)]  # Pre-trigger buffer
        self.trigger_position = [0.5] * self.num_channels  # Trigger position (0.0 to 1.0)
        self.samples_before_trigger = self.data_size // 2  # Number of samples to keep before trigger

        # Position settings
        self.channel_xpos = [0.0] * self.num_channels
        self.channel_ypos = [0.0] * self.num_channels
        self.position_range = 1.0        # Cursor settings
        self.cursor_enabled = [False] * self.num_channels  # General cursor enabled per channel (for backward compatibility)
        self.cursor_x_enabled = [False] * self.num_channels  # X cursor enabled per channel
        self.cursor_y_enabled = [False] * self.num_channels  # Y cursor enabled per channel
        self.cursor_x_pos = [0.0] * self.num_channels  # X cursor position (time)
        self.cursor_y_pos = [0.0] * self.num_channels  # Y cursor position (voltage)
        self.cursor_x_lines = []  # X cursor line objects
        self.cursor_y_lines = []  # Y cursor line objects
        self.cursor_dragging = [False] * self.num_channels  # Track if cursor is being dragged
        self.cursor_drag_type = [None] * self.num_channels  # 'x' or 'y' for which cursor is being dragged        # Math channel settings
        self.math_enabled = False
        self.math_color = "white"
        self.math_operation = "+"
        self.math_source1 = 0
        self.math_source2 = 1
        self.math_position = 0.0        # Main widget and central layout
        self.main_widget = QWidget(self)
        self.setCentralWidget(self.main_widget)
        self.main_layout = QVBoxLayout(self.main_widget)  # Changed to VBoxLayout
        
        # Setup menu bar
        self.setup_menu_bar()
        
        # Top section: Connection settings
        self.setup_connection_settings()
        
        # Create main splitter for plots and controls
        self.main_splitter = QSplitter(Qt.Vertical)
        self.main_layout.addWidget(self.main_splitter)
        
        # Setup plots and controls
        self.setup_plots_and_controls()        # Timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(self.timer_interval)
          # Load configuration on startup
        self.load_config()

    def setup_menu_bar(self):
        """Set up the menu bar with Configuration menu."""
        menubar = self.menuBar()
        
        # Configuration menu
        config_menu = menubar.addMenu('Configuration')
        
        # Configuration action
        config_action = QAction('Configuration...', self)
        config_action.setStatusTip('Open configuration dialog')
        config_action.triggered.connect(self.open_configuration_dialog)
        config_menu.addAction(config_action)
        
        # Reload configuration action
        reload_action = QAction('Reload Configuration', self)
        reload_action.setStatusTip('Reload configuration from file')
        reload_action.triggered.connect(self.reload_configuration)
        config_menu.addAction(reload_action)

    def open_configuration_dialog(self):
        """Open the configuration dialog."""
        try:
            # Get current configuration
            current_config = self.get_current_config()
            
            # Create and show dialog
            dialog = ConfigurationDialog(current_config, self)
            if dialog.exec_() == QDialog.Accepted:
                # Configuration was saved, reload it
                self.reload_configuration()
                print("Configuration updated successfully")
        except Exception as e:
            print(f"Error opening configuration dialog: {e}")
    
    def get_current_config(self):
        """Get the current configuration as a dictionary."""
        return {
            "com_port": getattr(self, 'configured_port', 'COM PORT NOT SELECTED'),
            "sampling_rate": str(getattr(self, 'sampling_rate', 9000)),
            "bit_depth": getattr(self, 'bit_depth', '8-bit'),
            "data_format": getattr(self, 'data_format', 'Offset Binary'),
            "endianness": getattr(self, 'endianness', 'Little Endian')
        }
    
    def reload_configuration(self):
        """Reload configuration from file and apply changes."""
        try:
            self.load_config()
            print("Configuration reloaded successfully")
        except Exception as e:
            print(f"Error reloading configuration: {e}")    
    def setup_connection_settings(self):
        """Set up the connection settings display at the top of the window."""
        connection_widget = QWidget()
        connection_layout = QHBoxLayout(connection_widget)
        connection_layout.setContentsMargins(5, 5, 5, 5)
        connection_layout.setSpacing(20)
        
        # Configuration status display - show loaded settings
        status_container = QWidget()
        status_layout = QHBoxLayout(status_container)
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.addWidget(QLabel("Configuration Status:"))
        
        # Display current config values (these will be set by load_config)
        self.config_status_label = QLabel("Loading...")
        self.config_status_label.setStyleSheet("color: green; font-weight: bold;")
        status_layout.addWidget(self.config_status_label)
        connection_layout.addWidget(status_container)
        
        # Measurement controls
        measure_container = QWidget()
        measure_layout = QHBoxLayout(measure_container)
        measure_layout.setContentsMargins(0, 0, 0, 0)
        measure_layout.setSpacing(10)
        
        # Channel selector for measurements
        measure_layout.addWidget(QLabel("Measure:"))
        self.measure_channel_selector = QComboBox()
        self.measure_channel_selector.addItems(self.channel_names)
        self.measure_channel_selector.setFixedWidth(80)
        self.measure_channel_selector.setStyleSheet("""
            QComboBox {
                background-color: #f0f0f0;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 5px;
            }
        """)
        measure_layout.addWidget(self.measure_channel_selector)
        
        # Measure button
        self.measure_btn = QPushButton("Measure")
        self.measure_btn.setFixedSize(80, 30)
        self.measure_btn.clicked.connect(self.show_measurements)
        self.measure_btn.setStyleSheet("""
            QPushButton {
                background-color: #1976D2;
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1565C0;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
        """)
        measure_layout.addWidget(self.measure_btn)
        
        connection_layout.addWidget(measure_container)
        connection_layout.addStretch()
        self.main_layout.addWidget(connection_widget)

    def show_measurements(self):
        """Show measurements dialog for the selected channel."""
        try:
            # Get selected channel index
            channel_idx = self.measure_channel_selector.currentIndex()
            channel_name = self.channel_names[channel_idx]
            
            # Get channel data
            if self.channel_enabled[channel_idx]:
                # Use last data if channel is stopped, otherwise use current data
                if not self.channel_running[channel_idx] and self.channel_last_data[channel_idx] is not None:
                    channel_data = self.channel_last_data[channel_idx]
                else:
                    channel_data = self.plot_data[channel_idx]
            else:
                channel_data = None
            
            # Get sampling rate and voltage division
            sampling_rate = self.sampling_rate
            vdiv = self.channel_vdiv[channel_idx]
            
            # Create and show measurement dialog
            dialog = MeasurementDialog(channel_name, channel_data, sampling_rate, vdiv, self)
            dialog.exec_()
            
        except Exception as e:
            print(f"Error showing measurements: {e}")
            QMessageBox.critical(self, "Error", f"Failed to show measurements:\n{str(e)}")

    def create_common_controls(self):
        """Create common controls for Time base and Trigger settings."""
        common_widget = QWidget()
        common_layout = QHBoxLayout(common_widget)
        common_layout.setContentsMargins(10, 8, 10, 8)
        common_layout.setSpacing(30)
        
        # Time Base Section
        timebase_container = QWidget()
        timebase_layout = QVBoxLayout(timebase_container)
        timebase_layout.setContentsMargins(0, 0, 0, 0)
        timebase_layout.setSpacing(2)
        
        timebase_label = QLabel("TIME BASE")
        timebase_label.setAlignment(Qt.AlignCenter)
        timebase_label.setStyleSheet("font-weight: bold; color: #888;")
        timebase_layout.addWidget(timebase_label)
        
        timebase_controls = QHBoxLayout()
        timebase_controls.setSpacing(8)
        
        # T/div label and dial
        tdiv_container = QWidget()
        tdiv_layout = QVBoxLayout(tdiv_container)
        tdiv_layout.setContentsMargins(0, 0, 0, 0)
        tdiv_layout.setSpacing(2)
        
        self.global_tdiv_label = QLabel(self.format_time_division(self.global_tdiv))
        self.global_tdiv_label.setAlignment(Qt.AlignCenter)
        self.global_tdiv_label.setStyleSheet("font-weight: bold;")
        tdiv_layout.addWidget(self.global_tdiv_label)
        
        self.global_tdiv_dial = QDial(self)
        self.global_tdiv_dial.setMinimum(0)
        self.global_tdiv_dial.setMaximum(len(self.time_divisions) - 1)
        self.global_tdiv_dial.setValue(self.default_tdiv_index)
        self.global_tdiv_dial.setNotchesVisible(True)
        self.global_tdiv_dial.setFixedSize(70, 70)
        self.global_tdiv_dial.valueChanged.connect(self.set_global_tdiv)
        tdiv_layout.addWidget(self.global_tdiv_dial)
        
        timebase_controls.addWidget(tdiv_container)
        timebase_layout.addLayout(timebase_controls)
        common_layout.addWidget(timebase_container)
        
        # Trigger Section
        trigger_container = QWidget()
        trigger_layout = QVBoxLayout(trigger_container)
        trigger_layout.setContentsMargins(0, 0, 0, 0)
        trigger_layout.setSpacing(2)
        
        trigger_label = QLabel("TRIGGER")
        trigger_label.setAlignment(Qt.AlignCenter)
        trigger_label.setStyleSheet("font-weight: bold; color: #888;")
        trigger_layout.addWidget(trigger_label)
        
        trigger_controls = QHBoxLayout()
        trigger_controls.setSpacing(8)
        
        # Trigger enable button
        self.global_trigger_btn = QPushButton("OFF")
        self.global_trigger_btn.setFixedSize(50, 30)
        self.global_trigger_btn.setCheckable(True)
        self.global_trigger_btn.setStyleSheet("""
            QPushButton {
                background-color: #666;
                color: white;
                border: none;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:checked {
                background-color: #4CAF50;
            }
        """)
        self.global_trigger_btn.clicked.connect(self.toggle_global_trigger)
        trigger_controls.addWidget(self.global_trigger_btn)
        
        # Trigger source channel
        trigger_controls.addWidget(QLabel("Ch:"))
        self.trigger_source_selector = QComboBox(self)
        self.trigger_source_selector.addItems(self.channel_names)
        self.trigger_source_selector.setFixedWidth(60)
        self.trigger_source_selector.currentIndexChanged.connect(self.set_trigger_source)
        trigger_controls.addWidget(self.trigger_source_selector)
        
        # Trigger edge
        trigger_controls.addWidget(QLabel("Edge:"))
        self.global_edge_selector = QComboBox(self)
        self.global_edge_selector.addItems(['↑', '↓'])
        self.global_edge_selector.setFixedWidth(45)
        self.global_edge_selector.currentTextChanged.connect(self.set_global_trigger_edge)
        trigger_controls.addWidget(self.global_edge_selector)
        
        # Trigger mode
        trigger_controls.addWidget(QLabel("Mode:"))
        self.global_mode_selector = QComboBox(self)
        self.global_mode_selector.addItems(['Auto', 'Normal'])
        self.global_mode_selector.setFixedWidth(70)
        self.global_mode_selector.currentTextChanged.connect(self.set_global_trigger_mode)
        trigger_controls.addWidget(self.global_mode_selector)
        
        # Trigger level dial
        trigger_level_container = QWidget()
        trigger_level_layout = QVBoxLayout(trigger_level_container)
        trigger_level_layout.setContentsMargins(0, 0, 0, 0)
        trigger_level_layout.setSpacing(2)
        
        level_label = QLabel("Level")
        level_label.setAlignment(Qt.AlignCenter)
        level_label.setStyleSheet("font-size: 10px;")
        trigger_level_layout.addWidget(level_label)
        
        self.global_trigger_level_dial = QDial(self)
        self.global_trigger_level_dial.setMinimum(-100)
        self.global_trigger_level_dial.setMaximum(100)
        self.global_trigger_level_dial.setValue(0)
        self.global_trigger_level_dial.setNotchesVisible(True)
        self.global_trigger_level_dial.setFixedSize(50, 50)
        self.global_trigger_level_dial.valueChanged.connect(self.set_global_trigger_level)
        trigger_level_layout.addWidget(self.global_trigger_level_dial)
        trigger_controls.addWidget(trigger_level_container)
        trigger_layout.addLayout(trigger_controls)
        common_layout.addWidget(trigger_container)
        
        common_layout.addStretch()
        common_widget.setMaximumHeight(120)
        return common_widget

    def setup_plots_and_controls(self):
        """Set up a single shared plot for all channels (left), with all controls stacked vertically on the right."""
        self.plots = []  # Only the shared plot
        self.plot_lines = []  # One line per channel
        self.plot_data = [np.zeros(self.data_size // 2) for _ in range(self.num_channels)]
        self.channel_groups = []

        # --- Main horizontal layout: plot (left) | controls (right) ---
        main_container = QWidget()
        main_layout = QHBoxLayout(main_container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- Shared Plot for All Channels (left) ---
        shared_plot_container = QWidget()
        shared_plot_layout = QVBoxLayout(shared_plot_container)
        shared_plot_layout.setContentsMargins(0, 0, 0, 0)
        shared_plot_layout.setSpacing(0)        
        self.shared_plot = PlotWidget(self)
        self.shared_plot.setBackground("k")
        self.shared_plot.showGrid(x=True, y=True, alpha=0.7)
        self.shared_plot.setLabel('left', "Voltage (V)")
        self.shared_plot.setLabel('bottom', 'Time (ms)')
        self.shared_plot.setYRange(-5, 5, padding=0.1)
        self.shared_plot.setMouseEnabled(x=True, y=True)
        self.shared_plot.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.shared_plot.setMinimumHeight(200)
        shared_plot_layout.addWidget(self.shared_plot)
        shared_plot_container.setMinimumWidth(400)  # Reduced plot width to give more space to controls
        main_layout.addWidget(shared_plot_container, stretch=1)# Create a PlotDataItem for each channel and add to the shared plot
        self.plot_lines = []
        for idx in range(self.num_channels):
            pen = pg.mkPen(color=self.channel_colors[idx], width=2)
            plot_line = self.shared_plot.plot(np.zeros(self.data_size // 2), pen=pen, name=self.channel_names[idx])
            plot_line.setVisible(self.channel_enabled[idx])
            self.plot_lines.append(plot_line)

        # Create math line and add to the shared plot
        math_pen = pg.mkPen(color=self.math_color, width=2)
        self.math_line = self.shared_plot.plot(np.zeros(self.data_size // 2), pen=math_pen, name="MATH")
        self.math_line.setVisible(False)  # Initially hidden

        # Create cursor lines for each channel
        self.cursor_x_lines = []
        self.cursor_y_lines = []
        for idx in range(self.num_channels):
            # X cursor (vertical line) - dotted line, same color as channel
            x_pen = pg.mkPen(color=self.channel_colors[idx], width=2, style=Qt.DotLine)
            x_line = pg.InfiniteLine(pos=0, angle=90, pen=x_pen, movable=False)
            x_line.setVisible(False)  # Initially hidden
            self.shared_plot.addItem(x_line)
            self.cursor_x_lines.append(x_line)
            
            # Y cursor (horizontal line) - dotted line, same color as channel
            y_pen = pg.mkPen(color=self.channel_colors[idx], width=2, style=Qt.DotLine)
            y_line = pg.InfiniteLine(pos=0, angle=0, pen=y_pen, movable=False)
            y_line.setVisible(False)  # Initially hidden
            self.shared_plot.addItem(y_line)
            self.cursor_y_lines.append(y_line)

        # Connect mouse events for cursor dragging
        self.shared_plot.scene().sigMouseClicked.connect(self.on_plot_clicked)
        self.shared_plot.scene().sigMouseMoved.connect(self.on_plot_mouse_moved)        # --- Controls (right) ---
        controls_container = QWidget()
        controls_layout = QVBoxLayout(controls_container)
        controls_layout.setContentsMargins(18, 12, 18, 12)  # More margin for text visibility
        controls_layout.setSpacing(15)  # Increased spacing between controls for better visibility
        controls_container.setFixedWidth(680)  # Increased width for better control panel visibility

        # Add common controls (Time Base and Trigger) at the top
        common_controls = self.create_common_controls()
        controls_layout.addWidget(common_controls)

        # Add channel controls (CH1-CH4)
        for idx in range(self.num_channels):
            channel_controls = self.create_channel_controls(idx)
            channel_controls.setMinimumHeight(100)  # Slightly increased height for better spacing
            controls_layout.addWidget(channel_controls)

        # Math channel controls (no separate plot)
        math_controls = self.create_math_controls()
        math_controls.setMinimumHeight(140)  # Increased height for better spacing
        controls_layout.addWidget(math_controls)
          # Add stretch to use remaining space
        controls_layout.addStretch()

        main_layout.addWidget(controls_container, stretch=1)
        self.main_splitter.addWidget(main_container)
    def create_channel_controls(self, channel_idx):
        """Create controls for a single channel."""
        controls = QWidget()
        controls.setFixedWidth(640)  # Increased width to match the new container width
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(4, 4, 4, 4)
        controls_layout.setSpacing(4)
          # Top row: Channel toggle and buttons
        top_row = QHBoxLayout()
        top_row.setSpacing(2)
        
        # Channel toggle with color indicator
        channel_container = QWidget()
        channel_layout = QHBoxLayout(channel_container)
        channel_layout.setContentsMargins(0, 0, 0, 0)
        channel_layout.setSpacing(4)
        
        # Color indicator box
        color_indicator = QLabel()
        color_indicator.setFixedSize(12, 12)
        color_indicator.setStyleSheet(f"""
            background-color: {self.channel_colors[channel_idx]};
            border: 1px solid #333;
            border-radius: 2px;
        """)
        channel_layout.addWidget(color_indicator)
          # Channel toggle
        toggle = QCheckBox(f"{self.channel_names[channel_idx]}")
        toggle.setChecked(True)
        toggle.stateChanged.connect(lambda state, idx=channel_idx: self.toggle_channel(idx, state))
        toggle.setStyleSheet("font-weight: bold;")
        channel_layout.addWidget(toggle)
        
        top_row.addWidget(channel_container)
          # Button container - simplified without individual trigger controls
        button_container = QWidget()
        button_layout = QHBoxLayout(button_container)
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(2)
        
        # Run/Stop button
        run_stop_btn = QPushButton("Stop", self)
        run_stop_btn.setFixedSize(50, 25)
        run_stop_btn.setCheckable(True)
        run_stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 2px;
                font-weight: bold;
            }
            QPushButton:checked {
                background-color: #f44336;
            }
        """)
        run_stop_btn.clicked.connect(lambda checked, idx=channel_idx, btn=run_stop_btn: 
                                   self.toggle_run_stop(idx, checked, btn))
        button_layout.addWidget(run_stop_btn)        # Reset Position button
        reset_btn = QPushButton("Reset", self)
        reset_btn.setFixedSize(50, 25)
        reset_btn.clicked.connect(lambda _, idx=channel_idx: self.reset_position(idx))
        button_layout.addWidget(reset_btn)
        
        # X Cursor button
        x_cursor_toggle = QPushButton("X1" if channel_idx == 0 else f"X{channel_idx+1}", self)
        x_cursor_toggle.setFixedSize(35, 25)
        x_cursor_toggle.setCheckable(True)
        x_cursor_toggle.setStyleSheet("""
            QPushButton {
                background-color: #666;
                color: white;
                border: none;
                border-radius: 3px;
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton:checked {
                background-color: #4CAF50;
            }
        """)
        x_cursor_toggle.clicked.connect(lambda checked, idx=channel_idx: self.toggle_x_cursor(idx, checked))
        button_layout.addWidget(x_cursor_toggle)
        
        # Y Cursor button  
        y_cursor_toggle = QPushButton("Y1" if channel_idx == 0 else f"Y{channel_idx+1}", self)
        y_cursor_toggle.setFixedSize(35, 25)
        y_cursor_toggle.setCheckable(True)
        y_cursor_toggle.setStyleSheet("""
            QPushButton {
                background-color: #666;
                color: white;
                border: none;
                border-radius: 3px;
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton:checked {
                background-color: #4CAF50;
            }
        """)
        y_cursor_toggle.clicked.connect(lambda checked, idx=channel_idx: self.toggle_y_cursor(idx, checked))
        button_layout.addWidget(y_cursor_toggle)
        
        top_row.addWidget(button_container)
        controls_layout.addLayout(top_row)
          # Main controls grid (dials and measurements) - removed T/div and trigger level
        main_grid = QGridLayout()
        main_grid.setSpacing(4)
        
        # Left side: Control dials
        # V/div dial and label
        vdiv_label = QLabel(self.format_voltage_division(self.voltage_divisions[self.default_vdiv_index]), self)
        vdiv_label.setAlignment(Qt.AlignCenter)
        main_grid.addWidget(vdiv_label, 0, 0)
        
        vdiv_dial = QDial(self)
        vdiv_dial.setMinimum(0)
        vdiv_dial.setMaximum(len(self.voltage_divisions) - 1)
        vdiv_dial.setValue(self.default_vdiv_index)
        vdiv_dial.setNotchesVisible(True)
        vdiv_dial.setFixedSize(60, 60)
        vdiv_dial.valueChanged.connect(lambda val, idx=channel_idx, lbl=vdiv_label: 
                                     self.set_vdiv(idx, val, lbl))
        main_grid.addWidget(vdiv_dial, 1, 0)
        
        # Position controls
        # X Position
        xpos_label = QLabel("X Pos", self)
        xpos_label.setAlignment(Qt.AlignCenter)
        main_grid.addWidget(xpos_label, 0, 1)
        
        xpos_dial = InfiniteKnob(self)
        xpos_dial.setFixedSize(60, 60)
        xpos_dial.valueChanged.connect(lambda val, idx=channel_idx: self.update_xpos(idx, xpos_dial))
        main_grid.addWidget(xpos_dial, 1, 1)
        
        # Y Position
        ypos_label = QLabel("Y Pos", self)
        ypos_label.setAlignment(Qt.AlignCenter)
        main_grid.addWidget(ypos_label, 0, 2)
        
        ypos_dial = InfiniteKnob(self)
        ypos_dial.setFixedSize(60, 60)        
        ypos_dial.valueChanged.connect(lambda val, idx=channel_idx: self.update_ypos(idx, ypos_dial))
        main_grid.addWidget(ypos_dial, 1, 2)
        
        controls_layout.addLayout(main_grid)
        
        # Cursor values display row
        cursor_row = QHBoxLayout()
        cursor_row.setSpacing(8)
        
        # Add label for clarity
        cursor_label = QLabel("Cursor:", self)
        cursor_label.setStyleSheet("font-weight: bold; color: #aaa;")
        cursor_row.addWidget(cursor_label)
        
        # Cursor value displays
        x_cursor_value = QLabel("X: ---", self)
        x_cursor_value.setStyleSheet("font-size: 9px; color: #aaa; min-width: 80px;")
        cursor_row.addWidget(x_cursor_value)
        
        y_cursor_value = QLabel("Y: ---", self)
        y_cursor_value.setStyleSheet("font-size: 9px; color: #aaa; min-width: 80px;")
        cursor_row.addWidget(y_cursor_value)
        cursor_row.addStretch()  # Push cursor values to the left
        controls_layout.addLayout(cursor_row)        
        # Update channel_groups tuple - only include actual controls (removed measurement displays)
        self.channel_groups.append((toggle, vdiv_label, vdiv_dial, 
                                  xpos_dial, ypos_dial, run_stop_btn,
                                  x_cursor_toggle, y_cursor_toggle, x_cursor_value, y_cursor_value))
        
        return controls
    def create_math_controls(self):
        """Create math controls widget."""
        controls = QWidget()
        controls.setFixedWidth(640)  # Increased width to match other controls
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(4, 4, 4, 4)
        controls_layout.setSpacing(4)
        
        # Top row: Math toggle and operation controls
        top_row = QHBoxLayout()
        top_row.setSpacing(2)
          # Math Enable with matching style
        self.math_toggle = QCheckBox("MATH")
        self.math_toggle.setChecked(False)
        self.math_toggle.stateChanged.connect(self.toggle_math)
        self.math_toggle.setStyleSheet(f"color: {self.math_color}; font-weight: bold;")
        top_row.addWidget(self.math_toggle)
        
        # Operation controls container
        op_container = QWidget()
        op_layout = QHBoxLayout(op_container)
        op_layout.setContentsMargins(0, 0, 0, 0)
        op_layout.setSpacing(2)
        
        # Operation selector with matching size
        op_layout.addWidget(QLabel("Op:"))
        self.math_op_selector = QComboBox()
        self.math_op_selector.addItems(["+", "-", "*", "/"])
        self.math_op_selector.currentTextChanged.connect(self.update_math)
        self.math_op_selector.setFixedWidth(50)
        op_layout.addWidget(self.math_op_selector)
        
        # Source selectors with matching size
        op_layout.addWidget(QLabel("Src1:"))
        self.source1_selector = QComboBox()
        self.source1_selector.addItems(self.channel_names)
        self.source1_selector.currentIndexChanged.connect(self.update_math)
        self.source1_selector.setFixedWidth(60)
        op_layout.addWidget(self.source1_selector)
        
        op_layout.addWidget(QLabel("Src2:"))
        self.source2_selector = QComboBox()
        self.source2_selector.addItems(self.channel_names)
        self.source2_selector.setCurrentIndex(1)
        self.source2_selector.currentIndexChanged.connect(self.update_math)
        self.source2_selector.setFixedWidth(60)
        op_layout.addWidget(self.source2_selector)
        
        top_row.addWidget(op_container)
        controls_layout.addLayout(top_row)
          # Main controls grid (similar to channel controls)
        main_grid = QGridLayout()
        main_grid.setSpacing(4)
        
        # Position control
        pos_label = QLabel("Position", self)
        pos_label.setAlignment(Qt.AlignCenter)
        main_grid.addWidget(pos_label, 0, 0)
        
        pos_dial = InfiniteKnob(self)
        pos_dial.setFixedSize(60, 60)
        pos_dial.valueChanged.connect(lambda val: self.update_math_position(pos_dial))
        main_grid.addWidget(pos_dial, 1, 0)
        
        # Measurements display (matching channel layout)
        measurements_container = QWidget()
        measurements_layout = QGridLayout(measurements_container)
        measurements_layout.setSpacing(2)
        measurements_layout.setContentsMargins(5, 0, 0, 0)# Create measurement labels with matching style
        max_label = QLabel("Max:", self)
        self.math_max_value = QLabel("0.0 V", self)
        self.math_max_value.setMinimumWidth(90)
        self.math_max_value.setStyleSheet("color: black;")
        measurements_layout.addWidget(max_label, 0, 0)
        measurements_layout.addWidget(self.math_max_value, 0, 1)
        
        min_label = QLabel("Min:", self)
        self.math_min_value = QLabel("0.0 V", self)
        self.math_min_value.setMinimumWidth(90)
        self.math_min_value.setStyleSheet("color: black;")
        measurements_layout.addWidget(min_label, 1, 0)
        measurements_layout.addWidget(self.math_min_value, 1, 1)
        
        pp_label = QLabel("Vpp:", self)
        self.math_pp_value = QLabel("0.0 V", self)
        self.math_pp_value.setMinimumWidth(90)
        self.math_pp_value.setStyleSheet("color: black;")
        measurements_layout.addWidget(pp_label, 2, 0)
        measurements_layout.addWidget(self.math_pp_value, 2, 1)
        
        rms_label = QLabel("RMS:", self)
        self.math_rms_value = QLabel("0.0 V", self)
        self.math_rms_value.setMinimumWidth(90)
        self.math_rms_value.setStyleSheet("color: black;")
        measurements_layout.addWidget(rms_label, 3, 0)
        measurements_layout.addWidget(self.math_rms_value, 3, 1)
        
        main_grid.addWidget(measurements_container, 0, 1, 2, 1)  # Span 2 rows
        
        controls_layout.addLayout(main_grid)
        
        return controls

    def toggle_channel(self, idx, state):
        self.channel_enabled[idx] = bool(state)
        self.plot_lines[idx].setVisible(bool(state))

    def set_vdiv(self, idx, value, label):
        """Set voltage/div for a channel."""
        vdiv = self.voltage_divisions[value]
        self.channel_vdiv[idx] = vdiv
        label.setText(self.format_voltage_division(vdiv))
        
        # Update Y-axis range to show 8 divisions (±4 divisions from center)
        self.plots[idx].setYRange(-4*vdiv, 4*vdiv, padding=0.1)
        
        # Update Y axis label based on current volt/div
        if vdiv < 1:
            self.plots[idx].setLabel('left', f"{self.channel_names[idx]} (mV)")
        else:
            self.plots[idx].setLabel('left', f"{self.channel_names[idx]} (V)")

    def set_tdiv(self, channel_idx, value, label):
        """Set time/div for individual channel."""
        tdiv = self.time_divisions[value]
        self.channel_tdiv[channel_idx] = tdiv
        label.setText(self.format_time_division(tdiv))
        
        # Calculate time range based on data size and sampling rate
        time_range = len(self.plot_data[channel_idx]) / self.sampling_rate
        # Set X range to show 10 divisions
        self.plots[channel_idx].setXRange(0, tdiv * 10, padding=0)
        
        # Update X axis label based on current time/div
        if tdiv < 1e-6:
            self.plots[channel_idx].setLabel('bottom', 'Time (ns)')
        elif tdiv < 1e-3:
            self.plots[channel_idx].setLabel('bottom', 'Time (µs)')
        elif tdiv < 1:
            self.plots[channel_idx].setLabel('bottom', 'Time (ms)')
        else:
            self.plots[channel_idx].setLabel('bottom', 'Time (s)')

    def update_xpos(self, channel_idx, dial):
        """Update X position based on infinite knob rotation."""
        self.channel_xpos[channel_idx] = dial.get_accumulated_value()
        # Force plot update even if channel is stopped
        if self.channel_enabled[channel_idx]:
            display_data = (self.channel_last_data[channel_idx] 
                          if not self.channel_running[channel_idx] and self.channel_last_data[channel_idx] is not None 
                          else self.plot_data[channel_idx])
              
            plot_data_adjusted = display_data.copy()
            plot_data_adjusted += self.channel_ypos[channel_idx]
            x_offset = int(self.channel_xpos[channel_idx] * len(display_data))
            plot_data_adjusted = np.roll(plot_data_adjusted, x_offset)
            self.plot_lines[channel_idx].setData(plot_data_adjusted)

    def update_ypos(self, channel_idx, dial):
        """Update Y position based on infinite knob rotation."""
        self.channel_ypos[channel_idx] = dial.get_accumulated_value()
        # Force plot update even if channel is stopped
        if self.channel_enabled[channel_idx]:
            display_data = (self.channel_last_data[channel_idx] 
                          if not self.channel_running[channel_idx] and self.channel_last_data[channel_idx] is not None 
                          else self.plot_data[channel_idx])
              
            plot_data_adjusted = display_data.copy()
            plot_data_adjusted += self.channel_ypos[channel_idx]            
            x_offset = int(self.channel_xpos[channel_idx] * len(display_data))
            plot_data_adjusted = np.roll(plot_data_adjusted, x_offset)
            self.plot_lines[channel_idx].setData(plot_data_adjusted)    
    def reset_position(self, channel_idx):
        """Reset both X and Y positions to center for a channel."""
        toggle, vdiv_label, vdiv_dial, xpos_dial, ypos_dial, run_stop_btn, x_cursor_toggle, y_cursor_toggle, x_cursor_value, y_cursor_value = self.channel_groups[channel_idx]
        xpos_dial.reset_accumulated_value()
        ypos_dial.reset_accumulated_value()
        self.channel_xpos[channel_idx] = 0.0
        self.channel_ypos[channel_idx] = 0.0
        self.update_plot()

    def update_plot(self):
        """Update the plot with new data."""
        if self.serial_port and self.serial_port.is_open:
            try:
                bytes_to_read = self.serial_port.in_waiting
                if bytes_to_read > 0:                    
                    data = self.serial_port.read(bytes_to_read)
                    if self.leftover_byte:
                        data = self.leftover_byte + data
                        self.leftover_byte = b''
                    
                    # Use configuration variables instead of UI selectors
                    is_16bit = self.bit_depth == "16-bit"
                    if is_16bit and len(data) % 2 != 0:
                        self.leftover_byte = data[-1:]
                        data = data[:-1]
                    
                    format_type = self.data_format
                    endian_type = self.endianness
                    
                    if is_16bit:
                        new_samples = np.frombuffer(data, dtype=np.uint16)
                        if endian_type == "Big Endian":
                            new_samples = new_samples.byteswap()
                        if format_type == "2's Complement":
                            new_samples = new_samples.view(np.int16)
                            data_volts = (new_samples.astype(np.float64) / 32768) * 0.6
                        else:
                            data_volts = (new_samples.astype(np.float64) / 65535) * 1.2
                    else:
                        new_samples = np.frombuffer(data, dtype=np.uint8)
                        if format_type == "2's Complement":
                            new_samples = np.where(new_samples >= 128, new_samples - 256, new_samples)
                        data_volts = (new_samples / 255) * 1.2
                        if format_type == "Offset Binary":
                            data_volts = data_volts - 0.6
                    n = len(data_volts)
                    max_len = len(self.plot_data[0])
                    if n > 0:
                        for i in range(self.num_channels):
                            if not self.channel_running[i]:
                                continue
                            self.trigger_buffer[i].extend(data_volts.tolist())                            # Check for global trigger instead of individual channel trigger
                            if self.global_trigger_enabled and i == self.global_trigger_channel and len(self.trigger_buffer[i]) >= max_len:
                                trigger_data = np.array(self.trigger_buffer[i][-max_len:])
                                if self.check_global_trigger_condition(trigger_data):
                                    self.plot_data[i] = trigger_data
                                    self.trigger_buffer[i] = []
                                elif len(self.trigger_buffer[i]) > max_len * 2:
                                    self.trigger_buffer[i] = self.trigger_buffer[i][-max_len:]
                            elif n >= max_len:
                                self.plot_data[i] = data_volts[-max_len:]
                            else:
                                self.plot_data[i] = np.roll(self.plot_data[i], -n)
                                self.plot_data[i][-n:] = data_volts[-n:]
                            if self.channel_enabled[i]:
                                display_data = (self.channel_last_data[i] 
                                              if not self.channel_running[i] and self.channel_last_data[i] is not None 
                                              else self.plot_data[i])
                                if self.channel_running[i]:
                                    freq = self.calculate_frequency(display_data)
                                    self.channel_frequencies[i] = freq                                # Measurement displays are now handled by universal measurement system
                                # No need to update individual channel measurement displays
                                plot_data_adjusted = display_data.copy()
                                if self.channel_vdiv[i] < 1:
                                    plot_data_adjusted *= 1000
                                plot_data_adjusted += self.channel_ypos[i]
                                x_offset = int(self.channel_xpos[i] * len(display_data))
                                plot_data_adjusted = np.roll(plot_data_adjusted, x_offset)
                                time_base = np.linspace(0, len(plot_data_adjusted) / self.sampling_rate, 
                                                      len(plot_data_adjusted))
                                if self.global_tdiv < 1e-6:
                                    time_base *= 1e9
                                elif self.global_tdiv < 1e-3:
                                    time_base *= 1e6
                                elif self.global_tdiv < 1:
                                    time_base *= 1e3
                                self.plot_lines[i].setData(time_base, plot_data_adjusted)
                            else:
                                self.plot_lines[i].setData([], [])
                        if self.math_enabled:
                            self.update_math()
            except Exception as e:
                print(f"Serial error: {e}")    
    def refresh_com_ports(self):
        """Legacy method - COM port management is now handled automatically via JSON configuration."""
        print("COM port management is handled automatically via JSON configuration")
        return    
    def select_com_port(self):
        """Legacy method - COM port connection is now handled automatically via JSON configuration."""
        print("COM port connection is handled automatically via JSON configuration")
        return    
    def toggle_endian_selector(self):
        """Legacy method - endianness is now configured via JSON configuration."""
        print("Endianness configuration is handled automatically via JSON configuration")
        return

    def update_graph_color(self):
        """Update the plot's color scheme."""
        color_schemes = {
            "Red and Black": ("r", "k"),
            "White and Blue": ("w", "b"),
            "Blue and Black": ("b", "k")
        }
        colors = color_schemes[self.color_selector.currentText()]
        self.plot_widget.setBackground(colors[1])
        self.plot_line.setPen(pg.mkPen(color=colors[0], width=2))

    def toggle_capture(self):
        """Start or stop capturing data."""
        self.is_capturing = not self.is_capturing
        self.capture_button.setText("Stop Capturing" if self.is_capturing else "Capture Data")

        if self.is_capturing:
            with open("CaptureData.bin", "wb") as f, open("ASCIIdatafile.txt", "w") as ascii_file:
                f.truncate()
                ascii_file.truncate()

    def pause_plotting(self):
        if (self.is_paused==True):
            self.is_paused = False
        else:
            self.is_paused = True      
    def set_sampling_rate(self):
        """Legacy method - sampling rate is now configured via JSON configuration."""
        print(f"Sampling rate is configured via JSON: {self.sampling_rate} Hz")
        
        # Clear all cached/calculated data that depends on sampling rate
        if hasattr(self, 'last_freq_str'):
            delattr(self, 'last_freq_str')
        
        # Reset channel frequencies 
        self.channel_frequencies = [0.0] * self.num_channels
        
        # Clear serial buffer and leftover bytes
        self.leftover_byte = b''
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.reset_input_buffer()
        
        # Clear data buffers to force fresh data collection
        for i in range(self.num_channels):
            self.plot_data[i] = np.zeros_like(self.plot_data[i])
            self.channel_last_data[i] = None
            self.trigger_buffer[i] = []
        
        # Update global time/div settings to reflect the new sampling rate
        self.set_global_tdiv(self.global_tdiv_dial.value())
          # Force update of all individual channel plots with current V/div settings
        for i in range(self.num_channels):
            # Get the current channel controls (updated for new structure without measurement displays)
            toggle, vdiv_label, vdiv_dial, xpos_dial, ypos_dial, run_stop_btn, x_cursor_toggle, y_cursor_toggle, x_cursor_value, y_cursor_value = self.channel_groups[i]
            # Force update each channel's voltage scale (which will refresh the display)
            self.set_vdiv(i, vdiv_dial.value(), vdiv_label)
        
        # Force update of shared plot time range
        if hasattr(self, 'shared_plot'):
            self.shared_plot.setXRange(0, self.global_tdiv * 10, padding=0)
            
        # Update math channel if enabled
        if self.math_enabled:
            self.update_math()
            
        print(f"Sampling rate update complete - all time calculations refreshed")






    def show_fft(self):
        """Perform FFT, process binary file, and display the spectrum."""
        try:
            # Check and remove old files
            if os.path.exists("CopyCaptureData.bin"):
                os.remove("CopyCaptureData.bin")
            if os.path.exists("CapturedAudio.wav"):
                os.remove("CapturedAudio.wav")            # Read data from CaptureData.bin
            with open("CaptureData.bin", "rb") as bin_file:
                raw_data = bin_file.read()

            # Get settings from configuration variables instead of combo boxes
            is_16bit = self.bit_depth == "16-bit"
            encoding = self.data_format  # e.g., "Offset Binary" or "2's Complement"

            # Interpret data based on bit-depth
            dtype = np.uint16 if is_16bit else np.uint8
            data = np.frombuffer(raw_data, dtype=dtype)

            # Apply encoding adjustments
            if encoding == "Offset Binary":
                data = data
            elif encoding == "2's Complement" and not is_16bit:
                data = np.where(data > 127, data , data)
            elif encoding == "2's Complement" and is_16bit:
                data = np.where(data > 32767, data, data)
            else:
                data=data

            # Add an audio chunk
            chunk_size = 1024
            audio_chunk = np.zeros(chunk_size, dtype=dtype)  # Silent chunk to append
            modified_data = np.concatenate((data, audio_chunk))

            # Save modified data as a .wav file
            with wave.open("CapturedAudio.wav", "w") as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2 if is_16bit else 1)  # 16-bit or 8-bit
                wav_file.setframerate(self.sampling_rate)
                wav_file.writeframes(modified_data.tobytes())

            # Copy the binary data to CopyCaptureData.bin
            with open("CopyCaptureData.bin", "wb") as copy_file:
                copy_file.write(raw_data)

            # Perform FFT
            fft_len = 4096
            window = hann(fft_len)
            spectrum = np.abs(np.fft.fft(data[:fft_len] * window))[:fft_len // 2]
            freq = np.fft.fftfreq(fft_len, d=1 / self.sampling_rate)[:fft_len // 2]

            # Show FFT spectrum in a new window
            self.fft_window = FFTWindow(freq, spectrum)
            self.fft_window.show()

        except Exception as e:
            print(f"FFT Error: {e}")


    def open_file(self):
        """Open a binary data file and display its content."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Open File", "", "Binary Files (*.bin)")
        if file_path:
            with open(file_path, "rb") as f:
                data = np.frombuffer(f.read(), dtype=np.uint8)
            self.plot_data = data[:len(self.plot_data)] / 255.0
            self.plot_line.setData(self.plot_data)


    def update_timer_interval(self):
        """Update the timer interval from the input and refresh the plot and scale."""
        try:
            new_interval = int(self.interval_input.text())
            if new_interval > 0:
                self.timer_interval = new_interval
                self.timer.setInterval(self.timer_interval)
                print(f"Timer interval updated to {self.timer_interval} ms")
            
                # Refresh the plot and scale after the update
                print (self.buffer)
                self.buffer = bytearray(self.data_size)  # Re-initialize the buffer
                print (self.buffer)
                self.refresh_plot()
            else:
                print("Interval must be greater than 0")
        except ValueError:
            print("Invalid input for interval. Please enter a positive integer.")

    def refresh_plot(self):
        """Refresh the plot data and scale based on the new interval."""
        # Clear current plot data
        self.plot_data = np.zeros(self.data_size // 2)
        self.plot_line.setData(self.plot_data)

        # Scale the x-axis to reflect the new sampling rate
        self.update_axis_scale()

    def update_axis_scale(self):
        """Update the x-axis scale based on the new sampling rate."""
        # Recalculate x-axis range based on the current sampling rate
        time_interval = self.timer_interval / 1000.0  # Convert to seconds
        samples_per_interval = int(self.sampling_rate * time_interval)        # Update x-axis limits and scale
        self.plot_widget.setXRange(0, samples_per_interval, padding=0)
        self.plot_widget.setLabel('left', 'Amplitude (V)')
        self.plot_widget.setLabel('bottom', 'Time (s)')

    def toggle_math(self, state):
        """Toggle math channel visibility and update the display."""
        self.math_enabled = bool(state)
        self.math_line.setVisible(self.math_enabled)  # Show/hide math line in main plot
        if self.math_enabled:
            self.math_operation = self.math_op_selector.currentText()
            self.math_source1 = self.source1_selector.currentIndex()
            self.math_source2 = self.source2_selector.currentIndex()
            self.update_math()
        else:
            # Clear math measurements when disabled
            self.math_max_value.setText("0.0 V")
            self.math_min_value.setText("0.0 V")
            self.math_pp_value.setText("0.0 V")
            self.math_rms_value.setText("0.0 V")
    
    def update_math(self):
        """Update math channel calculation and display."""
        if not self.math_enabled:
            return
            
        # Update operation and sources
        self.math_operation = self.math_op_selector.currentText()
        self.math_source1 = self.source1_selector.currentIndex()
        self.math_source2 = self.source2_selector.currentIndex()
            
        # Get source data
        data1 = self.plot_data[self.math_source1].copy()  # Make copies to prevent modifying originals
        data2 = self.plot_data[self.math_source2].copy()
        
        # Scale data according to their voltage divisions
        data1 = data1 * self.channel_vdiv[self.math_source1]
        data2 = data2 * self.channel_vdiv[self.math_source2]
        
        # Perform math operation
        if self.math_operation == '+':
            result = data1 + data2
        elif self.math_operation == '-':
            result = data1 - data2
        elif self.math_operation == '*':
            result = data1 * data2        
        elif self.math_operation == '/':
            # Avoid division by zero
            result = np.divide(data1, data2, out=np.zeros_like(data1), where=data2!=0)
            
        # Scale result for display (no voltage division scaling)
        display_result = result.copy()
        
        # Apply vertical position offset
        display_result += self.math_position
        
        # Create time base for math line (same as channels)
        time_base = np.linspace(0, len(display_result) / self.sampling_rate, len(display_result))
        if self.global_tdiv < 1e-6:
            time_base *= 1e9  # ns
        elif self.global_tdiv < 1e-3:
            time_base *= 1e6  # µs
        elif self.global_tdiv < 1:
            time_base *= 1e3  # ms
            
        # Update math line in main shared plot
        self.math_line.setData(time_base, display_result)
        
        # Update math measurements
        if len(result) > 0:
            vmax = np.max(result)
            vmin = np.min(result)
            vpp = vmax - vmin
            vrms = np.sqrt(np.mean(np.square(result)))
            
            self.math_max_value.setText(self.format_voltage(vmax))
            self.math_min_value.setText(self.format_voltage(vmin))
            self.math_pp_value.setText(self.format_voltage(vpp))
            self.math_rms_value.setText(self.format_voltage(vrms))

    def update_math_position(self, dial):
        """Update math channel vertical position."""
        self.math_position = dial.get_accumulated_value()
        if self.math_enabled:
            self.update_math()

    def toggle_run_stop(self, channel_idx, checked, button):
        """Toggle the run/stop state for a channel."""
        self.channel_running[channel_idx] = not checked
        if checked:
            button.setText("Run")
            # Store the current data
            self.channel_last_data[channel_idx] = self.plot_data[channel_idx].copy()
            button.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 4px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #d32f2f;
                }
            """)
        else:
            button.setText("Stop")
            # Clear stored data
            self.channel_last_data[channel_idx] = None
            button.setStyleSheet("""
                QPushButton {
                    background-color: #4CAF50;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 4px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #45a049;
                }
            """)

    def toggle_trigger(self, channel_idx, enabled):
        """Toggle trigger for a channel."""
        self.trigger_enabled[channel_idx] = enabled
        if enabled:
            print(f"Trigger enabled for channel {self.channel_names[channel_idx]}")
        else:
            print(f"Trigger disabled for channel {self.channel_names[channel_idx]}")

    def set_trigger_edge(self, channel_idx, edge):
        """Set trigger edge type for a channel."""
        self.trigger_edge[channel_idx] = edge
        print(f"Trigger edge set to {edge} for channel {self.channel_names[channel_idx]}")

    def set_trigger_mode(self, channel_idx, mode):
        """Set trigger mode for a channel."""
        self.trigger_mode[channel_idx] = mode
        print(f"Trigger mode set to {mode} for channel {self.channel_names[channel_idx]}")

    def set_trigger_level(self, channel_idx, value):
        """Set trigger level for a channel."""
        # Convert from dial value (-100 to 100) to voltage based on current V/div
        vdiv = self.channel_vdiv[channel_idx]
        voltage = (value / 100.0) * (vdiv * 4)  # Allow trigger within ±4 divisions
        
        # Format trigger level display with appropriate units
        if vdiv < 1:
            trigger_str = f"{voltage*1000:.1f} mV"
        else:
            trigger_str = f"{voltage:.3f} V"
            
        self.trigger_level[channel_idx] = voltage
        print(f"Trigger level set to {trigger_str} for channel {self.channel_names[channel_idx]}")

    def check_trigger_condition(self, channel_idx, data):
        """Check if trigger condition is met for a channel."""
        if not self.trigger_enabled[channel_idx]:
            return True

        if len(data) < 2:
            return False

        trigger_level = self.trigger_level[channel_idx]
        
        for i in range(1, len(data)):
            if self.trigger_edge[channel_idx] == 'Rising':
                if data[i-1] <= trigger_level <= data[i]:
                    return True
            else:  # Falling edge
                if data[i-1] >= trigger_level >= data[i]:
                    return True
        
        # In Auto mode, return True if no trigger found after timeout
        return self.trigger_mode[channel_idx] == 'Auto'

    def calculate_frequency(self, data):
        """Calculate frequency using FFT with improved accuracy and error handling."""
        try:
            if len(data) < 4:  # Need minimum samples for meaningful calculation
                return 0.0
            
            # Remove DC offset and normalize
            data_normalized = data - np.mean(data)
            if np.max(np.abs(data_normalized)) > 0:  # Avoid division by zero
                data_normalized = data_normalized / np.max(np.abs(data_normalized))
            
            # Apply Hanning window
            window = np.hanning(len(data_normalized))
            windowed_data = data_normalized * window
            
            # Compute FFT
            fft_result = np.fft.rfft(windowed_data)
            frequencies = np.fft.rfftfreq(len(data), d=1.0/self.sampling_rate)
            
            # Get magnitude spectrum
            magnitude_spectrum = np.abs(fft_result)
            
            # Find the peak frequency, excluding DC (index 0)
            # Use only the first half of the spectrum (up to Nyquist frequency)
            nyquist_idx = len(frequencies) // 2
            peak_idx = np.argmax(magnitude_spectrum[1:nyquist_idx]) + 1
            
            # Check if the peak is significant (above noise floor)
            noise_floor = np.mean(magnitude_spectrum[1:nyquist_idx])
            if magnitude_spectrum[peak_idx] < noise_floor * 3:  # Signal should be at least 3x noise
                return 0.0
            
            return float(frequencies[peak_idx])  # Ensure we return a float
            
        except Exception as e:
            print(f"Frequency calculation error: {e}")
            return 0.0

    def format_frequency(self, freq):
        """Format frequency with appropriate unit prefix and error handling."""
        try:
            if freq <= 0:
                return "0.0 Hz"
                
            # Add hysteresis to prevent unit switching flutter
            if hasattr(self, 'last_freq_str'):
                # If change is less than 10%, keep the same format
                if self.last_freq_str != "0.0 Hz":
                    last_val = float(''.join(c for c in self.last_freq_str if c.isdigit() or c == '.'))
                    last_unit = ''.join(c for c in self.last_freq_str if c.isalpha())
                    
                    # Convert last value to Hz for comparison
                    if 'kHz' in last_unit:
                        last_freq = last_val * 1000
                    elif 'MHz' in last_unit:
                        last_freq = last_val * 1000000
                    else:
                        last_freq = last_val
                        
                    # If change is small, keep same format
                    if abs(freq - last_freq) / last_freq < 0.1:
                        if 'kHz' in last_unit:
                            return f"{freq/1000:.1f} kHz"
                        elif 'MHz' in last_unit:
                            return f"{freq/1000000:.1f} MHz"
                        else:
                            return f"{freq:.1f} Hz"
            
            # Format based on frequency range
            if freq < 1000:
                result = f"{freq:.1f} Hz"
            elif freq < 1000000:
                result = f"{freq/1000:.1f} kHz"
            else:
                result = f"{freq/1000000:.1f} MHz"
            
            self.last_freq_str = result
            return result
            
        except Exception as e:
            print(f"Frequency formatting error: {e}")
            return "0.0 Hz"

    def format_time_division(self, time_value):
        """Format time division value with appropriate unit prefix."""
        if time_value < 1e-6:
            return f"{time_value*1e9:.3f} ns/div"  # Show 3 decimal places
        elif time_value < 1e-3:
            return f"{time_value*1e6:.3f} µs/div"
        elif time_value < 1:
            return f"{time_value*1e3:.3f} ms/div"
        else:
            return f"{time_value:.3f} s/div"

    def format_voltage_division(self, voltage_value):
        """Format voltage division value with appropriate unit prefix."""
        if voltage_value < 1:
            return f"{voltage_value*1000:.3f} mV/div"  # Show 3 decimal places for mV
        else:
            return f"{voltage_value:.3f} V/div"  # Show 3 decimal places for V

    def format_voltage(self, voltage):
        """Format voltage value with appropriate unit prefix."""
        abs_voltage = abs(voltage)
        if abs_voltage < 0.001:
            return f"{voltage*1e6:.1f} µV"
        elif abs_voltage < 1:
            return f"{voltage*1000:.1f} mV"
        else:
            return f"{voltage:.3f} V"    
    def check_com_ports(self):
        """Check for changes in available COM ports and maintain configured port connection."""
        try:
            # Get current list of ports
            current_ports = set(port.device for port in serial.tools.list_ports.comports())
            
            # If ports have changed
            if current_ports != self.current_ports:
                # Check if our configured port is still available
                if (self.configured_port and 
                    self.configured_port != "Select COM Port" and 
                    self.configured_port in current_ports):
                    
                    # If configured port is available but we're not connected, try to connect
                    if not (self.serial_port and self.serial_port.is_open):
                        print(f"Configured port {self.configured_port} detected, attempting connection...")
                        self.connect_to_port(self.configured_port)
                        
                elif (self.configured_port and 
                      self.configured_port != "Select COM Port" and 
                      self.configured_port not in current_ports):
                    
                    # If configured port is no longer available and we were connected, close connection
                    if self.serial_port and self.serial_port.is_open:
                        try:
                            self.serial_port.close()
                        except:
                            pass
                        self.serial_port = None
                        print(f"Lost connection to configured port {self.configured_port}")
                
                # Update stored ports
                self.current_ports = current_ports
        except Exception as e:
            print(f"Error checking COM ports: {e}")

    def set_global_tdiv(self, value):
        """Set global time/div for all channels."""
        self.global_tdiv = self.time_divisions[value]
        self.global_tdiv_label.setText(self.format_time_division(self.global_tdiv))
        
        # Update time scale for the shared plot
        time_range = len(self.plot_data[0]) / self.sampling_rate
        self.shared_plot.setXRange(0, self.global_tdiv * 10, padding=0)
        
        # Update X axis label based on current time/div
        if self.global_tdiv < 1e-6:
            self.shared_plot.setLabel('bottom', 'Time (ns)')
        elif self.global_tdiv < 1e-3:
            self.shared_plot.setLabel('bottom', 'Time (µs)')
        elif self.global_tdiv < 1:
            self.shared_plot.setLabel('bottom', 'Time (ms)')
        else:
            self.shared_plot.setLabel('bottom', 'Time (s)')
        
        print(f"Global T/div set to {self.format_time_division(self.global_tdiv)}")

    def toggle_global_trigger(self, checked):
        """Toggle global trigger on/off."""
        self.global_trigger_enabled = checked
        if checked:
            self.global_trigger_btn.setText("ON")
            print(f"Global trigger enabled on {self.channel_names[self.global_trigger_channel]}")
        else:
            self.global_trigger_btn.setText("OFF")
            print("Global trigger disabled")

    def set_trigger_source(self, channel_index):
        """Set which channel to use for triggering."""
        self.global_trigger_channel = channel_index
        print(f"Trigger source set to {self.channel_names[channel_index]}")

    def set_global_trigger_edge(self, edge_text):
        """Set global trigger edge type."""
        self.global_trigger_edge = 'Rising' if edge_text == '↑' else 'Falling'
        print(f"Global trigger edge set to {self.global_trigger_edge}")

    def set_global_trigger_mode(self, mode):
        """Set global trigger mode."""
        self.global_trigger_mode = mode
        print(f"Global trigger mode set to {mode}")

    def set_global_trigger_level(self, value):
        """Set global trigger level."""
        # Convert from dial value (-100 to 100) to voltage based on trigger channel's V/div
        if self.global_trigger_channel < len(self.channel_vdiv):
            vdiv = self.channel_vdiv[self.global_trigger_channel]
            voltage = (value / 100.0) * (vdiv * 4)  # Allow trigger within ±4 divisions
            
            # Format trigger level display with appropriate units
            if vdiv < 1:
                trigger_str = f"{voltage*1000:.1f} mV"
            else:
                trigger_str = f"{voltage:.3f} V"
                
            self.global_trigger_level = voltage
            print(f"Global trigger level set to {trigger_str}")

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
          # In Auto mode, return True if no trigger found after timeout
        return self.global_trigger_mode == 'Auto'

    def toggle_cursor(self, channel_idx, enabled):
        """Toggle cursor for a channel."""
        self.cursor_enabled[channel_idx] = enabled
        
        # Show/hide cursor lines
        self.cursor_x_lines[channel_idx].setVisible(enabled)
        self.cursor_y_lines[channel_idx].setVisible(enabled)
        
        if enabled:
            # Set initial cursor positions to center of plot
            plot_bounds = self.shared_plot.viewRange()
            center_x = (plot_bounds[0][0] + plot_bounds[0][1]) / 2
            center_y = (plot_bounds[1][0] + plot_bounds[1][1]) / 2
            
            self.cursor_x_pos[channel_idx] = center_x
            self.cursor_y_pos[channel_idx] = center_y
            
            self.cursor_x_lines[channel_idx].setPos(center_x)
            self.cursor_y_lines[channel_idx].setPos(center_y)
            
            # Update cursor value displays
            self.update_cursor_values(channel_idx)
            print(f"Cursor enabled for channel {self.channel_names[channel_idx]}")          
        else:            # Clear cursor value displays
            toggle, vdiv_label, vdiv_dial, xpos_dial, ypos_dial, run_stop_btn, x_cursor_toggle, y_cursor_toggle, x_cursor_value, y_cursor_value = self.channel_groups[channel_idx]
            x_cursor_value.setText("X: ---")
            y_cursor_value.setText("Y: ---")            
            print(f"Cursor disabled for channel {self.channel_names[channel_idx]}")    
    def toggle_x_cursor(self, channel_idx, enabled):
        """Toggle X cursor for a channel."""
        self.cursor_x_enabled[channel_idx] = enabled
        
        # Show/hide X cursor line
        self.cursor_x_lines[channel_idx].setVisible(enabled)
        
        if enabled:
            # Set initial X cursor position to center of plot
            plot_bounds = self.shared_plot.viewRange()
            center_x = (plot_bounds[0][0] + plot_bounds[0][1]) / 2
            self.cursor_x_pos[channel_idx] = center_x
            self.cursor_x_lines[channel_idx].setPos(center_x)
            
            # Enable general cursor for this channel if not already enabled
            if not self.cursor_enabled[channel_idx]:
                self.cursor_enabled[channel_idx] = True
            
            self.update_cursor_values(channel_idx)
            print(f"X cursor enabled for channel {self.channel_names[channel_idx]}")
        else:
            # Clear X cursor value display
            toggle, vdiv_label, vdiv_dial, xpos_dial, ypos_dial, run_stop_btn, freq_value, max_value, min_value, pp_value, rms_value, x_cursor_toggle, y_cursor_toggle, x_cursor_value, y_cursor_value = self.channel_groups[channel_idx]
            x_cursor_value.setText("X: ---")
            
            # If both X and Y cursors are disabled, disable general cursor
            if not self.cursor_y_enabled[channel_idx]:
                self.cursor_enabled[channel_idx] = False
            
            print(f"X cursor disabled for channel {self.channel_names[channel_idx]}")    
    def toggle_y_cursor(self, channel_idx, enabled):
        """Toggle Y cursor for a channel."""
        self.cursor_y_enabled[channel_idx] = enabled
        
        # Show/hide Y cursor line
        self.cursor_y_lines[channel_idx].setVisible(enabled)
        
        if enabled:
            # Set initial Y cursor position to center of plot
            plot_bounds = self.shared_plot.viewRange()
            center_y = (plot_bounds[1][0] + plot_bounds[1][1]) / 2
            self.cursor_y_pos[channel_idx] = center_y
            self.cursor_y_lines[channel_idx].setPos(center_y)
            
            # Enable general cursor for this channel if not already enabled
            if not self.cursor_enabled[channel_idx]:
                self.cursor_enabled[channel_idx] = True
            
            self.update_cursor_values(channel_idx)
            print(f"Y cursor enabled for channel {self.channel_names[channel_idx]}")
        else:
            # Clear Y cursor value display
            toggle, vdiv_label, vdiv_dial, xpos_dial, ypos_dial, run_stop_btn, freq_value, max_value, min_value, pp_value, rms_value, x_cursor_toggle, y_cursor_toggle, x_cursor_value, y_cursor_value = self.channel_groups[channel_idx]
            y_cursor_value.setText("Y: ---")
            
            # If both X and Y cursors are disabled, disable general cursor
            if not self.cursor_x_enabled[channel_idx]:
                self.cursor_enabled[channel_idx] = False
            
            print(f"Y cursor disabled for channel {self.channel_names[channel_idx]}")    
    def update_cursor_values(self, channel_idx):
        """Update cursor value displays for a channel."""
        # Get cursor positions
        x_pos = self.cursor_x_pos[channel_idx]
        y_pos = self.cursor_y_pos[channel_idx]
        
        # Get the UI elements
        toggle, vdiv_label, vdiv_dial, xpos_dial, ypos_dial, run_stop_btn, freq_value, max_value, min_value, pp_value, rms_value, x_cursor_toggle, y_cursor_toggle, x_cursor_value, y_cursor_value = self.channel_groups[channel_idx]
        
        # Update X cursor value if X cursor is enabled
        if self.cursor_x_enabled[channel_idx]:
            # Format X cursor value (time) based on global T/div
            if self.global_tdiv < 1e-6:
                x_str = f"X: {x_pos*1e9:.1f} ns"
            elif self.global_tdiv < 1e-3:
                x_str = f"X: {x_pos*1e6:.1f} µs"
            elif self.global_tdiv < 1:
                x_str = f"X: {x_pos*1e3:.1f} ms"
            else:
                x_str = f"X: {x_pos:.3f} s"
            x_cursor_value.setText(x_str)
        else:
            x_cursor_value.setText("X: ---")
        
        # Update Y cursor value if Y cursor is enabled
        if self.cursor_y_enabled[channel_idx]:
            # Format Y cursor value (voltage) based on channel V/div
            vdiv = self.channel_vdiv[channel_idx]
            if vdiv < 1:
                y_str = f"Y: {y_pos*1000:.1f} mV"
            else:
                y_str = f"Y: {y_pos:.3f} V"
            y_cursor_value.setText(y_str)
        else:
            y_cursor_value.setText("Y: ---")

    def on_plot_clicked(self, event):
        """Handle mouse click events on the plot for cursor interaction."""
        if event.button() != 1:  # Only handle left mouse button
            return
            
        # Convert screen coordinates to plot coordinates
        pos = event.scenePos()
        if self.shared_plot.sceneBoundingRect().contains(pos):
            mouse_point = self.shared_plot.plotItem.vb.mapSceneToView(pos)
            x_pos = mouse_point.x()
            y_pos = mouse_point.y()
            
            # Find the closest cursor to the click position
            min_distance = float('inf')
            closest_channel = -1
            closest_cursor_type = None
            for idx in range(self.num_channels):
                # Check if at least one cursor is enabled for this channel
                if not (self.cursor_x_enabled[idx] or self.cursor_y_enabled[idx]):
                    continue
                    
                # Calculate distance to X cursor (vertical line) if X cursor is enabled
                if self.cursor_x_enabled[idx]:
                    x_cursor_pos = self.cursor_x_pos[idx]
                    x_distance = abs(x_pos - x_cursor_pos)
                    
                    # Check if click is within cursor grab range (threshold)
                    threshold = (self.shared_plot.viewRange()[0][1] - self.shared_plot.viewRange()[0][0]) * 0.02  # 2% of plot width
                    
                    if x_distance < threshold and x_distance < min_distance:
                        min_distance = x_distance
                        closest_channel = idx
                        closest_cursor_type = 'x'
                
                # Calculate distance to Y cursor (horizontal line) if Y cursor is enabled
                if self.cursor_y_enabled[idx]:
                    y_cursor_pos = self.cursor_y_pos[idx]
                    y_distance = abs(y_pos - y_cursor_pos)
                    
                    # Check if click is within cursor grab range (threshold)
                    threshold = (self.shared_plot.viewRange()[0][1] - self.shared_plot.viewRange()[0][0]) * 0.02  # 2% of plot width
                    
                    if y_distance < threshold and y_distance < min_distance:
                        min_distance = y_distance
                        closest_channel = idx
                        closest_cursor_type = 'y'
            
            # Start dragging the closest cursor
            if closest_channel >= 0:
                self.cursor_dragging[closest_channel] = True
                self.cursor_drag_type[closest_channel] = closest_cursor_type
                
                # Update cursor position immediately
                if closest_cursor_type == 'x':
                    self.cursor_x_pos[closest_channel] = x_pos
                    self.cursor_x_lines[closest_channel].setPos(x_pos)                
                else:
                    self.cursor_y_pos[closest_channel] = y_pos
                    self.cursor_y_lines[closest_channel].setPos(y_pos)
                
                self.update_cursor_values(closest_channel)

    def on_plot_mouse_moved(self, pos):
        """Handle mouse move events for cursor dragging."""
        # Check if any cursor is being dragged
        for idx in range(self.num_channels):
            if self.cursor_dragging[idx]:
                # Convert screen coordinates to plot coordinates
                if self.shared_plot.sceneBoundingRect().contains(pos):
                    mouse_point = self.shared_plot.plotItem.vb.mapSceneToView(pos)
                    x_pos = mouse_point.x()
                    y_pos = mouse_point.y()
                    
                    # Constrain cursor to visible plot area
                    plot_bounds = self.shared_plot.viewRange()
                    x_pos = max(plot_bounds[0][0], min(plot_bounds[0][1], x_pos))
                    y_pos = max(plot_bounds[1][0], min(plot_bounds[1][1], y_pos))
                    
                    # Update cursor position based on drag type
                    if self.cursor_drag_type[idx] == 'x':
                        self.cursor_x_pos[idx] = x_pos
                        self.cursor_x_lines[idx].setPos(x_pos)
                    elif self.cursor_drag_type[idx] == 'y':
                        self.cursor_y_pos[idx] = y_pos
                        self.cursor_y_lines[idx].setPos(y_pos)
                    
                    self.update_cursor_values(idx)

    def mouseReleaseEvent(self, event):
        """Handle mouse release events to stop cursor dragging."""
        super().mouseReleaseEvent(event)
        
        # Stop all cursor dragging
        for idx in range(self.num_channels):
            self.cursor_dragging[idx] = False
            self.cursor_drag_type[idx] = None

    def load_config(self):
        """Load configuration from JSON file and apply settings."""
        config_file = os.path.join(os.getcwd(),"oscilloscope_config.json") 
        default_config = {
            "com_port": "COM PORT NOT SELECTED",
            "sampling_rate": "9000",
            "bit_depth": "8-bit",
            "data_format": "Offset Binary",
            "endianness": "Little Endian"
        }
        
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    config = json.load(f)
                print(f"Configuration loaded from {config_file}")
            else:
                config = default_config
                print("Using default configuration")
            
            # Apply the configuration
            self.apply_loaded_config(config)
            return config
        except Exception as e:
            print(f"Error loading configuration: {e}")
            self.apply_loaded_config(default_config)
            return default_config

    def apply_loaded_config(self, config):
        """Apply configuration settings directly to the application."""
        try:
            # Set sampling rate
            self.sampling_rate = int(config.get("sampling_rate", "9000"))
            
            # Set bit depth
            self.bit_depth = config.get("bit_depth", "8-bit")
            
            # Set data format
            self.data_format = config.get("data_format", "Offset Binary")
            
            # Set endianness
            self.endianness = config.get("endianness", "Little Endian")
            
            # Try to connect to COM port if specified and available
            com_port = config.get("com_port", "Select COM Port")
            self.configured_port = com_port  # Store the configured port
            if com_port != "Select COM Port":
                self.connect_to_port(com_port)
                # Start monitoring timer for the configured port
                if not hasattr(self, 'port_refresh_timer'):
                    self.port_refresh_timer = QTimer(self)
                    self.port_refresh_timer.timeout.connect(self.check_com_ports)
                self.port_refresh_timer.start(1000)  # Check every second
            else:
                self.serial_port = None
            
            # Update status display
            status_text = f"COM: {com_port}, Rate: {self.sampling_rate}Hz, Depth: {self.bit_depth}, Format: {self.data_format}"
            if hasattr(self, 'config_status_label'):
                self.config_status_label.setText(status_text)
            
            print("Configuration applied successfully")
        except Exception as e:
            print(f"Error applying configuration: {e}")

    def connect_to_port(self, port_name):
        """Connect to the specified COM port."""
        try:
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()
            
            # Check if port is available
            available_ports = [port.device for port in serial.tools.list_ports.comports()]
            if port_name in available_ports:
                self.serial_port = serial.Serial(port_name, baudrate=115200, timeout=0.1)
                print(f"Connected to {port_name}")
            else:
                print(f"Port {port_name} not available")
                self.serial_port = None
        except serial.SerialException as e:
            print(f"Error connecting to {port_name}: {e}")
            self.serial_port = None

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LivePlotter()
    window.show()
    sys.exit(app.exec_())
