"""
About Dialog for Virtual Oscilloscope
Displays information about different parts of the application using configurable text files.
"""

import os
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, 
                             QTextEdit, QLabel, QPushButton, QScrollArea, QWidget)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap
from utils import dpi_manager, FONTS

class AboutDialog(QDialog):
    """About dialog with tabbed information sections"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About  Keltron Virtual Oscilloscope")
        self.setModal(True)
        
        # Set dialog size
        dialog_width = dpi_manager.scale_size(800)
        dialog_height = dpi_manager.scale_size(600)
        self.resize(dialog_width, dialog_height)
        
        # Set background to match main UI
        self.setStyleSheet("""
            QDialog {
                background: #ACAEAE;
                color: rgba(40, 40, 40, 0.95);
            }
        """)
        
        # Center the dialog
        if parent:
            parent_geo = parent.geometry()
            x = parent_geo.x() + (parent_geo.width() - dialog_width) // 2
            y = parent_geo.y() + (parent_geo.height() - dialog_height) // 2
            self.move(x, y)
        
        self.setupUI()
        self.loadContent()
        
    def setupUI(self):
        """Setup the user interface"""
        layout = QVBoxLayout(self)
        
        # Title section
        title_layout = QHBoxLayout()
        
        # Application title
        title_label = QLabel(" Keltron Virtual Oscilloscope")
        title_font = QFont(FONTS['semibold'], dpi_manager.scale_font_size(18))
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                color: #2E86AB;
                padding: 20px;
                background: #F8F9FA;
                border-radius: 10px;
                margin: 10px;
            }
        """)
        title_layout.addWidget(title_label)
        
        layout.addLayout(title_layout)
        
        # Version and description
        version_label = QLabel("Version 4.0")
        version_label.setAlignment(Qt.AlignCenter)
        version_label.setStyleSheet("""
            QLabel {
                color: #666;
                font-size: 12px;
                margin-bottom: 20px;
            }
        """)
        layout.addWidget(version_label)
        
        # Tab widget for different sections
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 3px solid #C0C0C0;
                border-radius: 7px;
                background: white;
            }}
            QTabBar::tab {{
                background: #E0E0E0;
                border: 1px solid #C0C0C0;
                padding: {dpi_manager.scale_size(12)}px {dpi_manager.scale_size(20)}px;
                margin-right: 3px;
                border-radius: 5px;
                font-family: '{FONTS['medium']}';
                font-size: {dpi_manager.scale_font_size(8)}px;
                font-weight: 600;
                min-width: {dpi_manager.scale_size(60)}px;
                min-height: {dpi_manager.scale_size(20)}px;
            }}
            QTabBar::tab:selected {{
                background: #4169E1;
                color: white;
                border-bottom: 2px solid #4169E1;
                font-weight: bold;
            }}
            QTabBar::tab:hover {{
                background: #B0C4DE;
            }}
        """)
        
        # Create tabs
        self.menu_tab = self.createContentTab("Menu Bar", "about_content/menu_bar.txt")
        self.control_tab = self.createContentTab("Control Panel", "about_content/control_panel.txt")
        self.buttons_tab = self.createContentTab("Buttons", "about_content/buttons.txt")
        self.about_tab = self.createAboutTab()
        
        self.tab_widget.addTab(self.menu_tab, "Menu Bar")
        self.tab_widget.addTab(self.control_tab, "Control Panel") 
        self.tab_widget.addTab(self.buttons_tab, "Buttons")
        self.tab_widget.addTab(self.about_tab, "About")
        
        layout.addWidget(self.tab_widget)
        
        # Close button
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        close_button = QPushButton("Close")
        close_button.setStyleSheet(f"""
            QPushButton {{
                background: #4169E1;
                color: white;
                border: 2px solid #000000;
                border-radius: {dpi_manager.scale_size(5)}px;
                padding: {dpi_manager.scale_size(10)}px {dpi_manager.scale_size(20)}px;
                font-family: '{FONTS['medium']}';
                font-size: {dpi_manager.scale_font_size(12)}px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background: #5A7FE6;
            }}
            QPushButton:pressed {{
                background: #2E4BC6;
            }}
        """)
        close_button.clicked.connect(self.accept)
        button_layout.addWidget(close_button)
        
        layout.addLayout(button_layout)
        
    def createContentTab(self, title, file_path):
        """Create a tab with content from a text file"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Section title
        title_label = QLabel(title)
        title_font = QFont(FONTS['semibold'], dpi_manager.scale_font_size(14))
        title_label.setFont(title_font)
        title_label.setStyleSheet("""
            QLabel {
                color: #2E86AB;
                padding: 10px;
                background: #F0F8FF;
                border-radius: 5px;
                margin-bottom: 10px;
            }
        """)
        layout.addWidget(title_label)
        
        # Content text area
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setStyleSheet(f"""
            QTextEdit {{
                border: 1px solid #D0D0D0;
                border-radius: 5px;
                padding: {dpi_manager.scale_size(10)}px;
                background: white;
                font-family: '{FONTS['regular']}';
                font-size: {dpi_manager.scale_font_size(15)}px;
                line-height: 1.4;
            }}
        """)
        
        # Store file path for loading content
        text_edit.file_path = file_path
        layout.addWidget(text_edit)
        
        return widget
        
    def createAboutTab(self):
        """Create the general about tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Application info
        info_text = QTextEdit()
        info_text.setReadOnly(True)
        info_text.setStyleSheet(f"""
            QTextEdit {{
                border: 1px solid #D0D0D0;
                border-radius: 5px;
                padding: {dpi_manager.scale_size(15)}px;
                background: white;
                font-family: '{FONTS['regular']}';
                font-size: {dpi_manager.scale_font_size(15)}px;
                line-height: 1.5;
            }}
        """)
        
        about_content = """
