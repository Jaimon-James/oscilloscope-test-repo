#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Channel Configuration Dialog
Oscilloscope Configuration Dialog with channel button-based UI
"""

import serial.tools.list_ports
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                             QGroupBox, QPushButton, QComboBox, QLineEdit, 
                             QLabel, QDialogButtonBox, QSizePolicy, QFileDialog, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal
import json
import time
import os
import shutil
import tempfile

try:
    from utils import dpi_manager, FONTS
    DPI_AVAILABLE = True
except ImportError:
    DPI_AVAILABLE = False
    # Fallback DPI manager if utils is not available
    class SimpleDPIManager:
        _initialized = True
        def scale_size(self, size):
            return size
        def scale_font_size(self, size):
            return size
        def get_scaled_spacing(self, spacing):
            return spacing
    dpi_manager = SimpleDPIManager()
    FONTS = {'regular': 'Arial', 'medium': 'Arial', 'semibold': 'Arial'}


class ConfigurationDialog(QDialog):
    """
    Oscilloscope Configuration Dialog
    Manages channel configuration using centralized connect_config.json
    Uses button-based channel selection instead of tabs
    """
    
    # Signal emitted when configuration changes are saved
    configurationChanged = pyqtSignal()
    # Signal emitted when backend should be activated
    backendActivationRequested = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        super(ConfigurationDialog, self).__init__(parent)
        
        # Initialize DPI manager if available
        if DPI_AVAILABLE and not dpi_manager._initialized:
            dpi_manager.initialize()
        
        # Initialize configuration file path
        self.config_file_path = "connect_config.json"
        
        # Initialize current channel (0-3 for CH1-CH4)
        self.current_channel = 0
        
        # Initialize channel configs dictionary
        self.channel_configs = {}
        for ch in range(4):
            self.channel_configs[ch] = {
                "source_type": "Unassigned",
                "com_port": "",
                "file_path": "",
                "sampling_rate": "9000",
                "bit_depth": "int8",
                "data_format": "Offset Binary",
                "endianness": "Little Endian",
                "enabled": False,
                "color": ["#FF0000", "#00FF00", "#0000FF", "#FFFF00"][ch]
            }
        
        # Flag to prevent saving during initialization
        self.initializing = True
        
        print("🔧 Initial default channel configs:")
        for ch in range(4):
            print(f"🔧 CH{ch+1} (default): {self.channel_configs[ch]}")
        
        # Setup UI first (before loading config)
        print("🔧 Setting up UI...")
        self.setup_ui()
        
        # Setup connections (but block them during initial load)
        print("🔧 Setting up connections...")
        self.setup_connections()
        
        # Apply styling
        self.apply_styling()
        
        # Load current configuration
        print("🔧 Loading current configuration...")
        self.load_current_config()
        
        # Update UI to show current channel
        print("🔧 Updating channel display...")
        self.update_channel_display()
        
        # Mark initialization as complete
        self.initializing = False
        
    def setup_ui(self):
        """Setup the dialog UI"""
        # Set dialog properties
        if DPI_AVAILABLE:
            base_width = 600
            base_height = 500
            scaled_width = max(dpi_manager.scale_size(base_width), 500)
            scaled_height = max(dpi_manager.scale_size(base_height), 400)
            self.setMinimumSize(scaled_width, scaled_height)
            self.resize(scaled_width, scaled_height)
        else:
            self.setMinimumSize(600, 500)
            self.resize(600, 500)
        
        self.setWindowTitle("Oscilloscope Configuration")
        self.setModal(True)
        
        # Create main layout
        self.main_vertical_layout = QVBoxLayout(self)
        if DPI_AVAILABLE:
            margin = dpi_manager.scale_size(12)
            spacing = dpi_manager.get_scaled_spacing(9)
        else:
            margin = 12
            spacing = 9
        self.main_vertical_layout.setContentsMargins(margin, margin, margin, margin)
        self.main_vertical_layout.setSpacing(spacing)
        
        # Create channel selection group
        self.create_channel_selection_group()
        
        # Create configuration group
        self.create_configuration_group()
        
        # Create button box
        self.create_button_box()
        
    def create_channel_selection_group(self):
        """Create the channel selection group with CH1-CH4 buttons"""
        self.channel_selection_group = QGroupBox("Channel Selection")
        self.channel_selection_group.setSizePolicy(
            QSizePolicy.Preferred, QSizePolicy.Fixed
        )
        
        # Channel horizontal layout
        self.channel_horizontal_layout = QHBoxLayout(self.channel_selection_group)
        if DPI_AVAILABLE:
            margin = dpi_manager.scale_size(6)
            spacing = dpi_manager.scale_size(6)
        else:
            margin = 6
            spacing = 6
        self.channel_horizontal_layout.setContentsMargins(margin, margin, margin, margin)
        self.channel_horizontal_layout.setSpacing(spacing)
        
        # Create channel buttons (make them checkable to show selected state)
        self.channel_buttons = []
        for i in range(4):
            btn = QPushButton(f"CH{i+1}")
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, ch=i: self.on_channel_selected(ch))
            self.channel_buttons.append(btn)
            self.channel_horizontal_layout.addWidget(btn)
        
        # Set first channel as selected
        self.channel_buttons[0].setChecked(True)
        
        # Add group to main layout
        self.main_vertical_layout.addWidget(self.channel_selection_group)
        
    def create_configuration_group(self):
        """Create the configuration group with form layout"""
        self.configuration_tab = QGroupBox("Configuration")
        self.configuration_tab.setSizePolicy(
            QSizePolicy.Preferred, QSizePolicy.Expanding
        )
        
        # Create form layout
        self.config_form_layout = QFormLayout(self.configuration_tab)
        if DPI_AVAILABLE:
            margin = dpi_manager.scale_size(6)
            spacing = dpi_manager.scale_size(6)
        else:
            margin = 6
            spacing = 6
        self.config_form_layout.setContentsMargins(margin, margin, margin, margin)
        self.config_form_layout.setSpacing(spacing)
        
        # Source Selection
        self.source_label = QLabel("Source Selection:")
        self.source_selection = QComboBox()
        self.source_selection.addItems(["Unassigned", "COMPort", "File"])
        self.source_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.source_selection.currentTextChanged.connect(self.on_source_type_changed)
        self.config_form_layout.addRow(self.source_label, self.source_selection)
        
        # Source Path
        self.source_path_label = QLabel("Source Path:")
        self.source_path_horizontal_layout = QHBoxLayout()
        self.source_path_horizontal_layout.setSpacing(spacing)
        
        self.source_path = QLineEdit()
        self.source_path.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.source_path.setReadOnly(True)
        self.source_path.setPlaceholderText("No file selected")
        
        self.browse_button = QPushButton("Browse")
        self.browse_button.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        self.browse_button.clicked.connect(self.browse_for_file)
        
        self.source_path_horizontal_layout.addWidget(self.source_path)
        self.source_path_horizontal_layout.addWidget(self.browse_button)
        
        self.config_form_layout.addRow(self.source_path_label, self.source_path_horizontal_layout)
        
        # COM Port
        self.com_port_label = QLabel("COM Port:")
        self.com_port_selection = QComboBox()
        self.com_port_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.com_port_selection.currentTextChanged.connect(self.on_com_port_changed)
        self.populate_com_ports()
        self.config_form_layout.addRow(self.com_port_label, self.com_port_selection)
        
        # Sample Rate
        self.sample_rate_label = QLabel("Sample Rate:")
        self.samplerate_selection = QComboBox()
        self.samplerate_selection.addItems(["8000", "9000", "10000", "12000", "16000"])
        self.samplerate_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.samplerate_selection.currentTextChanged.connect(self.on_sampling_rate_changed)
        self.config_form_layout.addRow(self.sample_rate_label, self.samplerate_selection)
        
        # Type of Complement (Data Format)
        self.type_label = QLabel("Type of Complement:")
        self.typeof_complement = QComboBox()
        self.typeof_complement.addItems(["1's Complement", "2's Complement", "Offset Binary"])
        self.typeof_complement.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.typeof_complement.currentTextChanged.connect(self.on_data_format_changed)
        self.config_form_layout.addRow(self.type_label, self.typeof_complement)
        
        # Data Type (Bit Depth)
        self.data_type_label = QLabel("Data Type:")
        self.data_type_selection = QComboBox()
        self.data_type_selection.addItems(["int8", "int16", "int32", "Float"])
        self.data_type_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.data_type_selection.currentTextChanged.connect(self.on_bit_depth_changed)
        self.config_form_layout.addRow(self.data_type_label, self.data_type_selection)
        
        # Endian
        self.endian_label = QLabel("Endian:")
        self.endian_selection = QComboBox()
        self.endian_selection.addItems(["Little Endian", "Big Endian"])
        self.endian_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.endian_selection.currentTextChanged.connect(self.on_endianness_changed)
        self.config_form_layout.addRow(self.endian_label, self.endian_selection)
        
        # Add group to main layout
        self.main_vertical_layout.addWidget(self.configuration_tab)
        
    def create_button_box(self):
        """Create the dialog button box"""
        self.button_box = QDialogButtonBox(Qt.Horizontal)
        self.button_box.setStandardButtons(
            QDialogButtonBox.Cancel | QDialogButtonBox.Ok
        )
        self.button_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        # Add button box to main layout
        self.main_vertical_layout.addWidget(self.button_box)
        
    def setup_connections(self):
        """Setup signal-slot connections"""
        print("🔧 Setting up signal connections...")
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        
        # Block signals during initial setup to prevent premature saves
        self.source_selection.blockSignals(True)
        self.com_port_selection.blockSignals(True)
        self.samplerate_selection.blockSignals(True)
        self.typeof_complement.blockSignals(True)
        self.data_type_selection.blockSignals(True)
        self.endian_selection.blockSignals(True)
        
        # Connect signal handlers
        self.source_selection.currentTextChanged.connect(self.on_source_type_changed)
        self.com_port_selection.currentTextChanged.connect(self.on_com_port_changed)
        self.samplerate_selection.currentTextChanged.connect(self.on_sampling_rate_changed)
        self.typeof_complement.currentTextChanged.connect(self.on_data_format_changed)
        self.data_type_selection.currentTextChanged.connect(self.on_bit_depth_changed)
        self.endian_selection.currentTextChanged.connect(self.on_endianness_changed)
        
        # Unload signals after initial setup
        self.unblock_all_signals()
    
    def block_all_signals(self):
        """Block all UI signal handlers to prevent unwanted saves during loading"""
        self.source_selection.blockSignals(True)
        self.com_port_selection.blockSignals(True)
        self.samplerate_selection.blockSignals(True)
        self.typeof_complement.blockSignals(True)
        self.data_type_selection.blockSignals(True)
        self.endian_selection.blockSignals(True)
    
    def unblock_all_signals(self):
        """Unblock all UI signal handlers"""
        self.source_selection.blockSignals(False)
        self.com_port_selection.blockSignals(False)
        self.samplerate_selection.blockSignals(False)
        self.typeof_complement.blockSignals(False)
        self.data_type_selection.blockSignals(False)
        self.endian_selection.blockSignals(False)
        
    def populate_com_ports(self):
        """Populate COM port dropdown with available ports"""
        self.com_port_selection.clear()
        try:
            ports = serial.tools.list_ports.comports()
            for port in ports:
                self.com_port_selection.addItem(f"{port.device} - {port.description}")
            if not ports:
                self.com_port_selection.addItem("No COM ports available")
        except Exception as e:
            print(f"Error loading COM ports: {e}")
            self.com_port_selection.addItem("Error loading COM ports")
    
    def load_current_config(self):
        """Load current configuration from connect_config.json"""
        try:
            print(f"🔧 Loading configuration from: {self.config_file_path}")
            print(f"🔧 File exists: {os.path.exists(self.config_file_path)}")
            
            if os.path.exists(self.config_file_path):
                with open(self.config_file_path, 'r') as f:
                    config_data = json.load(f)
                
                print(f"🔧 Configuration data loaded: {config_data}")
                
                channels_config = config_data.get('channels', {})
                print(f"🔧 Channels config: {channels_config}")
                
                for ch in range(4):
                    channel_key = f'channel_{ch}'
                    print(f"🔧 Processing channel {ch} (key: {channel_key})")
                    
                    if channel_key in channels_config:
                        channel_config = channels_config[channel_key]
                        print(f"🔧 Found config for {channel_key}: {channel_config}")
                        
                        self.channel_configs[ch].update({
                            "source_type": channel_config.get("source_type", "Unassigned"),
                            "com_port": channel_config.get("com_port", ""),
                            "file_path": channel_config.get("file_path", ""),
                            "sampling_rate": str(channel_config.get("sampling_rate", "9000")),
                            "bit_depth": channel_config.get("bit_depth", "int8"),
                            "data_format": channel_config.get("data_format", "Offset Binary"),
                            "endianness": channel_config.get("endianness", "Little Endian"),
                            "enabled": channel_config.get("enabled", False),
                            "color": channel_config.get("color", self.channel_configs[ch]["color"])
                        })
                        print(f"🔧 Updated channel {ch}: {self.channel_configs[ch]}")
                    else:
                        print(f"🔧 No config found for {channel_key}, keeping defaults")
                
                print(f"✅ Configuration loaded from {self.config_file_path}")
                
                # Print final state of all channels
                print("🔧 Final channel configurations:")
                for ch in range(4):
                    print(f"🔧 CH{ch+1}: {self.channel_configs[ch]}")
                    
            else:
                print(f"⚠️ Config file not found at {self.config_file_path}, using defaults")
        except Exception as e:
            print(f"⚠️ Error loading config, using defaults: {e}")
            import traceback
            traceback.print_exc()
    
    def update_channel_display(self):
        """Update the configuration form to display the current channel's settings"""
        config = self.channel_configs[self.current_channel]
        print(f"🔧 Updating display for CH{self.current_channel + 1}: {config}")
        
        # Block signals to prevent triggering save operations during UI update
        self.block_all_signals()
        
        try:
            # Update source selection
            source_type = config.get("source_type", "Unassigned")
            print(f"🔧 Setting source type: {source_type}")
            index = self.source_selection.findText(source_type)
            if index >= 0:
                self.source_selection.setCurrentIndex(index)
            
            # Update file path
            file_path = config.get("file_path", "")
            print(f"🔧 Setting file path: {file_path}")
            self.source_path.setText(file_path)
            
            # Update COM port
            com_port = config.get("com_port", "")
            print(f"🔧 Setting COM port: {com_port}")
            if com_port:
                # Try to find matching COM port in dropdown
                found = False
                for i in range(self.com_port_selection.count()):
                    item_text = self.com_port_selection.itemText(i)
                    if item_text.startswith(com_port):
                        self.com_port_selection.setCurrentIndex(i)
                        found = True
                        break
                if not found:
                    # If not found, add it
                    self.com_port_selection.insertItem(0, f"{com_port} - (Not available)")
                    self.com_port_selection.setCurrentIndex(0)
            else:
                if self.com_port_selection.count() > 0:
                    self.com_port_selection.setCurrentIndex(0)
            
            # Update sample rate
            sampling_rate = str(config.get("sampling_rate", "9000"))
            print(f"🔧 Setting sampling rate: {sampling_rate}")
            index = self.samplerate_selection.findText(sampling_rate)
            if index >= 0:
                self.samplerate_selection.setCurrentIndex(index)
            
            # Update data format (type of complement)
            data_format = config.get("data_format", "Offset Binary")
            print(f"🔧 Setting data format: {data_format}")
            index = self.typeof_complement.findText(data_format)
            if index >= 0:
                self.typeof_complement.setCurrentIndex(index)
            
            # Update bit depth (data type)
            bit_depth = config.get("bit_depth", "int8")
            print(f"🔧 Setting bit depth: {bit_depth}")
            index = self.data_type_selection.findText(bit_depth)
            if index >= 0:
                self.data_type_selection.setCurrentIndex(index)
            
            # Update endianness
            endianness = config.get("endianness", "Little Endian")
            print(f"🔧 Setting endianness: {endianness}")
            index = self.endian_selection.findText(endianness)
            if index >= 0:
                self.endian_selection.setCurrentIndex(index)
        finally:
            # Unblock signals
            self.unblock_all_signals()
    
    def on_channel_selected(self, channel_idx):
        """Handle channel button selection"""
        # Save current channel's settings before switching
        self.save_current_channel_settings()
        
        # Update current channel
        self.current_channel = channel_idx
        
        # Update button states
        for i, btn in enumerate(self.channel_buttons):
            btn.setChecked(i == channel_idx)
        
        # Update display
        self.update_channel_display()
    
    def save_current_channel_settings(self):
        """Save the current form values to the current channel's config"""
        config = self.channel_configs[self.current_channel]
        config["source_type"] = self.source_selection.currentText()
        config["file_path"] = self.source_path.text()
        
        # Extract COM port from selection text
        com_text = self.com_port_selection.currentText()
        if com_text and " - " in com_text:
            config["com_port"] = com_text.split(" - ")[0]
        else:
            config["com_port"] = com_text if com_text else ""
        
        config["sampling_rate"] = self.samplerate_selection.currentText()
        config["data_format"] = self.typeof_complement.currentText()
        config["bit_depth"] = self.data_type_selection.currentText()
        config["endianness"] = self.endian_selection.currentText()
    
    def on_source_type_changed(self, text):
        """Handle source type change"""
        self.channel_configs[self.current_channel]["source_type"] = text
        if not hasattr(self, 'initializing') or not self.initializing:
            self.save_config_to_json()
    
    def on_sampling_rate_changed(self, value):
        """Handle sampling rate change"""
        self.channel_configs[self.current_channel]["sampling_rate"] = value
        if not hasattr(self, 'initializing') or not self.initializing:
            self.save_config_to_json()
    
    def on_data_format_changed(self, value):
        """Handle data format change"""
        self.channel_configs[self.current_channel]["data_format"] = value
        if not hasattr(self, 'initializing') or not self.initializing:
            self.save_config_to_json()
    
    def on_bit_depth_changed(self, value):
        """Handle bit depth change"""
        self.channel_configs[self.current_channel]["bit_depth"] = value
        if not hasattr(self, 'initializing') or not self.initializing:
            self.save_config_to_json()
    
    def on_endianness_changed(self, value):
        """Handle endianness change"""
        self.channel_configs[self.current_channel]["endianness"] = value
        if not hasattr(self, 'initializing') or not self.initializing:
            self.save_config_to_json()
    
    def on_com_port_changed(self, text):
        """Handle COM port change"""
        com_port = text.split(" - ")[0] if " - " in text else text
        self.channel_configs[self.current_channel]["com_port"] = com_port
        if not hasattr(self, 'initializing') or not self.initializing:
            self.save_config_to_json()
    
    def browse_for_file(self):
        """Open file dialog to browse for .bin files"""
        file_dialog = QFileDialog()
        file_path, _ = file_dialog.getOpenFileName(
            self,
            "Select Binary File",
            "",
            "Binary Files (*.bin);;All Files (*)"
        )
        
        if file_path:
            self.source_path.setText(file_path)
            self.channel_configs[self.current_channel]["file_path"] = file_path
            self.save_config_to_json()
    
    def save_config_to_json(self):
        """Save current configuration to centralized connect_config.json"""
        try:
            # Save current channel settings first
            self.save_current_channel_settings()
            
            # Load current config to preserve other settings
            current_config = {}
            try:
                if os.path.exists(self.config_file_path):
                    with open(self.config_file_path, 'r') as f:
                        current_config = json.load(f)
            except:
                # If file doesn't exist or can't be read, start with base structure
                current_config = {
                    "version": "3.0",
                    "backend_status": {
                        "is_active": False,
                        "last_activation": None,
                        "activation_source": "none"
                    },
                    "display_settings": {
                        "auto_scale": True,
                        "grid_enabled": True,
                        "cursors_enabled": True,
                        "max_points_per_channel": 2000,
                        "update_interval": 0.05
                    }
                }
            
            # Update channels configuration
            current_config["channels"] = {}
            for ch in range(4):
                current_config["channels"][f"channel_{ch}"] = self.channel_configs[ch].copy()
            
            # Atomic save
            temp_dir = os.path.dirname(os.path.abspath(self.config_file_path)) or "."
            with tempfile.NamedTemporaryFile(mode='w', dir=temp_dir, delete=False, suffix='.tmp') as tf:
                json.dump(current_config, tf, indent=4)
                temp_file = tf.name
            
            # Atomic move
            shutil.move(temp_file, self.config_file_path)
            print(f"✅ Configuration saved to {self.config_file_path}")
            
            # Emit signal to notify that configuration has changed
            self.configurationChanged.emit()
            
        except Exception as e:
            print(f"❌ Error saving configuration: {e}")
            import traceback
            traceback.print_exc()
    
    def apply_styling(self):
        """Apply custom styling to the dialog"""
        if not DPI_AVAILABLE:
            # Simple styling without DPI scaling
            self.setStyleSheet("""
                QDialog {
                    background: #2A2A2A;
                    color: #FFFFFF;
                }
                QGroupBox {
                    color: #FFFFFF;
                    font-weight: 500;
                    border: 2px solid #4A4A4A;
                    border-radius: 8px;
                    margin: 15px 0px;
                    padding-top: 15px;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 15px;
                    padding: 5px 10px;
                    color: #00B4C8;
                    background: #2A2A2A;
                }
                QComboBox, QLineEdit {
                    background: #4A4A4A;
                    color: #FFFFFF;
                    border: 1px solid #5A5A5A;
                    border-radius: 4px;
                    padding: 8px;
                }
                QPushButton {
                    background: #4A4A4A;
                    color: #FFFFFF;
                    border: 1px solid #5A5A5A;
                    border-radius: 6px;
                    padding: 8px 16px;
                }
                QPushButton:hover {
                    background: #5A5A5A;
                }
                QPushButton:checked {
                    background: #00B4C8;
                    border: 2px solid #00B4C8;
                }
            """)
            return
        
        # Styling with DPI scaling
        self.setStyleSheet(f"""
            QDialog {{
                background: #2A2A2A;
                color: #FFFFFF;
            }}
            QGroupBox {{
                color: #FFFFFF;
                font-family: "{FONTS.get('medium', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(14)}px;
                font-weight: 500;
                border: 2px solid #4A4A4A;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: {dpi_manager.scale_size(15)}px 0px;
                padding-top: {dpi_manager.scale_size(15)}px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: {dpi_manager.scale_size(15)}px;
                padding: {dpi_manager.scale_size(5)}px {dpi_manager.scale_size(10)}px;
                color: #00B4C8;
                background: #2A2A2A;
            }}
            QComboBox, QLineEdit {{
                background: #4A4A4A;
                color: #FFFFFF;
                border: 1px solid #5A5A5A;
                border-radius: {dpi_manager.scale_size(4)}px;
                padding: {dpi_manager.scale_size(8)}px;
                font-family: "{FONTS.get('regular', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(12)}px;
            }}
            QComboBox:hover, QLineEdit:hover {{
                border: 2px solid #00B4C8;
            }}
            QPushButton {{
                background: #4A4A4A;
                color: #FFFFFF;
                border: 1px solid #5A5A5A;
                border-radius: {dpi_manager.scale_size(6)}px;
                padding: {dpi_manager.scale_size(8)}px {dpi_manager.scale_size(16)}px;
                font-family: "{FONTS.get('medium', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(12)}px;
            }}
            QPushButton:hover {{
                background: #5A5A5A;
            }}
            QPushButton:checked {{
                background: #00B4C8;
                border: 2px solid #00B4C8;
                color: #FFFFFF;
            }}
            QPushButton:pressed {{
                background: #3A3A3A;
            }}
            QLabel {{
                color: #FFFFFF;
                font-family: "{FONTS.get('regular', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(12)}px;
            }}
        """)
    
    def accept(self):
        """Handle OK button click - Save configuration and trigger backend activation"""
        print("🔧 CONFIG DIALOG: OK clicked - Activating backend")
        
        try:
            # Save current channel settings
            self.save_current_channel_settings()
            
            # Save all configuration
            self.save_config_to_json()
            
            # Load the complete configuration for backend activation
            config_data = {}
            try:
                with open(self.config_file_path, 'r') as f:
                    config_data = json.load(f)
            except:
                # Create default config if file doesn't exist
                config_data = {
                    "version": "3.0",
                    "backend_status": {
                        "is_active": False,
                        "last_activation": None,
                        "activation_source": "none"
                    },
                    "display_settings": {
                        "auto_scale": True,
                        "grid_enabled": True,
                        "cursors_enabled": True,
                        "max_points_per_channel": 2000,
                        "update_interval": 0.05
                    },
                    "channels": {}
                }
                for ch in range(4):
                    config_data["channels"][f"channel_{ch}"] = self.channel_configs[ch].copy()
            
            # Update backend status
            config_data["backend_status"] = {
                "is_active": True,
                "last_activation": time.time(),
                "activation_source": "configuration_dialog"
            }
            
            # Save updated status
            temp_dir = os.path.dirname(os.path.abspath(self.config_file_path)) or "."
            with tempfile.NamedTemporaryFile(mode='w', dir=temp_dir, delete=False, suffix='.tmp') as tf:
                json.dump(config_data, tf, indent=4)
                temp_file = tf.name
            
            shutil.move(temp_file, self.config_file_path)
            
            # Emit signal to trigger backend activation
            self.backendActivationRequested.emit(config_data)
            self.configurationChanged.emit()
            
            print("✅ Configuration saved and backend activation requested")
            
            super().accept()
            
        except Exception as e:
            print(f"❌ Error during configuration save: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self, 
                "Configuration Error", 
                f"Error saving configuration:\n{e}"
            )
    
    def reject(self):
        """Handle Cancel button click"""
        print("🔧 CONFIG DIALOG: Cancel clicked")
        super().reject()


if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    dialog = ConfigurationDialog()
    dialog.show()
    sys.exit(app.exec_())
