"""
OSCILOSCOPEV3 Backend Manager
Extracted from OSCILOSCOPEV3.py to provide robust backend functionality
for the existing frontend interface.

Key Features:
- Real-time serial communication with hardware
- Multi-channel data acquisition and processing
- Global trigger system with configurable parameters
- Math channel operations (+, -, *, /)
- Frequency analysis and measurement calculations
- Configuration management via JSON
"""

import sys
import numpy as np
import serial
import serial.tools.list_ports
import json
import os
import time
import threading
from typing import Dict, List, Optional, Any, Tuple
from PyQt5.QtCore import QTimer, Qt, QObject, pyqtSignal
from scipy.signal.windows import hann


class FileDataReader:
    """
    File data reader for binary oscilloscope data files.
    Handles different data formats, bit depths, and endianness.
    Provides streaming functionality for real-time display simulation.
    """
    
    def __init__(self, file_path, sampling_rate=9000, bit_depth="8-bit", 
                 data_format="Offset Binary", endianness="Little Endian"):
        self.file_path = file_path
        self.sampling_rate = sampling_rate
        self.bit_depth = bit_depth
        self.data_format = data_format
        self.endianness = endianness
        
        self.file_handle = None
        self.file_size = 0
        self.current_position = 0
        self.total_samples = 0
        self.bytes_per_sample = 1 if bit_depth == "8-bit" else 2
        self.is_open = False
        self.loop_mode = True  # Loop file for continuous reading
        
        # Data buffers
        self.data_buffer = np.array([])
        self.buffer_index = 0
        
        self.open_file()
        
    def open_file(self):
        """Open and initialize the binary file for reading."""
        try:
            if not os.path.exists(self.file_path):
                print(f"File not found: {self.file_path}")
                return False
                
            self.file_handle = open(self.file_path, 'rb')
            self.file_size = os.path.getsize(self.file_path)
            self.total_samples = self.file_size // self.bytes_per_sample
            self.current_position = 0
            self.is_open = True
            
            print(f"File opened: {os.path.basename(self.file_path)} "
                  f"({self.file_size} bytes, {self.total_samples} samples)")
            
            # Pre-load entire file for better performance
            self._preload_data()
            return True
            
        except Exception as e:
            print(f"Error opening file {self.file_path}: {e}")
            self.is_open = False
            return False
            
    def _preload_data(self):
        """Pre-load the entire file data for efficient access."""
        try:
            if self.file_handle is None:
                print(f"Error: file_handle is None for {self.file_path}")
                self.data_buffer = np.array([])
                return
            self.file_handle.seek(0)
            raw_data = self.file_handle.read()
            
            if self.bit_depth == "16-bit":
                # Handle 16-bit data
                dtype = '<u2' if self.endianness == "Little Endian" else '>u2'
                self.data_buffer = np.frombuffer(raw_data, dtype=dtype)
            else:
                # Handle 8-bit data
                self.data_buffer = np.frombuffer(raw_data, dtype=np.uint8)
            
            print(f"Pre-loaded {len(self.data_buffer)} samples from file")
            
        except Exception as e:
            print(f"Error pre-loading file data: {e}")
            self.data_buffer = np.array([])
    
    def read_chunk(self, chunk_size=1000):
        """
        Read a chunk of data from the file with proper format conversion.
        Returns data converted to voltage values.
        """
        if not self.is_open or len(self.data_buffer) == 0:
            return np.array([])
            
        try:
            # Calculate how many samples to read
            remaining_samples = len(self.data_buffer) - self.buffer_index
            samples_to_read = min(chunk_size, remaining_samples)
            
            if samples_to_read <= 0:
                if self.loop_mode:
                    # Reset to beginning for continuous loop
                    self.buffer_index = 0
                    samples_to_read = min(chunk_size, len(self.data_buffer))
                else:
                    return np.array([])
            
            # Extract chunk from pre-loaded buffer
            chunk_data = self.data_buffer[self.buffer_index:self.buffer_index + samples_to_read]
            self.buffer_index += samples_to_read
            
            # Convert to voltage values based on configuration
            voltage_data = self._convert_to_voltage(chunk_data)
            
            return voltage_data
            
        except Exception as e:
            print(f"Error reading file chunk: {e}")
            return np.array([])
    
    def _convert_to_voltage(self, raw_data):
        """Convert raw data to voltage values based on configuration."""
        try:
            # Debug: Print raw data info
            print(f"🔍 CONVERSION: bit_depth={self.bit_depth}, data_format={self.data_format}")
            print(f"🔍 CONVERSION: raw_data range: {np.min(raw_data)} to {np.max(raw_data)}, dtype={raw_data.dtype}")
            
            if self.bit_depth == "16-bit":
                # 16-bit data processing
                if self.data_format == "2's Complement":
                    # Convert to signed 16-bit
                    signed_data = raw_data.view(np.int16)
                    voltage_data = (signed_data.astype(np.float64) / 32768) * 0.6
                else:
                    # Unsigned or Offset Binary
                    voltage_data = (raw_data.astype(np.float64) / 65535) * 1.2
                    if self.data_format == "Offset Binary":
                        voltage_data = voltage_data - 0.6
            else:
                # 8-bit data processing
                if self.data_format == "2's Complement":
                    # CRITICAL FIX: Ensure proper 8-bit signed conversion
                    # Convert uint8 values to int8 (signed 8-bit)
                    raw_uint8 = raw_data.astype(np.uint8)  # Ensure uint8
                    
                    # Method 1: Direct conversion to int8
                    signed_data = raw_uint8.astype(np.int8)
                    
                    # Method 2: Manual conversion (alternative approach)
                    # signed_data = np.where(raw_uint8 >= 128, raw_uint8.astype(np.int16) - 256, raw_uint8.astype(np.int16))
                    
                    print(f"🔍 CONVERSION: uint8 range: {np.min(raw_uint8)} to {np.max(raw_uint8)}")
                    print(f"🔍 CONVERSION: int8 range: {np.min(signed_data)} to {np.max(signed_data)}")
                    
                    # Convert to voltage: int8 range is -128 to +127, scale to ±0.6V
                    voltage_data = (signed_data.astype(np.float64) / 127.0) * 0.6
                    print(f"🔍 CONVERSION: voltage_data range: {np.min(voltage_data):.6f} to {np.max(voltage_data):.6f}")
                else:
                    # Unsigned or Offset Binary
                    voltage_data = (raw_data.astype(np.float64) / 255) * 1.2
                    if self.data_format == "Offset Binary":
                        voltage_data = voltage_data - 0.6
                    print(f"🔍 CONVERSION: voltage_data range: {np.min(voltage_data):.6f} to {np.max(voltage_data):.6f}")
            
            return voltage_data
            
        except Exception as e:
            print(f"Error converting data to voltage: {e}")
            return raw_data.astype(np.float64)
    
    def close(self):
        """Close the file and clean up resources."""
        if self.file_handle:
            self.file_handle.close()
            self.file_handle = None
        self.is_open = False
        print(f"File closed: {os.path.basename(self.file_path)}")
    
    def get_file_info(self):
        """Get information about the loaded file."""
        return {
            "file_path": self.file_path,
            "file_size": self.file_size,
            "total_samples": self.total_samples,
            "sampling_rate": self.sampling_rate,
            "bit_depth": self.bit_depth,
            "data_format": self.data_format,
            "endianness": self.endianness,
            "is_open": self.is_open
        }


