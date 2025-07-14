"""
Core utilities for the Keltroscope Virtual Oscilloscope.
Contains DPI management, font loading, and global constants.
"""

import os
from PyQt5.QtGui import QFontDatabase, QGuiApplication


def load_fonts():
    """Load the Funnel Display fonts and return font family names with enhanced validation"""
    try:
        from PyQt5.QtWidgets import QApplication
        # Check if QApplication exists before accessing QFontDatabase
        if QApplication.instance() is None:
            print("DEBUG: No QApplication instance, using Arial fallback")
            return {
                'semibold': "Arial",
                'medium': "Arial", 
                'regular': "Arial"
            }
        
        font_db = QFontDatabase()
        font_dir = os.path.join(os.path.dirname(__file__), "Funnel_Display", "static")
        print(f"DEBUG: Font directory: {font_dir}")
        
        font_files = [
            "FunnelDisplay-Regular.ttf",
            "FunnelDisplay-Medium.ttf", 
            "FunnelDisplay-SemiBold.ttf",
            "FunnelDisplay-Bold.ttf"
        ]
        
        fonts_loaded = 0
        for font_file in font_files:
            font_path = os.path.join(font_dir, font_file)
            if os.path.exists(font_path):
                result = font_db.addApplicationFont(font_path)
                if result != -1:
                    fonts_loaded += 1
                    print(f"DEBUG: Loaded font: {font_file} (ID: {result})")
                else:
                    print(f"DEBUG: Failed to load font: {font_file}")
            else:
                print(f"DEBUG: Font file not found: {font_path}")
        
        # Return the font family names if loaded, otherwise use system defaults
        if fonts_loaded > 0:
            print(f"DEBUG: Successfully loaded {fonts_loaded} Funnel Display fonts")
            return {
                'semibold': "Funnel Display",
                'medium': "Funnel Display",
                'regular': "Funnel Display"
            }
        else:
            print("DEBUG: No Funnel Display fonts loaded, using Arial fallback")
            return {
                'semibold': "Arial",
                'medium': "Arial", 
                'regular': "Arial"
            }
    except Exception as e:
        print(f"DEBUG: Font loading exception: {e}")
        # Fallback to system defaults if anything goes wrong
        return {
            'semibold': "Arial",
            'medium': "Arial", 
            'regular': "Arial"
        }


class DPIManager:
    """Manages DPI scaling for the application"""
    
    def __init__(self):
        self.base_dpi = 96.0  # Standard DPI baseline
        self.current_dpi = 96.0  # Default fallback
        self.scale_factor = 1.0  # Default scale factor
        self._initialized = False
        
    def initialize(self):
        """Initialize DPI settings after QApplication is created"""
        if not self._initialized:
            self.current_dpi = self.get_screen_dpi()
            # Cap maximum scale factor to prevent Windows horizontal scrolling issues
            self.scale_factor = min(1.5, self.current_dpi / self.base_dpi)
            self._initialized = True
            print(f"DEBUG: DPI Manager - Current DPI: {self.current_dpi}, Scale Factor: {self.scale_factor} (capped at 1.5x)")
        
    def get_screen_dpi(self):
        """Get the logical DPI of the primary screen"""
        screen = QGuiApplication.primaryScreen()
        if screen:
            return screen.logicalDotsPerInch()
        return self.base_dpi  # Fallback to base DPI
    
    def scale_size(self, size):
        """Scale a size value based on DPI"""
        if not self._initialized:
            self.initialize()
        return int(size * self.scale_factor)
    
    def scale_font_size(self, point_size):
        """Scale font size maintaining readability with bigger fonts"""
        if not self._initialized:
            self.initialize()
        # Increase base font sizes by 10% and apply DPI scaling
        scaled_size = int(point_size * 1.1 * self.scale_factor)
        return max(10, scaled_size)  # Minimum font size of 10
    
    def get_scaled_margins(self, base_margin=10):
        """Get scaled margins for layouts"""
        return self.scale_size(base_margin)
    
    def get_scaled_spacing(self, base_spacing=5):
        """Get scaled spacing for layouts"""
        return self.scale_size(base_spacing)


# Global DPI manager instance
dpi_manager = DPIManager()

# Global font family names - will be set during initialization
FONTS = {
    'semibold': "Arial",  # For headers and dropdowns
    'medium': "Arial",    # For other text
    'regular': "Arial"    # Fallback
}

def initialize_fonts():
    """Initialize global FONTS dictionary with loaded fonts"""
    global FONTS
    loaded_fonts = load_fonts()
    FONTS.update(loaded_fonts)
    print(f"DEBUG: FONTS initialized: {FONTS}")
    return FONTS
