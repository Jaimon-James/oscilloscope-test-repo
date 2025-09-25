#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Channel Configuration Dialog
Converted from ChannelConfigDialog.ui
"""

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                             QGroupBox, QPushButton, QComboBox, QLineEdit, 
                             QLabel, QDialogButtonBox, QSizePolicy)
from PyQt5.QtCore import Qt


class ChannelConfigDialog(QDialog):
    def __init__(self, parent=None):
        super(ChannelConfigDialog, self).__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        # Set dialog properties
        self.setMinimumSize(400, 300)
        self.setWindowTitle("Channel Configuration")
        self.setModal(True)
        
        # Create main layout
        self.main_vertical_layout = QVBoxLayout(self)
        self.main_vertical_layout.setContentsMargins(12, 12, 12, 12)
        self.main_vertical_layout.setSpacing(9)
        
        # Create channel selection group
        self.create_channel_selection_group()
        
        # Create configuration group
        self.create_configuration_group()
        
        # Create button box
        self.create_button_box()
        
        # Setup connections
        self.setup_connections()
        
    def create_channel_selection_group(self):
        """Create the channel selection group with CH1-CH4 buttons"""
        self.channel_selection_group = QGroupBox("Channel Selection")
        self.channel_selection_group.setSizePolicy(
            QSizePolicy.Preferred, QSizePolicy.Fixed
        )
        
        # Channel horizontal layout
        self.channel_horizontal_layout = QHBoxLayout(self.channel_selection_group)
        self.channel_horizontal_layout.setContentsMargins(6, 6, 6, 6)
        self.channel_horizontal_layout.setSpacing(6)
        
        # Create channel buttons
        self.CH1 = QPushButton("CH1")
        self.CH1.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        self.CH2 = QPushButton("CH2")
        self.CH2.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        self.CH3 = QPushButton("CH3")
        self.CH3.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        self.CH4 = QPushButton("CH4")
        self.CH4.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        # Add buttons to layout
        self.channel_horizontal_layout.addWidget(self.CH1)
        self.channel_horizontal_layout.addWidget(self.CH2)
        self.channel_horizontal_layout.addWidget(self.CH3)
        self.channel_horizontal_layout.addWidget(self.CH4)
        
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
        self.config_form_layout.setContentsMargins(6, 6, 6, 6)
        self.config_form_layout.setSpacing(6)
        
        # Source Selection
        self.source_label = QLabel("Source Selection:")
        self.source_selection = QComboBox()
        self.source_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.config_form_layout.addRow(self.source_label, self.source_selection)
        
        # Source Path
        self.source_path_label = QLabel("Source Path:")
        self.source_path_horizontal_layout = QHBoxLayout()
        self.source_path_horizontal_layout.setSpacing(6)
        
        self.source_path = QLineEdit()
        self.source_path.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        self.browse_button = QPushButton("Browse")
        self.browse_button.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        
        self.source_path_horizontal_layout.addWidget(self.source_path)
        self.source_path_horizontal_layout.addWidget(self.browse_button)
        
        self.config_form_layout.addRow(self.source_path_label, self.source_path_horizontal_layout)
        
        # COM Port
        self.com_port_label = QLabel("COM Port:")
        self.com_port_selection = QComboBox()
        self.com_port_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.config_form_layout.addRow(self.com_port_label, self.com_port_selection)
        
        # Sample Rate
        self.sample_rate_label = QLabel("Sample Rate:")
        self.samplerate_selection = QComboBox()
        self.samplerate_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.config_form_layout.addRow(self.sample_rate_label, self.samplerate_selection)
        
        # Type of Complement
        self.type_label = QLabel("Type of Complement:")
        self.typeof_complement = QComboBox()
        self.typeof_complement.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.config_form_layout.addRow(self.type_label, self.typeof_complement)
        
        # Data Type
        self.data_type_label = QLabel("Data Type:")
        self.data_type_selection = QComboBox()
        self.data_type_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.config_form_layout.addRow(self.data_type_label, self.data_type_selection)
        
        # Endian
        self.endian_label = QLabel("Endian:")
        self.endian_selection = QComboBox()
        self.endian_selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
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
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)


if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    dialog = ChannelConfigDialog()
    dialog.show()
    sys.exit(app.exec_())
