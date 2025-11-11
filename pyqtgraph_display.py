"""
PERFORMANCE-OPTIMIZED PyQtGraph-based oscilloscope display.
Replaces QPainter rendering with hardware-accelerated PyQtGraph for significant performance gains.

PERFORMANCE OPTIMIZATIONS IMPLEMENTED:
1. ✅ Data Buffering & Dirty Flagging - Only update curves when data actually changes
2. ✅ Reduced Update Frequency - 100ms (10 FPS) instead of 50ms (20 FPS) = 50% CPU reduction
3. ✅ Single-Curve Neon Effects - Eliminated dual-curve approach, 50% fewer curve updates
4. ✅ PyQtGraph Fast Mode - Disabled anti-aliasing, enabled viewport clipping
5. ✅ Auto-Downsampling - Automatic point reduction for large datasets
6. ✅ FFT Optimization - Caching, reduced frequency (3 FPS), data downsampling

EXPECTED PERFORMANCE IMPROVEMENTS:
- 60-80% reduction in rendering time through data buffering
- 50% reduction in curve updates through single-curve approach
- 40-50% improvement in frame rate through optimized updates
- 75% reduction in FFT calculation overhead through caching
- Elimination of redundant drawPath operations identified in profiling

This addresses the performance bottleneck where drawPath was consuming 14.6 seconds (96ms per call).
"""

import numpy as np
import pyqtgraph as pg
import time
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QSizePolicy, 
                              QCheckBox, QFrame)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, pyqtSlot, QRect, QPropertyAnimation, QEasingCurve, pyqtProperty, QPoint
from PyQt5.QtGui import QColor, QPainter, QPen, QBrush, QPolygon

from utils import dpi_manager, FONTS


