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
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QGridLayout, QFrame, QGraphicsView,
                            QGroupBox, QSpinBox, QDial, QComboBox, QPushButton,
                            QLabel, QRadioButton, QMenuBar, QStatusBar, QMenu, 
                            QAction, QProgressBar, QSpacerItem, QSizePolicy, QTextEdit)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

# Import the existing main application class
from main import ResponsiveVirtualOscilloscope


class MainWindow(ResponsiveVirtualOscilloscope):
    def __init__(self):
        # Initialize the parent class (ResponsiveVirtualOscilloscope) first
        super().__init__()
        
        # Override the window title
        self.setWindowTitle("Oscilloscope - Main Window")
        
        # Replace the existing UI with our new layout
        self.setup_new_ui()
        
        # Connect all the controls to the existing backend functionality
        self.connect_controls_to_backend()
        
        # Initialize terminal display with sample data - matching existing implementation
        self.updateTerminalDisplay()
    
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
                border: 3px solid #555555;
                border-radius: 8px;
                margin: 0px;
            }
        """)
        self.oscilloscopeFrame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Create main horizontal layout for left and right sections inside the oscilloscope frame
        self.mainHorizontalLayout = QHBoxLayout(self.oscilloscopeFrame)
        self.mainHorizontalLayout.setContentsMargins(15, 15, 15, 15)
        self.mainHorizontalLayout.setSpacing(15)
        
        # Set size policy for central widget to expand properly
        self.centralwidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Create all panels and widgets
        self.create_left_section()
        self.create_right_section()
        
        # Set stretch factors: left section gets 70%, right section gets 30%
        self.mainHorizontalLayout.addLayout(self.leftVerticalLayout, 7)  # 70% of space
        self.mainHorizontalLayout.addLayout(self.rightVerticalLayout, 3)  # 30% of space
        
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
        
        # Add components to left section
        self.leftVerticalLayout.addWidget(self.graphframe, 3)  # Graph gets most space
        self.leftVerticalLayout.addLayout(self.channelHorizontalLayout, 1)  # Channel panels
        self.leftVerticalLayout.addWidget(self.Control_Button_Panel, 0)  # Control panel (fixed height)
        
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
        self.graphframe.setFrameShape(QFrame.NoFrame)
        self.graphframe.setFrameShadow(QFrame.Plain)
        # Ensure graph frame expands properly
        self.graphframe.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        self.graphVerticalLayout = QVBoxLayout(self.graphframe)
        self.graphVerticalLayout.setContentsMargins(0, 0, 0, 0)
        self.graphVerticalLayout.setSpacing(0)
        
        # Use the existing PyQtGraph display from parent class
        if hasattr(self, 'scope_display'):
            self.graphView = self.scope_display
            self.graphView.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.graphVerticalLayout.addWidget(self.graphView)
        else:
            # Fallback to QGraphicsView if scope_display is not available
            self.graphView = QGraphicsView()
            self.graphView.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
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
        """Create the top panels (Timebase, Trigger, Cursor)"""
        self.topPanelsHorizontalLayout = QHBoxLayout()
        self.topPanelsHorizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.topPanelsHorizontalLayout.setSpacing(6)
        # Ensure equal distribution of space among panels
        self.topPanelsHorizontalLayout.setStretch(0, 1)  # Timebase panel
        self.topPanelsHorizontalLayout.setStretch(1, 1)  # Trigger panel
        self.topPanelsHorizontalLayout.setStretch(2, 1)  # Cursor panel
        
        # Timebase Panel
        self.create_timebase_panel()
        
        # Trigger Panel
        self.create_trigger_panel()
        
        # Cursor Panel
        self.create_cursor_panel()
        
        self.topPanelsHorizontalLayout.addWidget(self.Time_Div_Pannel)
        self.topPanelsHorizontalLayout.addWidget(self.TriggerPanel)
        self.topPanelsHorizontalLayout.addWidget(self.CursorPanel)
        
    def create_fft_math_panels(self):
        """Create FFT and Math panels for the right section"""
        self.fftMathHorizontalLayout = QHBoxLayout()
        self.fftMathHorizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.fftMathHorizontalLayout.setSpacing(6)
        
        # FFT Panel
        self.create_fft_panel()
        
        # Math Panel
        self.create_math_panel()
        
        self.fftMathHorizontalLayout.addWidget(self.FFTpanel)
        self.fftMathHorizontalLayout.addWidget(self.MathPanel)
        
    def create_timebase_panel(self):
        """Create Timebase Panel"""
        self.Time_Div_Pannel = QGroupBox("Timebase")
        self.Time_Div_Pannel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Set minimum height to accommodate larger dials
        self.Time_Div_Pannel.setMinimumHeight(150)  # Reduced height to match cursor panel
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
        
        # Time base range spinbox (acts as multiplier/scale factor)
        self.timebaserange = QSpinBox()
        self.timebaserange.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        self.timebaserange.setRange(-3, 3)  # Range multiplier (-3 to +3, matching existing)
        self.timebaserange.setValue(0)  # Default multiplier (x1)
        self.timebaserange.setSuffix("x")  # Add 'x' suffix to indicate multiplier
        
        # Time base dial (fine adjustment) - matching existing range
        self.timebasedial = QDial()
        self.timebasedial.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.timebasedial.setRange(0, 100)  # Fine adjustment range (matching existing)
        self.timebasedial.setValue(25)  # Default value (matching existing initial_val=25)
        self.timebasedial.setNotchesVisible(True)  # Show notches
        self.timebasedial.setMaximumSize(120, 120)  # Increased size for timebase dial
        
        # Time base value label (shows calculated value)
        self.timebaseValueLabel = QLabel("2.5ms")  # Initial value matching existing
        self.timebaseValueLabel.setAlignment(Qt.AlignCenter)
        self.timebaseValueLabel.setStyleSheet("QLabel { background-color: #f0f0f0; border: 1px solid #ccc; padding: 2px; }")
        
        # Voltage division spinbox (acts as multiplier/scale factor)
        self.voltageDivisionSpinBox = QSpinBox()
        self.voltageDivisionSpinBox.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        self.voltageDivisionSpinBox.setRange(0, 1)  # Range multiplier (0 = volts, 1 = millivolts, matching existing)
        self.voltageDivisionSpinBox.setValue(0)  # Default multiplier (volts)
        self.voltageDivisionSpinBox.setSuffix("x")  # Add 'x' suffix to indicate multiplier
        
        # Voltage division dial (fine adjustment) - matching existing range
        self.voltagadivisondial = QDial()
        self.voltagadivisondial.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.voltagadivisondial.setRange(0, 100)  # Fine adjustment range (matching existing)
        self.voltagadivisondial.setValue(40)  # Default value (matching existing initial_val=40)
        self.voltagadivisondial.setNotchesVisible(True)  # Show notches
        self.voltagadivisondial.setMaximumSize(120, 120)  # Increased size for voltage division dial
        
        # Voltage division value label (shows calculated value)
        self.voltageValueLabel = QLabel("40.0V")  # Initial value matching existing
        self.voltageValueLabel.setAlignment(Qt.AlignCenter)
        self.voltageValueLabel.setStyleSheet("QLabel { background-color: #f0f0f0; border: 1px solid #ccc; padding: 2px; }")
        
        # Connect value changes to update calculated values
        self.timebasedial.valueChanged.connect(self.update_timebase_label)
        self.timebaserange.valueChanged.connect(self.update_timebase_label)
        self.voltagadivisondial.valueChanged.connect(self.update_voltage_label)
        self.voltageDivisionSpinBox.valueChanged.connect(self.update_voltage_label)
        
        # Add descriptive labels with white color
        timebaseRangeLabel = QLabel("Range:")
        timebaseRangeLabel.setAlignment(Qt.AlignCenter)
        timebaseRangeLabel.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        
        timebaseDialLabel = QLabel("Fine:")
        timebaseDialLabel.setAlignment(Qt.AlignCenter)
        timebaseDialLabel.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        
        timebaseValueLabel = QLabel("Value:")
        timebaseValueLabel.setAlignment(Qt.AlignCenter)
        timebaseValueLabel.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        
        voltageRangeLabel = QLabel("Range:")
        voltageRangeLabel.setAlignment(Qt.AlignCenter)
        voltageRangeLabel.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        
        voltageDialLabel = QLabel("Fine:")
        voltageDialLabel.setAlignment(Qt.AlignCenter)
        voltageDialLabel.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        
        voltageValueLabel = QLabel("Value:")
        voltageValueLabel.setAlignment(Qt.AlignCenter)
        voltageValueLabel.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        
        # Layout: Row 0 - Time base controls, Row 1 - Voltage controls
        # Time base row
        self.timeDivGridLayout.addWidget(timebaseRangeLabel, 0, 0)
        self.timeDivGridLayout.addWidget(timebaseDialLabel, 0, 1)
        self.timeDivGridLayout.addWidget(timebaseValueLabel, 0, 2)
        
        self.timeDivGridLayout.addWidget(self.timebaserange, 1, 0)
        self.timeDivGridLayout.addWidget(self.timebasedial, 1, 1)
        self.timeDivGridLayout.addWidget(self.timebaseValueLabel, 1, 2)
        
        # Voltage division row
        self.timeDivGridLayout.addWidget(voltageRangeLabel, 2, 0)
        self.timeDivGridLayout.addWidget(voltageDialLabel, 2, 1)
        self.timeDivGridLayout.addWidget(voltageValueLabel, 2, 2)
        
        self.timeDivGridLayout.addWidget(self.voltageDivisionSpinBox, 3, 0)
        self.timeDivGridLayout.addWidget(self.voltagadivisondial, 3, 1)
        self.timeDivGridLayout.addWidget(self.voltageValueLabel, 3, 2)
        
    def create_trigger_panel(self):
        """Create Trigger Panel"""
        self.TriggerPanel = QGroupBox("Trigger")
        self.TriggerPanel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Match the timebase panel size by setting minimum height
        self.TriggerPanel.setMinimumHeight(150)  # Reduced height to match cursor panel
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
        
        # Edge selection combo box - matching existing implementation
        self.Edge_Selection = QComboBox()
        self.Edge_Selection.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.Edge_Selection.setMaximumHeight(25)
        # Add edge options (matching existing format)
        self.Edge_Selection.addItems(["Rising Edge", "Falling Edge"])
        self.Edge_Selection.setCurrentText("Rising Edge")  # Set Rising Edge as default
        
        # Mode selection combo box - matching existing implementation
        self.Mode_Selection_2 = QComboBox()
        self.Mode_Selection_2.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.Mode_Selection_2.setMaximumHeight(25)
        # Add mode options with None as default (matching existing order)
        self.Mode_Selection_2.addItems(["None", "Normal", "Auto", "Single"])
        self.Mode_Selection_2.setCurrentText("None")  # Set None as default
        
        self.triggerVerticalLayout.addWidget(self.Trigger_Dial)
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
        
        # Target dropdown - matching existing implementation
        self.target_dropdown = QComboBox()
        self.target_dropdown.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.target_dropdown.setMaximumHeight(25)
        self.target_dropdown.addItems(["No Target"])
        self.target_dropdown.setEnabled(False)  # Disabled by default for "None" mode
        
        # Action dropdown - matching existing implementation
        self.action_dropdown = QComboBox()
        self.action_dropdown.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.action_dropdown.setMaximumHeight(25)
        self.action_dropdown.addItems(["Reset", "Save"])
        self.action_dropdown.setCurrentText("Reset")
        
        # Add widgets to layout
        self.cursorPanelVerticalLayout.addWidget(self.control_knob_widget)
        self.cursorPanelVerticalLayout.addWidget(self.knob_value_label)
        self.cursorPanelVerticalLayout.addWidget(self.mode_dropdown)
        self.cursorPanelVerticalLayout.addWidget(self.target_dropdown)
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
        """Create individual channel panel"""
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
        
        # Toggle button (spans 2 columns)
        button = QPushButton(title)
        button.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        setattr(self, button_name, button)
        layout.addWidget(button, 0, 0, 1, 2)
        
        # X and Y dials
        x_dial = QDial()
        x_dial.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        x_dial.setMaximumSize(60, 60)  # Limit maximum size for channel dials
        setattr(self, x_dial_name, x_dial)
        
        y_dial = QDial()
        y_dial.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        y_dial.setMaximumSize(60, 60)  # Limit maximum size for channel dials
        setattr(self, y_dial_name, y_dial)
        
        # Labels with center alignment and white color
        x_label = QLabel(x_text)
        x_label.setAlignment(Qt.AlignCenter)
        x_label.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        x_label.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        setattr(self, x_label_name, x_label)
        
        y_label = QLabel(y_text)
        y_label.setAlignment(Qt.AlignCenter)
        y_label.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        y_label.setStyleSheet("QLabel { color: white; font-weight: bold; }")
        setattr(self, y_label_name, y_label)
        
        layout.addWidget(x_dial, 1, 0)
        layout.addWidget(y_dial, 1, 1)
        layout.addWidget(x_label, 2, 0)
        layout.addWidget(y_label, 2, 1)
        
        # Store the group box as an attribute
        setattr(self, f"Channel{title[-1]}XY", group_box)
        
        
    def create_fft_panel(self):
        """Create FFT Panel"""
        self.FFTpanel = QGroupBox("FFT")
        self.FFTpanel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Set compact height to prevent overlaps
        self.FFTpanel.setMaximumHeight(120)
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
        
        # FFT toggle button
        self.FFT_Toggle = QPushButton("FFT FUNCTION")
        self.FFT_Toggle.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        
        # Channel selection combo box
        self.Channel_Selection = QComboBox()
        self.Channel_Selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        # Mode selection combo box
        self.Mode_Selection = QComboBox()
        self.Mode_Selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        # Scaling selection combo box
        self.Scaling_Selection = QComboBox()
        self.Scaling_Selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        self.fftVerticalLayout.addWidget(self.FFT_Toggle)
        self.fftVerticalLayout.addWidget(self.Channel_Selection)
        self.fftVerticalLayout.addWidget(self.Mode_Selection)
        self.fftVerticalLayout.addWidget(self.Scaling_Selection)
        
    def create_math_panel(self):
        """Create Math Panel"""
        self.MathPanel = QGroupBox("Math")
        self.MathPanel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Set compact height to prevent overlaps
        self.MathPanel.setMaximumHeight(120)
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
        
        # Math function button
        self.mathFunctionButton = QPushButton("MATH FUNCTION")
        self.mathFunctionButton.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        
        # Operation selection combo box
        self.Operation_Selection = QComboBox()
        self.Operation_Selection.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        # Channel source 1 combo box
        self.Channel_Source1 = QComboBox()
        self.Channel_Source1.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        # Channel source 2 combo box
        self.Channel_Source2 = QComboBox()
        self.Channel_Source2.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        self.mathVerticalLayout.addWidget(self.mathFunctionButton)
        self.mathVerticalLayout.addWidget(self.Operation_Selection)
        self.mathVerticalLayout.addWidget(self.Channel_Source1)
        self.mathVerticalLayout.addWidget(self.Channel_Source2)
        
    def create_cursor_toggle_panel(self):
        """Create Cursor Toggle Panel"""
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
        
        # Create radio buttons with white labels
        self.X1 = QRadioButton("X1 CURSOR")
        self.X1.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.X1.setStyleSheet("QRadioButton { color: white; font-weight: bold; }")
        
        self.X2 = QRadioButton("X2 CURSOR")
        self.X2.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.X2.setStyleSheet("QRadioButton { color: white; font-weight: bold; }")
        
        self.FFT_X = QRadioButton("FFT X CURSOR")
        self.FFT_X.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.FFT_X.setStyleSheet("QRadioButton { color: white; font-weight: bold; }")
        
        self.Y1 = QRadioButton("Y1 CURSOR")
        self.Y1.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.Y1.setStyleSheet("QRadioButton { color: white; font-weight: bold; }")
        
        self.Y2 = QRadioButton("Y2 CURSOR")
        self.Y2.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.Y2.setStyleSheet("QRadioButton { color: white; font-weight: bold; }")
        
        self.FFT_Y = QRadioButton("FFT Y CURSOR")
        self.FFT_Y.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        self.FFT_Y.setStyleSheet("QRadioButton { color: white; font-weight: bold; }")
        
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
        
        # Create control buttons (removed CONFIG button and progress bar)
        buttons = [
            ("Stop_Run_Toggle_Button", "STOP"),
            ("Clear_Toggle_Button", "CLEAR"),
            ("Measure_Toggle_Button", "MEASURE"),
            ("Auto_Toggle_Button", "AUTO"),
            ("Default_Toggle_Button", "DEFAULT"),
            ("Undo_Toggle_Button", "UNDO")
        ]
        
        for button_name, button_text in buttons:
            button = QPushButton(button_text)
            button.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
            setattr(self, button_name, button)
            self.controlHorizontalLayout.addWidget(button)
        
    def create_menu_bar(self):
        """Create menu bar and actions"""
        self.menubar = self.menuBar()
        self.menubar.setGeometry(0, 0, 800, 21)
        
        # File menu
        self.menuFile = self.menubar.addMenu("File")
        self.actionLoad_Waveform = QAction("Load Waveform", self)
        self.actionConfiguration = QAction("Configuration", self)
        self.actionExit = QAction("Exit", self)
        self.menuFile.addAction(self.actionLoad_Waveform)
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
        # Calculate actual value using existing formula
        voltage_div_base = self.voltagadivisondial.value() / 100.0 * 10.0  # Scale 0-100 to 0-10V base range
        voltage_div_range = self.voltageDivisionSpinBox.value()  # Range multiplier (0 = volts, 1 = millivolts)
        
        if voltage_div_range == 0:
            # Volts range
            actual_voltage_div = voltage_div_base
            formatted_value = f"{actual_voltage_div:.1f}V"
        else:
            # Millivolts range
            actual_voltage_div = voltage_div_base * 1000.0  # Convert to mV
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
            self.Measure_Toggle_Button.clicked.connect(self.toggleMeasurements)
        
        if hasattr(self, 'Auto_Toggle_Button'):
            self.Auto_Toggle_Button.clicked.connect(self.autoSetup)
        
        if hasattr(self, 'Default_Toggle_Button'):
            self.Default_Toggle_Button.clicked.connect(self.defaultSettings)
        
        if hasattr(self, 'Undo_Toggle_Button'):
            self.Undo_Toggle_Button.clicked.connect(self.undoLastAction)
        
        if hasattr(self, 'Config_Toggle_Button'):
            self.Config_Toggle_Button.clicked.connect(self.openConfiguration)
    
    def connect_channel_controls(self):
        """Connect channel toggle buttons and controls"""
        # Connect channel toggle buttons
        for i in range(4):
            button_name = f"CH{i+1}_Toggle_Button"
            if hasattr(self, button_name):
                button = getattr(self, button_name)
                button.clicked.connect(lambda checked, ch=i: self.toggleChannel(ch))
        
        # Connect channel X/Y dials
        for i in range(4):
            x_dial_name = f"CH{i+1}_X"
            y_dial_name = f"CH{i+1}_Y"
            
            if hasattr(self, x_dial_name):
                x_dial = getattr(self, x_dial_name)
                x_dial.valueChanged.connect(lambda value, ch=i: self.setChannelXPosition(ch, value))
            
            if hasattr(self, y_dial_name):
                y_dial = getattr(self, y_dial_name)
                y_dial.valueChanged.connect(lambda value, ch=i: self.setChannelYPosition(ch, value))
    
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
        
        # Connect target dropdown
        if hasattr(self, 'target_dropdown'):
            self.target_dropdown.currentTextChanged.connect(self.onTargetDropdownChanged)
        
        # Connect action dropdown
        if hasattr(self, 'action_dropdown'):
            self.action_dropdown.currentTextChanged.connect(self.onActionDropdownChanged)
        
        # Connect cursor toggle radio buttons
        cursor_buttons = ['X1', 'X2', 'FFT_X', 'Y1', 'Y2', 'FFT_Y']
        for button_name in cursor_buttons:
            if hasattr(self, button_name):
                button = getattr(self, button_name)
                button.toggled.connect(lambda checked, name=button_name: self.onCursorToggleChanged(name, checked))
    
    def connect_fft_math_controls(self):
        """Connect FFT and Math controls"""
        # Connect FFT controls
        if hasattr(self, 'FFT_Toggle'):
            self.FFT_Toggle.clicked.connect(self.toggleFFT)
        
        if hasattr(self, 'Channel_Selection'):
            self.Channel_Selection.currentTextChanged.connect(self.onFFTChannelChanged)
        
        if hasattr(self, 'Mode_Selection'):
            self.Mode_Selection.currentTextChanged.connect(self.onFFTModeChanged)
        
        if hasattr(self, 'Scaling_Selection'):
            self.Scaling_Selection.currentTextChanged.connect(self.onFFTScalingChanged)
        
        # Connect Math controls
        if hasattr(self, 'mathFunctionButton'):
            self.mathFunctionButton.clicked.connect(self.toggleMath)
        
        if hasattr(self, 'Operation_Selection'):
            self.Operation_Selection.currentTextChanged.connect(self.onMathOperationChanged)
        
        if hasattr(self, 'Channel_Source1'):
            self.Channel_Source1.currentTextChanged.connect(self.onMathSource1Changed)
        
        if hasattr(self, 'Channel_Source2'):
            self.Channel_Source2.currentTextChanged.connect(self.onMathSource2Changed)
    
    # Backend connection methods - these will call the existing backend methods
    def toggleRunStop(self):
        """Toggle run/stop state"""
        if hasattr(self, 'is_running'):
            self.is_running = not self.is_running
            if hasattr(self, 'Stop_Run_Toggle_Button'):
                self.Stop_Run_Toggle_Button.setText("RUN" if not self.is_running else "STOP")
            print(f"🔄 Run/Stop toggled: {'Running' if self.is_running else 'Stopped'}")
    
    def clearDisplay(self):
        """Clear the display"""
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'clearDisplay'):
            self.scope_display.clearDisplay()
        print("🧹 Display cleared")
    
    def toggleMeasurements(self):
        """Toggle measurements display"""
        if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'toggleMeasurements'):
            self.scope_display.toggleMeasurements()
        print("📊 Measurements toggled")
    
    def autoSetup(self):
        """Auto setup oscilloscope"""
        if hasattr(self, 'autoSetup'):
            super().autoSetup()
        print("⚡ Auto setup triggered")
    
    def defaultSettings(self):
        """Reset to default settings"""
        if hasattr(self, 'defaultSettings'):
            super().defaultSettings()
        print("🔄 Default settings applied")
    
    def undoLastAction(self):
        """Undo last action"""
        print("↩️ Undo last action")
    
    def openConfiguration(self):
        """Open configuration dialog"""
        if hasattr(self, 'openConfigurationDialog'):
            super().openConfigurationDialog()
        print("⚙️ Configuration dialog opened")
    
    def toggleChannel(self, channel_idx):
        """Toggle channel on/off"""
        if hasattr(self, 'channel_enabled') and channel_idx < len(self.channel_enabled):
            self.channel_enabled[channel_idx] = not self.channel_enabled[channel_idx]
            if hasattr(self, 'scope_display'):
                self.scope_display.setChannelEnabled(channel_idx, self.channel_enabled[channel_idx])
            print(f"📡 CH{channel_idx+1} {'enabled' if self.channel_enabled[channel_idx] else 'disabled'}")
    
    def setChannelXPosition(self, channel_idx, value):
        """Set channel X position"""
        if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_channel_position'):
            self.backend_manager.set_channel_position(channel_idx, xpos=value/100.0)
        print(f"📡 CH{channel_idx+1} X position: {value}")
    
    def setChannelYPosition(self, channel_idx, value):
        """Set channel Y position"""
        if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_channel_position'):
            self.backend_manager.set_channel_position(channel_idx, ypos=value/100.0)
        print(f"📡 CH{channel_idx+1} Y position: {value}")
    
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
            # Calculate actual voltage division using existing formula
            voltage_div_base = self.voltagadivisondial.value() / 100.0 * 10.0  # Scale 0-100 to 0-10V base range
            voltage_div_range = self.voltageDivisionSpinBox.value()  # Range multiplier (0 = volts, 1 = millivolts)
            
            if voltage_div_range == 0:
                # Volts range
                actual_voltage_div = voltage_div_base
            else:
                # Millivolts range
                actual_voltage_div = voltage_div_base * 1000.0  # Convert to mV
            
            # Find closest voltage division index
            voltage_divisions = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0]
            
            min_diff = abs(voltage_divisions[0] - actual_voltage_div)
            closest_index = 0
            for i, vd in enumerate(voltage_divisions):
                diff = abs(vd - actual_voltage_div)
                if diff < min_diff:
                    min_diff = diff
                    closest_index = i
            
            # Apply to all enabled channels and update scope display
            channels_updated = []
            for ch in range(4):
                # Check if channel is enabled/visible in the display
                if (hasattr(self, 'scope_display') and
                    hasattr(self.scope_display, 'channel_enabled') and
                    ch < len(self.scope_display.channel_enabled) and
                    self.scope_display.channel_enabled[ch]):
                    
                    # Update backend voltage division
                    if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_channel_vdiv'):
                        self.backend_manager.set_channel_vdiv(ch, closest_index)
                    
                    # CRITICAL: Update scope display voltage scale for Y-axis labels
                    if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'setVoltageDiv'):
                        self.scope_display.setVoltageDiv(ch, actual_voltage_div)
                        channels_updated.append(ch)
                        print(f"🔧 VOLTAGE: Updated CH{ch} voltage division to {actual_voltage_div:.6f}V")
            
            if channels_updated:
                print(f"🔧 VOLTAGE: Applied voltage division {actual_voltage_div:.6f}V to enabled channels: {channels_updated}")
            else:
                print("🔧 VOLTAGE: No enabled channels found - voltage division not applied")
            
            print(f"⚡ Voltage division changed: {actual_voltage_div:.3f}V (index: {closest_index})")
    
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
        """Handle SCP target dropdown changes - matching existing implementation"""
        # Load saved position for this target if available
        mode_text = self.mode_dropdown.currentText()
        if hasattr(self, 'saved_positions') and target_text in self.saved_positions:
            if mode_text in self.saved_positions[target_text]:
                saved_value = self.saved_positions[target_text][mode_text]
                # Use setValue() method for BipolarControlWidget compatibility
                if hasattr(self.control_knob_widget, 'setValue'):
                    self.control_knob_widget.setValue(saved_value)
                else:
                    self.control_knob_widget.setValue(saved_value)
        
        self.updateKnobValueDisplay()
        print(f"🎯 CONSOLE A: Target changed to: {target_text}")
    
    def onActionDropdownChanged(self, action_text):
        """Handle SCP action dropdown changes with cursor system integration - matching existing implementation"""
        if action_text == "Save":
            # Save current control knob position
            mode_text = self.mode_dropdown.currentText()
            target_text = self.target_dropdown.currentText()
            # Use getValue() method for BipolarControlWidget compatibility
            if hasattr(self.control_knob_widget, 'getValue'):
                current_value = self.control_knob_widget.getValue()
            else:
                current_value = self.control_knob_widget.value()
            
            if hasattr(self, 'saved_positions'):
                if target_text not in self.saved_positions:
                    self.saved_positions[target_text] = {}
                self.saved_positions[target_text][mode_text] = current_value
            
            # Save cursor configuration in display
            if hasattr(self, 'scope_display') and hasattr(self.scope_display, 'saveCursorConfiguration'):
                self.scope_display.saveCursorConfiguration()
            print(f"🎯 CONSOLE A: Saved cursor configuration for {target_text} - {mode_text}")
            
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
        """Handle cursor toggle changes"""
        if checked:
            print(f"📏 Cursor {cursor_name} enabled")
    
    def toggleFFT(self):
        """Toggle FFT display"""
        print("📊 FFT toggled")
    
    def onFFTChannelChanged(self, channel_text):
        """Handle FFT channel changes"""
        print(f"📊 FFT channel: {channel_text}")
    
    def onFFTModeChanged(self, mode_text):
        """Handle FFT mode changes"""
        print(f"📊 FFT mode: {mode_text}")
    
    def onFFTScalingChanged(self, scaling_text):
        """Handle FFT scaling changes"""
        print(f"📊 FFT scaling: {scaling_text}")
    
    def toggleMath(self):
        """Toggle Math channel"""
        if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_math_enabled'):
            # Toggle math enabled state
            current_state = getattr(self.backend_manager, 'math_enabled', False)
            self.backend_manager.set_math_enabled(not current_state)
        print("🧮 Math channel toggled")
    
    def onMathOperationChanged(self, operation):
        """Handle Math operation changes"""
        if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_math_enabled'):
            self.backend_manager.set_math_enabled(True, operation=operation)
        print(f"🧮 Math operation: {operation}")
    
    def onMathSource1Changed(self, source_text):
        """Handle Math source 1 changes"""
        try:
            source_idx = int(source_text.replace('CH', '')) - 1
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_math_enabled'):
                self.backend_manager.set_math_enabled(True, source1=source_idx)
            print(f"🧮 Math source 1: {source_text}")
        except:
            pass
    
    def onMathSource2Changed(self, source_text):
        """Handle Math source 2 changes"""
        try:
            source_idx = int(source_text.replace('CH', '')) - 1
            if hasattr(self, 'backend_manager') and hasattr(self.backend_manager, 'set_math_enabled'):
                self.backend_manager.set_math_enabled(True, source2=source_idx)
            print(f"🧮 Math source 2: {source_text}")
        except:
            pass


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
