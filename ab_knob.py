import sys
import math
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QMenu
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QFontDatabase
from PyQt5.QtCore import QRect
import os

# Load custom fonts
def load_fonts():
    """Load the Funnel Display fonts"""
    font_db = QFontDatabase()
    font_dir = os.path.join(os.path.dirname(__file__), "Funnel_Display", "static")
    
    font_files = [
        "FunnelDisplay-Regular.ttf",
        "FunnelDisplay-Medium.ttf", 
        "FunnelDisplay-SemiBold.ttf",
        "FunnelDisplay-Bold.ttf"
    ]
    
    for font_file in font_files:
        font_path = os.path.join(font_dir, font_file)
        if os.path.exists(font_path):
            font_db.addApplicationFont(font_path)
    
    return "Funnel Display"  # Return the font family name

# Global font family name
CUSTOM_FONT = "Funnel Display"

class AbletonKnob(QWidget):
    valueChanged = pyqtSignal(float)  # Add signal for compatibility
    
    def __init__(self, size=70, min_val=0, max_val=100, initial_val=55, label="", unit=""):
        super().__init__()
        self.size = size
        self.min_val = min_val
        self.max_val = max_val
        self.value = initial_val
        self.label = label
        self.unit = unit
        self.center_x = size // 2
        self.center_y = size // 2
        
        # Exact Ableton colors
        self.bg_color = QColor("#ACAEAE")  # Updated background color
        self.active_color = QColor("#00CCFF")
        self.track_color = QColor("#8C8C8C")  # Lighter gray track color
        
        self.dragging = False
        self.last_y = 0
        
        self.setFixedSize(size, size)
        self.setStyleSheet("background-color: #ACAEAE;")
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Calculate angles - 0% at 135°, 50% at 270°, 100% at 45° (next cycle)
        start_angle = 135  # 0% position (between 3 and 6 o'clock)
        middle_angle = 270  # 50% position (12 o'clock)
        end_angle = 45 + 360  # 100% position (45° in next cycle = 405°)
        total_range = 270   # 270 degrees total range
        
        # Calculate current angle based on value - mapping 0-100% across 270°
        value_ratio = (self.value - self.min_val) / (self.max_val - self.min_val)
        current_angle = start_angle + (value_ratio * total_range)
        
        # Normalize angle to 0-360 range for drawing
        display_angle = current_angle % 360
        
        # Main knob radius
        knob_radius = self.size // 2 - 6
        arc_radius = knob_radius + 3
        
        # Draw the full gray track first (270° arc from 135° to 45° next cycle)
        self.draw_track_arc(painter, start_angle, end_angle, arc_radius)
        
        # Draw the cyan progress arc over the gray track (from start position following black tip)
        # Cyan line starts 90° clockwise from where black tip is at 0% and follows with 90° offset
        cyan_start_angle = start_angle + 90  # 135° + 90° = 225°
        cyan_current_angle = current_angle + 90  # Current position + 90° offset
        self.draw_cyan_arc(painter, cyan_start_angle, cyan_current_angle, arc_radius)
        
        # Draw black pointer tip (A) - line from center to exactly the gray line
        self.draw_pointer_tip(painter, display_angle, arc_radius)
    
    def draw_track_arc(self, painter, start_angle, end_angle, radius):
        """Draw the full gray track (270 degrees from 135° to 45° next cycle)"""
        pen = QPen(self.track_color)
        pen.setWidth(3)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        
        rect = QRect(
            self.center_x - radius, self.center_y - radius,
            radius * 2, radius * 2
        )
        
        # Convert to Qt's coordinate system (0° at 3 o'clock, clockwise)
        # Since we cross 0°, we need to draw the arc differently
        qt_start_angle = int((90 - start_angle) * 16)  # Convert to Qt's 16ths of a degree
        span_angle = int(270 * 16)  # 270 degrees span
        
        painter.drawArc(rect, qt_start_angle, span_angle)
    
    def draw_cyan_arc(self, painter, start_angle, end_angle, radius):
        """Draw cyan progress arc from start_angle to current position (following black tip)"""
        # Only draw if there's progress (end_angle > start_angle)
        if end_angle <= start_angle:
            return
            
        rect = QRect(
            self.center_x - radius, self.center_y - radius,
            radius * 2, radius * 2
        )
        
        # Calculate the span angle for the progress arc
        span_degrees = end_angle - start_angle
        
        # Convert to Qt's coordinate system, matching the gray track direction
        qt_start_angle = int((90 - start_angle) * 16)
        qt_span_angle = int(-span_degrees * 16)  # Negative to draw clockwise like gray track
        
        # First draw black stroke (outline)
        black_pen = QPen(QColor("#2A2A2A"))
        black_pen.setWidth(4)  # Slightly thicker than cyan
        black_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(black_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawArc(rect, qt_start_angle, qt_span_angle)
        
        # Then draw cyan line on top
        cyan_pen = QPen(self.active_color)
        cyan_pen.setWidth(3)
        cyan_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(cyan_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawArc(rect, qt_start_angle, qt_span_angle)
    
    def draw_pointer_tip(self, painter, angle, radius):
        """Draw black pointer tip (A) - rotated line from center to current position"""
        # Convert angle to radians for trigonometric calculations
        # Standard mathematical convention: 0° = positive X-axis (3 o'clock), counterclockwise
        # But we need to adjust for our knob: 225° = 7 o'clock, 270° = 12 o'clock, 315° = 5 o'clock
        angle_rad = math.radians(angle)
        
        # Calculate endpoint of pointer
        pointer_x = self.center_x + radius * math.cos(angle_rad)
        pointer_y = self.center_y + radius * math.sin(angle_rad)
        
        # Draw thick black line from center to current position
        pen = QPen(QColor("#2A2A2A"))
        pen.setWidth(4)  # Same combined thickness as cyan line (stroke + line)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        
        painter.drawLine(
            self.center_x, self.center_y,
            int(pointer_x), int(pointer_y)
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
        context_menu.setStyleSheet("""
            QMenu {
                background-color: #ACAEAE;
                border: 1px solid #2A2A2A;
                font-family: "Funnel Display";
                font-size: 10px;
            }
            QMenu::item {
                background-color: transparent;
                padding: 4px 8px;
                color: #2A2A2A;
            }
            QMenu::item:selected {
                background-color: #8C8C8C;
            }
        """)
        
        reset_action = context_menu.addAction("Reset")
        
        action = context_menu.exec_(self.mapToGlobal(event.pos()))
        
        if action == reset_action:
            self.set_value(0)  # Reset to 0 (minimum value)
    
    def get_value(self):
        return self.value

class AbletonKnobApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
    
    def initUI(self):
        self.setWindowTitle('Exact Ableton Knob')
        self.setFixedSize(180, 160)
        self.setStyleSheet("background-color: #ACAEAE;")
        
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)
        
        # Title
        title_label = QLabel("Rate")
        title_label.setFont(QFont(CUSTOM_FONT, 12, QFont.Bold))
        title_label.setStyleSheet("color: #2A2A2A; background-color: transparent;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Create knob
        self.knob = AbletonKnob(size=70, initial_val=55)
        layout.addWidget(self.knob, alignment=Qt.AlignCenter)
        
        # Value display
        self.value_label = QLabel("55")
        self.value_label.setFont(QFont(CUSTOM_FONT, 14, QFont.Bold))
        self.value_label.setStyleSheet("color: #2A2A2A; background-color: transparent;")
        self.value_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.value_label)
        
        self.setLayout(layout)
        
        # Timer to update value display
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_display)
        self.timer.start(50)
    
    def update_display(self):
        current_value = int(self.knob.get_value())
        self.value_label.setText(str(current_value))

def main():
    app = QApplication(sys.argv)
    
    # Load custom fonts
    load_fonts()
    
    window = AbletonKnobApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()