class OSCILOSCOPEV3_Backend(QObject):
    '''
    Backend manager extracted from OSCILOSCOPEV3.py for integration with existing frontend.
    Provides robust data acquisition, processing, and trigger functionality.
    '''
    # Signals for communication with frontend
    data_updated = pyqtSignal(dict)  # Emitted when new data is available
    
    def __init__(self):
        super().__init__()
        
        # Core configuration
        self.num_channels = 4
        self.data_size = 1000
        self.channel_names = ["Ch1", "Ch2", "Ch3", "Ch4"]
        self.channel_colors = ["red", "blue", "green", "yellow"]
        self.timer_interval = 33  # ANTI-FLICKERING: 30 FPS (33ms) - optimal for smooth plotting
        
        # Channel-specific configurations
        self.channel_configs = {}
        for i in range(self.num_channels):
            self.channel_configs[i] = {
                "source_type": "Unassigned",
                "com_port": None,
                "file_path": "",
                "sampling_rate": 9000,
                "bit_depth": "8-bit",
                "data_format": "Offset Binary",
                "endianness": "Little Endian",
                "enabled": False
            }
        
        # Data sources for each channel
        self.channel_sources = {}  # Will hold FileDataReader or serial port objects
        self.serial_ports = {}     # Channel-specific serial ports
        self.file_readers = {}     # Channel-specific file readers
        self.leftover_bytes = {}   # Channel-specific leftover bytes for 16-bit data
        
        # COM port monitoring
        self.current_ports = set()
        
        # Channel data and state
        self.plot_data = [np.zeros(self.data_size // 2) for _ in range(self.num_channels)]
        # Start with all channels disabled - processing controlled by channel buttons
        self.channel_enabled = [False, False, False, False]
        self.channel_running = [True] * self.num_channels
        self.channel_last_data = [None] * self.num_channels
        self.channel_frequencies = [0.0] * self.num_channels
        
        # Voltage and time divisions
        self.voltage_divisions = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0]
        self.time_divisions = [1e-9, 2e-9, 5e-9, 1e-8, 2e-8, 5e-8, 1e-7, 2e-7, 5e-7, 1e-6, 2e-6, 5e-6, 
                              1e-5, 2e-5, 5e-5, 1e-4, 2e-4, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2, 
                              1e-1, 2e-1, 5e-1, 1.0, 2.0, 5.0]
        
        self.default_vdiv_index = 9  # 1.0 V/div
        self.default_tdiv_index = 20  # 5 ms/div
        
        self.channel_vdiv = [self.voltage_divisions[self.default_vdiv_index]] * self.num_channels
        self.channel_tdiv = [1.0] * self.num_channels
        
        # Global Time/Trigger settings
        self.global_tdiv = self.time_divisions[self.default_tdiv_index]
        self.global_trigger_enabled = True  # Enable trigger by default in Auto mode
        self.global_trigger_channel = 0  # Which channel to trigger on (0-3)
        self.global_trigger_level = 0.0  # 0V trigger level (center)
        self.global_trigger_edge = 'Rising'
        self.global_trigger_mode = 'Auto'  # Auto mode allows continuous display
        
        # Trigger buffers and settings
        self.trigger_buffer = [[] for _ in range(self.num_channels)]
        self.samples_before_trigger = self.data_size // 2
        
        # Position settings
        self.channel_xpos = [0.0] * self.num_channels
        self.channel_ypos = [0.0] * self.num_channels
        
        # Math channel settings
        self.math_enabled = False
        self.math_operation = "+"
        self.math_source1 = 0
        self.math_source2 = 1
        self.math_position = 0.0
        
        # ANTI-FLICKERING: Simple, efficient timer system
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_data)  # Direct call - no double wrapping
        # DON'T START TIMER AUTOMATICALLY - only start when first channel button is clicked
        # self.timer.start(self.timer_interval)  # DISABLED: Timer starts on-demand
        
        # Port monitoring timer
        self.port_refresh_timer = QTimer(self)
        self.port_refresh_timer.timeout.connect(self.check_com_ports)
        self.port_refresh_timer.start(1000)  # Check every second
        
        # Load configuration
        self.load_config()

        print("OSCILOSCOPEV3_Backend initialized successfully")



    def reload_config(self):
        """Reload configuration and reinitialize data sources."""
        print("🔄 BACKEND: Reloading configuration...")
        print(f"🔍 BACKEND: Current channel states before reload: {self.channel_enabled}")
        self.load_config()
        print(f"🔍 BACKEND: Channel states after reload: {self.channel_enabled}")
        print(f"🔍 BACKEND: File readers after reload: {list(self.file_readers.keys())}")
        print(f"🔍 BACKEND: Serial ports after reload: {list(self.serial_ports.keys())}")
        
    def auto_detect_oscilloscope_port(self, baudrate=115200, timeout=1):
        """
        Scan all COM ports and return the one that appears to be the oscilloscope.
        Enhanced to prioritize USB Serial ports and handle device independence.
        Uses cached result to avoid multiple detections.
        """
        # Use cached result if available
        if hasattr(self, '_cached_detected_port') and self._cached_detected_port:
            print(f"🔄 Using cached auto-detected port: {self._cached_detected_port}")
            return self._cached_detected_port

        ports = serial.tools.list_ports.comports()

        # First, try to find USB Serial ports (most likely to be oscilloscope)
        usb_serial_ports = []
        other_ports = []

        for port in ports:
            if 'USB Serial' in port.description or 'USB' in port.description:
                usb_serial_ports.append(port)
            else:
                other_ports.append(port)

        # Try USB Serial ports first, then other ports
        all_ports_prioritized = usb_serial_ports + other_ports

        for port in all_ports_prioritized:
            # Skip if port is already in use by this backend
            if port.device in self.serial_ports and self.serial_ports[port.device].is_open:
                print(f"✅ Port {port.device} already in use by backend, using it")
                self._cached_detected_port = port.device
                return port.device

            try:
                print(f"🔍 Testing COM port: {port.device} - {port.description}")
                # Quick test - just try to open and close immediately
                test_port = serial.Serial(port.device, baudrate=baudrate, timeout=timeout)
                if test_port.is_open:
                    test_port.close()  # Close immediately after test
                    print(f"✅ Successfully tested: {port.device}")
                    self._cached_detected_port = port.device
                    return port.device
            except (OSError, serial.SerialException) as e:
                print(f"❌ Failed to test {port.device}: {e}")
                continue

        # If no ports work, return the first available port as last resort
        if ports:
            fallback_port = ports[0].device
            print(f"🔄 No ports responded, using fallback: {fallback_port}")
            self._cached_detected_port = fallback_port
            return fallback_port

        return None

    def load_config(self):
        """Load configuration from connect_config.json (new format) or fallback to oscilloscope_config.json."""
        # Try new config format first
        new_config_file = os.path.join(os.getcwd(), "connect_config.json")
        old_config_file = os.path.join(os.getcwd(), "oscilloscope_config.json")
        try:
            if os.path.exists(new_config_file):
                with open(new_config_file, 'r') as f:
                    config = json.load(f)
                print(f"Configuration loaded from {new_config_file}")
                # Auto-detect COM port if not set, not available, or set to AUTO_DETECT
                # Do this once for all channels to avoid multiple detections
                detected_port = None
                available_ports = [p.device for p in serial.tools.list_ports.comports()]

                for ch_key, ch_cfg in config.get('channels', {}).items():
                    if ch_cfg.get('source_type') == 'COMPort':
                        com_port = ch_cfg.get('com_port', '')

                        # Auto-detect if port is not set, not available, or explicitly set to AUTO_DETECT
                        needs_auto_detect = (
                            not com_port or
                            com_port == "AUTO_DETECT" or
                            com_port not in available_ports
                        )

                        if needs_auto_detect:
                            # Only auto-detect once for all channels
                            if detected_port is None:
                                detected_port = self.auto_detect_oscilloscope_port()
                                if detected_port:
                                    print(f"🔎 Auto-detected oscilloscope COM port: {detected_port}")
                                else:
                                    print("❌ Could not auto-detect oscilloscope COM port.")
                                    # Try to use the first available port as fallback
                                    if available_ports:
                                        detected_port = available_ports[0]
                                        print(f"🔄 Using fallback COM port: {detected_port}")

                            # Apply the detected port to this channel
                            if detected_port:
                                ch_cfg['com_port'] = detected_port
                self.apply_new_config_format(config)
                return config
            elif os.path.exists(old_config_file):
                with open(old_config_file, 'r') as f:
                    config = json.load(f)
                print(f"Configuration loaded from {old_config_file}")
                # Auto-detect COM port if not set or not available
                com_port = config.get('com_port', '')
                available_ports = [p.device for p in serial.tools.list_ports.comports()]
                if not com_port or com_port not in available_ports:
                    detected_port = self.auto_detect_oscilloscope_port()
                    if detected_port:
                        print(f"🔎 Auto-detected oscilloscope COM port: {detected_port}")
                        config['com_port'] = detected_port
                    else:
                        print("❌ Could not auto-detect oscilloscope COM port.")
                self.apply_old_config_format(config)
                return config
            else:
                print("No configuration file found, using defaults")
                self.apply_default_config()
                return None
        except Exception as e:
            print(f"Error loading configuration: {e}")
            self.apply_default_config()
            return None
            
    def apply_new_config_format(self, config):
        """Apply new connect_config.json format with channel-specific configurations."""
        try:
            channels_config = config.get("channels", {})
            
            # Apply configuration for each channel
            for ch in range(self.num_channels):
                channel_key = f"channel_{ch}"
                if channel_key in channels_config:
                    channel_config = channels_config[channel_key]
                    
                    # Update channel configuration
                    self.channel_configs[ch].update({
                        "source_type": channel_config.get("source_type", "Unassigned"),
                        "com_port": channel_config.get("com_port", None),
                        "file_path": channel_config.get("file_path", ""),
                        "sampling_rate": int(channel_config.get("sampling_rate", "9000")),
                        "bit_depth": self.map_bit_depth(channel_config.get("bit_depth", "int8")),
                        "data_format": self.map_data_format(channel_config.get("data_format", "Offset Binary")),
                        "endianness": channel_config.get("endianness", "Little Endian"),
                        "enabled": channel_config.get("enabled", False)
                    })
                    
                    # DON'T auto-enable channels from config - controlled by channel buttons only
                    # self.channel_enabled[ch] = self.channel_configs[ch]["enabled"]  # DISABLED
                    
                    print(f"CH{ch+1}: {self.channel_configs[ch]['source_type']} - "
                          f"{'Enabled' if self.channel_configs[ch]['enabled'] else 'Disabled'}")
            
            # Initialize data sources for all channels
            self._initialize_data_sources()
                
            print("New configuration format applied successfully")
        except Exception as e:
            print(f"Error applying new configuration format: {e}")
            
    def apply_old_config_format(self, config):
        """Apply old oscilloscope_config.json format."""
        try:
            # Set sampling rate
            self.sampling_rate = int(config.get("sampling_rate", "9000"))
            
            # Set bit depth
            self.bit_depth = config.get("bit_depth", "8-bit")
            
            # Set data format
            self.data_format = config.get("data_format", "Offset Binary")
            
            # Set endianness
            self.endianness = config.get("endianness", "Little Endian")
            
            # Try to connect to COM port if specified
            com_port = config.get("com_port", "COM PORT NOT SELECTED")
            self.configured_port = com_port
            if com_port != "COM PORT NOT SELECTED":
                self.connect_to_port(com_port)
            else:
                self.serial_port = None
                
            print("Old configuration format applied successfully")
        except Exception as e:
            print(f"Error applying old configuration format: {e}")
            
    def apply_default_config(self):
        """Apply default configuration settings."""
        self.sampling_rate = 9000
        self.bit_depth = "8-bit"
        self.data_format = "Offset Binary"
        self.endianness = "Little Endian"
        self.configured_port = "COM PORT NOT SELECTED"
        self.serial_port = None
        print("Default configuration applied")

    def set_channel_enabled_by_button(self, channel_idx, enabled):
        """Enable/disable channel processing based on channel button state.

        This method controls both channel processing and timer management:
        - Starts timer when first channel is enabled
        - Stops timer when all channels are disabled

        Args:
            channel_idx (int): Channel index (0-3)
            enabled (bool): True to enable channel, False to disable
        """
        if 0 <= channel_idx < len(self.channel_enabled):
            old_state = self.channel_enabled[channel_idx]
            self.channel_enabled[channel_idx] = enabled

            # Count how many channels are now enabled
            enabled_count = sum(self.channel_enabled)

            print(f"🔘 BACKEND: CH{channel_idx+1} button {'ENABLED' if enabled else 'DISABLED'}")
            print(f"🔘 BACKEND: Total enabled channels: {enabled_count}")

            # Timer management based on enabled channels
            if enabled and not old_state:
                # Channel was just enabled
                if enabled_count == 1:
                    # This is the first channel enabled - start timer
                    if not self.timer.isActive():
                        self.timer.start(self.timer_interval)
                        print(f"⏰ BACKEND: Timer STARTED (first channel enabled)")

            elif not enabled and old_state:
                # Channel was just disabled
                if enabled_count == 0:
                    # No channels enabled - stop timer
                    if self.timer.isActive():
                        self.timer.stop()
                        print(f"⏰ BACKEND: Timer STOPPED (all channels disabled)")

        else:
            print(f"❌ BACKEND: Invalid channel index {channel_idx}")
        
    def map_data_format(self, format_str):
        """Map new format strings to OSCILOSCOPEV3 format strings."""
        mapping = {
            "Signed Integer": "2's Complement",
            "Offset Binary": "Offset Binary",
            "1's Complement": "2's Complement",
            "2's Complement": "2's Complement"
        }
        return mapping.get(format_str, "Offset Binary")
        
    def map_bit_depth(self, bit_depth_str):
        """Map new bit depth strings to OSCILOSCOPEV3 format strings."""
        mapping = {
            "int8": "8-bit",
            "int16": "16-bit",
            "int32": "16-bit",  # Map to 16-bit as closest supported
            "Float": "16-bit"   # Map to 16-bit as closest supported
        }
        return mapping.get(bit_depth_str, "8-bit")
        
    def _initialize_data_sources(self):
        """Initialize data sources for all channels based on their configuration."""
        print("🔄 BACKEND: Initializing data sources...")
        
        # Clean up existing sources
        self._cleanup_data_sources()
        
        for ch in range(self.num_channels):
            config = self.channel_configs[ch]
            source_type = config["source_type"]
            enabled = config["enabled"]
            
            print(f"🔍 CH{ch}: Config = {config}")
            
            if not enabled or source_type == "Unassigned":
                print(f"⏭️ CH{ch}: Skipping - enabled={enabled}, source_type={source_type}")
                continue
                
            try:
                if source_type == "File":
                    # Initialize file data reader
                    file_path = config["file_path"]
                    print(f"📁 CH{ch}: Initializing file reader for {file_path}")

                    # Check if path is relative and make it absolute
                    if file_path and not os.path.isabs(file_path):
                        # Try relative to current working directory
                        abs_path = os.path.abspath(file_path)
                        if os.path.exists(abs_path):
                            file_path = abs_path
                            print(f"🔧 CH{ch}: Using absolute path: {file_path}")
                        else:
                            print(f"⚠️ CH{ch}: Relative path not found, trying as-is: {file_path}")

                    if file_path and os.path.exists(file_path):
                        self.file_readers[ch] = FileDataReader(
                            file_path=file_path,
                            sampling_rate=config["sampling_rate"],
                            bit_depth=config["bit_depth"],
                            data_format=config["data_format"],
                            endianness=config["endianness"]
                        )
                        print(f"✅ CH{ch}: File reader initialized for {os.path.basename(file_path)}")
                    else:
                        print(f"❌ CH{ch}: File not found: {file_path}")
                        
                elif source_type == "COMPort":
                    # Initialize COM port connection
                    com_port = config["com_port"]
                    print(f"📡 CH{ch}: Initializing COM port connection to {com_port}")
                    if com_port:
                        self._connect_channel_to_port(ch, com_port)
                    # Always initialize leftover_bytes for each channel
                    self.leftover_bytes[ch] = b''
                        
            except Exception as e:
                print(f"❌ Error initializing data source for CH{ch}: {e}")
                import traceback
                traceback.print_exc()
                
        print(f"🔄 BACKEND: Data source initialization complete. File readers: {list(self.file_readers.keys())}, Serial ports: {list(self.serial_ports.keys())}")
    
    def _cleanup_data_sources(self):
        """Clean up existing data sources."""
        # Close file readers
        for ch, reader in self.file_readers.items():
            if reader:
                reader.close()
        self.file_readers.clear()
        
        # Close serial ports
        for port_name, port in self.serial_ports.items():
            if port and port.is_open:
                try:
                    port.close()
                except:
                    pass
        self.serial_ports.clear()
        self.leftover_bytes.clear()
    
    def _connect_channel_to_port(self, channel_idx, port_name):
        """Connect a specific channel to a COM port, sharing the port object among all channels using the same port."""
        try:
            # Only open the port if it hasn't been opened yet
            if port_name in self.serial_ports and self.serial_ports[port_name].is_open:
                print(f"Port {port_name} already open, sharing for channel {channel_idx+1}")
                return
            available_ports = [port.device for port in serial.tools.list_ports.comports()]
            if port_name in available_ports:
                self.serial_ports[port_name] = serial.Serial(port_name, baudrate=115200, timeout=0.1)
                print(f"CH{channel_idx+1}: Connected to {port_name}")
            else:
                print(f"CH{channel_idx+1}: Port {port_name} not available")
        except serial.SerialException as e:
            print(f"CH{channel_idx+1}: Error connecting to {port_name}: {e}")
            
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
            
    def check_com_ports(self):
        """Check for changes in available COM ports and maintain configured port connection."""
        try:
            # Get current list of ports
            current_ports = set(port.device for port in serial.tools.list_ports.comports())
            
            # If ports have changed
            if current_ports != self.current_ports:
                # Check if our configured port is still available
                if (self.configured_port and 
                    self.configured_port != "COM PORT NOT SELECTED" and 
                    self.configured_port in current_ports):
                    
                    # If configured port is available but we're not connected, try to connect
                    if not (self.serial_port and self.serial_port.is_open):
                        print(f"Configured port {self.configured_port} detected, attempting connection...")
                        self.connect_to_port(self.configured_port)
                        
                elif (self.configured_port and 
                      self.configured_port != "COM PORT NOT SELECTED" and 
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
            
    def update_data(self):
        """Main data acquisition loop with multi-source support."""
        data_updated = False
        try:
            print(f"🔄 BACKEND: update_data() called - Processing {self.num_channels} channels")
            
            # --- NEW LOGIC: Group channels by COM port ---
            com_port_to_channels = {}
            for ch in range(self.num_channels):
                config = self.channel_configs[ch]
                source_type = config["source_type"]
                print(f"{self.channel_names[ch]}: enabled={self.channel_enabled[ch]}, running={self.channel_running[ch]}, source_type={source_type}")
                if source_type == "COMPort" and config["com_port"] in self.serial_ports:
                    com_port = config["com_port"]
                    if com_port:
                        com_port_to_channels.setdefault(com_port, []).append(ch)

            # --- Process each unique COM port only once, then broadcast to all assigned channels ---
            for com_port, channels in com_port_to_channels.items():
                serial_port = self.serial_ports.get(com_port)
                if serial_port and serial_port.is_open:
                    bytes_to_read = serial_port.in_waiting
                    print(f"📡 COM {com_port}: {bytes_to_read} bytes waiting in serial buffer for channels {channels}")
                    if bytes_to_read > 0:
                        data = serial_port.read(bytes_to_read)
                        for ch in channels:
                            # Use per-channel leftover_bytes
                            if ch in self.leftover_bytes:
                                data_ch = self.leftover_bytes[ch] + data
                                self.leftover_bytes[ch] = b''
                            else:
                                data_ch = data
                            channel_data = self._process_serial_data(ch, data_ch)
                            if channel_data is None:
                                channel_data = np.array([])
                            print(f"📡 {self.channel_names[ch]}: Processed {len(channel_data)} data points from serial (shared port)")
                            if len(channel_data) > 0:
                                self._update_channel_data(ch, channel_data)
                                data_updated = True
                                print(f"[DEBUG] {self.channel_names[ch]}: Updated plot data, first 5 points: {self.plot_data[ch][:5]}")
                            else:
                                print(f"⚠️ {self.channel_names[ch]}: No data to update (shared port)")
                    else:
                        print(f"⚠️ COM {com_port}: Serial buffer empty for channels {channels}")
                        t = np.linspace(0, 0.1, 100)
                        channel_data = 0.5 * np.sin(2 * np.pi * 5 * t)
                        for ch in channels:
                            self._update_channel_data(ch, channel_data)
                            data_updated = True
                            print(f"[DEBUG] {self.channel_names[ch]}: Updated plot data, first 5 points: {self.plot_data[ch][:5]}")
                else:
                    print(f"❌ COM {com_port}: Serial port not available or closed for channels {channels}")
                        
            # --- Process file sources and any COMPort channels not handled above (should be none) ---
            for ch in range(self.num_channels):
                config = self.channel_configs[ch]
                source_type = config["source_type"]
                channel_data = np.array([])
                if not self.channel_enabled[ch] or not self.channel_running[ch]:
                    continue
                if source_type == "File" and ch in self.file_readers:
                    reader = self.file_readers[ch]
                    if reader and reader.is_open:
                        chunk_data = reader.read_chunk(chunk_size=100)
                        if chunk_data is not None and len(chunk_data) > 0:
                            channel_data = chunk_data
                    if len(channel_data) > 0:
                        self._update_channel_data(ch, channel_data)
                        data_updated = True
                        print(f"[DEBUG] {self.channel_names[ch]}: Updated plot data, first 5 points: {self.plot_data[ch][:5]}")
                elif source_type == "File" and ch not in self.file_readers:
                    print(f"❌ {self.channel_names[ch]}: File source configured but no file reader initialized")
                elif source_type == "COMPort" and config["com_port"] not in self.serial_ports:
                    print(f"❌ {self.channel_names[ch]}: COMPort source configured but no serial port initialized")
                # COMPort channels with serial_ports are handled above
            
            # Update math channel if enabled and data was updated
            if data_updated and self.math_enabled:
                print("🧮 MATH: Updating math channel")
                self.update_math()
                
            # ANTI-FLICKERING: Simple signal emission - no double throttling
            if data_updated:
                print("📡 BACKEND: Emitting data_updated signal (30 FPS)")
                self.data_updated.emit(self.get_display_data())
            else:
                print("⚠️ BACKEND: No data updated, not emitting signal")
                
        except Exception as e:
            print(f"❌ Data acquisition error: {e}")
            import traceback
            traceback.print_exc()
    
    def _process_serial_data(self, channel_idx, raw_data):
        """Process raw serial data for a specific channel."""
        try:
            config = self.channel_configs[channel_idx]
            is_16bit = config["bit_depth"] == "16-bit"
            format_type = config["data_format"]
            endian_type = config["endianness"]

            # Debug: Print first 10 raw bytes
            print(f"[DEBUG] CH{channel_idx+1} RAW BYTES: {list(raw_data[:10])}")

            # Handle 16-bit data alignment
            if is_16bit and len(raw_data) % 2 != 0:
                if channel_idx not in self.leftover_bytes:
                    self.leftover_bytes[channel_idx] = b''
                self.leftover_bytes[channel_idx] = raw_data[-1:]
                raw_data = raw_data[:-1]

            if len(raw_data) == 0:
                return np.array([])

            # Convert raw bytes to samples based on bit depth and endianness
            if is_16bit:
                new_samples = np.frombuffer(raw_data, dtype=np.uint16)
                if endian_type == "Big Endian":
                    new_samples = new_samples.byteswap()
                # Apply data format conversion
                if format_type == "2's Complement":
                    new_samples = new_samples.view(np.int16)
                    data_volts = (new_samples.astype(np.float64) / 32768) * 0.6
                else:
                    data_volts = (new_samples.astype(np.float64) / 65535) * 1.2
                    if format_type == "Offset Binary":
                        data_volts = data_volts - 0.6
            else:
                new_samples = np.frombuffer(raw_data, dtype=np.uint8)
                # Apply data format conversion
                if format_type == "2's Complement":
                    new_samples = np.where(new_samples >= 128, new_samples - 256, new_samples)
                    data_volts = (new_samples / 127) * 0.6
                else:
                    data_volts = (new_samples.astype(np.float64) / 255) * 1.2
                    if format_type == "Offset Binary":
                        data_volts = data_volts - 0.6

            # Debug: Print first 10 decoded voltage values
            print(f"[DEBUG] CH{channel_idx+1} VOLTAGE SAMPLES: {data_volts[:10]}")

            return data_volts
        except Exception as e:
            print(f"Error processing serial data for CH{channel_idx+1}: {e}")
            return np.array([])
    
    def _update_channel_data(self, channel_idx, new_data):
        """Update plot data for a specific channel."""
        try:
            n = len(new_data)
            max_len = len(self.plot_data[channel_idx])
            
            if n > 0:
                # Handle trigger processing
                self.trigger_buffer[channel_idx].extend(new_data.tolist())
                
                # Check for global trigger
                if (self.global_trigger_enabled and 
                    channel_idx == self.global_trigger_channel and 
                    len(self.trigger_buffer[channel_idx]) >= max_len):
                    
                    trigger_data = np.array(self.trigger_buffer[channel_idx][-max_len:])
                    trigger_condition_met = self.check_global_trigger_condition(trigger_data)

                    if trigger_condition_met:
                        # Trigger condition met - update display
                        self.plot_data[channel_idx] = trigger_data
                        self.trigger_buffer[channel_idx] = []
                        print(f"🔧 TRIGGER: Condition met on CH{channel_idx+1}, updating display")
                    elif self.global_trigger_mode == 'Auto':
                        # Auto mode - update display even without trigger
                        self.plot_data[channel_idx] = trigger_data
                        self.trigger_buffer[channel_idx] = []
                        print(f"🔧 TRIGGER: Auto mode - updating display on CH{channel_idx+1}")
                    elif len(self.trigger_buffer[channel_idx]) > max_len * 2:
                        # Buffer overflow protection
                        self.trigger_buffer[channel_idx] = self.trigger_buffer[channel_idx][-max_len:]
                        print(f"🔧 TRIGGER: Buffer overflow protection on CH{channel_idx+1}")
                        
                elif n >= max_len:
                    # New data is larger than buffer, use latest samples
                    self.plot_data[channel_idx] = new_data[-max_len:]
                else:
                    # Roll buffer and add new data
                    self.plot_data[channel_idx] = np.roll(self.plot_data[channel_idx], -n)
                    self.plot_data[channel_idx][-n:] = new_data[-n:]
                
                # FREQUENCY FIX: Calculate frequency using actual channel sampling rate
                if len(self.plot_data[channel_idx]) > 0:
                    channel_sampling_rate = self.channel_configs[channel_idx].get('sampling_rate', 8000)
                    freq = self.calculate_frequency(self.plot_data[channel_idx], channel_sampling_rate)
                    self.channel_frequencies[channel_idx] = freq
                    
        except Exception as e:
            print(f"Error updating data for CH{channel_idx+1}: {e}")
                
    def check_global_trigger_condition(self, data):
        """Check if global trigger condition is met."""
        if not self.global_trigger_enabled:
            return True

        if len(data) < 2:
            return self.global_trigger_mode == 'Auto'

        trigger_level = self.global_trigger_level

        # Look for trigger condition in the data
        for i in range(1, len(data)):
            if self.global_trigger_edge == 'Rising':
                # Rising edge: previous sample below trigger, current sample above
                if data[i-1] < trigger_level and data[i] >= trigger_level:
                    print(f"🔧 TRIGGER: Rising edge detected at level {trigger_level:.3f}V")
                    return True
            else:  # Falling edge
                # Falling edge: previous sample above trigger, current sample below
                if data[i-1] > trigger_level and data[i] <= trigger_level:
                    print(f"🔧 TRIGGER: Falling edge detected at level {trigger_level:.3f}V")
                    return True

        # In Auto mode, always trigger if no condition found (free-running)
        # In Normal/Single mode, wait for trigger condition
        if self.global_trigger_mode == 'Auto':
            return True
        else:
            return False
        
    def calculate_frequency(self, data, sampling_rate=8000):
        """FREQUENCY FIX: Calculate frequency using FFT with actual sampling rate."""
        try:
            if len(data) < 4:
                return 0.0

            # Remove DC offset and normalize
            data_normalized = data - np.mean(data)
            if np.max(np.abs(data_normalized)) > 0:
                data_normalized = data_normalized / np.max(np.abs(data_normalized))

            # Apply Hanning window
            window = np.hanning(len(data_normalized))
            windowed_data = data_normalized * window

            # Compute FFT
            fft_result = np.fft.rfft(windowed_data)
            # FREQUENCY FIX: Use actual sampling rate instead of hardcoded value
            frequencies = np.fft.rfftfreq(len(data), d=1.0/sampling_rate)

            # Get magnitude spectrum
            magnitude_spectrum = np.abs(fft_result)

            # Find the peak frequency, excluding DC
            nyquist_idx = len(frequencies) // 2
            peak_idx = np.argmax(magnitude_spectrum[1:nyquist_idx]) + 1

            # Check if the peak is significant
            noise_floor = np.mean(magnitude_spectrum[1:nyquist_idx])
            if magnitude_spectrum[peak_idx] < noise_floor * 3:
                return 0.0

            # Validate frequency is within Nyquist limit
            nyquist_freq = sampling_rate / 2
            calculated_freq = float(frequencies[peak_idx])

            if calculated_freq > nyquist_freq:
                print(f"⚠️ FREQ: Calculated {calculated_freq:.1f}Hz exceeds Nyquist limit {nyquist_freq:.1f}Hz")
                return 0.0

            print(f"📊 FREQ: Calculated {calculated_freq:.1f}Hz using {sampling_rate}Hz sampling rate")
            return calculated_freq
            
        except Exception as e:
            print(f"Frequency calculation error: {e}")
            return 0.0
            
    def update_math(self):
        """Update math channel calculation."""
        if not self.math_enabled:
            return
            
        # Get source data
        data1 = self.plot_data[self.math_source1].copy()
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
        
        # Store math result (can be accessed via get_display_data)
        self.math_result = result
        
    def get_display_data(self):
        """
        Get data formatted for display - compatible with existing Backend_Manager interface.
        Returns data in the format expected by the existing frontend.
        """
        # Get sampling rate from first enabled channel or use default
        sampling_rate = 9000
        for ch in range(self.num_channels):
            if self.channel_enabled[ch] and ch in self.channel_configs:
                sampling_rate = self.channel_configs[ch].get("sampling_rate", 9000)
                break
        
        display_data = {
            "channels": {},
            "timestamp": time.time(),
            "display_settings": {
                "sampling_rate": sampling_rate,
                "global_trigger_enabled": self.global_trigger_enabled,
                "global_trigger_channel": self.global_trigger_channel,
                "global_trigger_level": self.global_trigger_level,
                "global_trigger_edge": self.global_trigger_edge,
                "global_trigger_mode": self.global_trigger_mode,
                "math_enabled": self.math_enabled,
                "math_operation": self.math_operation,
                "math_source1": self.math_source1,
                "math_source2": self.math_source2
            }
        }
        
        # Add channel data
        for i in range(self.num_channels):
            print(f"📊 CH{i+1}: Processing for display - enabled={self.channel_enabled[i]}, running={self.channel_running[i]}")

            if self.channel_enabled[i]:
                # Use last data if channel is stopped, otherwise use current data
                if not self.channel_running[i] and self.channel_last_data[i] is not None:
                    channel_data = self.channel_last_data[i]
                    if channel_data is not None:
                        print(f"📊 CH{i+1}: Using last data ({len(channel_data)} points)")
                    else:
                        print(f"📊 CH{i+1}: Using last data (None)")
                else:
                    channel_data = self.plot_data[i]
                    if channel_data is not None:
                        print(f"📊 CH{i+1}: Using current data ({len(channel_data)} points)")
                    else:
                        print(f"📊 CH{i+1}: Using current data (None)")
                # Ensure channel_data is not None
                if channel_data is None:
                    channel_data = np.array([])
                # Apply position and scaling adjustments
                plot_data_adjusted = channel_data.copy()

                # Apply voltage division scaling (this is the key fix!)
                # Scale the amplitude based on the voltage division setting
                plot_data_adjusted *= self.channel_vdiv[i]

                # Apply millivolt conversion if needed (for display purposes)
                if self.channel_vdiv[i] < 1:
                    plot_data_adjusted *= 1000

                # Apply vertical position offset
                plot_data_adjusted += self.channel_ypos[i]
                # Apply horizontal position
                x_offset = int(self.channel_xpos[i] * len(channel_data))
                plot_data_adjusted = np.roll(plot_data_adjusted, x_offset)
                # Create time base using channel-specific sampling rate
                channel_sampling_rate = self.channel_configs[i].get("sampling_rate", 9000)
                # CRITICAL FIX: Create display-friendly time base
                # For oscilloscope display, normalize time to a reasonable range
                num_points = len(plot_data_adjusted)
                # Option 1: Short time window (good for oscilloscope-like display)
                # Show data as if it's a ~100ms window regardless of actual duration
                display_duration = 0.1  # 100ms window for oscilloscope display
                time_base = np.linspace(0, display_duration, num_points)
                # Option 2: Use actual time but limit to reasonable range
                # actual_duration = num_points / channel_sampling_rate
                # if actual_duration > 1.0:  # If longer than 1 second, scale down
                #     time_base = np.linspace(0, 1.0, num_points)
                # else:
                #     time_base = np.linspace(0, actual_duration, num_points)
                print(f"📊 CH{i+1}: Normalized time range for display: 0.000 to {display_duration:.3f}s ({num_points} points)")
                print(f"📊 CH{i+1}: Voltage range: {np.min(plot_data_adjusted):.3f} to {np.max(plot_data_adjusted):.3f}")
                print(f"📊 CH{i+1}: Time range: {np.min(time_base):.6f} to {np.max(time_base):.6f}")
                display_data["channels"][i] = {
                    "voltage_data": plot_data_adjusted.tolist(),
                    "time_data": time_base.tolist(),
                    "enabled": self.channel_enabled[i],
                    "running": self.channel_running[i],
                    "frequency": self.channel_frequencies[i],
                    "vdiv": self.channel_vdiv[i],
                    "color": self.channel_colors[i],
                    "name": self.channel_names[i]
                }
                print(f"📊 CH{i}: Added to display data with {len(plot_data_adjusted)} voltage points and {len(time_base)} time points")
            else:
                print(f"📊 CH{i}: Skipping - channel disabled")
        
        # Add math channel data if enabled
        if self.math_enabled and hasattr(self, 'math_result'):
            display_result = self.math_result.copy()
            display_result += self.math_position
            
            # Use sampling rate from first enabled channel
            sampling_rate_for_math = 9000
            for ch in range(self.num_channels):
                if self.channel_enabled[ch] and ch in self.channel_configs:
                    sampling_rate_for_math = self.channel_configs[ch].get("sampling_rate", 9000)
                    break
            time_base = np.linspace(0, len(display_result) / sampling_rate_for_math, len(display_result))
            if self.global_tdiv < 1e-6:
                time_base *= 1e9
            elif self.global_tdiv < 1e-3:
                time_base *= 1e6
            elif self.global_tdiv < 1:
                time_base *= 1e3
            
            display_data["channels"]["math"] = {
                "voltage_data": display_result.tolist(),
                "time_data": time_base.tolist(),
                "enabled": True,
                "running": True,
                "frequency": 0.0,
                "vdiv": 1.0,
                "color": "white",
                "name": "MATH"
            }
        
        return display_data
        
    def set_channel_enabled(self, channel_idx, enabled):
        """Enable/disable a channel."""
        if 0 <= channel_idx < self.num_channels:
            self.channel_enabled[channel_idx] = enabled
            
    def set_channel_running(self, channel_idx, running):
        """Set channel running state."""
        if 0 <= channel_idx < self.num_channels:
            if not running and self.channel_running[channel_idx]:
                # Store current data when stopping
                self.channel_last_data[channel_idx] = self.plot_data[channel_idx].copy()
            elif running and not self.channel_running[channel_idx]:
                # Clear stored data when starting
                self.channel_last_data[channel_idx] = None
            self.channel_running[channel_idx] = running
            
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
        return f"Global trigger update: Enabled={enabled}, Channel={channel}, Level={level}, Edge={edge}, Mode={mode}"

     #FRONTEND COMPATIBLE WRAPPERS
    def set_global_trigger_edge(self, edge):
        """Set global trigger edge."""
        self.global_trigger_edge = 'Rising' if edge == '↑' else 'Falling'
        return f"Global trigger edge set to {self.global_trigger_edge}"
    
    def set_global_trigger_mode(self, mode):
        """Set global trigger mode."""
        self.global_trigger_mode = mode
        return f"Global trigger mode set to {self.global_trigger_mode}"
    
    def set_global_trigger_level(self, level_percent, channel_vdiv=None):
        """Set global trigger level from percentage value."""
        # Convert from percentage (0-100) to voltage based on trigger channel's V/div
        if self.global_trigger_channel < len(self.channel_vdiv):
            vdiv = self.channel_vdiv[self.global_trigger_channel]
            # Map 0-100% to ±4 divisions range
            voltage = ((level_percent - 50) / 50.0) * (vdiv * 4)

            self.global_trigger_level = voltage

            # Format trigger level display with appropriate units
            if abs(voltage) < 1:
                trigger_str = f"{voltage*1000:.1f} mV"
            else:
                trigger_str = f"{voltage:.3f} V"

            print(f"🔧 TRIGGER: Level set to {trigger_str} ({level_percent:.1f}%)")
            return f"Global trigger level set to {trigger_str}"
        else:
            self.global_trigger_level = 0.0
            return "Global trigger level set to 0.0V (no channel)"

    def set_trigger_source(self, channel_idx):
        """Set which channel to use for triggering."""
        if 0 <= channel_idx < self.num_channels:
            self.global_trigger_channel = channel_idx
            print(f"🔧 TRIGGER: Source set to CH{channel_idx+1}")
            return f"Trigger source set to CH{channel_idx+1}"
        else:
            print(f"❌ TRIGGER: Invalid channel index {channel_idx}")
            return f"Invalid trigger source channel: {channel_idx}"

    def toggle_global_trigger(self, enabled):
        """Toggle global trigger on/off."""
        self.global_trigger_enabled = enabled
        if enabled:
            print(f"🔧 TRIGGER: Global trigger ENABLED on CH{self.global_trigger_channel+1}")
            return f"Global trigger enabled on CH{self.global_trigger_channel+1}"
        else:
            print(f"🔧 TRIGGER: Global trigger DISABLED")
            return "Global trigger disabled"

    def set_math_enabled(self, enabled, operation=None, source1=None, source2=None):
        """Configure math channel settings."""
        self.math_enabled = enabled
        if operation is not None:
            self.math_operation = operation
        if source1 is not None:
            self.math_source1 = source1
        if source2 is not None:
            self.math_source2 = source2

    def set_math_position(self, position):
        """Set math channel vertical position."""
        self.math_position = position
        print(f"🧮 BACKEND: Math position set to {position:.2f} divisions")

    def set_channel_vdiv(self, channel_idx, vdiv_index):
        """Set voltage division for a channel."""
        if 0 <= channel_idx < self.num_channels and 0 <= vdiv_index < len(self.voltage_divisions):
            self.channel_vdiv[channel_idx] = self.voltage_divisions[vdiv_index]
            
    def set_global_tdiv(self, tdiv_index):
        """Set global time division."""
        if 0 <= tdiv_index < len(self.time_divisions):
            self.global_tdiv = self.time_divisions[tdiv_index]
            
    def set_channel_position(self, channel_idx, xpos=None, ypos=None):
        """Set channel position."""
        if 0 <= channel_idx < self.num_channels:
            if xpos is not None:
                self.channel_xpos[channel_idx] = xpos
            if ypos is not None:
                self.channel_ypos[channel_idx] = ypos
                
    def close(self):
        """Clean up resources."""
        if self.timer.isActive():
            self.timer.stop()
        if self.port_refresh_timer.isActive():
            self.port_refresh_timer.stop()
            
        # Clean up all data sources
        self._cleanup_data_sources()
        
        # Clean up legacy serial port if it exists
        if hasattr(self, 'serial_port') and self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
    
   
def pauseAcquisition(self):
    """Pause incoming data filling."""
    if hasattr(self, 'data_timer'):
        self.data_timer.stop()
    elif hasattr(self, 'acquisition_running'):
        self.acquisition_running = False
    print("⏸️ Backend acquisition paused.")

def resumeAcquisition(self):
    """Resume incoming data filling."""
    if hasattr(self, 'data_timer'):
        self.data_timer.start(100)  # or your original refresh interval
    elif hasattr(self, 'acquisition_running'):
        self.acquisition_running = True
    print("▶️ Backend acquisition resumed.")
