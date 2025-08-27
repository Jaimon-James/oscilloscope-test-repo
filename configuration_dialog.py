"""
Oscilloscope Configuration Dialog
Non-functional UI for configuration display purposes only.
"""

import serial.tools.list_ports
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, 
    QComboBox, QPushButton, QDialogButtonBox, QLabel,
    QLineEdit, QWidget, QMessageBox, QTabWidget, QFileDialog
)
from utils import dpi_manager, FONTS
from PyQt5.QtCore import Qt, pyqtSignal
from config_manager import OscilloscopeConfigManager
import json
import time

class ConfigurationDialog(QDialog):
    """
    Oscilloscope Configuration Dialog
    Manages channel configuration using centralized connect_config.json
    """
    
    # Signal emitted when configuration changes are saved
    configurationChanged = pyqtSignal()
    # Signal emitted when backend should be activated
    backendActivationRequested = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # CRITICAL FIX: Ensure DPI manager is initialized before using it
        if not dpi_manager._initialized:
            dpi_manager.initialize()
        
        self.setWindowTitle("Oscilloscope Configuration")
        
        # Improved scaling calculations with better responsiveness
        base_width = 1000
        base_height = 700
        
        # Calculate scaled dimensions with better DPI handling
        scaled_width = dpi_manager.scale_size(base_width)
        scaled_height = dpi_manager.scale_size(base_height)
        
        # Ensure minimum usable size
        scaled_width = max(scaled_width, 600)
        scaled_height = max(scaled_height, 400)
        
        self.setMinimumSize(scaled_width, scaled_height)
        self.resize(scaled_width, scaled_height)
        
        # Initialize centralized configuration file path
        self.config_file_path = "connect_config.json"
        
        # Initialize current channel for UI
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
        
        # Store UI references for conditional enabling
        self.file_sections = {}
        self.com_sections = {}
        self.source_dropdowns = {}
        
        # Load current configuration for display
        self.load_current_config()
        
        # Setup UI
        self.setupUI()
        
        # Apply custom styling
        self.applyCustomStyling()
    
    def load_current_config(self):
        """Load current configuration from connect_config.json"""
        try:
            with open(self.config_file_path, 'r') as f:
                config_data = json.load(f)
            
            channels_config = config_data.get('channels', {})
            
            for ch in range(4):
                channel_key = f'channel_{ch}'
                if channel_key in channels_config:
                    # Update with loaded configuration
                    channel_config = channels_config[channel_key]
                    self.channel_configs[ch].update({
                        "source_type": channel_config.get("source_type", "Unassigned"),
                        "com_port": channel_config.get("com_port", None),
                        "file_path": channel_config.get("file_path", ""),
                        "sampling_rate": str(channel_config.get("sampling_rate", "9000")),
                        "bit_depth": channel_config.get("bit_depth", "int8"),
                        "data_format": channel_config.get("data_format", "Offset Binary"),
                        "endianness": channel_config.get("endianness", "Little Endian"),
                        "enabled": channel_config.get("enabled", False),
                        "color": channel_config.get("color", self.channel_configs[ch]["color"])
                    })
            
            print(f"✅ Configuration loaded from {self.config_file_path}")
                    
        except Exception as e:
            print(f"⚠️ Error loading config, using defaults: {e}")
    
    def setupUI(self):
        """Setup the configuration dialog UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(dpi_manager.get_scaled_spacing(20))
        
        # Title label
        title_label = QLabel("Oscilloscope Configuration")
        title_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        title_label.setStyleSheet(f"""
            QLabel {{
                color: #FFFFFF;
                font-family: "{FONTS.get('semibold', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(18)}px;
                font-weight: 600;
                padding: {dpi_manager.scale_size(15)}px;
                background: #2A2A2A;
                border-radius: {dpi_manager.scale_size(8)}px;
                margin: {dpi_manager.scale_size(10)}px;
            }}
        """)
        main_layout.addWidget(title_label)
        
        # Create tab widget for channels
        self.tab_widget = QTabWidget()
        
        # Create tabs for each channel with identical layouts
        for ch in range(4):
            tab = self.createChannelTab(ch)
            self.tab_widget.addTab(tab, f"CH{ch + 1}")

        # Force all channels to have identical layout design
        self.force_all_channels_identical_layout()

        main_layout.addWidget(self.tab_widget)
        
        # Button box
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        
        # Add some extra spacing before the button box
        main_layout.addSpacing(dpi_manager.get_scaled_spacing(15))
        main_layout.addWidget(self.button_box)
    
    def createChannelTab(self, channel_idx):
        """Create configuration tab with identical layout design for all channels"""
        tab_widget = QWidget()
        tab_layout = QVBoxLayout(tab_widget)

        # STANDARDIZED LAYOUT PROPERTIES - Same for all channels
        tab_layout.setSpacing(dpi_manager.get_scaled_spacing(5))
        tab_layout.setContentsMargins(
            dpi_manager.scale_size(15),
            dpi_manager.scale_size(5),
            dpi_manager.scale_size(15),
            dpi_manager.scale_size(5)
        )

        # STANDARDIZED CHANNEL HEADER - Same styling for all channels
        header_label = QLabel(f"Channel {channel_idx + 1} Configuration")
        header_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        header_label.setStyleSheet(f"""
            QLabel {{
                color: #FFFFFF;
                font-family: "{FONTS.get('medium', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(14)}px;
                font-weight: 500;
                padding: {dpi_manager.scale_size(15)}px;
                background: #3A3A3A;
                border-radius: {dpi_manager.scale_size(6)}px;
                margin-bottom: {dpi_manager.scale_size(20)}px;
            }}
        """)
        tab_layout.addWidget(header_label)

        # STANDARDIZED SECTIONS - Same order and properties for all channels
        # 1. Source Type Section
        source_section = self.create_standardized_source_section(channel_idx)
        tab_layout.addWidget(source_section)

        # 2. File Configuration Section (always visible)
        file_section = self.create_standardized_file_section(channel_idx)
        tab_layout.addWidget(file_section)
        self.file_sections[channel_idx] = file_section

        # 3. COM Port Configuration Section (always visible)
        com_section = self.create_standardized_com_section(channel_idx)
        tab_layout.addWidget(com_section)
        self.com_sections[channel_idx] = com_section

        # 4. Data Configuration Section
        data_section = self.create_standardized_data_section(channel_idx)
        tab_layout.addWidget(data_section)

        # STANDARDIZED STRETCH - Same for all channels
        tab_layout.addStretch()

        # ENSURE ALL SECTIONS ARE ALWAYS ENABLED AND VISIBLE
        self.ensure_consistent_layout(channel_idx)

        return tab_widget

    def create_standardized_source_section(self, channel_idx):
        """Create standardized SOURCE TYPE section - identical for all channels"""
        return self.create_source_type_section(channel_idx)

    def create_standardized_file_section(self, channel_idx):
        """Create standardized FILE section - identical for all channels"""
        return self.create_file_configuration_section(channel_idx)

    def create_standardized_com_section(self, channel_idx):
        """Create standardized COM section - identical for all channels"""
        return self.create_com_port_section(channel_idx)

    def create_standardized_data_section(self, channel_idx):
        """Create standardized DATA section - identical for all channels"""
        return self.create_data_configuration_section(channel_idx)

    def ensure_consistent_layout(self, channel_idx):
        """Ensure all sections are always enabled and visible for consistent layout"""
        # Force all sections to be enabled and visible regardless of source type
        # This guarantees all channels look identical to Channel 1

        # Always enable and show FILE section
        if channel_idx in self.file_sections:
            file_section = self.file_sections[channel_idx]
            file_section.setEnabled(True)
            file_section.setVisible(True)
            file_section.show()  # Explicitly show the widget
            # Remove any opacity styling that might hide the section
            current_style = file_section.styleSheet()
            if "opacity:" in current_style:
                # Remove opacity styling
                new_style = "; ".join([s for s in current_style.split(";") if "opacity:" not in s])
                file_section.setStyleSheet(new_style)

        # Always enable and show COM section
        if channel_idx in self.com_sections:
            com_section = self.com_sections[channel_idx]
            com_section.setEnabled(True)
            com_section.setVisible(True)
            com_section.show()  # Explicitly show the widget
            # Remove any opacity styling that might hide the section
            current_style = com_section.styleSheet()
            if "opacity:" in current_style:
                # Remove opacity styling
                new_style = "; ".join([s for s in current_style.split(";") if "opacity:" not in s])
                com_section.setStyleSheet(new_style)

    def force_all_channels_identical_layout(self):
        """Force all channels to have identical layout to Channel 1"""
        for ch in range(4):
            self.ensure_consistent_layout(ch)

    def create_source_type_section(self, channel_idx):
        """Create ultra-compact SOURCE TYPE section - NO HEADER"""
        section_widget = QWidget()
        section_layout = QHBoxLayout(section_widget)  # Direct horizontal layout
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.setSpacing(0)
        
        # Source type dropdown - DIRECT, NO CONTAINER
        source_combo = QComboBox()
        source_combo.addItems(["Unassigned", "COMPort", "File"])
        source_combo.setCurrentText(self.channel_configs[channel_idx]["source_type"])
        source_combo.currentTextChanged.connect(lambda text: self.on_source_type_changed(channel_idx, text))
        
        # Improved scaling for dropdown size
        dropdown_width = dpi_manager.scale_size(300)
        dropdown_height = dpi_manager.scale_size(26)
        
        source_combo.setFixedWidth(dropdown_width)
        source_combo.setFixedHeight(dropdown_height)
        source_combo.setStyleSheet(f"""
            QComboBox {{
                font-size: {dpi_manager.scale_font_size(10)}px;
                padding: {dpi_manager.scale_size(6)}px;
                border: 2px solid #4A4A4A;
                border-radius: {dpi_manager.scale_size(3)}px;
                background: #3A3A3A;
                color: #FFFFFF;
            }}
            QComboBox:hover {{
                border: 2px solid #00B4C8;
            }}
        """)
        
        # CENTER THE DROPDOWN
        section_layout.addStretch()
        section_layout.addWidget(source_combo)
        section_layout.addStretch()
        
        self.source_dropdowns[channel_idx] = source_combo
        
        return section_widget
    
    def create_file_configuration_section(self, channel_idx):
        """Create ultra-compact FILE CONFIGURATION section - NO HEADER"""
        section_widget = QWidget()
        section_layout = QHBoxLayout(section_widget)  # Direct horizontal layout
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.setSpacing(dpi_manager.scale_size(8))
        
        # File path display - ULTRA-COMPACT with improved scaling
        file_path_edit = QLineEdit()
        file_path_edit.setText(self.channel_configs[channel_idx]["file_path"])
        file_path_edit.setReadOnly(True)
        file_path_edit.setPlaceholderText("No file selected")
        
        # Improved scaling for file path edit
        edit_width = dpi_manager.scale_size(220)
        edit_height = dpi_manager.scale_size(26)
        
        file_path_edit.setFixedWidth(edit_width)
        file_path_edit.setFixedHeight(edit_height)
        file_path_edit.setStyleSheet(f"""
            QLineEdit {{
                font-size: {dpi_manager.scale_font_size(10)}px;
                padding: {dpi_manager.scale_size(6)}px;
                border: 2px solid #4A4A4A;
                border-radius: {dpi_manager.scale_size(3)}px;
                background: #2A2A2A;
                color: #FFFFFF;
            }}
        """)
        
        # Browse button - ULTRA-COMPACT with improved scaling
        browse_btn = QPushButton("Browse")
        browse_btn.clicked.connect(lambda: self.browse_for_file(channel_idx, file_path_edit))
        
        # Improved scaling for browse button
        btn_width = dpi_manager.scale_size(80)
        btn_height = dpi_manager.scale_size(26)
        
        browse_btn.setFixedWidth(btn_width)
        browse_btn.setFixedHeight(btn_height)
        browse_btn.setStyleSheet(f"""
            QPushButton {{
                font-size: {dpi_manager.scale_font_size(10)}px;
                padding: {dpi_manager.scale_size(6)}px;
                border: 2px solid #4A4A4A;
                border-radius: {dpi_manager.scale_size(3)}px;
                background: #4A4A4A;
                color: #FFFFFF;
            }}
            QPushButton:hover {{
                background: #5A5A5A;
                border: 2px solid #00B4C8;
            }}
        """)
        
        # CENTER THE FILE CONTROLS
        section_layout.addStretch()
        section_layout.addWidget(file_path_edit)
        section_layout.addWidget(browse_btn)
        section_layout.addStretch()
        
        # Store references for conditional enabling
        section_widget.file_path_edit = file_path_edit
        section_widget.browse_btn = browse_btn
        
        return section_widget
    
    def create_com_port_section(self, channel_idx):
        """Create ultra-compact COM PORT section - NO HEADER"""
        section_widget = QWidget()
        section_layout = QHBoxLayout(section_widget)  # Direct horizontal layout
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.setSpacing(0)
        
        # COM port dropdown - DIRECT, NO CONTAINER
        com_combo = QComboBox()
        # Populate with available COM ports
        try:
            ports = serial.tools.list_ports.comports()
            for port in ports:
                com_combo.addItem(f"{port.device} - {port.description}")
            if not ports:
                com_combo.addItem("No COM ports available")
        except:
            com_combo.addItem("Error loading COM ports")
        
        # Set current COM port selection if available
        current_com_port = self.channel_configs[channel_idx]["com_port"]
        if current_com_port:
            # Find and select the matching COM port
            for i in range(com_combo.count()):
                item_text = com_combo.itemText(i)
                if item_text.startswith(current_com_port):
                    com_combo.setCurrentIndex(i)
                    break
        
        # Improved scaling for COM port dropdown
        dropdown_width = dpi_manager.scale_size(300)
        dropdown_height = dpi_manager.scale_size(26)
        
        com_combo.setFixedWidth(dropdown_width)
        com_combo.setFixedHeight(dropdown_height)
        com_combo.setStyleSheet(f"""
            QComboBox {{
                font-size: {dpi_manager.scale_font_size(10)}px;
                padding: {dpi_manager.scale_size(6)}px;
                border: 2px solid #4A4A4A;
                border-radius: {dpi_manager.scale_size(3)}px;
                background: #3A3A3A;
                color: #FFFFFF;
            }}
            QComboBox:hover {{
                border: 2px solid #00B4C8;
            }}
        """)
        
        # CENTER THE COM DROPDOWN
        section_layout.addStretch()
        section_layout.addWidget(com_combo)
        section_layout.addStretch()
        
        # Store reference for conditional enabling
        section_widget.com_combo = com_combo
        
        # CRITICAL FIX: Connect COM port selection to save COM port
        com_combo.currentTextChanged.connect(lambda text, ch=channel_idx: self.on_com_port_changed(ch, text))
        
        return section_widget
    
    def create_data_configuration_section(self, channel_idx):
        """Create ultra-compact DATA CONFIGURATION section - NO HEADERS"""
        section_widget = QWidget()
        section_layout = QVBoxLayout(section_widget)
        section_layout.setSpacing(dpi_manager.get_scaled_spacing(3))  # Ultra-minimal spacing
        section_layout.setContentsMargins(0, 0, 0, 0)

        # Data configuration controls - ULTRA-COMPACT, NO LABELS
        data_controls = [
            (["8000", "9000", "10000", "12000", "16000"], self.channel_configs[channel_idx]["sampling_rate"]),
            (["1's Complement", "2's Complement"], self.channel_configs[channel_idx]["data_format"]),
            (["int8", "int16", "int32", "Float"], self.channel_configs[channel_idx]["bit_depth"]),
            (["Little Endian", "Big Endian"], self.channel_configs[channel_idx]["endianness"])
        ]

        # Map each dropdown to its config key and handler
        config_keys = ["sampling_rate", "data_format", "bit_depth", "endianness"]
        handler_methods = [self.on_sampling_rate_changed, self.on_data_format_changed, self.on_bit_depth_changed, self.on_endianness_changed]

        for idx, (items, current_value) in enumerate(data_controls):
            # Direct dropdown container - NO LABELS
            dropdown_container = QWidget()
            dropdown_layout = QHBoxLayout(dropdown_container)
            dropdown_layout.setContentsMargins(0, 0, 0, 0)
            dropdown_layout.setSpacing(0)

            # ComboBox - ULTRA-COMPACT, DIRECT with improved scaling
            combo = QComboBox()
            combo.addItems(items)
            if current_value in items:
                combo.setCurrentText(current_value)

            # Improved scaling for data configuration dropdowns
            dropdown_width = dpi_manager.scale_size(300)
            dropdown_height = dpi_manager.scale_size(26)

            combo.setFixedWidth(dropdown_width)
            combo.setFixedHeight(dropdown_height)
            combo.setStyleSheet(f"""
                QComboBox {{
                    font-size: {dpi_manager.scale_font_size(10)}px;
                    padding: {dpi_manager.scale_size(6)}px;
                    border: 2px solid #4A4A4A;
                    border-radius: {dpi_manager.scale_size(3)}px;
                    background: #3A3A3A;
                    color: #FFFFFF;
                }}
                QComboBox:hover {{
                    border: 2px solid #00B4C8;
                }}
            """)

            # Connect change signal to handler
            combo.currentTextChanged.connect(lambda value, ch=channel_idx, key=config_keys[idx], handler=handler_methods[idx]: handler(ch, value))

            # CENTER THE DROPDOWN
            dropdown_layout.addStretch()
            dropdown_layout.addWidget(combo)
            dropdown_layout.addStretch()

            section_layout.addWidget(dropdown_container)

        return section_widget

    def on_sampling_rate_changed(self, channel_idx, value):
        self.channel_configs[channel_idx]["sampling_rate"] = value
        self.save_config_to_json()

    def on_data_format_changed(self, channel_idx, value):
        self.channel_configs[channel_idx]["data_format"] = value
        self.save_config_to_json()

    def on_bit_depth_changed(self, channel_idx, value):
        self.channel_configs[channel_idx]["bit_depth"] = value
        self.save_config_to_json()

    def on_endianness_changed(self, channel_idx, value):
        self.channel_configs[channel_idx]["endianness"] = value
        self.save_config_to_json()
    
    def on_source_type_changed(self, channel_idx, source_type):
        """Handle source type change while maintaining identical layout across all channels"""
        self.channel_configs[channel_idx]["source_type"] = source_type
        # Ensure all sections remain enabled and visible for consistent layout
        self.ensure_consistent_layout(channel_idx)
        self.save_config_to_json()
    
    def update_conditional_sections(self, channel_idx):
        """Ensure all sections are always visible and enabled for consistent layout"""
        # Use the standardized layout enforcement method
        self.ensure_consistent_layout(channel_idx)
    
    def browse_for_file(self, channel_idx, file_path_edit):
        """Open file dialog to browse for .bin files"""
        file_dialog = QFileDialog()
        file_path, _ = file_dialog.getOpenFileName(
            self,
            "Select Binary File",
            "",
            "Binary Files (*.bin);;All Files (*)"
        )
        
        if file_path:
            file_path_edit.setText(file_path)
            self.channel_configs[channel_idx]["file_path"] = file_path
            self.save_config_to_json()
    
    def on_com_port_changed(self, channel_idx, com_port_text):
        """Handle COM port selection change"""
        # Extract the actual COM port from the displayed text (e.g., "COM3 - USB Serial Port")
        com_port = com_port_text.split(' - ')[0] if ' - ' in com_port_text else com_port_text
        
        # Update channel configuration
        self.channel_configs[channel_idx]["com_port"] = com_port
        
        # Save to JSON
        self.save_config_to_json()
        
        print(f"✅ COM port updated for CH{channel_idx + 1}: {com_port}")
    
    def save_config_to_json(self):
        """Save current configuration to centralized connect_config.json"""
        try:
            # Load current config to preserve other settings
            current_config = {}
            try:
                with open(self.config_file_path, 'r') as f:
                    current_config = json.load(f)
            except:
                # If file doesn't exist, start with base structure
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
            import tempfile
            import shutil
            import os
            
            # Create temporary file
            temp_dir = os.path.dirname(os.path.abspath(self.config_file_path))
            with tempfile.NamedTemporaryFile(mode='w', dir=temp_dir, delete=False, suffix='.tmp') as tf:
                json.dump(current_config, tf, indent=4)
                temp_file = tf.name
            
            # Atomic move
            shutil.move(temp_file, self.config_file_path)
            print(f"✅ Configuration saved to {self.config_file_path}")
            
            # Emit signals to notify that configuration has changed
            self.configurationChanged.emit()
            self.backendActivationRequested.emit(current_config)
            
        except Exception as e:
            print(f"❌ Error saving configuration: {e}")
    
    def applyCustomStyling(self):
        """Apply custom styling to the dialog with improved scaling"""
        self.setStyleSheet(f"""
            QDialog {{
                background: #2A2A2A;
                color: #FFFFFF;
            }}
            
            QTabWidget::pane {{
                border: 2px solid #4A4A4A;
                background: #3A3A3A;
                border-radius: {dpi_manager.scale_size(8)}px;
            }}
            
            QTabWidget::tab-bar {{
                alignment: center;
            }}
            
            QTabBar::tab {{
                background: #4A4A4A;
                color: #FFFFFF;
                padding: {dpi_manager.scale_size(12)}px {dpi_manager.scale_size(40)}px;
                margin: {dpi_manager.scale_size(3)}px;
                border-radius: {dpi_manager.scale_size(6)}px;
                font-family: "{FONTS.get('medium', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(12)}px;
                min-height: {dpi_manager.scale_size(16)}px;
                min-width: {dpi_manager.scale_size(120)}px;
            }}
            
            QTabBar::tab:selected {{
                background: #00B4C8;
                color: #FFFFFF;
            }}
            
            QTabBar::tab:hover {{
                background: #5A5A5A;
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
            
            QRadioButton {{
                color: #FFFFFF;
                font-family: "{FONTS.get('regular', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(12)}px;
                padding: {dpi_manager.scale_size(8)}px;
                margin: {dpi_manager.scale_size(5)}px 0px;
            }}
            
            QRadioButton::indicator {{
                width: {dpi_manager.scale_size(16)}px;
                height: {dpi_manager.scale_size(16)}px;
                border-radius: {dpi_manager.scale_size(8)}px;
                border: 2px solid #4A4A4A;
                background: #2A2A2A;
            }}
            
            QRadioButton::indicator:checked {{
                background: #00B4C8;
                border: 2px solid #00B4C8;
            }}
            
            QComboBox, QLineEdit {{
                background: #4A4A4A;
                color: #FFFFFF;
                border: 1px solid #5A5A5A;
                border-radius: {dpi_manager.scale_size(4)}px;
                padding: {dpi_manager.scale_size(10)}px;
                margin: {dpi_manager.scale_size(3)}px 0px;
                font-family: "{FONTS.get('regular', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(12)}px;
                min-height: {dpi_manager.scale_size(16)}px;
            }}
            
            QComboBox:disabled, QLineEdit:disabled {{
                background: #3A3A3A;
                color: #888888;
                border: 1px solid #3A3A3A;
            }}
            
            QPushButton {{
                background: #4A4A4A;
                color: #FFFFFF;
                border: 1px solid #5A5A5A;
                border-radius: {dpi_manager.scale_size(6)}px;
                padding: {dpi_manager.scale_size(12)}px {dpi_manager.scale_size(20)}px;
                margin: {dpi_manager.scale_size(5)}px;
                font-family: "{FONTS.get('medium', 'Arial')}";
                font-size: {dpi_manager.scale_font_size(12)}px;
                min-height: {dpi_manager.scale_size(20)}px;
            }}
            
            QPushButton:hover {{
                background: #5A5A5A;
            }}
            
            QPushButton:pressed {{
                background: #3A3A3A;
            }}
            
            QPushButton:disabled {{
                background: #3A3A3A;
                color: #666666;
                border: 1px solid #3A3A3A;
            }}
        """)
    
    def accept(self):
        """Handle OK button click - Save configuration and trigger backend activation"""
        print("🔧 CONFIG DIALOG: OK clicked - Activating backend")
        
        try:
            # Save current configuration
            self.save_config_to_json()
            
            # Load the complete configuration for backend activation
            with open(self.config_file_path, 'r') as f:
                config_data = json.load(f)
            
            # Update backend status
            config_data["backend_status"] = {
                "is_active": True,
                "last_activation": time.time(),
                "activation_source": "configuration_dialog"
            }
            
            # Save updated status
            import tempfile
            import shutil
            import os
            
            temp_dir = os.path.dirname(os.path.abspath(self.config_file_path))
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
            QMessageBox.critical(
                self, 
                "Configuration Error", 
                f"Error saving configuration:\n{e}"
            )
    
    def reject(self):
        """Handle Cancel button click"""
        print("🔧 CONFIG DIALOG: Cancel clicked")
        super().reject()