<h2 style="color: #2E86AB;"> Keltron Virtual Oscilloscope</h2>
<p><strong>Version:</strong> 4.0</p>
<p><strong>Developer:</strong> Keltron Development Team</p>
<p><strong>Description:</strong> Professional digital oscilloscope software with advanced measurement capabilities.</p>

<h3 style="color: #4169E1;">Features:</h3>
<ul>
<li>Multi-channel waveform display</li>
<li>Real-time data acquisition from files and COM ports</li>
<li>Advanced triggering system</li>
<li>FFT analysis capabilities</li>
<li>Precision cursor measurements</li>
<li>Configurable timebase and voltage scales</li>
<li>Professional measurement tools</li>
<li>Keyboard shortcuts for efficient operation</li>
</ul>

<h3 style="color: #4169E1;">Keyboard Shortcuts:</h3>
<ul>
<li><strong>S</strong> - Run/Stop data acquisition</li>
<li><strong>R</strong> - Clear display</li>
<li><strong>M</strong> - Toggle measurements</li>
<li><strong>A</strong> - Auto setup</li>
<li><strong>D</strong> - Default settings</li>
<li><strong>C</strong> - Configuration</li>
<li><strong>1-4</strong> - Toggle channels 1-4</li>
<li><strong>Shift+M</strong> - Toggle Math Function Shift+M</li>
<li><strong>Shift+F</strong> -  Toggel FFT Function Shift+F</li>
</ul>

<h3 style="color: #4169E1;">Support:</h3>
<p>For technical support and updates, please refer to the documentation or contact the development team.</p>

<p style="margin-top: 30px; color: #666; font-style: italic;">
This software is designed for professional oscilloscope applications and educational purposes.
</p>
        """
        
        info_text.setHtml(about_content)
        layout.addWidget(info_text)
        
        return widget
        
    def loadContent(self):
        """Load content from text files into tabs"""
        for i in range(self.tab_widget.count() - 1):  # Skip the About tab
            widget = self.tab_widget.widget(i)
            text_edit = widget.findChild(QTextEdit)
            
            if hasattr(text_edit, 'file_path'):
                try:
                    if os.path.exists(text_edit.file_path):
                        with open(text_edit.file_path, 'r', encoding='utf-8') as file:
                            content = file.read()
                            text_edit.setPlainText(content)
                    else:
                        text_edit.setPlainText(f"Content file not found: {text_edit.file_path}\n\nPlease create this file to add information about this section.")
                except Exception as e:
                    text_edit.setPlainText(f"Error loading content: {str(e)}\n\nPlease check the file path and permissions.")
                    
    def showEvent(self, event):
        """Reload content when dialog is shown"""
        super().showEvent(event)
        self.loadContent()  # Reload content each time dialog opens