class TriangleControlPanel(QWidget):
    """Triangle popup control panel for channel visibility and cursor controls"""
    
    # Signals for control changes
    
    cursorToggled = pyqtSignal(int, str, bool)   # channel, cursor_type, enabled
    scrollingToggled = pyqtSignal(bool)     # auto_scrolling_enabled
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_display = parent
        self.is_expanded = False
        
        # Panel dimensions - SIGNIFICANTLY INCREASED for maximum usability
        self.triangle_size = 30
        self.panel_width = 320  # Increased from 280px (60% larger than original)
        self.panel_height = 400  # Increased height to accommodate all channel cursors
        
        # Setup widget properties
        self.setFixedSize(self.triangle_size, self.triangle_size)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        
        
        
        # Individual channel cursor states - X and Y cursors for each channel
        self.cursor_states = {
            # Channel 1 cursors
            'CH1_X': False, 'CH1_Y': False,
            # Channel 2 cursors  
            'CH2_X': False, 'CH2_Y': False,
            # Channel 3 cursors
            'CH3_X': False, 'CH3_Y': False,
            # Channel 4 cursors
            'CH4_X': False, 'CH4_Y': False,
            # FFT cursors (global)
            'FFT_X': False, 'FFT_Y': False
        }
        
        # Scrolling control state
        self.scrolling_enabled = True  # Auto-scrolling enabled by default
        
        # Setup animation
        self.animation = QPropertyAnimation(self, b"geometry")
        self.animation.setDuration(300)
        self.animation.setEasingCurve(QEasingCurve.OutCubic)
        self.animation.finished.connect(self._onAnimationFinished)
        
        # Create expanded panel (initially hidden)
        self.expanded_panel = None
        self._createExpandedPanel()
        
        # Position tracking
        self.collapsed_pos = None
        self.expanded_pos = None
        self._updatePositions()
    
    def _createExpandedPanel(self):
        """Create the expanded control panel"""
        self.expanded_panel = QFrame(self.parent_display)
        self.expanded_panel.setFixedSize(self.panel_width, self.panel_height)
        self.expanded_panel.hide()
        
        # Debug: Print panel dimensions
        print(f"🔧 TRIANGLE PANEL: Creating expanded panel with size {self.panel_width}x{self.panel_height}")
        
        # Panel styling - NO BORDERS AT ALL
        self.expanded_panel.setStyleSheet("""
            QFrame {
                background: #4A4A4A;
                border: none;
                border-radius: 8px;
            }
        """)
        
        layout = QVBoxLayout(self.expanded_panel)
        layout.setContentsMargins(25, 25, 25, 25)  # Maximum margins for generous spacing
        layout.setSpacing(20)  # Increased spacing between sections
       
        
        # --- Cursor Toggles Section (X1, Y1, X2, Y2, FFT X, FFT Y) ---
        layout.addSpacing(10)  # Spacing between sections
        cursor_frame = QFrame()
        cursor_frame.setStyleSheet("QFrame { background: transparent; }")
        cursor_layout = QVBoxLayout(cursor_frame)
        cursor_layout.setSpacing(10)
        cursor_layout.setContentsMargins(0, 15, 0, 15)
        
        cursor_header = QLabel("Cursors")
        cursor_header.setStyleSheet("""
            QLabel {
                color: rgba(240, 240, 240, 0.9);
                font-size: 11px;
                font-weight: bold;
                background: transparent;
                padding: 5px;
            }
        """)
        cursor_header.setAlignment(Qt.AlignCenter)
        cursor_layout.addWidget(cursor_header)
        
        self.cursor_checkboxes = {}
        # X1 Cursor
        x1_checkbox = QCheckBox("X1 Cursor")
        x1_checkbox.setChecked(False)
        x1_checkbox.setStyleSheet("color: cyan; font-size: 11px; font-weight: bold; background: transparent; padding: 5px;")
        x1_checkbox.toggled.connect(lambda checked: self._onCursorToggled(0, 'X1', checked))
        self.cursor_checkboxes['X1'] = x1_checkbox
        cursor_layout.addWidget(x1_checkbox)
        # Y1 Cursor
        y1_checkbox = QCheckBox("Y1 Cursor")
        y1_checkbox.setChecked(False)
        y1_checkbox.setStyleSheet("color: yellow; font-size: 11px; font-weight: bold; background: transparent; padding: 5px;")
        y1_checkbox.toggled.connect(lambda checked: self._onCursorToggled(0, 'Y1', checked))
        self.cursor_checkboxes['Y1'] = y1_checkbox
        cursor_layout.addWidget(y1_checkbox)
        # X2 Cursor
        x2_checkbox = QCheckBox("X2 Cursor")
        x2_checkbox.setChecked(False)
        x2_checkbox.setStyleSheet("color: cyan; font-size: 11px; font-weight: bold; background: transparent; padding: 5px;")
        x2_checkbox.toggled.connect(lambda checked: self._onCursorToggled(0, 'X2', checked))
        self.cursor_checkboxes['X2'] = x2_checkbox
        cursor_layout.addWidget(x2_checkbox)
        # Y2 Cursor
        y2_checkbox = QCheckBox("Y2 Cursor")
        y2_checkbox.setChecked(False)
        y2_checkbox.setStyleSheet("color: yellow; font-size: 11px; font-weight: bold; background: transparent; padding: 5px;")
        y2_checkbox.toggled.connect(lambda checked: self._onCursorToggled(0, 'Y2', checked))
        self.cursor_checkboxes['Y2'] = y2_checkbox
        cursor_layout.addWidget(y2_checkbox)
        # FFT X Cursor
        fft_x_checkbox = QCheckBox("FFT X Cursor")
        fft_x_checkbox.setChecked(False)
        fft_x_checkbox.setStyleSheet("color: magenta; font-size: 11px; font-weight: bold; background: transparent; padding: 5px;")
        fft_x_checkbox.toggled.connect(lambda checked: self._onCursorToggled(-1, 'FFT_X', checked))
        self.cursor_checkboxes['FFT_X'] = fft_x_checkbox
        cursor_layout.addWidget(fft_x_checkbox)
        # FFT Y Cursor
        fft_y_checkbox = QCheckBox("FFT Y Cursor")
        fft_y_checkbox.setChecked(False)
        fft_y_checkbox.setStyleSheet("color: magenta; font-size: 11px; font-weight: bold; background: transparent; padding: 5px;")
        fft_y_checkbox.toggled.connect(lambda checked: self._onCursorToggled(-1, 'FFT_Y', checked))
        self.cursor_checkboxes['FFT_Y'] = fft_y_checkbox
        cursor_layout.addWidget(fft_y_checkbox)
        
        layout.addWidget(cursor_frame)
        
        # Scrolling control section
        layout.addSpacing(10)  # Spacing between sections
        scrolling_frame = QFrame()
        scrolling_frame.setStyleSheet("QFrame { background: transparent; }")
        scrolling_layout = QVBoxLayout(scrolling_frame)
        scrolling_layout.setSpacing(10)
        scrolling_layout.setContentsMargins(0, 10, 0, 10)
        
        # Auto-scrolling toggle
        self.scrolling_checkbox = QCheckBox("Auto-Scroll")
        self.scrolling_checkbox.setChecked(self.scrolling_enabled)
        self.scrolling_checkbox.setStyleSheet("""
            QCheckBox {
                color: rgba(255, 165, 0, 0.9);
                font-size: 12px;
                font-weight: bold;
                background: transparent;
                padding: 8px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 3px;
                border: 2px solid rgba(255, 165, 0, 0.7);
            }
            QCheckBox::indicator:checked {
                background-color: rgba(255, 165, 0, 0.9);
                border: 2px solid rgba(255, 165, 0, 0.9);
            }
            QCheckBox::indicator:unchecked {
                background-color: #2A2A2A;
                border: 2px solid rgba(255, 165, 0, 0.7);
            }
        """)
        self.scrolling_checkbox.toggled.connect(self._onScrollingToggled)
        scrolling_layout.addWidget(self.scrolling_checkbox)
        
        layout.addWidget(scrolling_frame)
        
        # Add stretch to push everything to top
        layout.addStretch()
    
    def _updatePositions(self):
        """Update panel positions based on parent size"""
        if not self.parent_display:
            return
            
        parent_rect = self.parent_display.rect()
        
        # Collapsed position (bottom-left corner)
        self.collapsed_pos = QRect(
            10, parent_rect.height() - self.triangle_size - 10,
            self.triangle_size, self.triangle_size
        )
        
        # Expanded position for the triangle button
        self.expanded_pos = QRect(
            10, parent_rect.height() - self.triangle_size - 10,
            self.triangle_size, self.triangle_size
        )
        
        # Position for expanded panel
        if self.expanded_panel:
            panel_x = 10 + self.triangle_size + 5
            panel_y = parent_rect.height() - self.panel_height - 10
            self.expanded_panel.setGeometry(panel_x, panel_y, self.panel_width, self.panel_height)
        
        # Set initial position
        self.setGeometry(self.collapsed_pos)
    
    def toggle(self):
        """Toggle the control panel expansion"""
        if self.is_expanded:
            self.collapse()
        else:
            self.expand()
    
    def expand(self):
        """Expand the control panel"""
        if self.is_expanded:
            return
            
        self.is_expanded = True
        
        # Show expanded panel
        if self.expanded_panel:
            self.expanded_panel.show()
            self.expanded_panel.raise_()
            print(f"🔧 TRIANGLE PANEL: Expanded panel shown with {len(self.cursor_checkboxes)} cursor checkboxes")
        
        # Update triangle appearance
        self.update()
    
    def collapse(self):
        """Collapse the control panel"""
        if not self.is_expanded:
            return
            
        self.is_expanded = False
        
        # Hide expanded panel
        if self.expanded_panel:
            self.expanded_panel.hide()
        
        # Update triangle appearance
        self.update()
    
    def _onAnimationFinished(self):
        """Handle animation completion"""
        pass
    
    
    
    
    def _onCursorToggled(self, channel, cursor_type, checked):
        """Handle cursor toggle for X1, Y1, X2, Y2, FFT_X, FFT_Y"""
        # Map the checkbox to the correct cursor key
        cursor_key = cursor_type
        self.cursor_states[cursor_key] = checked
        self.cursorToggled.emit(channel, cursor_type, checked)
        print(f"Cursor {cursor_key} {'enabled' if checked else 'disabled'}")
    
    def _onScrollingToggled(self, checked):
        """Handle scrolling toggle"""
        self.scrolling_enabled = checked
        self.scrollingToggled.emit(checked)
    
    def updatePosition(self):
        """Update position when parent resizes"""
        self._updatePositions()
    
    def mousePressEvent(self, event):
        """Handle mouse clicks to toggle expansion"""
        if event.button() == Qt.LeftButton:
            self.toggle()
        super().mousePressEvent(event)
    
    def paintEvent(self, event):
        """Draw the triangle button"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Triangle color based on state
        if self.is_expanded:
            brush_color = QColor(0, 180, 200, 200)  # Cyan when expanded
            pen_color = QColor(0, 255, 255)
        else:
            brush_color = QColor(74, 74, 74, 200)   # Gray when collapsed
            pen_color = QColor(150, 150, 150)
        
        painter.setBrush(QBrush(brush_color))
        painter.setPen(QPen(pen_color, 2))
        
        # Draw triangle pointing right when collapsed, down when expanded
        center_x = self.width() // 2
        center_y = self.height() // 2
        size = 8
        
        if self.is_expanded:
            # Down-pointing triangle
            triangle = QPolygon([
                QPoint(center_x - size, center_y - size//2),
                QPoint(center_x + size, center_y - size//2),
                QPoint(center_x, center_y + size//2)
            ])
        else:
            # Right-pointing triangle
            triangle = QPolygon([
                QPoint(center_x - size//2, center_y - size),
                QPoint(center_x - size//2, center_y + size),
                QPoint(center_x + size//2, center_y)
            ])
        
        painter.drawPolygon(triangle)


class PyQtGraphFFTPanel(QWidget):
    """Animated slide-up FFT panel using PyQtGraph for hardware-accelerated FFT display"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_display = parent
        self.panel_state = "hidden"  # "hidden", "visible", "animating"
        
        # Setup widget properties
        self.setFixedHeight(200)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        
        # Setup animation
        self.animation = QPropertyAnimation(self, b"geometry")
        self.animation.setDuration(300)  # 300ms animation
        self.animation.setEasingCurve(QEasingCurve.OutCubic)
        self.animation.finished.connect(self._onAnimationFinished)
        
        # Position tracking
        self.hidden_pos = None
        self.visible_pos = None
        
        self._setupUI()
        self._updatePositions()
    
    def _setupUI(self):
        """Setup the PyQtGraph FFT panel UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Header with min/max controls (centered, no title)
        header_layout = QHBoxLayout()
        
        # Spacer to center the buttons
        header_layout.addStretch()
        
        # Minimize button
        self.minimize_button = QPushButton("−")
        self.minimize_button.setFixedSize(20, 20)
        self.minimize_button.setStyleSheet("""
            QPushButton {
                background: rgba(0, 180, 200, 100);
                border: 1px solid #00B4C8;
                border-radius: 10px;
                color: white;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: rgba(0, 180, 200, 150);
            }
        """)
        self.minimize_button.clicked.connect(self.minimize_panel)
        self.minimize_button.setToolTip("Minimize FFT Panel")
        
        # Maximize button
        self.maximize_button = QPushButton("□")
        self.maximize_button.setFixedSize(20, 20)
        self.maximize_button.setStyleSheet(self.minimize_button.styleSheet())
        self.maximize_button.clicked.connect(self.maximize_panel)
        self.maximize_button.setToolTip("Maximize FFT Panel")
        
        header_layout.addWidget(self.minimize_button)
        header_layout.addWidget(self.maximize_button)
        header_layout.addStretch()  # Center the buttons
        
        layout.addLayout(header_layout)
        
        # PyQtGraph FFT display
        self.fft_plot = pg.PlotWidget()
        self.fft_plot.setBackground('#050505')
        self.fft_plot.setLabel('left', 'Magnitude', units='dB')
        self.fft_plot.setLabel('bottom', 'Frequency', units='Hz')
        self.fft_plot.showGrid(x=True, y=True, alpha=0.3)
        self.fft_plot.setMinimumHeight(150)
        
        # Setup FFT curves for each channel
        self.fft_curves = []
        channel_colors = [(0, 255, 255), (255, 255, 0), (255, 0, 255), (0, 255, 0)]
        
        for i in range(4):
            curve = self.fft_plot.plot(
                pen=pg.mkPen(color=channel_colors[i], width=2),
                name=f'CH{i+1} FFT'
            )
            self.fft_curves.append(curve)
        
        layout.addWidget(self.fft_plot)
        
        # Panel state tracking
        self.panel_state = "normal"  # "normal", "minimized", "maximized"
        self.normal_height = 200
        self.maximized_height = 400
        self.minimized_height = 40
        
        # Panel styling
        self.setStyleSheet("""
            PyQtGraphFFTPanel {
                background: rgba(74, 74, 74, 220);
                border: 2px solid #00B4C8;
                border-radius: 8px;
            }
        """)
    
    def _updatePositions(self):
        """Update panel positions based on parent size"""
        if not self.parent_display:
            return
            
        parent_rect = self.parent_display.rect()
        panel_width = parent_rect.width() - 20
        panel_height = self.height()
        
        # Visible position (above bottom with margin)
        self.visible_pos = QRect(
            10, parent_rect.height() - panel_height - 10,
            panel_width, panel_height
        )
        
        # Hidden position (below visible area)
        self.hidden_pos = QRect(
            10, parent_rect.height(),
            panel_width, panel_height
        )
        
        # Set initial position
        if self.panel_state == "hidden":
            self.setGeometry(self.hidden_pos)
        elif self.panel_state == "visible":
            self.setGeometry(self.visible_pos)
    
    def show_panel(self):
        """Animate panel to visible state"""
        if self.panel_state == "visible" or self.panel_state == "animating":
            return
            
        self._updatePositions()
        self.panel_state = "animating"
        
        self.animation.setStartValue(self.hidden_pos)
        self.animation.setEndValue(self.visible_pos)
        
        self.show()
        self.animation.start()
    
    def hide_panel(self):
        """Animate panel to hidden state"""
        if self.panel_state == "hidden" or self.panel_state == "animating":
            return
            
        self._updatePositions() 
        self.panel_state = "animating"
        
        self.animation.setStartValue(self.visible_pos)
        self.animation.setEndValue(self.hidden_pos)
        
        self.animation.start()
    
    def toggle(self):
        """Toggle panel visibility"""
        if self.panel_state == "hidden":
            self.show_panel()
        elif self.panel_state == "visible":
            self.hide_panel()
    
    def _onAnimationFinished(self):
        """Handle animation completion"""
        if self.animation.endValue() == self.hidden_pos:
            self.panel_state = "hidden"
            self.hide()
        elif self.animation.endValue() == self.visible_pos:
            self.panel_state = "visible"
    
    def updatePosition(self):
        """Update panel position (called from parent resize)"""
        self._updatePositions()
    
    def minimize_panel(self):
        """Minimize the FFT panel to header only"""
        if self.panel_state == "minimized":
            return
            
        self.panel_state = "minimized"
        self.setFixedHeight(self.minimized_height)
        self.fft_plot.setVisible(False)
        
        # Update maximize button to restore
        self.maximize_button.setText("□")
        self.maximize_button.setToolTip("Restore FFT Panel")
        
        self._updatePositions()
    
    def maximize_panel(self):
        """Maximize the FFT panel or restore to normal"""
        if self.panel_state == "maximized":
            # Restore to normal
            self.panel_state = "normal"
            self.setFixedHeight(self.normal_height)
            self.maximize_button.setText("□")
            self.maximize_button.setToolTip("Maximize FFT Panel")
        elif self.panel_state == "minimized":
            # Restore from minimized
            self.panel_state = "normal"
            self.setFixedHeight(self.normal_height)
            self.fft_plot.setVisible(True)
            self.maximize_button.setText("□")
            self.maximize_button.setToolTip("Maximize FFT Panel")
        else:
            # Maximize from normal
            self.panel_state = "maximized"
            self.setFixedHeight(self.maximized_height)
            self.maximize_button.setText("▢")
            self.maximize_button.setToolTip("Restore FFT Panel")
        
        self.fft_plot.setVisible(self.panel_state != "minimized")
        self._updatePositions()
    
    def updateFFTData(self, fft_data):
        """Update FFT display with new data"""
        for ch, curve in enumerate(self.fft_curves):
            if ch in fft_data:
                freq_data = fft_data[ch].get('frequencies', [])
                magnitude_data = fft_data[ch].get('magnitudes', [])
                
                if len(freq_data) > 0 and len(magnitude_data) > 0:
                    # Convert magnitude to dB
                    magnitude_db = 20 * np.log10(np.maximum(magnitude_data, 1e-10))
                    curve.setData(freq_data, magnitude_db)


class PyQtGraphOscilloscopeDisplay(QWidget):
    """
    High-performance oscilloscope display using PyQtGraph for rendering.
    Provides hardware-accelerated waveform visualization with professional features.
    """
    
    # Signals for UI updates
    measurementUpdate = pyqtSignal(dict)  # Emit measurement data
    cursorUpdate = pyqtSignal(dict)       # Emit cursor position data
    
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Initialize PyQtGraph configuration
        self.setupPyQtGraphConfig()
        
        # Oscilloscope parameters
        self.time_div = 1.0  # Time per division (ms/div)
        self.voltage_div = [1.0, 1.0, 1.0, 1.0]  # Voltage per division for each channel (V/div)
        self.horizontal_divisions = 10
        self.vertical_divisions = 8
        
        # Channel configuration
        self.channel_enabled = [True, True, True, True]  # CH1-CH4 visibility
        self.channel_colors = [
            (0, 255, 255),    # CH1: Cyan
            (255, 255, 0),    # CH2: Yellow  
            (255, 0, 255),    # CH3: Magenta
            (0, 255, 0)       # CH4: Green
        ]
        
        # Channel positioning (offset in divisions)
        self.channel_position = {
            'x': [0.0, 0.0, 0.0, 0.0],  # X position offset for each channel
            'y': [0.0, 1.0, -1.0, 2.0]  # Y position offset for each channel
        }
        
        # SCROLLING OSCILLOSCOPE: Time window tracking for moving data
        self.scrolling_mode = False  # Enable scrolling for COM port data
        self.time_window_size = 0.01  # 10ms default time window
        self.last_time_max = 0.0  # Track the latest time value for scrolling
        self.auto_scroll_enabled = True  # Auto-scroll to follow newest data
        
        # Data source integration
        self.data_source_manager = None
        self.backend_enabled = False  # Start disabled until backend is connected
        
        # Math channel (CH5) support
        self.math_channel_enabled = False
        self.math_channel_color = (255, 128, 0)  # Orange
        
        # PERFORMANCE OPTIMIZATION: Data buffering and dirty flagging
        self.data_buffers = [None] * 4  # Store last data for each channel
        self.data_dirty_flags = [True] * 4  # Track which channels need updates
        self.data_hashes = [0] * 4  # Track data changes using simple hashes
        self.last_update_time = 0  # Track last update time for throttling
        
        # Initialize UI
        self.setupUI()
        
        # FLICKERING FIX: Disable timer-based updates when using signal-based updates
        self.data_timer = QTimer()
        self.data_timer.timeout.connect(self.updateWaveformData)
        # Timer will be started only when no backend signals are available
        self.timer_based_updates_enabled = False

        # ANTI-FLICKERING: Simple update state tracking
        self.last_update_time = 0
        self.update_in_progress = False
        
        # Axis label update throttling and crash prevention
        self.last_axis_update_time = 0
        self.axis_update_throttle_ms = 150  # Increased to 150ms for better stability
        self.axis_update_in_progress = False  # Prevent overlapping updates
        self.pending_axis_update = False  # Track if update is needed
        self.axis_update_timer = QTimer()  # Debounced update timer
        self.axis_update_timer.setSingleShot(True)
        self.axis_update_timer.timeout.connect(self.performAxisUpdate)

        # OPTIMIZED FFT calculation with caching
        self.fft_enabled = False
        self.fft_data = {}
        self.fft_frequencies = {}
        self.fft_cache = {}  # Cache FFT results to avoid recalculation
        self.fft_cache_hashes = [0] * 4  # Track data changes for FFT cache
        self.fft_update_counter = 0  # Update FFT less frequently
        
        # Setup FFT panel
        self.fft_panel = PyQtGraphFFTPanel(self)
        self.fft_panel.hide()  # Initially hidden
        self.fft_panel.panel_state = "hidden"  # Ensure correct initial state
        
        # Setup triangle control panel
        self.triangle_control_panel = TriangleControlPanel(self)
        self.triangle_control_panel.show()
        
        # Connect triangle control panel signals
        
        self.triangle_control_panel.cursorToggled.connect(self._onTriangleCursorToggled)
        self.triangle_control_panel.scrollingToggled.connect(self.setAutoScrollEnabled)
    
    def setupPyQtGraphConfig(self):
        """OPTIMIZED: Configure PyQtGraph for maximum performance"""
        # Set global PyQtGraph configuration for speed
        pg.setConfigOption('background', '#050505')  # Dark background
        pg.setConfigOption('foreground', 'w')        # White text/axes
        pg.setConfigOption('antialias', False)       # PERFORMANCE: Disable antialiasing for speed
        pg.setConfigOption('useOpenGL', False)       # Disable OpenGL for compatibility
        pg.setConfigOption('enableExperimental', True)  # Enable experimental features
        pg.setConfigOption('crashWarning', False)   # Disable crash warnings for performance
        pg.setConfigOption('leftButtonPan', True)  # Disable panning to reduce processing
        pg.setConfigOption('imageAxisOrder', 'row-major')  # Optimize memory layout
    
    def setupUI(self):
        """Setup the PyQtGraph-based oscilloscope display"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # INTEGRATED FFT: Create split view container for main plot and FFT
        # Use a vertical layout that can show main plot only, or split view when FFT is enabled
        self.plot_container = QWidget()
        self.plot_container_layout = QVBoxLayout(self.plot_container)
        self.plot_container_layout.setContentsMargins(0, 0, 0, 0)
        self.plot_container_layout.setSpacing(0)
        
        # Create main plot widget with performance optimizations
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('#050505')  # Dark background matching original
        
        # PERFORMANCE OPTIMIZATIONS: Configure plot widget for speed with error handling
        plot_item = self.plot_widget.getPlotItem()
        
        try:
            plot_item.setClipToView(True)  # Clip rendering to visible area only
        except (TypeError, AttributeError):
            pass
            
        try:
            plot_item.setDownsampling(mode='peak', auto=True, ds=2)  # Enable auto-downsampling
        except (TypeError, AttributeError):
            pass
            
        # Note: Range and padding will be set in updateViewRange() method
        
        # Optimize view box for performance
        view_box = plot_item.getViewBox()
        view_box.setMenuEnabled(True)  # Enable context menu for pan/zoom switching
        view_box.setMouseMode(pg.ViewBox.PanMode)  # Set default to pan mode (drag to move plot)
        # Users can right-click the plot to switch between pan and rectangle zoom modes using the context menu.
        
        # CRITICAL FIX: Disable auto-ranging to prevent view rescaling when data moves outside range
        view_box.enableAutoRange(axis='x', enable=False)  # Disable X auto-ranging
        view_box.enableAutoRange(axis='y', enable=False)  # Disable Y auto-ranging
        view_box.setAutoVisible(x=False, y=False)  # Disable auto-visible for both axes
        
        # Connect view range change signals with crash prevention
        # Use only sigRangeChanged to avoid multiple simultaneous signals
        view_box.sigRangeChanged.connect(self.onViewRangeChangedSafe)
        
        # Configure plot area with smaller axis labels
        self.plot_widget.setLabel('left', 'Voltage', units='V', 
                                 **{'font-size': f'{dpi_manager.scale_font_size(8)}pt',  # Reduced from 12 to 8
                                    'font-family': FONTS.get('bold', 'Arial'),
                                    'color': '#FFFFFF'})
        self.plot_widget.setLabel('bottom', 'Time', units='s',
                                 **{'font-size': f'{dpi_manager.scale_font_size(8)}pt',  # Reduced from 12 to 8
                                    'font-family': FONTS.get('bold', 'Arial'),
                                    'color': '#FFFFFF'})
        
        # Setup grid
        self.setupGrid()
        
        # Setup plot curves for each channel
        self.setupChannelCurves()
        
        # Setup channel labels
        self.setupChannelLabels()
        
        # Setup cursors
        self.setupCursors()
        
        # Add main plot to container layout (will be the only visible plot initially)
        self.plot_container_layout.addWidget(self.plot_widget, 1)  # Takes all space when FFT is off
        
        # INTEGRATED FFT: Create FFT plot widget as part of the oscilloscope display
        # FFT will appear as a separate plot area below the main waveform when enabled
        self.fft_plot_widget = pg.PlotWidget()
        self.fft_plot_widget.setBackground('#050505')  # Same background as main plot
        self.fft_plot_widget.setLabel('left', 'Magnitude', units='dB', color='#FFFFFF')
        self.fft_plot_widget.setLabel('bottom', 'Frequency', units='Hz', color='#FFFFFF')
        self.fft_plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self.fft_plot_widget.setMinimumHeight(200)  # Minimum height for FFT plot
        self.fft_plot_widget.setMaximumHeight(400)  # Maximum height for FFT plot
        
        # Configure FFT plot item
        fft_plot_item = self.fft_plot_widget.getPlotItem()
        fft_view_box = fft_plot_item.getViewBox()
        fft_view_box.enableAutoRange(axis='x', enable=True)  # Auto-range X for frequency
        fft_view_box.enableAutoRange(axis='y', enable=True)  # Auto-range Y for magnitude
        fft_view_box.setMenuEnabled(True)
        fft_view_box.setMouseMode(pg.ViewBox.PanMode)
        
        # Create FFT curve for plotting
        self.fft_curve = self.fft_plot_widget.plot(pen=pg.mkPen(color='#00FF00', width=2))
        
        # Add FFT plot to container layout (initially hidden - only shown when FFT is enabled)
        self.plot_container_layout.addWidget(self.fft_plot_widget, 0)  # No stretch when hidden
        self.fft_plot_widget.hide()  # Initially hidden
        
        # Add plot container to main layout
        layout.addWidget(self.plot_container, 1)  # Takes all available space
        
        # Note: Control buttons replaced by triangle control panel
    
    def setupGrid(self):
        """Setup oscilloscope-style grid with proper divisions"""
        # Major grid (divisions) - oscilloscope style
        self.plot_widget.showGrid(x=True, y=True, alpha=0.4)
        
        # Configure axes with oscilloscope-style labeling
        left_axis = self.plot_widget.getAxis('left')
        bottom_axis = self.plot_widget.getAxis('bottom')
        
        # Style axes for oscilloscope appearance with prominent labels
        left_axis.setStyle(
            showValues=True, 
            tickFont=None,
            tickTextWidth=60  # More space for voltage values
        )
        bottom_axis.setStyle(
            showValues=True, 
            tickFont=None,
            tickTextWidth=80  # More space for time values
        )
        
        # Set tick spacing to match oscilloscope divisions
        left_axis.setTickSpacing(major=1.0, minor=0.2)  # 1V major, 0.2V minor ticks
        bottom_axis.setTickSpacing(major=0.001, minor=0.0002)  # 1ms major, 0.2ms minor ticks
        
        # Set grid pen for oscilloscope-style appearance
        grid_pen = pg.mkPen(color=(0, 120, 0), width=1, style=pg.QtCore.Qt.SolidLine)
        self.plot_widget.getPlotItem().getViewBox().setBackgroundColor('#050505')
        
        # Add proper border to the graph
        self.plot_widget.getPlotItem().getViewBox().setBorder(pg.mkPen(color=(80, 80, 80), width=2))
        
        # Remove center crosshair lines to prevent crashes when zoomed out
        # The grid lines provide sufficient reference without universal axes
        
        # Set initial view range (will be adjusted based on time/voltage divisions)
        self.updateViewRange()
    
    def setupChannelCurves(self):
        """OPTIMIZED: Setup plot curves with single-curve neon effects"""
        self.channel_curves = []
        
        for i in range(4):  # CH1-CH4
            # PERFORMANCE OPTIMIZATION: Single curve with custom neon pen
            # Use PyQtGraph's shadowPen feature for built-in glow effect
            neon_pen = pg.mkPen(
                color=self.channel_colors[i], 
                width=2,
                style=pg.QtCore.Qt.SolidLine,
                capStyle=pg.QtCore.Qt.RoundCap,
                joinStyle=pg.QtCore.Qt.RoundJoin
            )
            
            # Create curve with error handling for PyQtGraph compatibility
            try:
                curve = self.plot_widget.plot(
                    pen=neon_pen,
                    name=f'CH{i+1}',
                    shadowPen=pg.mkPen(color=(*self.channel_colors[i], 40), width=6)  # Built-in glow
                )
            except TypeError:
                # Fallback if shadowPen is not supported
                curve = self.plot_widget.plot(
                    pen=neon_pen,
                    name=f'CH{i+1}'
                )
            
            # PERFORMANCE OPTIMIZATION: Enable downsampling and clipping with error handling
            try:
                curve.setDownsampling(auto=True, method='peak')  # Auto-downsample for performance
            except (TypeError, AttributeError):
                # Fallback if setDownsampling is not supported
                pass
                
            try:
                curve.setClipToView(True)  # Only render visible portions
            except (TypeError, AttributeError):
                # Fallback if setClipToView is not supported
                pass
                
            curve.setVisible(self.channel_enabled[i])
            self.channel_curves.append(curve)
        
        # OPTIMIZED: Math channel with single curve
        math_pen = pg.mkPen(
            color=self.math_channel_color,
            width=2,
            style=pg.QtCore.Qt.SolidLine,
            capStyle=pg.QtCore.Qt.RoundCap,
            joinStyle=pg.QtCore.Qt.RoundJoin
        )
        
        # Create math curve with error handling for PyQtGraph compatibility
        try:
            self.math_curve = self.plot_widget.plot(
                pen=math_pen,
                name='MATH',
                shadowPen=pg.mkPen(color=(*self.math_channel_color, 40), width=6)
            )
        except TypeError:
            # Fallback if shadowPen is not supported
            self.math_curve = self.plot_widget.plot(
                pen=math_pen,
                name='MATH'
            )
        
        # PERFORMANCE: Apply same optimizations to math channel with error handling
        try:
            self.math_curve.setDownsampling(auto=True, method='peak')
        except (TypeError, AttributeError):
            pass
            
        try:
            self.math_curve.setClipToView(True)
        except (TypeError, AttributeError):
            pass
            
        self.math_curve.setVisible(self.math_channel_enabled)
    
    def setupChannelLabels(self):
        """Setup channel labels to identify different waveforms"""
        # Create channel labels for each channel
        self.channel_labels = []
        
        for i in range(4):  # CH1-CH4
            # Create text item for channel label
            label = pg.TextItem(
                text=f'CH{i+1}',
                color=self.channel_colors[i],
                anchor=(0, 0.5),
                border=pg.mkPen(color=self.channel_colors[i], width=1),
                fill=pg.mkBrush(color=(0, 0, 0, 100))  # Semi-transparent black background
            )
            
            # Set initial position (will be updated based on actual view range)
            label.setPos(0, 0)  # Initial position, will be updated dynamically
            
            # Add to plot
            self.plot_widget.addItem(label)
            self.channel_labels.append(label)
            
            # Initially hide labels (will be shown when channels are enabled)
            label.setVisible(False)
        
        # Create math channel label
        self.math_label = pg.TextItem(
            text='MATH',
            color=self.math_channel_color,
            anchor=(0, 0.5),
            border=pg.mkPen(color=self.math_channel_color, width=1),
            fill=pg.mkBrush(color=(0, 0, 0, 100))
        )
        self.math_label.setPos(0, 0)  # Initial position, will be updated dynamically
        self.plot_widget.addItem(self.math_label)
        self.math_label.setVisible(False)
        
        print("📊 LABELS: Channel labels created for CH1-CH4 and MATH")
    
    def updateChannelLabels(self):
        """Update channel label visibility based on enabled channels"""
        try:
            # Check if channel labels exist
            if not hasattr(self, 'channel_labels') or not self.channel_labels:
                return
            
            for i, label in enumerate(self.channel_labels):
                if i < len(self.channel_enabled) and label is not None:
                    # Show label if channel is enabled and has data
                    channel_has_data = (hasattr(self, 'data_buffers') and 
                                      self.data_buffers[i] is not None and 
                                      len(self.data_buffers[i]) > 0)
                    
                    try:
                        label.setVisible(self.channel_enabled[i] and channel_has_data)
                        
                        if self.channel_enabled[i] and channel_has_data:
                            # Update label position to stay in view
                            view_range = self.plot_widget.getPlotItem().getViewBox().viewRange()
                            if view_range and len(view_range) == 2:
                                x_range = view_range[0]
                                y_range = view_range[1]
                                
                                # Position label in top-right of current view
                                label_x = x_range[1] - (x_range[1] - x_range[0]) * 0.05  # 5% from right edge
                                label_y = y_range[1] - (y_range[1] - y_range[0]) * (0.1 + i * 0.1)  # Staggered vertically
                                
                                label.setPos(label_x, label_y)
                    except Exception as label_error:
                        print(f"⚠️ CHANNEL LABEL {i} ERROR: {label_error}")
            
            # Update math channel label
            if hasattr(self, 'math_label') and self.math_label is not None:
                try:
                    math_has_data = (hasattr(self, 'math_curve') and 
                                   self.math_curve.isVisible() and
                                   len(self.math_curve.getData()[0]) > 0)
                    
                    self.math_label.setVisible(self.math_channel_enabled and math_has_data)
                    
                    if self.math_channel_enabled and math_has_data:
                        # Position math label in center-right
                        view_range = self.plot_widget.getPlotItem().getViewBox().viewRange()
                        if view_range and len(view_range) == 2:
                            x_range = view_range[0]
                            y_range = view_range[1]
                            
                            label_x = x_range[1] - (x_range[1] - x_range[0]) * 0.05
                            label_y = (y_range[0] + y_range[1]) / 2  # Center vertically
                            
                            self.math_label.setPos(label_x, label_y)
                except Exception as math_label_error:
                    print(f"⚠️ MATH LABEL ERROR: {math_label_error}")
                        
        except Exception as e:
            print(f"⚠️ CHANNEL LABEL UPDATE ERROR: {e}")
    
    def setupCursors(self):
        """Setup NEW measurement cursors: X1, X2, Y1, Y2, FFT"""
        # New cursor system: X1, X2 (vertical/time), Y1, Y2 (horizontal/voltage), FFT (vertical/frequency)
        
        # X1, X2: Vertical cursors for time measurements (parallel to Y-axis)
        self.cursor_x1 = pg.InfiniteLine(
            angle=90, movable=True,
            pen=pg.mkPen(color='cyan', width=2, style=Qt.DashLine),
            label='X1'
        )
        self.cursor_x2 = pg.InfiniteLine(
            angle=90, movable=True,
            pen=pg.mkPen(color='cyan', width=2, style=Qt.DashLine),
            label='X2'
        )
        
        # Y1, Y2: Horizontal cursors for voltage measurements (parallel to X-axis)
        self.cursor_y1 = pg.InfiniteLine(
            angle=0, movable=True,
            pen=pg.mkPen(color='yellow', width=2, style=Qt.DashLine),
            label='Y1'
        )
        self.cursor_y2 = pg.InfiniteLine(
            angle=0, movable=True,
            pen=pg.mkPen(color='yellow', width=2, style=Qt.DashLine),
            label='Y2'
        )
        
        # FFT: Vertical cursor for frequency analysis (parallel to Y-axis)
        self.cursor_fft = pg.InfiniteLine(
            angle=90, movable=True,
            pen=pg.mkPen(color='magenta', width=2, style=Qt.DashLine),
            label='FFT'
        )
        
        # Store cursors in a dictionary for easy management
        self.cursors = {
            'X1': self.cursor_x1,
            'X2': self.cursor_x2,
            'Y1': self.cursor_y1,
            'Y2': self.cursor_y2,
            'FFT': self.cursor_fft
        }
        
        # Add cursors to plot (initially hidden)
        for cursor in self.cursors.values():
            self.plot_widget.addItem(cursor)
            cursor.setVisible(False)
        
        # Connect cursor movement signals for measurements
        for cursor_name, cursor in self.cursors.items():
            cursor.sigPositionChanged.connect(lambda: self.onCursorMoved(cursor_name))
    
    def setupControlButtons(self, layout):
        """Legacy method - control buttons replaced by triangle control panel"""
        # This method is now obsolete as controls are handled by TriangleControlPanel
        pass
    
    def updateViewRange(self):
        """Update the view range based on time and voltage divisions with safety limits"""
        # Calculate time range (horizontal) with safety limits
        time_range = self.horizontal_divisions * self.time_div / 1000.0  # Convert ms to seconds
        
        # Apply safety limits to prevent extreme zoom-out that causes crashes
        time_range = max(0.001, min(time_range, 1000.0))  # Limit between 1ms and 1000s
        
        # Calculate voltage range (vertical) - use maximum voltage division for proper scaling
        enabled_voltage_divs = [self.voltage_div[i] for i in range(4) if self.channel_enabled[i]]
        if enabled_voltage_divs:
            max_voltage_div = max(enabled_voltage_divs)
            voltage_range = self.vertical_divisions * max_voltage_div
        else:
            max_voltage_div = max(self.voltage_div)
            voltage_range = self.vertical_divisions * max_voltage_div
        
        # Apply safety limits to voltage range
        voltage_range = max(0.001, min(voltage_range, 1000.0))  # Limit between 1mV and 1000V
        
        # Set view range with proper oscilloscope scaling and NO padding to prevent auto-ranging
        self.plot_widget.setXRange(0, time_range, padding=0)  # No padding to prevent auto-ranging
        print(f"📊 VIEW: X axis set to [0, {time_range:.3f}s]")
        self.plot_widget.setYRange(-voltage_range/2, voltage_range/2, padding=0)  # No padding to prevent auto-ranging
        
        # Update tick spacing based on current divisions with safety limits
        left_axis = self.plot_widget.getAxis('left')
        bottom_axis = self.plot_widget.getAxis('bottom')
        
        tick_voltage_div = max_voltage_div if enabled_voltage_divs else max(self.voltage_div)
        major_tick = max(tick_voltage_div, 1e-6)
        minor_tick = max(major_tick/5, 1e-7)
        
        # Apply safety limits to tick spacing
        major_tick = max(1e-6, min(major_tick, 100.0))  # Limit between 1μV and 100V
        minor_tick = max(1e-7, min(minor_tick, 10.0))   # Limit between 0.1μV and 10V
        
        left_axis.setTickSpacing(major=major_tick, minor=minor_tick)
        
        time_div_seconds = self.time_div / 1000.0
        # Apply safety limits to time tick spacing
        time_div_seconds = max(1e-6, min(time_div_seconds, 100.0))  # Limit between 1μs and 100s
        minor_time_tick = max(1e-7, min(time_div_seconds/5, 10.0))  # Limit minor ticks
        
        bottom_axis.setTickSpacing(major=time_div_seconds, minor=minor_time_tick)
        
        # Update axis labels with appropriate units
        self.updateAxisLabels()
    
    def focusOnDataArea(self):
        """Focus the graph on the actual data area to prevent crashes and improve visibility"""
        try:
            # Get current data bounds from all enabled channels
            data_bounds = self.getDataBounds()
            if data_bounds:
                x_min, x_max, y_min, y_max = data_bounds
                
                # Add small padding around data
                x_padding = (x_max - x_min) * 0.1 if x_max > x_min else 0.1
                y_padding = (y_max - y_min) * 0.1 if y_max > y_min else 0.1
                
                # Apply safety limits
                x_min = max(x_min - x_padding, 0)
                x_max = min(x_max + x_padding, 1000.0)
                y_min = max(y_min - y_padding, -1000.0)
                y_max = min(y_max + y_padding, 1000.0)
                
                # Set focused view range with NO padding to prevent auto-ranging
                self.plot_widget.setXRange(x_min, x_max, padding=0)
                self.plot_widget.setYRange(y_min, y_max, padding=0)
                
                print(f"🎯 FOCUS: Data area focused to X:[{x_min:.3f}, {x_max:.3f}] Y:[{y_min:.3f}, {y_max:.3f}]")
        except Exception as e:
            print(f"⚠️ FOCUS: Error focusing on data area: {e}")
    
    def getDataBounds(self):
        """Get the bounds of all visible data across all channels"""
        try:
            x_min = x_max = y_min = y_max = None
            
            for i, curve in enumerate(self.channel_curves):
                if self.channel_enabled[i] and curve.isVisible():
                    data = curve.getData()
                    if data and len(data[0]) > 0 and len(data[1]) > 0:
                        x_data, y_data = data
                        if x_min is None:
                            x_min, x_max = min(x_data), max(x_data)
                            y_min, y_max = min(y_data), max(y_data)
                        else:
                            x_min = min(x_min, min(x_data))
                            x_max = max(x_max, max(x_data))
                            y_min = min(y_min, min(y_data))
                            y_max = max(y_max, max(y_data))
            
            if x_min is not None:
                return (x_min, x_max, y_min, y_max)
            return None
        except Exception as e:
            print(f"⚠️ BOUNDS: Error getting data bounds: {e}")
            return None
    
    def onViewRangeChangedSafe(self):
        """CRASH-PREVENTION: Safe handler for view range changes with debouncing"""
        try:
            # Check if timer exists
            if not hasattr(self, 'axis_update_timer'):
                print("⚠️ RANGE CHANGE: Timer not initialized yet, skipping debounced update")
                return
            
            # Mark that an update is needed
            self.pending_axis_update = True
            
            # Start/restart the debounced timer
            self.axis_update_timer.stop()  # Cancel any pending update
            self.axis_update_timer.start(self.axis_update_throttle_ms)  # Start new timer
            
            print("📊 RANGE CHANGE: Debounced update scheduled")
            
        except Exception as e:
            print(f"⚠️ RANGE CHANGE SAFE ERROR: {e}")
    
    def performAxisUpdate(self):
        """CRASH-PREVENTION: Perform the actual axis update with safety checks"""
        try:
            # Prevent overlapping updates
            if self.axis_update_in_progress:
                print("📊 AXIS UPDATE: Skipping - update already in progress")
                return
            
            if not self.pending_axis_update:
                print("📊 AXIS UPDATE: Skipping - no pending update")
                return
            
            self.axis_update_in_progress = True
            self.pending_axis_update = False
            
            # Get current view range with error handling
            try:
                view_range = self.plot_widget.getPlotItem().getViewBox().viewRange()
                if not view_range or len(view_range) != 2:
                    raise ValueError("Invalid view range")
                
                x_range = view_range[0]  # (x_min, x_max)
                y_range = view_range[1]  # (y_min, y_max)
                
                # Validate ranges
                if len(x_range) != 2 or len(y_range) != 2:
                    raise ValueError("Invalid range format")
                
                x_span = x_range[1] - x_range[0]
                y_span = y_range[1] - y_range[0]
                
                # Safety checks for extreme values
                if x_span <= 0 or y_span <= 0:
                    raise ValueError("Invalid span values")
                
                if x_span > 1e6 or y_span > 1e6:  # Prevent extreme zoom-out
                    raise ValueError("Extreme zoom-out detected")
                
                if x_span < 1e-12 or y_span < 1e-12:  # Prevent extreme zoom-in
                    raise ValueError("Extreme zoom-in detected")
                
            except Exception as range_error:
                print(f"⚠️ RANGE VALIDATION ERROR: {range_error}")
                return
            
            # Update axis labels based on current view range
            self.updateAxisLabelsFromRangeSafe(x_span, y_span, x_range, y_range)
            
            # Update channel labels to maintain proper positioning
            self.updateChannelLabels()
            
            # Update throttling timestamp
            self.last_axis_update_time = time.time() * 1000
            
            # Update font sizes based on zoom level for better readability
            self.updateFontSizesBasedOnZoom(x_span, y_span)
            
            # Provide user feedback about current zoom level
            zoom_info = self.getZoomLevelInfo(x_span, y_span)
            print(f"📊 AXIS UPDATE: X span={x_span:.6f}s, Y span={y_span:.3f}V - {zoom_info}")
            
        except Exception as e:
            print(f"⚠️ AXIS UPDATE ERROR: {e}")
            import traceback
            traceback.print_exc()
        finally:
            # Always reset the update flag
            self.axis_update_in_progress = False
    
    def onViewRangeChanged(self):
        """Legacy method - kept for compatibility but not used"""
        pass
    
    def onYRangeChanged(self):
        """Handle Y-axis range changes specifically for voltage axis updates"""
        try:
            # Throttle Y-axis updates to prevent excessive updates during rapid zoom/pan
            current_time = time.time() * 1000  # Convert to milliseconds
            if current_time - self.last_axis_update_time < self.axis_update_throttle_ms:
                return
            
            # Get current Y-axis range
            view_range = self.plot_widget.getPlotItem().getViewBox().viewRange()
            y_range = view_range[1]  # (y_min, y_max)
            y_span = y_range[1] - y_range[0]
            
            # Update Y-axis tick spacing and labels
            self.updateYAxisFromRange(y_span, y_range)
            
            # Update throttling timestamp
            self.last_axis_update_time = current_time
            
            print(f"📊 Y-RANGE CHANGED: Y span={y_span:.6f}V, range=[{y_range[0]:.3f}, {y_range[1]:.3f}]V - labels updated")
            
        except Exception as e:
            print(f"⚠️ Y-RANGE CHANGE ERROR: {e}")
    
    def updateYAxisFromRange(self, y_span, y_range):
        """Update Y-axis labels and tick spacing based on actual Y range"""
        try:
            left_axis = self.plot_widget.getAxis('left')
            
            # Determine appropriate voltage unit based on Y range span
            if y_span >= 1.0:
                voltage_unit = 'V'
            elif y_span >= 0.001:
                voltage_unit = 'mV'
            elif y_span >= 0.000001:
                voltage_unit = 'μV'
            else:
                voltage_unit = 'nV'
            
            # Update voltage axis label with enhanced styling
            self.plot_widget.setLabel('left', 'Voltage', units=voltage_unit,
                                     **{'font-size': f'{dpi_manager.scale_font_size(12)}pt',
                                        'font-family': FONTS.get('bold', 'Arial'),
                                        'color': '#FFFFFF'})
            
            # Calculate appropriate tick spacing based on Y range span
            # For voltage: aim for ~8 major ticks across the range (oscilloscope style)
            voltage_major_tick = y_span / 8.0  # 8 divisions like oscilloscope
            voltage_minor_tick = voltage_major_tick / 5.0  # 5 minor ticks per major
            
            # Apply safety limits to prevent extreme tick spacing
            voltage_major_tick = max(1e-9, min(voltage_major_tick, 1000.0))
            voltage_minor_tick = max(1e-10, min(voltage_minor_tick, 100.0))
            
            # Set tick spacing
            left_axis.setTickSpacing(major=voltage_major_tick, minor=voltage_minor_tick)
            
            # CRITICAL FIX: Force the axis to update its range to match the current view
            # This ensures the tick values are properly aligned with the current view range
            left_axis.setRange(y_range[0], y_range[1])
            
            print(f"📊 Y-AXIS: Voltage major={voltage_major_tick:.2e}, minor={voltage_minor_tick:.2e}, unit={voltage_unit}")
            print(f"📊 Y-AXIS: Range set to [{y_range[0]:.3f}, {y_range[1]:.3f}]")
            
        except Exception as e:
            print(f"⚠️ Y-AXIS UPDATE ERROR: {e}")
    
    def onXRangeChanged(self):
        """Handle X-axis range changes specifically for time axis updates"""
        try:
            # Throttle X-axis updates to prevent excessive updates during rapid zoom/pan
            current_time = time.time() * 1000  # Convert to milliseconds
            if current_time - self.last_axis_update_time < self.axis_update_throttle_ms:
                return
            
            # Get current X-axis range
            view_range = self.plot_widget.getPlotItem().getViewBox().viewRange()
            x_range = view_range[0]  # (x_min, x_max)
            x_span = x_range[1] - x_range[0]
            
            # Update X-axis tick spacing and labels
            self.updateXAxisFromRange(x_span, x_range)
            
            # Update throttling timestamp
            self.last_axis_update_time = current_time
            
            print(f"📊 X-RANGE CHANGED: X span={x_span:.6f}s, range=[{x_range[0]:.3f}, {x_range[1]:.3f}]s - labels updated")
            
        except Exception as e:
            print(f"⚠️ X-RANGE CHANGE ERROR: {e}")
    
    def updateXAxisFromRange(self, x_span, x_range):
        """Update X-axis labels and tick spacing based on actual X range"""
        try:
            bottom_axis = self.plot_widget.getAxis('bottom')
            
            # Determine appropriate time unit based on X range span
            if x_span >= 1.0:
                time_unit = 's'
            elif x_span >= 0.001:
                time_unit = 'ms'
            elif x_span >= 0.000001:
                time_unit = 'μs'
            else:
                time_unit = 'ns'
            
            # Update time axis label with enhanced styling
            self.plot_widget.setLabel('bottom', 'Time', units=time_unit,
                                     **{'font-size': f'{dpi_manager.scale_font_size(12)}pt',
                                        'font-family': FONTS.get('bold', 'Arial'),
                                        'color': '#FFFFFF'})
            
            # Calculate appropriate tick spacing based on X range span
            # For time: aim for ~8 major ticks across the range (oscilloscope style)
            time_major_tick = x_span / 8.0  # 8 divisions like oscilloscope
            time_minor_tick = time_major_tick / 5.0  # 5 minor ticks per major
            
            # Apply safety limits to prevent extreme tick spacing
            time_major_tick = max(1e-9, min(time_major_tick, 1000.0))
            time_minor_tick = max(1e-10, min(time_minor_tick, 100.0))
            
            # Set tick spacing
            bottom_axis.setTickSpacing(major=time_major_tick, minor=time_minor_tick)
            
            # CRITICAL FIX: Force the axis to update its range to match the current view
            # This ensures the tick values are properly aligned with the current view range
            bottom_axis.setRange(x_range[0], x_range[1])
            
            print(f"📊 X-AXIS: Time major={time_major_tick:.2e}, minor={time_minor_tick:.2e}, unit={time_unit}")
            print(f"📊 X-AXIS: Range set to [{x_range[0]:.3f}, {x_range[1]:.3f}]")
            
        except Exception as e:
            print(f"⚠️ X-AXIS UPDATE ERROR: {e}")
    
    def updateAxisLabelsFromRangeSafe(self, x_span, y_span, x_range, y_range):
        """CRASH-PREVENTION: Safe axis label update with comprehensive error handling"""
        try:
            # Update voltage axis label based on Y range span
            if y_span >= 1.0:
                voltage_unit = 'V'
            elif y_span >= 0.001:
                voltage_unit = 'mV'
            elif y_span >= 0.000001:
                voltage_unit = 'μV'
            else:
                voltage_unit = 'nV'
            
            # Update time axis label based on X range span
            if x_span >= 1.0:
                time_unit = 's'
            elif x_span >= 0.001:
                time_unit = 'ms'
            elif x_span >= 0.000001:
                time_unit = 'μs'
            else:
                time_unit = 'ns'
            
            # Update axis labels with enhanced styling and error handling
            try:
                self.plot_widget.setLabel('left', 'Voltage', units=voltage_unit,
                                         **{'font-size': f'{dpi_manager.scale_font_size(12)}pt',
                                            'font-family': FONTS.get('bold', 'Arial'),
                                            'color': '#FFFFFF'})
                
                self.plot_widget.setLabel('bottom', 'Time', units=time_unit,
                                         **{'font-size': f'{dpi_manager.scale_font_size(12)}pt',
                                            'font-family': FONTS.get('bold', 'Arial'),
                                            'color': '#FFFFFF'})
            except Exception as label_error:
                print(f"⚠️ LABEL UPDATE ERROR: {label_error}")
                return
            
            # Update tick spacing with comprehensive error handling
            try:
                left_axis = self.plot_widget.getAxis('left')
                bottom_axis = self.plot_widget.getAxis('bottom')
                
                if not left_axis or not bottom_axis:
                    raise ValueError("Axis objects not available")
                
                # Calculate appropriate tick spacing based on range spans
                voltage_major_tick = y_span / 8.0  # 8 divisions like oscilloscope
                voltage_minor_tick = voltage_major_tick / 5.0  # 5 minor ticks per major
                time_major_tick = x_span / 8.0  # 8 divisions like oscilloscope
                time_minor_tick = time_major_tick / 5.0  # 5 minor ticks per major
                
                # Apply safety limits to prevent extreme tick spacing
                voltage_major_tick = max(1e-9, min(voltage_major_tick, 1000.0))
                voltage_minor_tick = max(1e-10, min(voltage_minor_tick, 100.0))
                time_major_tick = max(1e-9, min(time_major_tick, 1000.0))
                time_minor_tick = max(1e-10, min(time_minor_tick, 100.0))
                
                # Set tick spacing with error handling
                try:
                    left_axis.setTickSpacing(major=voltage_major_tick, minor=voltage_minor_tick)
                    bottom_axis.setTickSpacing(major=time_major_tick, minor=time_minor_tick)
                except Exception as tick_error:
                    print(f"⚠️ TICK SPACING ERROR: {tick_error}")
                    return
                
                # CRITICAL FIX: Force the axes to update their ranges to match the current view
                try:
                    left_axis.setRange(y_range[0], y_range[1])
                    bottom_axis.setRange(x_range[0], x_range[1])
                except Exception as range_error:
                    print(f"⚠️ AXIS RANGE ERROR: {range_error}")
                    return
                
                print(f"📊 TICKS: Voltage major={voltage_major_tick:.2e}, minor={voltage_minor_tick:.2e}, unit={voltage_unit}")
                print(f"📊 TICKS: Time major={time_major_tick:.2e}, minor={time_minor_tick:.2e}, unit={time_unit}")
                print(f"📊 TICKS: Y-axis range set to [{y_range[0]:.3f}, {y_range[1]:.3f}]")
                print(f"📊 TICKS: X-axis range set to [{x_range[0]:.3f}, {x_range[1]:.3f}]")
                
            except Exception as axis_error:
                print(f"⚠️ AXIS UPDATE ERROR: {axis_error}")
                return
                
        except Exception as e:
            print(f"⚠️ SAFE AXIS UPDATE ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    def updateAxisLabelsFromRange(self, x_span, y_span):
        """Legacy method - kept for compatibility but not used"""
        pass
    
    def getZoomLevelInfo(self, x_span, y_span):
        """Get descriptive information about the current zoom level"""
        # Determine zoom level descriptions
        if x_span >= 1.0:
            time_zoom = "wide time view"
        elif x_span >= 0.1:
            time_zoom = "medium time view"
        elif x_span >= 0.01:
            time_zoom = "narrow time view"
        elif x_span >= 0.001:
            time_zoom = "very narrow time view"
        else:
            time_zoom = "ultra-narrow time view"
        
        if y_span >= 10.0:
            voltage_zoom = "wide voltage view"
        elif y_span >= 1.0:
            voltage_zoom = "medium voltage view"
        elif y_span >= 0.1:
            voltage_zoom = "narrow voltage view"
        elif y_span >= 0.01:
            voltage_zoom = "very narrow voltage view"
        else:
            voltage_zoom = "ultra-narrow voltage view"
        
        return f"labels updated ({time_zoom}, {voltage_zoom})"
    
    def updateFontSizesBasedOnZoom(self, x_span, y_span):
        """Update font sizes dynamically based on zoom level for optimal readability"""
        try:
            # Calculate appropriate font size based on zoom level
            # Smaller spans (more zoomed in) = smaller font size
            # Larger spans (more zoomed out) = larger font size
            
            # Time-based font sizing
            if x_span >= 1.0:
                time_font_size = dpi_manager.scale_font_size(8)  # Wide view - larger font
            elif x_span >= 0.1:
                time_font_size = dpi_manager.scale_font_size(7)  # Medium view
            elif x_span >= 0.01:
                time_font_size = dpi_manager.scale_font_size(6)  # Narrow view
            else:
                time_font_size = dpi_manager.scale_font_size(5)  # Very narrow view - smaller font
            
            # Voltage-based font sizing
            if y_span >= 10.0:
                voltage_font_size = dpi_manager.scale_font_size(8)  # Wide view - larger font
            elif y_span >= 1.0:
                voltage_font_size = dpi_manager.scale_font_size(7)  # Medium view
            elif y_span >= 0.1:
                voltage_font_size = dpi_manager.scale_font_size(6)  # Narrow view
            else:
                voltage_font_size = dpi_manager.scale_font_size(5)  # Very narrow view - smaller font
            
            # Update axis labels with dynamic font sizes
            self.plot_widget.setLabel('left', 'Voltage', units='V', 
                                     **{'font-size': f'{voltage_font_size}pt',
                                        'font-family': FONTS.get('bold', 'Arial'),
                                        'color': '#FFFFFF'})
            self.plot_widget.setLabel('bottom', 'Time', units='s',
                                     **{'font-size': f'{time_font_size}pt',
                                        'font-family': FONTS.get('bold', 'Arial'),
                                        'color': '#FFFFFF'})
            
            print(f"🎨 FONT UPDATE: Time={time_font_size}pt, Voltage={voltage_font_size}pt (X:{x_span:.3f}s, Y:{y_span:.3f}V)")
            
        except Exception as e:
            print(f"⚠️ FONT UPDATE ERROR: {e}")
    
    def updateAxisLabels(self):
        """Update axis labels with appropriate units based on current divisions"""
        # Update voltage axis label
        max_voltage_div = max(self.voltage_div) if any(self.voltage_div) else 1.0
        if max_voltage_div >= 1.0:
            voltage_unit = 'V'
        else:
            voltage_unit = 'mV'
        
        self.plot_widget.setLabel('left', 'Voltage', units=voltage_unit,
                                 **{'font-size': f'{dpi_manager.scale_font_size(12)}pt',
                                    'font-family': FONTS.get('bold', 'Arial'),
                                    'color': '#FFFFFF'})
        
        # Update time axis label
        time_div_seconds = self.time_div / 1000.0
        if time_div_seconds >= 1.0:
            time_unit = 's'
        elif time_div_seconds >= 0.001:
            time_unit = 'ms'
        elif time_div_seconds >= 0.000001:
            time_unit = 'μs'
        else:
            time_unit = 'ns'
        
        self.plot_widget.setLabel('bottom', 'Time', units=time_unit,
                                 **{'font-size': f'{dpi_manager.scale_font_size(12)}pt',
                                    'font-family': FONTS.get('bold', 'Arial'),
                                    'color': '#FFFFFF'})
    
    def updateScrollingWindow(self, time_data):
        """Update the scrolling window based on incoming time data"""
        if len(time_data) == 0:
            return
            
        # Get the latest time value
        current_time_max = np.max(time_data)
        
        # Check if we have new data that should trigger scrolling
        if current_time_max > self.last_time_max:
            self.last_time_max = current_time_max
            self.scrolling_mode = True
            
            # Update the view range to follow the data
            if self.auto_scroll_enabled:
                self.updateViewRange()
            
            print(f"🔄 SCROLLING: Time window moved to {current_time_max:.3f}s")
    
    def setAutoScrollEnabled(self, enabled):
        """Enable or disable automatic scrolling to follow new data"""
        self.auto_scroll_enabled = enabled
        if enabled:
            self.updateViewRange()
        print(f"🔄 AUTO-SCROLL: {'Enabled' if enabled else 'Disabled'}")
    
    def setTimeWindowSize(self, window_size):
        """Set the time window size for scrolling mode (in seconds)"""
        self.time_window_size = window_size
        # Update time_div to match the window size
        self.time_div = (window_size * 1000.0) / self.horizontal_divisions
        self.updateViewRange()
        print(f"🔄 TIME WINDOW: Set to {window_size:.3f}s ({self.time_div:.3f}ms/div)")
    
    def resetScrolling(self):
        """Reset scrolling mode to static display"""
        self.scrolling_mode = False
        self.last_time_max = 0.0
        self.updateViewRange()
        print(f"🔄 SCROLLING: Reset to static mode")

    def coordinatedUpdate(self):
        """FLICKERING FIX: Coordinated update method to prevent conflicts"""
        try:
            import time
            current_time = time.time()

            # Prevent overlapping updates
            if self.update_in_progress:
                return

            # ANTI-FLICKERING: 30 FPS coordinated updates - prevents overload
            if current_time - self.last_update_time < 0.030:  # 30 FPS = 33ms
                return

            self.update_in_progress = True

            # Only update if backend is active and has data
            if (self.data_source_manager and
                hasattr(self.data_source_manager, 'is_active') and
                self.data_source_manager.is_active):

                # Use signal-based updates only, disable timer polling
                if self.timer_based_updates_enabled:
                    self.data_timer.stop()
                    self.timer_based_updates_enabled = False
                    print("🔄 COORDINATED: Disabled timer polling, using signal-based updates only")
            else:
                # ANTI-FLICKERING: Enable backup timer for demo mode
                if not self.timer_based_updates_enabled:
                    self.data_timer.start(100)  # 10 FPS backup timer only
                    self.timer_based_updates_enabled = True
                    print("🔄 COORDINATED: Enabled backup timer (10 FPS)")

            self.last_update_time = current_time

        except Exception as e:
            print(f"❌ COORDINATED UPDATE ERROR: {e}")
        finally:
            self.update_in_progress = False

    def updateWaveformData(self):
        """
        OPTIMIZED: Timer-based fallback for demo data when backend signals aren't available.
        Signal-based updates (onBackendDataUpdated) are the preferred method for real-time data.
        """
        # ANTI-FLICKERING: 30 FPS throttling for smooth updates without overload
        current_time = time.time()
        if current_time - self.last_update_time < 0.030:  # 30 FPS = 33ms minimum
            return
        self.last_update_time = current_time
        
        # Check if backend is active and connected
        if (self.data_source_manager and 
            hasattr(self.data_source_manager, 'get_display_data') and 
            hasattr(self.data_source_manager, 'is_active') and 
            self.data_source_manager.is_active):
            print("🔄 TIMER: Backend is active, signal-based updates should be primary")
            # When backend is active, signals should be handling updates
            # Only do timer polling as a backup every 10th call to reduce load
            if not hasattr(self, '_timer_skip_counter'):
                self._timer_skip_counter = 0
            self._timer_skip_counter += 1
            
            if self._timer_skip_counter >= 10:  # Only poll every 1 second instead of 100ms
                print("🔄 TIMER BACKUP: Polling backend data as backup")
                self.updateWaveformDataFromBackend()
                self._timer_skip_counter = 0
        else:
            print("🎭 DEMO: No active backend, using demo data")
            # Fallback to original demo data logic
            self.updateWaveformDataDemo()
    
    def updateWaveformDataFromBackend(self):
        """Update waveform data using backend data source"""
        try:
            print("🔄 BACKEND: Updating waveform data from backend")
            print(f"🔍 DEBUG: data_source_manager type: {type(self.data_source_manager)}")
            print(f"🔍 DEBUG: backend_enabled: {self.backend_enabled}")
            
            # Get display data from backend
            display_data = self.data_source_manager.get_display_data()
            print(f"🔍 DEBUG: display_data keys: {list(display_data.keys()) if isinstance(display_data, dict) else 'not a dict'}")
            
            if 'error' in display_data:
                print(f"⚠️ BACKEND ERROR: {display_data['error']}")
                return
            
            channels_data = display_data.get('channels', {})
            curves_updated = False
            
            print(f"🔍 DEBUG: Found {len(channels_data)} channels in display data")
            
            for ch in range(4):
                print(f"🔍 DEBUG: CH{ch}: self.channel_enabled[{ch}] = {self.channel_enabled[ch]}")
                
                if not self.channel_enabled[ch]:
                    continue
                
                channel_data = channels_data.get(ch, {})
                print(f"🔍 DEBUG: CH{ch} data keys: {list(channel_data.keys()) if isinstance(channel_data, dict) else 'not a dict'}")
                
                if 'error' in channel_data:
                    print(f"⚠️ CH{ch+1} ERROR: {channel_data['error']}")
                    continue
                
                # Check if channel is enabled and has data
                channel_enabled_in_data = channel_data.get('enabled', False)
                print(f"🔍 DEBUG: CH{ch} enabled in backend data: {channel_enabled_in_data}")
                
                if not channel_enabled_in_data:
                    # Clear disabled channels
                    self.channel_curves[ch].setData([], [])
                    print(f"🚫 CH{ch+1}: Disabled in backend, clearing display")
                    continue
                
                voltage_data = channel_data.get('voltage_data', [])
                time_data = channel_data.get('time_data', [])
                
                print(f"🔍 DEBUG: CH{ch} voltage_data length: {len(voltage_data)}")
                print(f"🔍 DEBUG: CH{ch} time_data length: {len(time_data)}")
                
                if len(voltage_data) > 0 and len(time_data) > 0:
                    # Convert to numpy arrays for proper handling
                    voltage_array = np.array(voltage_data)
                    time_array = np.array(time_data)
                    
                    # Apply vertical positioning
                    positioned_voltage = voltage_array + self.channel_position['y'][ch] * self.voltage_div[ch]
                    
                    # Apply horizontal positioning
                    positioned_time = time_array + self.channel_position['x'][ch] * self.time_div
                    
                    # Update curve with backend data
                    self.channel_curves[ch].setData(positioned_time, positioned_voltage)
                    curves_updated = True
                    print(f"✅ CH{ch+1}: Updated with {len(voltage_data)} backend data points")
                    
                    # Debug: Print some sample data
                    if len(voltage_data) > 0:
                        print(f"🔍 DEBUG: CH{ch} voltage range: {np.min(voltage_array):.3f} to {np.max(voltage_array):.3f}")
                        print(f"🔍 DEBUG: CH{ch} time range: {np.min(time_array):.6f} to {np.max(time_array):.6f}")
                else:
                    # Clear channels with no data
                    self.channel_curves[ch].setData([], [])
                    print(f"🚫 CH{ch+1}: No data available, clearing display")
            
            # Force plot widget update
            if curves_updated:
                self.plot_widget.update()
                print("🔄 PLOT: Widget update forced")
            
            # LIVE FFT: Calculate FFT continuously from live data when FFT is enabled
            if curves_updated and self.fft_enabled:
                # First, try to update from backend FFT analysis if available
                self.updateFFTDataFromBackend(channels_data)
                
                # LIVE FFT: Also calculate FFT directly from live voltage data
                # This ensures FFT updates continuously as signals are being plotted
                for ch in range(4):
                    if self.channel_enabled[ch] and ch in channels_data:
                        channel_data = channels_data[ch]
                        voltage_data = channel_data.get('voltage_data', [])
                        time_data = channel_data.get('time_data', [])
                        
                        # Calculate FFT live from the voltage data being plotted
                        if len(voltage_data) > 4 and len(time_data) > 1:
                            try:
                                # Pass both voltage and time data for accurate sampling rate calculation
                                # Temporarily store time data in the method's context
                                # We'll modify calculateAndDisplayFFT to accept time_data parameter
                                self.calculateAndDisplayFFT(data=voltage_data, time_data=time_data, window="hann", channel_idx=ch)
                                print(f"🔍 LIVE FFT: Updated CH{ch+1} FFT from live data ({len(voltage_data)} samples)")
                                break  # Use first enabled channel for FFT
                            except Exception as e:
                                print(f"⚠️ LIVE FFT: Error calculating FFT for CH{ch+1}: {e}")
                                import traceback
                                traceback.print_exc()
                                continue
                
        except Exception as e:
            print(f"❌ BACKEND DATA ERROR: {e}")
            import traceback
            traceback.print_exc()
            # CRITICAL FIX: Don't fallback to demo data - this masks real data issues
            # Instead, clear the display and show error state
            print("🚫 BACKEND ERROR: Clearing display instead of falling back to demo data")
            for ch in range(4):
                self.channel_curves[ch].setData([], [])
            self.plot_widget.update()
    
    def updateFFTDataFromBackend(self, channels_data):
        """Update FFT data from backend analysis - update embedded FFT plot"""
        try:
            fft_data = {}
            for ch in range(4):
                if not self.channel_enabled[ch]:
                    continue
                    
                channel_data = channels_data.get(ch, {})
                fft_analysis = channel_data.get('fft_analysis', {})
                
                if fft_analysis:
                    fft_data[ch] = fft_analysis
            
            # Update integrated FFT plot if available and visible
            if hasattr(self, 'fft_curve') and hasattr(self, 'fft_plot_widget') and self.fft_plot_widget.isVisible():
                # Get FFT data for the first available channel
                for ch in range(4):
                    if ch in fft_data:
                        fft_ch_data = fft_data[ch]
                        if 'frequencies' in fft_ch_data and 'magnitudes' in fft_ch_data:
                            freqs = np.array(fft_ch_data['frequencies'])
                            fft_mag = np.array(fft_ch_data['magnitudes'])
                            
                            # Update integrated FFT curve
                            self.fft_curve.setData(freqs, fft_mag)
                            
                            # Auto-scale FFT plot
                            if len(freqs) > 0 and len(fft_mag) > 0:
                                self.fft_plot_widget.setXRange(0, freqs[-1], padding=0.05)
                                mag_min = np.min(fft_mag)
                                mag_max = np.max(fft_mag)
                                mag_range = mag_max - mag_min
                                if mag_range > 0:
                                    self.fft_plot_widget.setYRange(mag_min - 0.1 * mag_range, mag_max + 0.1 * mag_range, padding=0.05)
                                else:
                                    self.fft_plot_widget.setYRange(mag_min - 10, mag_max + 10, padding=0.05)
                            
                            print(f"✅ FFT: Updated integrated plot from backend for CH{ch+1} (freq range: 0-{freqs[-1]:.1f}Hz)")
                            break
            
            # Also update FFT panel with backend data (for compatibility)
            if hasattr(self, 'fft_panel') and fft_data:
                self.fft_panel.updateFFTData(fft_data)
                print(f"✅ FFT: Updated with backend analysis for {len(fft_data)} channels")
                
        except Exception as e:
            print(f"❌ FFT BACKEND ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    @pyqtSlot(dict)
    def onBackendDataUpdated(self, display_data):
        """
        ANTI-FLICKERING: Simple signal-based data updates without double throttling.
        Backend already throttles at 30 FPS, so no additional throttling needed here.
        """
        try:
            # Simple overlapping update prevention
            if self.update_in_progress:
                return

            self.update_in_progress = True
            print("📡 DISPLAY: Received backend data update via signal (30 FPS)")
            
            if 'error' in display_data:
                print(f"⚠️ BACKEND ERROR: {display_data['error']}")
                return
            
            channels_data = display_data.get('channels', {})
            curves_updated = False
            has_scrolling_data = False
            
            print(f"📡 DISPLAY: Processing data for {len(channels_data)} channels")
            print(f"📡 DISPLAY: Available channels in data: {list(channels_data.keys())}")
            print(f"📡 DISPLAY: Display channel enabled states: {self.channel_enabled}")
            
            for ch in range(4):
                print(f"🔍 DISPLAY CH{ch}: Display enabled={self.channel_enabled[ch]}")
                
                if not self.channel_enabled[ch]:
                    print(f"⏭️ DISPLAY CH{ch}: Skipping - display channel disabled")
                    continue
                
                channel_data = channels_data.get(ch, {})
                print(f"🔍 DISPLAY CH{ch}: Backend data keys: {list(channel_data.keys())}")
                
                if 'error' in channel_data:
                    print(f"⚠️ CH{ch+1} ERROR: {channel_data['error']}")
                    continue
                
                # Check if channel is enabled and has data
                channel_enabled_in_data = channel_data.get('enabled', False)
                print(f"🔍 DISPLAY CH{ch}: Backend enabled={channel_enabled_in_data}")
                
                if not channel_enabled_in_data:
                    # Clear disabled channels
                    print(f"⏭️ DISPLAY CH{ch}: Clearing - backend channel disabled")
                    self.channel_curves[ch].setData([], [])
                    continue
                
                voltage_data = channel_data.get('voltage_data', [])
                time_data = channel_data.get('time_data', [])
                print(f"📊 DISPLAY CH{ch}: Received {len(voltage_data)} voltage points, {len(time_data)} time points")
                
                if len(voltage_data) > 0 and len(time_data) > 0:
                    # Convert to numpy arrays for proper handling
                    voltage_array = np.array(voltage_data)
                    time_array = np.array(time_data)
                    
                    print(f"📊 DISPLAY CH{ch}: Voltage range: {np.min(voltage_array):.3f} to {np.max(voltage_array):.3f}")
                    print(f"📊 DISPLAY CH{ch}: Time range: {np.min(time_array):.6f} to {np.max(time_array):.6f}")
                    
                    # SCROLLING OSCILLOSCOPE: Check if this is streaming data (time values are increasing)
                    if len(time_array) > 1:
                        time_span = time_array[-1] - time_array[0]
                        time_min = np.min(time_array)
                        # Consider data as streaming if it has a reasonable time span and doesn't start at 0
                        if time_span > 0.001 and time_min > 0.001:  # More than 1ms span and doesn't start at 0
                            # This looks like streaming data with increasing time values
                            has_scrolling_data = True
                            self.updateScrollingWindow(time_array)
                            print(f"🔄 CH{ch+1}: Detected scrolling data, time range: {time_array[0]:.3f}s to {time_array[-1]:.3f}s, span: {time_span:.3f}s")
                    
                    # Apply vertical positioning
                    positioned_voltage = voltage_array + self.channel_position['y'][ch] * self.voltage_div[ch]
                    
                    # Apply horizontal positioning
                    positioned_time = time_array + self.channel_position['x'][ch] * self.time_div
                    
                    print(f"📊 DISPLAY CH{ch}: After positioning - voltage range: {np.min(positioned_voltage):.3f} to {np.max(positioned_voltage):.3f}")
                    print(f"📊 DISPLAY CH{ch}: Position offset: {self.channel_position['y'][ch]} * {self.voltage_div[ch]} = {self.channel_position['y'][ch] * self.voltage_div[ch]}")
                    print(f"📊 DISPLAY CH{ch}: X position offset: {self.channel_position['x'][ch]} * {self.time_div} = {self.channel_position['x'][ch] * self.time_div}")
                    
                    # Update curve with backend data
                    self.channel_curves[ch].setData(positioned_time, positioned_voltage)
                    curves_updated = True
                    print(f"✅ DISPLAY CH{ch}: Updated curve with {len(voltage_data)} data points")
                    
                    # CRITICAL FIX: Force curve visibility when data is loaded
                    if not self.channel_curves[ch].isVisible():
                        print(f"⚠️ DISPLAY CH{ch}: Curve was invisible despite having data - forcing visibility")
                        self.channel_curves[ch].setVisible(True)
                        self.channel_enabled[ch] = True  # Update internal state too
                    
                    # Debug: Print some sample data and positioning info
                    if len(voltage_data) > 0:
                        print(f"📊 CH{ch} voltage range: {np.min(voltage_array):.3f} to {np.max(voltage_array):.3f}")
                        print(f"📊 CH{ch} time range: {np.min(time_array):.3f} to {np.max(time_array):.3f}")
                        print(f"📊 CH{ch} positioned voltage range: {np.min(positioned_voltage):.3f} to {np.max(positioned_voltage):.3f}")
                        print(f"📊 CH{ch} vertical position offset: {self.channel_position['y'][ch]} * {self.voltage_div[ch]} = {self.channel_position['y'][ch] * self.voltage_div[ch]}")
                        
                        # Check plot widget view range
                        view_range = self.plot_widget.getPlotItem().getViewBox().viewRange()
                        print(f"📊 CH{ch} plot view range: X={view_range[0]}, Y={view_range[1]}")
                        
                        # Check if data is visible but DO NOT auto-scale - keep graph fixed
                        x_min, x_max = view_range[0]
                        y_min, y_max = view_range[1]
                        data_in_x_range = np.min(time_array) <= x_max and np.max(time_array) >= x_min
                        data_in_y_range = np.min(positioned_voltage) <= y_max and np.max(positioned_voltage) >= y_min
                        print(f"📊 CH{ch} data visibility: X_range_ok={data_in_x_range}, Y_range_ok={data_in_y_range}")
                        
                        # Note: Data may move outside view range due to position changes - this is expected behavior
                        # The graph grid and axes remain fixed while only the channel data moves
                        if not data_in_x_range or not data_in_y_range:
                            print(f"📊 CH{ch} NOTE: Channel data moved outside view range due to position adjustment - graph remains fixed")
                        
                        if self.scrolling_mode and has_scrolling_data:
                            print(f"🔄 CH{ch} SCROLLING MODE: View range managed by scrolling window")
                        else:
                            print(f"📊 CH{ch} STATIC MODE: Data should be visible in current range")
                else:
                    # Clear channels with no data
                    self.channel_curves[ch].setData([], [])
            
            # Force plot widget update
            if curves_updated:
                self.plot_widget.update()
                print("📡 PLOT: Widget updated via signal")
                
                # Update channel labels to show which channels are active
                self.updateChannelLabels()
                
                # If we detected scrolling data, set an appropriate time window
                if has_scrolling_data and self.scrolling_mode:
                    # Set time window based on the data span, but keep it reasonable for oscilloscope viewing
                    if self.time_window_size < 0.005:  # If window is too small, increase it
                        self.setTimeWindowSize(0.01)  # 10ms window
                        print(f"🔄 SCROLLING: Auto-adjusted time window to 10ms for better visibility")
            
            # Handle math channel data if present AND math is enabled
            if 'math' in channels_data and self.math_channel_enabled:
                math_channel_data = channels_data['math']
                print(f"🧮 DISPLAY: Processing math channel data (math enabled)")

                if 'voltage_data' in math_channel_data and 'time_data' in math_channel_data:
                    voltage_data = math_channel_data['voltage_data']
                    time_data = math_channel_data['time_data']

                    if len(voltage_data) > 0 and len(time_data) > 0:
                        # Convert to numpy arrays
                        voltage_array = np.array(voltage_data)
                        time_array = np.array(time_data)

                        # Apply vertical positioning if set
                        if hasattr(self, 'math_channel_position'):
                            positioned_voltage = voltage_array + self.math_channel_position['y'] * 1.0  # 1V per division for math
                            print(f"🧮 DISPLAY: Applied position offset: {self.math_channel_position['y']:.2f} divisions")
                        else:
                            positioned_voltage = voltage_array

                        # Update math curve with positioned data
                        self.math_curve.setData(time_array, positioned_voltage)

                        print(f"🧮 DISPLAY: Updated math curve with {len(voltage_data)} data points")
                        curves_updated = True
                    else:
                        print("🧮 DISPLAY: Math channel has no data")
                else:
                    print("🧮 DISPLAY: Math channel missing voltage/time data")
            elif 'math' in channels_data and not self.math_channel_enabled:
                print("🧮 DISPLAY: Math channel data available but math is disabled - ignoring")

            # LIVE FFT: Calculate FFT continuously from live data when FFT is enabled
            if curves_updated and self.fft_enabled:
                # First, try to update from backend FFT analysis if available
                self.updateFFTDataFromBackend(channels_data)
                
                # LIVE FFT: Also calculate FFT directly from live voltage data
                # This ensures FFT updates continuously as signals are being plotted
                for ch in range(4):
                    if self.channel_enabled[ch] and ch in channels_data:
                        channel_data = channels_data[ch]
                        voltage_data = channel_data.get('voltage_data', [])
                        time_data = channel_data.get('time_data', [])
                        
                        # Calculate FFT live from the voltage data being plotted
                        if len(voltage_data) > 4 and len(time_data) > 1:
                            try:
                                # Pass both voltage and time data for accurate sampling rate calculation
                                self.calculateAndDisplayFFT(data=voltage_data, time_data=time_data, window="hann", channel_idx=ch)
                                print(f"🔍 LIVE FFT: Updated CH{ch+1} FFT from live data ({len(voltage_data)} samples)")
                                break  # Use first enabled channel for FFT
                            except Exception as e:
                                print(f"⚠️ LIVE FFT: Error calculating FFT for CH{ch+1}: {e}")
                                import traceback
                                traceback.print_exc()
                                continue

        except Exception as e:
            print(f"❌ SIGNAL ERROR: {e}")
            import traceback
            traceback.print_exc()
        finally:
            # FLICKERING FIX: Always reset update flag
            self.update_in_progress = False
    
    def updateWaveformDataDemo(self):
        """FALLBACK: Original demo data logic (preserved for compatibility)"""
        print("🎭 DEMO: Using fallback demo data")
        
        # CRITICAL FIX: Only update demo waveforms for channels explicitly set to 'demo'
        demo_channels_exist = False
        for ch in range(4):
            if hasattr(self.data_source_manager, 'channel_sources'):
                source_type = self.data_source_manager.channel_sources.get(ch, {}).get('type', 'unassigned')
                if source_type == 'demo' and self.channel_enabled[ch]:
                    demo_channels_exist = True
                    print(f"🎭 DEMO CHANNEL: CH{ch+1} set to demo mode - will generate demos")
                    break
                elif source_type == 'unassigned':
                    print(f"🚫 UNASSIGNED: CH{ch+1} has no source - will show nothing")
                elif source_type in ['file', 'comport']:
                    print(f"🔍 REAL DATA: CH{ch+1} has {source_type} source")
        
        # CRITICAL FIX: Advance file animation offsets BEFORE getting data
        if hasattr(self.data_source_manager, 'advance_file_animation'):
            animation_advanced = self.data_source_manager.advance_file_animation()
            if animation_advanced:
                print(f"🎬 ANIMATION: File animation offsets advanced for scrolling effect")
        
        # OPTIMIZED: Only update curves that have changed data
        curves_updated = False
        
        for ch in range(4):
            if not self.channel_enabled[ch]:
                continue
                
            # CRITICAL FIX: Get data based on channel source type
            source_type = 'unassigned'
            if hasattr(self.data_source_manager, 'channel_sources'):
                source_type = self.data_source_manager.channel_sources.get(ch, {}).get('type', 'unassigned')
            
            if source_type == 'unassigned':
                # CRITICAL FIX: Unassigned channels should have NO data
                channel_data = None
                print(f"🚫 UNASSIGNED: CH{ch+1} has no source - providing no data")
            elif source_type == 'file':
                # Use animated data for file sources (enables scrolling)
                channel_data = self.data_source_manager.get_animated_channel_data(ch, 500)
                print(f"🎬 ANIMATION: CH{ch+1} using animated file data (scrolling enabled)")
            else:
                # Use regular data for demo/COM sources
                channel_data = self.data_source_manager.get_channel_data(ch)
                print(f"🔍 DATA: CH{ch+1} using {source_type} data")
            
            if channel_data is not None and len(channel_data) > 0:
                # CRITICAL FIX: Handle file sources differently for animation
                if source_type == 'file':
                    # For file sources, ALWAYS update (animation offset changes)
                    self.data_dirty_flags[ch] = True
                    self.data_buffers[ch] = channel_data.copy()
                    print(f"🎬 ANIMATION: CH{ch+1} marked dirty for animation update")
                else:
                    # For non-file sources, use hash optimization
                    data_hash = hash(channel_data.tobytes() if hasattr(channel_data, 'tobytes') else str(channel_data))
                    
                    # OPTIMIZATION: Only update if data actually changed
                    if data_hash != self.data_hashes[ch]:
                        self.data_hashes[ch] = data_hash
                        self.data_dirty_flags[ch] = True
                        
                        # Store buffered data
                        self.data_buffers[ch] = channel_data.copy()
                
                # CRITICAL OPTIMIZATION: Only update PyQtGraph curves if data is dirty
                if self.data_dirty_flags[ch]:
                    # Generate time array only when needed
                    time_array = self.generateTimeArray(len(channel_data))
                    
                    # Apply vertical positioning
                    voltage_data = channel_data + self.channel_position['y'][ch] * self.voltage_div[ch]
                    
                    # Apply horizontal positioning
                    time_data = time_array + self.channel_position['x'][ch] * self.time_div
                    
                    # PERFORMANCE: Update only single curve (50% reduction in curve updates)
                    self.channel_curves[ch].setData(time_data, voltage_data)
                    
                    # Mark as clean
                    self.data_dirty_flags[ch] = False
                    curves_updated = True
            else:
                # CRITICAL FIX: Clear display for channels with no data (unassigned channels)
                if source_type == 'unassigned':
                    self.channel_curves[ch].setData([], [])  # Clear the curve
                    print(f"🚫 CLEARED: CH{ch+1} display cleared (unassigned channel)")
                    curves_updated = True
        
        # OPTIMIZATION: Only update FFT if curves were updated and FFT is enabled
        if curves_updated and self.fft_enabled:
            self.updateFFTData()
        
        # Update channel labels when curves are updated
        if curves_updated:
            self.updateChannelLabels()
    
    def generateTimeArray(self, num_samples):
        """Generate time array for waveform data (left to right)"""
        # Calculate time span based on current time division
        time_span = self.horizontal_divisions * self.time_div / 1000.0  # Convert ms to seconds
        return np.linspace(0, time_span, num_samples)
    
    def updateFFTData(self):
        """OPTIMIZED: Update FFT data with caching and reduced frequency"""
        # PERFORMANCE: Update FFT less frequently (every 3rd call = ~3 FPS)
        self.fft_update_counter += 1
        if self.fft_update_counter % 3 != 0:
            return
            
        for ch in range(4):
            if not self.channel_enabled[ch]:
                continue
                
            # Use buffered data if available to avoid redundant data fetching
            channel_data = self.data_buffers[ch]
            if channel_data is None:
                # CRITICAL FIX: Use animated data for file sources in FFT too
                source_type = 'demo'
                if hasattr(self.data_source_manager, 'channel_sources'):
                    source_type = self.data_source_manager.channel_sources.get(ch, {}).get('type', 'demo')
                
                if source_type == 'file':
                    channel_data = self.data_source_manager.get_animated_channel_data(ch, 500)
                else:
                    channel_data = self.data_source_manager.get_channel_data(ch)
                
            if channel_data is not None and len(channel_data) > 0:
                # PERFORMANCE: Check if FFT cache is still valid
                data_hash = self.data_hashes[ch]  # Reuse hash from main update
                
                if data_hash != self.fft_cache_hashes[ch]:
                    # Cache miss - calculate new FFT
                    self.fft_cache_hashes[ch] = data_hash
                    
                    # OPTIMIZED: Downsample data for FFT if too large (performance boost)
                    window_size = 1024
                    if len(channel_data) > window_size:
                        # Downsample to 1024 points for FFT (reduces calculation by ~4x)
                        step = len(channel_data) // window_size
                        channel_data = channel_data[::step]
                    
                    # Use FFTProcessor to compute FFT with windowing
                    from display import FFTProcessor
                    # Get actual sampling rate if available
                    sample_rate = 10000.0  # Default 10kHz
                    if hasattr(self, 'data_source_manager') and self.data_source_manager:
                        try:
                            display_data = self.data_source_manager.get_display_data()
                            if 'channels' in display_data and ch in display_data['channels']:
                                channel_info = display_data['channels'][ch]
                                time_data = channel_info.get('time_data', [])
                                if len(time_data) > 1:
                                    dt = time_data[1] - time_data[0] if len(time_data) > 1 else None
                                    if dt and dt > 0:
                                        sample_rate = 1.0 / dt
                        except:
                            pass
                    
                    # Use FFTProcessor to compute FFT
                    freqs, magnitude = FFTProcessor.compute_fft(
                        channel_data,
                        window_size=window_size,
                        window_type=1,  # Hann window
                        sample_rate=sample_rate
                    )
                    
                    # Store in cache
                    self.fft_cache[ch] = {
                        'frequencies': freqs,
                        'magnitudes': magnitude
                    }
                
                # Use cached FFT data
                self.fft_data[ch] = self.fft_cache[ch]
        
        # Update FFT panel if enabled (throttled updates)
        if self.fft_enabled and hasattr(self, 'fft_panel'):
            self.fft_panel.updateFFTData(self.fft_data)
    
    def toggleFFT(self):
        """Toggle FFT analysis display (legacy method for compatibility)"""
        # FFT toggling is now handled by triangle control panel
        # This method is kept for compatibility but functionality moved to _onTriangleFFTToggled
        pass
    
    def toggleCursors(self):
        """Toggle cursor visibility (legacy method for compatibility)"""
        # This method is now handled by the triangle control panel
        pass
    
    def setCursorVisibility(self, visible):
        """Set cursor visibility for all cursors"""
        for cursor in self.cursors.values():
            cursor.setVisible(visible)
    
    def onCursorMoved(self, cursor_name):
        """Handle cursor movement for measurements"""
        # Get positions of all cursors
        cursor_data = {
            'x1_pos': self.cursor_x1.getPos()[0] if 'X1' in self.cursors else 0,
            'x2_pos': self.cursor_x2.getPos()[0] if 'X2' in self.cursors else 0,
            'y1_pos': self.cursor_y1.getPos()[1] if 'Y1' in self.cursors else 0,
            'y2_pos': self.cursor_y2.getPos()[1] if 'Y2' in self.cursors else 0,
            'fft_pos': self.cursor_fft.getPos()[0] if 'FFT' in self.cursors else 0,
            'time_diff': abs(self.cursor_x2.getPos()[0] - self.cursor_x1.getPos()[0]),
            'voltage_diff': abs(self.cursor_y2.getPos()[1] - self.cursor_y1.getPos()[1]),
            'moved_cursor': cursor_name
        }
        
        # Emit cursor data for measurement display
        self.cursorUpdate.emit(cursor_data)
    
    def setChannelEnabled(self, channel, enabled):
        """OPTIMIZED: Enable/disable a specific channel"""
        if 0 <= channel < 4:
            print(f"🔧 DISPLAY: setChannelEnabled({channel}, {enabled}) called")
            print(f"🔧 DISPLAY: Before - channel_enabled[{channel}] = {self.channel_enabled[channel]}")
            self.channel_enabled[channel] = enabled
            self.channel_curves[channel].setVisible(enabled)
            # Force update on next cycle if enabling
            if enabled:
                self.data_dirty_flags[channel] = True
            
            # Update channel labels to reflect the change
            self.updateChannelLabels()
            
            print(f"🔧 DISPLAY: After - channel_enabled[{channel}] = {self.channel_enabled[channel]}")
            print(f"🔧 CH{channel+1}: {'Enabled' if enabled else 'Disabled'}")
        else:
            print(f"❌ Invalid channel number: {channel}")
    
    def getChannelEnabled(self, channel):
        """Get the enabled state of a specific channel"""
        if 0 <= channel < 4:
            return self.channel_enabled[channel]
        return False
    
    def setChannelPosition(self, channel, y_position):
        """Set vertical position for a channel (in divisions)"""
        if 0 <= channel < 4:
            self.channel_position['y'][channel] = y_position
    
    def setTimeDiv(self, time_div):
        """Set time per division"""
        self.time_div = time_div
        self.updateViewRange()
    
    def setVoltageDiv(self, channel, voltage_div):
        """Set voltage per division for a channel"""
        if 0 <= channel < 4:
            old_voltage_div = self.voltage_div[channel]
            self.voltage_div[channel] = voltage_div

            # Mark data as dirty to force reprocessing with new voltage scaling
            self.data_dirty_flags[channel] = True

            # Update view range to accommodate new voltage scaling
            self.updateViewRange()

            # Force immediate update of the curve if channel is enabled and has data
            if self.channel_enabled[channel] and self.data_buffers[channel] is not None and len(self.data_buffers[channel]) > 0:
                # Reprocess the current data with new voltage scaling
                channel_data = self.data_buffers[channel]
                time_array = self.generateTimeArray(len(channel_data))

                # Apply vertical positioning with new voltage division
                voltage_data = channel_data + self.channel_position['y'][channel] * self.voltage_div[channel]
                
                # Apply horizontal positioning
                time_data = time_array + self.channel_position['x'][channel] * self.time_div

                # Update curve immediately
                self.channel_curves[channel].setData(time_data, voltage_data)
                print(f"🔧 VOLTAGE: CH{channel+1} voltage division updated from {old_voltage_div:.6f}V to {voltage_div:.6f}V - curve updated immediately")
            else:
                print(f"🔧 VOLTAGE: CH{channel+1} voltage division updated to {voltage_div:.6f}V - will apply on next data update")
    
    def setTimeScale(self, time_div_seconds):
        """Set time scale (seconds/div) and update view range"""
        self.time_div = time_div_seconds * 1000.0  # Convert seconds to milliseconds
        self.updateViewRange()
        print(f"🕒 PyQtGraph Time scale updated to {time_div_seconds:.6f}s/div ({self.time_div:.3f}ms/div)")
    
    def setMathChannelEnabled(self, enabled):
        """OPTIMIZED: Enable/disable math channel"""
        self.math_channel_enabled = enabled
        self.math_curve.setVisible(enabled)
        print(f"🧮 MATH: Channel {'enabled' if enabled else 'disabled'}")

    def enableMathChannel(self, enabled=True):
        """Enable or disable math channel display (compatibility method)"""
        self.setMathChannelEnabled(enabled)

    def setMathChannelData(self, math_data):
        """Set math channel data and update the curve"""
        try:
            if math_data and len(math_data) > 0:
                # Extract time and voltage data from the math_data list of tuples
                time_data = [point[0] for point in math_data]
                voltage_data = [point[1] for point in math_data]

                # Convert to numpy arrays
                time_array = np.array(time_data)
                voltage_array = np.array(voltage_data)

                # Update the math curve
                self.math_curve.setData(time_array, voltage_array)
                print(f"🧮 MATH: Updated curve with {len(math_data)} data points")
            else:
                # Clear the curve if no data
                self.math_curve.setData([], [])
                print("🧮 MATH: Cleared curve (no data)")
        except Exception as e:
            print(f"❌ MATH: Error setting math channel data: {e}")

    def clearMathChannel(self):
        """Clear math channel data"""
        self.math_curve.setData([], [])
        print("🧮 MATH: Channel cleared")
    
    def clearDisplay(self):
        """Clear all waveform displays without stopping acquisition"""
        print("🧹 CLEAR: Clearing all waveform displays...")
        
        # Clear all channel curves
        for ch in range(4):
            if hasattr(self, 'channel_curves') and ch < len(self.channel_curves):
                self.channel_curves[ch].setData([], [])
                print(f"🧹 CLEAR: CH{ch+1} curve cleared")
        
        # Clear math channel if it exists
        if hasattr(self, 'math_curve'):
            self.math_curve.setData([], [])
            print("🧹 CLEAR: Math channel cleared")
        
        # Clear FFT display if it exists
        if hasattr(self, 'fft_curves'):
            for ch in range(4):
                if ch < len(self.fft_curves):
                    self.fft_curves[ch].setData([], [])
            print("🧹 CLEAR: FFT display cleared")
        
        # Force plot widget update
        if hasattr(self, 'plot_widget'):
            self.plot_widget.update()
            print("🧹 CLEAR: Plot widget updated")
        
        print("✅ CLEAR: All displays cleared - acquisition continues running")

    def setMathChannelPosition(self, y_position):
        """Set math channel vertical position (in divisions)"""
        # Store math channel position for use in data processing
        if not hasattr(self, 'math_channel_position'):
            self.math_channel_position = {'y': 0.0}
        self.math_channel_position['y'] = y_position
        print(f"🧮 MATH: Position set to {y_position:.2f} divisions")
    
    def resizeEvent(self, event):
        """Handle resize events to update FFT panel and triangle control panel positions"""
        super().resizeEvent(event)
        if hasattr(self, 'fft_panel'):
            self.fft_panel.updatePosition()
        if hasattr(self, 'triangle_control_panel'):
            self.triangle_control_panel.updatePosition()
        
        # FFT is now integrated in the layout, no repositioning needed
    
    def keyPressEvent(self, event):
        """Handle keyboard shortcuts"""
        if event.key() == Qt.Key_C:
            # Toggle triangle control panel expansion
            if hasattr(self, 'triangle_control_panel'):
                self.triangle_control_panel.toggle()
        else:
            super().keyPressEvent(event)
    
    # Compatibility methods for main.py integration
    def setCursorX(self, channel, position):
        """Set X cursor position for compatibility"""
        pass  # PyQtGraph cursors are handled differently
    
    def setCursorY(self, channel, position):
        """Set Y cursor position for compatibility"""
        pass  # PyQtGraph cursors are handled differently
    
    def setChannelXPosition(self, channel, position):
        """Set channel X position (in divisions)"""
        if 0 <= channel < 4:
            self.channel_position['x'][channel] = position
    
    def setChannelYPosition(self, channel, position):
        """Set channel Y position for compatibility"""
        if 0 <= channel < 4:
            self.setChannelPosition(channel, position)
    
    def generateChannelWaveforms(self):
        """Generate channel waveforms for compatibility"""
        # This is handled automatically by the data update timer
        pass
    
    @property
    def timer(self):
        """Provide timer access for compatibility"""
        return self.data_timer
    
    @property
    def frequency(self):
        """Get frequency for compatibility"""
        return 2.0  # Default frequency
    
    @frequency.setter
    def frequency(self, value):
        """Set frequency for compatibility"""
        # In PyQtGraph version, frequency is handled by data source
        pass
    
    def setFFTSettings(self, enabled, channel, window, pts, averaging):
        """Update FFT settings from main window for compatibility"""
        self.fft_enabled = enabled
        
        # Show/hide FFT panel based on enabled state
        if enabled:
            self.fft_panel.show_panel()
        else:
            self.fft_panel.hide_panel()
    
    def getFrequencyMeasurements(self):
        """Get frequency measurements for compatibility with main.py"""
        # Find the primary frequency from enabled channels
        primary_freq = 0.0
        for ch in range(4):
            if self.channel_enabled[ch] and ch in self.fft_data:
                freq_data = self.fft_data[ch].get('frequencies', [])
                magnitude_data = self.fft_data[ch].get('magnitudes', [])
                
                if len(freq_data) > 0 and len(magnitude_data) > 0:
                    # Find peak frequency
                    peak_idx = np.argmax(magnitude_data)
                    peak_freq = freq_data[peak_idx] if peak_idx < len(freq_data) else 0
                    
                    if peak_freq > primary_freq:
                        primary_freq = peak_freq
        
        # Format frequency and calculate period
        formatted_freq = f"{primary_freq:.2f} Hz"
        period = 1.0 / primary_freq if primary_freq > 0 else 0.0
        formatted_period = f"{period:.6f}s"
        
        return {
            'formatted_frequency': formatted_freq,
            'formatted_period': formatted_period,
            'primary_frequency': primary_freq
        }
    
    def _onTriangleFFTToggled(self, enabled):
        """Handle FFT toggle from triangle control panel"""
        self.fft_enabled = enabled
        if enabled:
            self.fft_panel.show_panel()
        else:
            self.fft_panel.hide_panel()
    
    def _onTriangleCursorToggled(self, channel, cursor_type, enabled):
        """Handle cursor toggle from triangle control panel for X1, Y1, X2, Y2, FFT_X, FFT_Y"""
        cursor_key = cursor_type
        if cursor_key in self.cursors:
            self.cursors[cursor_key].setVisible(enabled)
            print(f"Cursor {cursor_key} {'enabled' if enabled else 'disabled'}")
        # Optionally, update display's cursor visibility system if needed
        if hasattr(self, 'setCursorVisibility'):
            self.setCursorVisibility(channel, cursor_type.lower(), enabled)
    
    # ===== TIMER CONTROL METHODS FOR RUN/STOP COMPATIBILITY =====
    
    def startAcquisition(self):
        """Start data acquisition - improved Run/Stop compatibility"""
        if not self.data_timer.isActive():
            self.data_timer.start(100)  # 10 FPS
            print("🟢 STARTED: PyQtGraph data acquisition timer")
            return True
        else:
            print("🟢 ALREADY RUNNING: PyQtGraph data acquisition")
            return False
    
    def stopAcquisition(self):
        """Stop data acquisition - improved Run/Stop compatibility"""
        if self.data_timer.isActive():
            self.data_timer.stop()
            print("🔴 STOPPED: PyQtGraph data acquisition timer")
            return True
        else:
            print("🔴 ALREADY STOPPED: PyQtGraph data acquisition")
            return False
    
    def isAcquisitionRunning(self):
        """Check if data acquisition is running"""
        return self.data_timer.isActive()
    
    def enableBackendData(self, data_source_manager=None):
        """Enable backend data integration - compatibility method"""
        print("🔧 BACKEND DATA: Integration enabled for PyQtGraph display")
        
        # Set the data source manager if provided
        if data_source_manager:
            self.data_source_manager = data_source_manager
            print(f"🔧 BACKEND: Data source manager connected: {type(data_source_manager).__name__}")
        
        # Enable backend data mode
        self.backend_enabled = True
        
        # Ensure data acquisition is running
        if not self.isAcquisitionRunning():
            self.startAcquisition()
    
    def disableBackendData(self):
        """Disable backend data integration - compatibility method"""
        print("🔧 BACKEND DATA: Integration disabled for PyQtGraph display")
        # This could optionally stop data acquisition, but we'll leave it running
        # for continuous display updates
    
    # Alias methods for backward compatibility with main.py timer access patterns
    def start_timer(self):
        """Alias for startAcquisition"""
        return self.startAcquisition()
    
    def stop_timer(self):
        """Alias for stopAcquisition"""
        return self.stopAcquisition()
    
    def cleanup(self):
        """CRASH-PREVENTION: Cleanup method to prevent memory leaks and crashes"""
        try:
            # Stop and cleanup axis update timer
            if hasattr(self, 'axis_update_timer'):
                self.axis_update_timer.stop()
                self.axis_update_timer.deleteLater()
            
            # Reset update flags
            self.axis_update_in_progress = False
            self.pending_axis_update = False
            
            print("🧹 CLEANUP: PyQtGraph display cleanup completed")
            
        except Exception as e:
            print(f"⚠️ CLEANUP ERROR: {e}")
    
    def __del__(self):
        """Destructor to ensure cleanup"""
        try:
            self.cleanup()
        except:
            pass

    # NEW FFT METHODS FOR PYQTGRAPH DISPLAY

    def showFFTWindow(self):
        """Show integrated FFT plot as part of the oscilloscope display (split view)"""
        if not hasattr(self, 'fft_plot_widget'):
            print("🔍 FFT: FFT plot widget not initialized")
            return
            
        # Show FFT plot as part of the integrated display
        if hasattr(self, 'plot_container_layout'):
            # Show FFT plot widget
            self.fft_plot_widget.show()
            
            # Adjust layout stretch factors: main plot gets 60%, FFT gets 40%
            self.plot_container_layout.setStretchFactor(self.plot_widget, 6)  # 60% for main plot
            self.plot_container_layout.setStretchFactor(self.fft_plot_widget, 4)  # 40% for FFT
            
            print("🔍 FFT: Integrated FFT plot shown as part of oscilloscope display (split view)")
        else:
            print("🔍 FFT: Plot container layout not available")
            
        # Mark FFT as enabled
        self.fft_enabled = True

    def hideFFTWindow(self):
        """Hide integrated FFT plot - restore full main plot view"""
        if hasattr(self, 'fft_plot_widget'):
            self.fft_plot_widget.hide()
            
            # Adjust layout: main plot gets all space when FFT is hidden
            if hasattr(self, 'plot_container_layout'):
                self.plot_container_layout.setStretchFactor(self.plot_widget, 1)  # 100% for main plot
            
            print("🔍 FFT: Integrated FFT plot hidden - showing full main plot")
        else:
            print("🔍 FFT: FFT plot widget not available")
            
        # Mark FFT as disabled
        self.fft_enabled = False
    

    def calculateAndDisplayFFT(self, data=None, time_data=None, window="hann", channel_idx=0):
        """Calculate FFT using the new implementation and display results with actual sampling rate
        Args:
            data: Voltage data array (if None, will get from channel curve)
            time_data: Time data array (used to calculate actual sampling rate)
            window: Window function for FFT (default: "hann")
            channel_idx: Channel index (0-3)
        """
        try:
            # Get actual sampling rate from backend or time data
            sampling_rate = None
            provided_time_data = time_data  # Store provided time_data
            
            # CRITICAL: Calculate sampling rate from provided time_data first (for live updates)
            if provided_time_data is not None and len(provided_time_data) > 1:
                time_array = np.array(provided_time_data)
                dt = time_array[1] - time_array[0] if len(time_array) > 1 else None
                if dt and dt > 0:
                    sampling_rate = 1.0 / dt
                    print(f"🔍 FFT: Calculated sampling rate from provided time data: {sampling_rate:.1f}Hz")
            
            # CRITICAL: Get actual sampling rate from backend data source (if time_data not provided)
            if sampling_rate is None and hasattr(self, 'data_source_manager') and self.data_source_manager:
                try:
                    display_data = self.data_source_manager.get_display_data()
                    if 'channels' in display_data:
                        channels_data = display_data['channels']
                        if channel_idx in channels_data:
                            channel_data = channels_data[channel_idx]
                            # Get time data to calculate actual sampling rate
                            time_data = channel_data.get('time_data', [])
                            voltage_data = channel_data.get('voltage_data', [])
                            
                            # Calculate sampling rate from time data (same method as frequency measurement)
                            if time_data and len(time_data) > 1:
                                time_array = np.array(time_data)
                                dt = time_array[1] - time_array[0] if len(time_array) > 1 else None
                                if dt and dt > 0:
                                    sampling_rate = 1.0 / dt
                                    print(f"🔍 FFT: Calculated sampling rate from backend time data: {sampling_rate:.1f}Hz")
                            
                            # Fallback: Get sampling rate from channel config
                            if sampling_rate is None:
                                if hasattr(self.data_source_manager, 'channel_configs'):
                                    channel_config = self.data_source_manager.channel_configs.get(channel_idx, {})
                                    sampling_rate = channel_config.get('sampling_rate', None)
                                    if sampling_rate:
                                        print(f"🔍 FFT: Using sampling rate from channel config: {sampling_rate}Hz")
                except Exception as e:
                    print(f"⚠️ FFT: Error getting sampling rate from backend: {e}")
            
            # If no data provided, get data from the specified channel curve
            if data is None:
                if (hasattr(self, 'channel_curves') and
                    len(self.channel_curves) > channel_idx and
                    self.channel_curves[channel_idx] is not None):

                    # Get data from the curve (both time and voltage)
                    curve_data = self.channel_curves[channel_idx].getData()
                    if curve_data[1] is not None and len(curve_data[1]) > 4:
                        data = curve_data[1]  # Use voltage data (y-axis)
                        
                        # Try to get time data from curve (x-axis)
                        if curve_data[0] is not None and len(curve_data[0]) > 1:
                            time_data_from_curve = np.array(curve_data[0])
                            if len(time_data_from_curve) > 1:
                                dt = time_data_from_curve[1] - time_data_from_curve[0]
                                if dt > 0:
                                    sampling_rate = 1.0 / dt
                                    print(f"🔍 FFT: Calculated sampling rate from curve time data: {sampling_rate:.1f}Hz")
                        
                        print(f"🔍 FFT: Using data from CH{channel_idx+1} curve: {len(data)} samples")
                    else:
                        print(f"🔍 FFT: No data available in CH{channel_idx+1} curve")
                        return
                else:
                    print(f"🔍 FFT: CH{channel_idx+1} curve not available")
                    return
            else:
                # Use provided data (already handled above with provided_time_data)
                pass

            # Convert data to numpy array
            if isinstance(data, list):
                data = np.array(data)

            if len(data) < 4:
                print("🔍 FFT: Insufficient data for calculation (PyQtGraph)")
                return

            # CRITICAL: Use actual sampling rate or fallback to default
            if sampling_rate is None or sampling_rate <= 0:
                # Fallback: Try to get from backend manager if available
                if hasattr(self, 'data_source_manager') and hasattr(self.data_source_manager, 'channel_configs'):
                    channel_config = self.data_source_manager.channel_configs.get(channel_idx, {})
                    sampling_rate = channel_config.get('sampling_rate', 10000.0)
                    print(f"🔍 FFT: Using backend channel config sampling rate: {sampling_rate}Hz")
                else:
                    sampling_rate = 10000.0  # 10kHz default fallback
                    print(f"⚠️ FFT: Using default sampling rate: {sampling_rate}Hz (actual rate not available)")

            fs = float(sampling_rate)  # Ensure it's a float

            print(f"🔍 FFT: Calculating with {len(data)} samples, fs={fs:.1f}Hz, window={window} (PyQtGraph)")
            print(f"🔍 FFT: Data range: {np.min(data):.3f} to {np.max(data):.3f}")

            # Convert window name to window type
            window_type = 1  # Default to Hann
            window_name = window.lower() if isinstance(window, str) else "hann"
            if window_name == "rectangular":
                window_type = 0
            elif window_name == "hann" or window_name == "hanning":
                window_type = 1
            elif window_name == "hamming":
                window_type = 2
            elif window_name == "blackman":
                window_type = 3
            elif window_name == "kaiser":
                window_type = 4

            # Use FFTProcessor to compute FFT with windowing
            from display import FFTProcessor
            window_size = len(data)
            freqs, magnitude = FFTProcessor.compute_fft(
                data,
                window_size=window_size,
                window_type=window_type,
                sample_rate=fs
            )

            # Apply scaling (dB scale for display)
            fft_mag = FFTProcessor.apply_scaling(magnitude, scaling_type=1)  # 1 = dB

            print(f"🔍 FFT: Calculated {len(freqs)} frequency points (PyQtGraph)")
            print(f"🔍 FFT: Frequency range: 0 to {freqs[-1]:.1f}Hz")
            print(f"🔍 FFT: Magnitude range: {np.min(fft_mag):.1f} to {np.max(fft_mag):.1f} dB")

            # Update integrated FFT plot as part of the oscilloscope display
            if hasattr(self, 'fft_curve') and hasattr(self, 'fft_plot_widget') and self.fft_plot_widget.isVisible():
                # Update the integrated FFT curve
                self.fft_curve.setData(freqs, fft_mag)
                
                # Auto-scale FFT plot to fit data and show peak clearly
                if len(freqs) > 0 and len(fft_mag) > 0:
                    # Set X range to show full frequency range
                    self.fft_plot_widget.setXRange(0, freqs[-1], padding=0.05)
                    
                    # Find peak frequency for verification
                    peak_idx = np.argmax(fft_mag)
                    peak_freq = freqs[peak_idx] if peak_idx < len(freqs) else 0
                    peak_mag = fft_mag[peak_idx] if peak_idx < len(fft_mag) else 0
                    
                    # Set Y range based on magnitude range to show peak clearly
                    mag_min = np.min(fft_mag)
                    mag_max = np.max(fft_mag)
                    mag_range = mag_max - mag_min
                    if mag_range > 0:
                        # Add padding to show peak clearly
                        self.fft_plot_widget.setYRange(mag_min - 0.1 * mag_range, mag_max + 0.1 * mag_range, padding=0.05)
                    else:
                        self.fft_plot_widget.setYRange(mag_min - 10, mag_max + 10, padding=0.05)
                    
                    print(f"🔍 FFT: Updated integrated plot - Peak at {peak_freq:.1f}Hz with magnitude {peak_mag:.1f}dB")
                    print(f"🔍 FFT: Frequency range: 0-{freqs[-1]:.1f}Hz, Magnitude range: {mag_min:.1f} to {mag_max:.1f}dB")
                else:
                    print("🔍 FFT: No valid frequency data to display")
                
                print(f"🔍 FFT: Updated integrated plot with frequency range 0-{freqs[-1]:.1f}Hz using {fs:.1f}Hz sampling rate (PyQtGraph)")
            else:
                print("🔍 FFT: Integrated FFT plot widget not available or not visible")

        except Exception as e:
            print(f"🔍 FFT: Calculation error - {e} (PyQtGraph)")
            import traceback
            traceback.print_exc()

    def toggleFFTWindow(self):
        """Toggle FFT window visibility (keyboard shortcut F)"""
        if not hasattr(self, 'fft_window_widget'):
            from display import FFTWindow
            self.fft_window_widget = FFTWindow(self)

        if hasattr(self.fft_window_widget, 'is_visible') and self.fft_window_widget.is_visible:
            self.fft_window_widget.hideWindow()
        else:
            self.fft_window_widget.showWindow()

    def setFFTSettings(self, enabled, channel, window, pts, averaging):
        """Set FFT settings for new implementation"""
        self.fft_enabled = enabled
        self.current_fft_window = window.lower() if window else "hann"

        # Convert channel name to index
        self.current_fft_channel = 0
        if channel == "CH2":
            self.current_fft_channel = 1
        elif channel == "CH3":
            self.current_fft_channel = 2
        elif channel == "CH4":
            self.current_fft_channel = 3

        print(f"🔍 FFT: Settings updated - enabled={enabled}, channel={channel} (idx={self.current_fft_channel}), window={self.current_fft_window} (PyQtGraph)")

        # If FFT is enabled, show window and trigger immediate calculation
        if enabled:
            # Show FFT window
            self.showFFTWindow()

            # Trigger FFT calculation with current channel data
            self.calculateAndDisplayFFT(window=self.current_fft_window, channel_idx=self.current_fft_channel)
        else:
            # Hide FFT window when disabled
            self.hideFFTWindow()