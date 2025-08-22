"""
Custom widgets for the Keltroscope Virtual Oscilloscope.
Contains all custom UI components including knobs, XY pads, control sections, and buttons.
"""

import math
import os
from PyQt5.QtWidgets import (QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, 
                             QFrame, QSizePolicy, QMenu)
from PyQt5.QtCore import Qt, pyqtSignal, QSize, QRect, QPoint
from PyQt5.QtGui import (QPainter, QPen, QBrush, QColor, QFont, QPixmap, 
                         QPainterPath, QLinearGradient)

from utils import dpi_manager, FONTS


class ResponsiveRotaryKnob(QWidget):
    """DPI-aware custom rotary knob widget inspired by Ableton's design"""
    valueChanged = pyqtSignal(float)
    
    def __init__(self, min_val=0, max_val=100, initial_val=50, label="", unit="", knob_image_path=None):
        super().__init__()
        self.min_val = min_val
        self.max_val = max_val
        self.value = initial_val
        self.label = label
        self.unit = unit
        self.dragging = False
        self.last_mouse_y = 0
        self.knob_image_path = knob_image_path
        self.knob_pixmap = None
        
        # Set responsive size policy
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        
        # Load and scale knob image if provided
        self.loadKnobImage()
        
        # Set minimum size based on DPI - reduced size
        base_size = QSize(60, 90)
        scaled_size = QSize(dpi_manager.scale_size(base_size.width()), 
                           dpi_manager.scale_size(base_size.height()))
        self.setMinimumSize(scaled_size)
        self.setMaximumSize(scaled_size)
        
    def loadKnobImage(self):
        """Load and scale knob image for current DPI"""
        if self.knob_image_path and os.path.exists(self.knob_image_path):
            original_pixmap = QPixmap(self.knob_image_path)
            if not original_pixmap.isNull():
                # Scale image based on DPI
                knob_size = dpi_manager.scale_size(60)
                self.knob_pixmap = original_pixmap.scaled(
                    knob_size, knob_size, 
                    Qt.KeepAspectRatio, 
                    Qt.SmoothTransformation
                )
                # Set device pixel ratio for high DPI displays
                self.knob_pixmap.setDevicePixelRatio(dpi_manager.scale_factor)
        
    def sizeHint(self):
        """Provide size hint based on DPI scaling"""
        base_size = QSize(60, 90)
        return QSize(dpi_manager.scale_size(base_size.width()), 
                    dpi_manager.scale_size(base_size.height()))
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Get scaled dimensions
        widget_width = self.width()
        widget_height = self.height()
        knob_area_height = int(widget_height * 0.7)  # 70% for knob, 30% for labels
        
        # Calculate center and radius based on actual widget size
        center = QPoint(widget_width // 2, knob_area_height // 2)
        radius = min(widget_width, knob_area_height) // 3
        
        if self.knob_pixmap and not self.knob_pixmap.isNull():
            # Draw image-based knob
            self.drawImageKnob(painter, center, radius)
        else:
            # Draw vector-based knob as fallback
            self.drawVectorKnob(painter, center, radius)
            
        # Draw labels
        self.drawLabels(painter, knob_area_height)
        
    def drawImageKnob(self, painter, center, radius):
        """Draw knob using loaded image"""
        # Calculate rotation angle based on value
        angle = ((self.value - self.min_val) / (self.max_val - self.min_val)) * 270 - 135
        
        # Save painter state
        painter.save()
        
        # Move to center and rotate
        painter.translate(center)
        painter.rotate(angle)
        
        # Draw the pixmap centered
        pixmap_rect = self.knob_pixmap.rect()
        painter.drawPixmap(-pixmap_rect.width() // 2, -pixmap_rect.height() // 2, self.knob_pixmap)
        
        # Restore painter state
        painter.restore()
        
    def drawVectorKnob(self, painter, center, radius):
        """Draw Ableton-style vector knob as fallback"""
        # Ableton-style outer ring with solid color
        painter.setBrush(QBrush(QColor(45, 45, 45)))
        painter.setPen(QPen(QColor(60, 60, 60), dpi_manager.scale_size(1)))
        painter.drawEllipse(center, radius, radius)
        
        # Ableton-style inner knob with solid color
        inner_radius = radius - dpi_manager.scale_size(3)
        painter.setBrush(QBrush(QColor(40, 40, 40)))
        painter.setPen(QPen(QColor(70, 70, 70), 1))
        painter.drawEllipse(center, inner_radius, inner_radius)
        
        # Value track (background arc)
        track_pen = QPen(QColor(25, 25, 25), dpi_manager.scale_size(4), Qt.SolidLine, Qt.RoundCap)
        painter.setPen(track_pen)
        track_radius = radius - dpi_manager.scale_size(8)
        track_rect = QRect(center.x() - track_radius, center.y() - track_radius, 
                          track_radius * 2, track_radius * 2)
        painter.drawArc(track_rect, -135 * 16, 270 * 16)  # 270 degree arc
        
        # Cyan value indicator (like Ableton)
        value_progress = (self.value - self.min_val) / (self.max_val - self.min_val)
        cyan_pen = QPen(QColor(0, 180, 200), dpi_manager.scale_size(4), Qt.SolidLine, Qt.RoundCap)
        painter.setPen(cyan_pen)
        painter.drawArc(track_rect, -135 * 16, int(270 * 16 * value_progress))
        
        # Center dot indicator
        dot_radius = dpi_manager.scale_size(3)
        painter.setBrush(QBrush(QColor(0, 180, 200)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(center.x() - dot_radius, center.y() - dot_radius, 
                           dot_radius * 2, dot_radius * 2)
        
    def drawLabels(self, painter, knob_area_height):
        """Draw value and label text"""
        # Label font
        label_font = QFont(FONTS['medium'], dpi_manager.scale_font_size(10))
        label_font.setWeight(QFont.Medium)
        painter.setFont(label_font)
        painter.setPen(QColor(200, 200, 200))
        
        # Label text
        label_rect = QRect(0, knob_area_height + dpi_manager.scale_size(5), 
                          self.width(), dpi_manager.scale_size(15))
        painter.drawText(label_rect, Qt.AlignCenter, self.label)
        
        # Value display
        value_font = QFont(FONTS['medium'], dpi_manager.scale_font_size(9))
        value_font.setWeight(QFont.Medium)
        painter.setFont(value_font)
        value_text = f"{self.value:.2f} {self.unit}"
        value_rect = QRect(0, dpi_manager.scale_size(5), self.width(), dpi_manager.scale_size(15))
        painter.drawText(value_rect, Qt.AlignCenter, value_text)
        
    def resizeEvent(self, event):
        """Handle resize events to maintain proportions"""
        super().resizeEvent(event)
        # Reload image at new scale if needed
        if self.knob_image_path:
            self.loadKnobImage()
        
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.last_mouse_y = event.y()
            
    def mouseMoveEvent(self, event):
        if self.dragging:
            delta_y = self.last_mouse_y - event.y()
            sensitivity = 0.5
            new_value = self.value + delta_y * sensitivity
            new_value = max(self.min_val, min(self.max_val, new_value))
            
            if new_value != self.value:
                self.value = new_value
                self.valueChanged.emit(self.value)
                self.update()
                
            self.last_mouse_y = event.y()
            
    def mouseReleaseEvent(self, event):
        self.dragging = False
        
    def setValue(self, value):
        self.value = max(self.min_val, min(self.max_val, value))
        self.update()



class ResponsiveControlSection(QFrame):
    """DPI-aware control section with dark styling"""
    
    def __init__(self, title="", has_black_stroke=False):
        super().__init__()
        self.setFrameStyle(QFrame.NoFrame)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        
        # DPI-aware styling with Ableton colors
        scaled_padding = dpi_manager.get_scaled_margins(8)
        scaled_margin = dpi_manager.get_scaled_margins(4)
        scaled_border_radius = dpi_manager.scale_size(8)
        scaled_font_size = dpi_manager.scale_font_size(12)
        
        # Check if this is the Trigger Panel or Div Base for special styling
        if title == "Trigger Panel" or title == "Div Base":
            border_style = f"border: 2px solid #000000;"
        else:
            border_style = "border: none;"
        
        self.setStyleSheet(f"""
            QFrame {{
                background: #4A4A4A;
                {border_style}
                border-radius: {scaled_border_radius}px;
                padding: {scaled_padding}px;
                margin: {scaled_margin}px;
            }}
            QLabel {{
                color: rgba(240, 240, 240, 0.9);
                font-family: "{FONTS['medium']}";
                font-size: {scaled_font_size}px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.8px;
                background: transparent;
                padding: {dpi_manager.scale_size(4)}px 0px;
            }}
            QComboBox {{
                background: rgba(140, 140, 140, 0.9);
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(6)}px;
                color: rgba(40, 40, 40, 0.95);
                padding: {dpi_manager.scale_size(8)}px {dpi_manager.scale_size(12)}px;
                font-family: "{FONTS['medium']}";
                font-size: {scaled_font_size}px;
                font-weight: 500;
                min-height: {dpi_manager.scale_size(18)}px;
                selection-background-color: rgba(160, 160, 160, 0.3);
            }}
            QComboBox::drop-down {{
                border: none;
                width: {dpi_manager.scale_size(24)}px;
                background: transparent;
                padding-right: {dpi_manager.scale_size(6)}px;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: {dpi_manager.scale_size(6)}px solid transparent;
                border-right: {dpi_manager.scale_size(6)}px solid transparent;
                border-top: {dpi_manager.scale_size(6)}px solid #2A2A2A;
                margin-right: {dpi_manager.scale_size(10)}px;
                margin-top: {dpi_manager.scale_size(3)}px;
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
                border-radius: {dpi_manager.scale_size(6)}px;
                color: rgba(40, 40, 40, 0.95);
                font-family: "{FONTS['medium']}";
                font-size: {scaled_font_size}px;
                selection-background-color: rgba(160, 160, 160, 0.5);
                outline: none;
                show-decoration-selected: 0;
                padding: {dpi_manager.scale_size(4)}px;
            }}
            QComboBox QAbstractItemView::item {{
                padding: {dpi_manager.scale_size(12)}px {dpi_manager.scale_size(16)}px;
                margin: {dpi_manager.scale_size(3)}px {dpi_manager.scale_size(6)}px;
                border-radius: {dpi_manager.scale_size(6)}px;
                min-height: {dpi_manager.scale_size(20)}px;
                border: 1px solid transparent;
            }}
            QComboBox QAbstractItemView::item:selected {{
                background: rgba(160, 160, 160, 0.7);
                color: rgba(20, 20, 20, 0.95);
                border: 1px solid #2A2A2A;
            }}
            QComboBox QAbstractItemView::item:hover {{
                background: rgba(180, 180, 180, 0.5);
                border: 1px solid rgba(42, 42, 42, 0.5);
            }}
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(dpi_manager.get_scaled_spacing(6))
        
        if title and title != "Trigger Panel" and title != "Div Base":
            title_label = QLabel(title)
            title_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(title_label)
            
        self.setLayout(layout)
        
    def addWidget(self, widget):
        self.layout().addWidget(widget)




class BipolarKnob(QWidget):
    """Bipolar knob for +/- controls (like pan, balance in Ableton)"""
    valueChanged = pyqtSignal(float)
    
    def __init__(self, size=45, min_val=-50, max_val=50, initial_val=0, label="", unit=""):
        super().__init__()
        self.size = size
        self.min_val = min_val
        self.max_val = max_val
        self.value = initial_val
        self.label = label
        self.unit = unit
        self.center_x = size // 2
        self.center_y = size // 2
        
        # Ableton colors
        self.bg_color = QColor("#ACAEAE")
        self.active_color = QColor("#00CCFF")
        self.track_color = QColor("#8C8C8C")
        
        self.dragging = False
        self.last_y = 0
        
        self.setFixedSize(size, size)
        self.setStyleSheet("background-color: #ACAEAE;")
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        center_angle = 270
        max_range = 135
        value_ratio = (self.value - self.min_val) / (self.max_val - self.min_val)
        bipolar_ratio = (value_ratio - 0.5) * 2
        current_angle = center_angle + (bipolar_ratio * max_range)
        knob_radius = self.size // 2 - 6
        arc_radius = knob_radius + 3
        start_angle = 135
        end_angle = 45 + 360
        self.draw_track_arc(painter, start_angle, end_angle, arc_radius)
        # Draw cyan arc with 90° rightward offset from pointer position
        if self.value != 0:
            cyan_offset = 90  # 90° rightward offset
            if self.value > 0:
                self.draw_cyan_arc(painter, center_angle + cyan_offset, current_angle + cyan_offset, arc_radius)
            else:
                self.draw_cyan_arc(painter, current_angle + cyan_offset, center_angle + cyan_offset, arc_radius)
        pointer_angle = center_angle + (bipolar_ratio * max_range)
        self.draw_pointer_tip(painter, pointer_angle % 360, arc_radius)
        self.draw_center_dot(painter)
    
    def draw_track_arc(self, painter, start_angle, end_angle, radius):
        """Draw the gray track arc"""
        pen = QPen(self.track_color)
        pen.setWidth(3)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        
        rect = QRect(
            self.center_x - radius, self.center_y - radius,
            radius * 2, radius * 2
        )
        
        qt_start_angle = int((90 - start_angle) * 16)
        span_angle = int((end_angle - start_angle) * 16)
        
        painter.drawArc(rect, qt_start_angle, span_angle)
    
    def draw_cyan_arc(self, painter, start_angle, end_angle, radius):
        """Draw cyan progress arc"""
        rect = QRect(
            self.center_x - radius, self.center_y - radius,
            radius * 2, radius * 2
        )
        
        span_degrees = end_angle - start_angle
        qt_start_angle = int((90 - start_angle) * 16)
        qt_span_angle = int(-span_degrees * 16)
        
        # Black outline
        black_pen = QPen(QColor("#2A2A2A"))
        black_pen.setWidth(4)
        black_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(black_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawArc(rect, qt_start_angle, qt_span_angle)
        
        # Cyan line on top
        cyan_pen = QPen(self.active_color)
        cyan_pen.setWidth(3)
        cyan_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(cyan_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawArc(rect, qt_start_angle, qt_span_angle)
    
    def draw_pointer_tip(self, painter, angle, radius):
        """Draw black pointer tip"""
        angle_rad = math.radians(angle)
        
        pointer_x = self.center_x + radius * math.cos(angle_rad)
        pointer_y = self.center_y + radius * math.sin(angle_rad)
        
        pen = QPen(QColor("#2A2A2A"))
        pen.setWidth(4)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        
        painter.drawLine(
            self.center_x, self.center_y,
            int(pointer_x), int(pointer_y)
        )
    
    def draw_center_dot(self, painter):
        """Draw black dot indicator at bottom center (like Quartz logo)"""
        dot_radius = dpi_manager.scale_size(4)
        dot_y_offset = dpi_manager.scale_size(22)
        painter.setBrush(QBrush(QColor("#2A2A2A")))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(
            self.center_x - dot_radius,
            self.center_y + dot_y_offset - dot_radius,
            dot_radius * 2,
            dot_radius * 2
        )
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.last_y = event.y()
    
    def mouseMoveEvent(self, event):
        if self.dragging:
            delta = self.last_y - event.y()
            sensitivity = 0.3
            value_change = delta * sensitivity
            
            old_value = self.value
            self.value = max(self.min_val, min(self.max_val, self.value + value_change))
            
            if self.value != old_value:
                self.valueChanged.emit(self.value)
                
            self.last_y = event.y()
            self.update()
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = False
    
    def wheelEvent(self, event):
        delta = event.angleDelta().y() / 120
        old_value = self.value
        self.value = max(self.min_val, min(self.max_val, self.value + delta))
        
        if self.value != old_value:
            self.valueChanged.emit(self.value)
            
        self.update()
    
    def set_value(self, value):
        old_value = self.value
        self.value = max(self.min_val, min(self.max_val, value))
        
        if self.value != old_value:
            self.valueChanged.emit(self.value)
            
        self.update()
    
    def contextMenuEvent(self, event):
        """Handle right-click context menu"""
        context_menu = QMenu(self)
        
        # Style the context menu to look like simple dropdown
        context_menu.setStyleSheet(f"""
            QMenu {{
                background-color: #ACAEAE;
                border: 1px solid #2A2A2A;
                font-family: "{FONTS['medium']}";
                font-size: {dpi_manager.scale_font_size(10)}px;
            }}
            QMenu::item {{
                background-color: transparent;
                padding: {dpi_manager.scale_size(4)}px {dpi_manager.scale_size(8)}px;
                color: #2A2A2A;
            }}
            QMenu::item:selected {{
                background-color: #8C8C8C;
            }}
        """)
        
        reset_action = context_menu.addAction("Reset")
        
        action = context_menu.exec_(self.mapToGlobal(event.pos()))
        
        if action == reset_action:
            self.set_value(0)  # Reset to center position
    
    def get_value(self):
        return self.value


class BipolarControlWidget(QWidget):
    """Widget with +/- controls around a bipolar knob"""
    valueChanged = pyqtSignal(float)
    
    def __init__(self, size=45):
        super().__init__()
        self.knob_size = size
        self.button_size = dpi_manager.scale_size(20)
        self.spacing = dpi_manager.scale_size(4)
        
        # Create the bipolar knob
        self.knob = BipolarKnob(size=size, min_val=-50, max_val=50, initial_val=0)
        self.knob.valueChanged.connect(self.onKnobChanged)
        
        # Track display value separately from knob position
        self.display_value = 0
        
        # Create +/- controls
        self.setupControls()
        self.setupLayout()
        
    def setupControls(self):
        """Setup the +/- control buttons and displays"""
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
        
        # Controls
        self.neg_button = QPushButton("−")
        self.neg_button.setFixedSize(self.button_size, self.button_size)
        self.neg_button.setStyleSheet(button_style)
        self.neg_button.clicked.connect(self.decrementValue)
        
        self.neg_display = QLabel("−1")
        self.neg_display.setFixedSize(self.button_size, self.button_size)
        self.neg_display.setStyleSheet(display_style)
        self.neg_display.setAlignment(Qt.AlignCenter)
        
        self.pos_button = QPushButton("+")
        self.pos_button.setFixedSize(self.button_size, self.button_size)
        self.pos_button.setStyleSheet(button_style)
        self.pos_button.clicked.connect(self.incrementValue)
        
        self.pos_display = QLabel("+1")
        self.pos_display.setFixedSize(self.button_size, self.button_size)
        self.pos_display.setStyleSheet(display_style)
        self.pos_display.setAlignment(Qt.AlignCenter)
    
    def setupLayout(self):
        """Setup the layout with knob in center and single-column controls on left"""
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(self.spacing)
        
        # Left side (single column: +, display, -)
        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        left_layout.addWidget(self.pos_button)
        left_layout.addWidget(self.pos_display)
        left_layout.addWidget(self.neg_button)
        
        left_widget = QWidget()
        left_widget.setLayout(left_layout)
        
        main_layout.addWidget(left_widget)
        main_layout.addWidget(self.knob)
        
        self.setLayout(main_layout)
        self.updateDisplayOnly()
    
    def onKnobChanged(self, value):
        """Handle knob value changes"""
        self.valueChanged.emit(value)
    
    def incrementValue(self):
        """Increment display value and emit range increment signal"""
        self.display_value = min(50, self.display_value + 10)
        self.updateDisplayOnly()
        self.rangeIncremented.emit()  # Emit signal for external handling
    
    def decrementValue(self):
        """Decrement display value and emit range decrement signal"""
        self.display_value = max(-50, self.display_value - 10)
        self.updateDisplayOnly()
        self.rangeDecremented.emit()  # Emit signal for external handling
    
    def updateDisplayOnly(self):
        """Update only the display text without changing knob position"""
        if self.display_value > 0:
            step = int(abs(self.display_value) // 10) + 1
            self.pos_display.setText(f"+{step}")
            self.neg_display.setText("−1")
        elif self.display_value < 0:
            step = int(abs(self.display_value) // 10) + 1
            self.neg_display.setText(f"−{step}")
            self.pos_display.setText("+1")
        else:
            self.pos_display.setText("+1")
            self.neg_display.setText("−1")
    
    def setValue(self, value):
        """Set the knob value"""
        self.knob.set_value(value)
    
    def getValue(self):
        """Get the knob value"""
        return self.knob.get_value()


class ResponsiveStyledButton(QPushButton):
    """DPI-aware custom styled button with gradients"""
    
    def __init__(self, text, button_type="default"):
        super().__init__(text)
        self.button_type = button_type
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        
        # Set responsive minimum size
        if button_type == "math":
            min_width = dpi_manager.scale_size(200)
            min_height = dpi_manager.scale_size(45)
        else:
            min_width = dpi_manager.scale_size(90)
            min_height = dpi_manager.scale_size(35)
        self.setMinimumSize(min_width, min_height)
        
        self.setStyleSheet(self.getButtonStyle())
        
    def getButtonStyle(self):
        # DPI-aware values
        border_radius = dpi_manager.scale_size(8)
        font_size = dpi_manager.scale_font_size(11)
        padding_v = dpi_manager.scale_size(10)
        padding_h = dpi_manager.scale_size(16)
        
        base_style = f"""
            QPushButton {{
                background: #8C8C8C;
                border: 2px solid #000000;
                border-radius: {border_radius}px;
                font-family: "{FONTS['semibold']}";
                font-weight: 600;
                font-size: {font_size}px;
                text-transform: uppercase;
                letter-spacing: 0.8px;
                padding: {padding_v}px {padding_h}px;
                color: #2A2A2A;
            }}
            QPushButton:hover {{
                border: 2px solid #000000;
            }}
            QPushButton:pressed {{
                background: #FFB733;
                color: #2A2A2A;
                border: 2px solid #000000;
            }}
        """
        
        if self.button_type == "run_stop":
            return base_style + """
                QPushButton {
                    background: #44AA44;
                    color: white;
                    border: 2px solid #000000;
                }
                QPushButton:checked {
                    background: #FF4444;
                    color: white;
                    border: 2px solid #000000;
                }
                QPushButton:hover {
                    background: #66CC66;
                    border: 2px solid #000000;
                }
                QPushButton:checked:hover {
                    background: #FF6666;
                    border: 2px solid #000000;
                }
            """
        elif self.button_type == "measure":
            return base_style + """
                QPushButton {
                    background: #4169E1;
                    color: white;
                    border: 2px solid #000000;
                }
                QPushButton:hover {
                    background: #5A7FE6;
                    border: 2px solid #000000;
                }
                QPushButton:pressed {
                    background: #2E4BC7;
                    border: 2px solid #000000;
                }
            """
        elif self.button_type == "auto":
            return base_style + """
                QPushButton {
                    background: #FFD700;
                    color: #2A2A2A;
                    border: 2px solid #000000;
                }
                QPushButton:hover {
                    background: #FFDC33;
                    border: 2px solid #000000;
                }
                QPushButton:pressed {
                    background: #E6C200;
                    border: 2px solid #000000;
                }
            """
        elif self.button_type == "undo":
            return base_style + """
                QPushButton {
                    background: #FF8C00;
                    color: white;
                    border: 2px solid #000000;
                }
                QPushButton:hover {
                    background: #FFA533;
                    border: 2px solid #000000;
                }
                QPushButton:pressed {
                    background: #E67300;
                    border: 2px solid #000000;
                }
            """
        elif self.button_type == "config":
            return base_style + """
                QPushButton {
                    background: #8A2BE2;
                    color: white;
                    border: 2px solid #000000;
                }
                QPushButton:hover {
                    background: #9A4FE8;
                    border: 2px solid #000000;
                }
                QPushButton:pressed {
                    background: #7B1FD3;
                    border: 2px solid #000000;
                }
            """
        elif self.button_type == "clear":
            return base_style + """
                QPushButton {
                    background: #DC143C;
                    color: white;
                    border: 2px solid #000000;
                }
                QPushButton:hover {
                    background: #E23A5C;
                    border: 2px solid #000000;
                }
                QPushButton:pressed {
                    background: #C30E2E;
                    border: 2px solid #000000;
                }
            """
        elif self.button_type == "math":
            return base_style + f"""
                QPushButton {{
                    background: #4A4A4A;
                    color: rgba(240, 240, 240, 0.9);
                    border: 2px solid #000000;
                    border-radius: 0px;
                }}
                QPushButton:hover {{
                    background: #4A4A4A;
                    color: rgba(240, 240, 240, 0.9);
                    border: 2px solid #000000;
                }}
                QPushButton:checked {{
                    background: #FFB733;
                    color: rgba(20, 20, 20, 0.95);
                    border: 2px solid #000000;
                    border-radius: 0px;
                }}
                QPushButton:pressed {{
                    background: #FFB733;
                    color: rgba(20, 20, 20, 0.95);
                    border: 2px solid #000000;
                    border-radius: 0px;
                }}
            """
        else:
            # Default button (white background)
            return base_style + """
                QPushButton {
                    background: #FFFFFF;
                    color: #2A2A2A;
                    border: 2px solid #000000;
                }
                QPushButton:hover {
                    background: #F0F0F0;
                    border: 2px solid #000000;
                }
                QPushButton:pressed {
                    background: #E0E0E0;
                    border: 2px solid #000000;
                }
            """


class KnobWithControlsWidget(QWidget):
    """Widget with +/- controls and cyan display to the left of a knob"""
    valueChanged = pyqtSignal(float)
    rangeIncremented = pyqtSignal()  # Signal for range increment (+)
    rangeDecremented = pyqtSignal()  # Signal for range decrement (-)

    def __init__(self, knob_class, *knob_args, **knob_kwargs):
        super().__init__()
        self.knob = knob_class(*knob_args, **knob_kwargs)
        self.knob.valueChanged.connect(self.onKnobChanged)
        self.button_size = dpi_manager.scale_size(15)
        self.spacing = dpi_manager.scale_size(20)
        self.display_value = 0
        self.setupControls()
        self.setupLayout()

    def setupControls(self):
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
        self.neg_button = QPushButton("−")
        self.neg_button.setFixedSize(self.button_size, self.button_size)
        self.neg_button.setStyleSheet(button_style)
        self.neg_button.clicked.connect(self.decrementValue)
        self.neg_display = QLabel("−1")
        self.neg_display.setFixedSize(self.button_size, self.button_size)
        self.neg_display.setStyleSheet(display_style)
        self.neg_display.setAlignment(Qt.AlignCenter)
        self.pos_button = QPushButton("+")
        self.pos_button.setFixedSize(self.button_size, self.button_size)
        self.pos_button.setStyleSheet(button_style)
        self.pos_button.clicked.connect(self.incrementValue)
        self.pos_display = QLabel("+1")
        self.pos_display.setFixedSize(self.button_size, self.button_size)
        self.pos_display.setStyleSheet(display_style)
        self.pos_display.setAlignment(Qt.AlignCenter)

    def setupLayout(self):
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(self.spacing)
        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        left_layout.addWidget(self.pos_button)
        left_layout.addWidget(self.pos_display)
        left_layout.addWidget(self.neg_button)
        left_widget = QWidget()
        left_widget.setLayout(left_layout)
        main_layout.addWidget(left_widget, 0, Qt.AlignVCenter)
        main_layout.addWidget(self.knob, 0, Qt.AlignHCenter | Qt.AlignVCenter)
        main_layout.addStretch(1)
        self.setLayout(main_layout)
        self.updateDisplayOnly()

    def onKnobChanged(self, value):
        self.valueChanged.emit(value)

    def incrementValue(self):
        print(f"🔧 KNOB CONTROLS: Increment button clicked, current display_value: {self.display_value}")
        
        # Check if this is a voltage knob by checking the unit
        is_voltage_knob = hasattr(self, 'knob') and hasattr(self.knob, 'unit') and 'V' in str(getattr(self.knob, 'unit', ''))
        
        if is_voltage_knob:
            self.display_value = min(1, self.display_value + 1)  # Max 1 for voltage (volts/millivolts)
        else:
            self.display_value = min(3, self.display_value + 1)  # Max +3 for time division
            
        print(f"🔧 KNOB CONTROLS: New display_value: {self.display_value}")
        self.updateDisplayOnly()
        print(f"🔧 KNOB CONTROLS: Emitting rangeIncremented signal")
        self.rangeIncremented.emit()  # Emit signal for range increment

    def decrementValue(self):
        print(f"🔧 KNOB CONTROLS: Decrement button clicked, current display_value: {self.display_value}")
        
        # Check if this is a voltage knob by checking the unit
        is_voltage_knob = hasattr(self, 'knob') and hasattr(self.knob, 'unit') and 'V' in str(getattr(self.knob, 'unit', ''))
        
        if is_voltage_knob:
            self.display_value = max(0, self.display_value - 1)  # Min 0 for voltage (volts/millivolts)
        else:
            self.display_value = max(-3, self.display_value - 1)  # Min -3 for time division
            
        print(f"🔧 KNOB CONTROLS: New display_value: {self.display_value}")
        self.updateDisplayOnly()
        print(f"🔧 KNOB CONTROLS: Emitting rangeDecremented signal")
        self.rangeDecremented.emit()  # Emit signal for range decrement

    def updateDisplayOnly(self):
        # Check if this is a voltage knob by checking the unit
        is_voltage_knob = hasattr(self, 'knob') and hasattr(self.knob, 'unit') and 'V' in str(getattr(self.knob, 'unit', ''))
        
        if is_voltage_knob:
            # Voltage knob: 2-range system (0 = volts, 1 = millivolts)
            if self.display_value == 0:
                self.pos_display.setText("V")  # Volts
                self.neg_display.setText("−")
            elif self.display_value == 1:
                self.pos_display.setText("mV")  # Millivolts
                self.neg_display.setText("−")
            else:
                # Default display for out-of-range values
                self.pos_display.setText("V")
                self.neg_display.setText("−")
        else:
            # Time knob: original multi-range system
            if self.display_value > 0:
                self.pos_display.setText(f"{self.display_value}")  # Show current positive range
                self.neg_display.setText("−")
            elif self.display_value < 0:
                self.neg_display.setText(f"{abs(self.display_value)}")  # Show current negative range
                self.pos_display.setText("+")
            else:
                # At range 0, show the range number in the more prominent display
                self.pos_display.setText("0")  # Show current range (0 = seconds)
                self.neg_display.setText("−")

    def setValue(self, value):
        self.knob.set_value(value)
    
    def setDisplayValue(self, value):
        """Set the display value for the cyan square indicator"""
        self.display_value = max(-3, min(3, value))  # Clamp to valid range
        self.updateDisplayOnly()

    def getValue(self):
        return self.knob.get_value()



