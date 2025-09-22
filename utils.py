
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
    """Enhanced DPI and resolution manager for responsive layouts"""

    def __init__(self):
        self.base_dpi = 96.0  # Standard DPI baseline
        self.current_dpi = 96.0  # Default fallback
        self.scale_factor = 1.0  # Default scale factor
        self._initialized = False

        # Screen resolution information
        self.screen_width = 1920  # Default fallback
        self.screen_height = 1080  # Default fallback
        self.available_width = 1920  # Available screen width (excluding taskbar)
        self.available_height = 1040  # Available screen height (excluding taskbar)

        # Responsive breakpoints
        self.breakpoints = {
            'small': 1366,    # Small laptops
            'medium': 1920,   # Standard HD
            'large': 2560,    # QHD
            'xlarge': 3840    # 4K
        }

    def initialize(self):
        """Initialize DPI and resolution settings after QApplication is created"""
        if not self._initialized:
            self.current_dpi = self.get_screen_dpi()
            self.update_screen_info()

            # Enhanced scale factor calculation
            self.scale_factor = self.calculate_optimal_scale_factor()
            self._initialized = True

            print(f"DEBUG: Enhanced DPI Manager Initialized:")
            print(f"  Screen: {self.screen_width}x{self.screen_height}")
            print(f"  Available: {self.available_width}x{self.available_height}")
            print(f"  DPI: {self.current_dpi}, Scale Factor: {self.scale_factor}")
            print(f"  Breakpoint: {self.get_current_breakpoint()}")

    def get_screen_dpi(self):
        """Get the logical DPI of the primary screen"""
        screen = QGuiApplication.primaryScreen()
        if screen:
            return screen.logicalDotsPerInch()
        return self.base_dpi  # Fallback to base DPI

    def update_screen_info(self):
        """Update screen resolution and available space information"""
        screen = QGuiApplication.primaryScreen()
        if screen:
            # Get full screen geometry
            screen_geometry = screen.geometry()
            self.screen_width = screen_geometry.width()
            self.screen_height = screen_geometry.height()

            # Get available geometry (excluding taskbar, dock, etc.)
            available_geometry = screen.availableGeometry()
            self.available_width = available_geometry.width()
            self.available_height = available_geometry.height()

            print(f"DEBUG: Screen info updated - Full: {self.screen_width}x{self.screen_height}, Available: {self.available_width}x{self.available_height}")

    def calculate_optimal_scale_factor(self):
        """Calculate optimal scale factor based on DPI and screen size"""
        # Base DPI scaling
        dpi_scale = self.current_dpi / self.base_dpi

        # Resolution-based adjustments
        if self.screen_width <= self.breakpoints['small']:
            # Small screens: reduce scaling to fit more content
            resolution_factor = 0.85
        elif self.screen_width <= self.breakpoints['medium']:
            # Medium screens: standard scaling
            resolution_factor = 1.0
        elif self.screen_width <= self.breakpoints['large']:
            # Large screens: slightly increased scaling
            resolution_factor = 1.1
        else:
            # Very large screens: increased scaling for readability
            resolution_factor = 1.2

        # Combine factors and apply reasonable limits
        combined_scale = dpi_scale * resolution_factor
        return max(0.7, min(2.0, combined_scale))  # Clamp between 0.7x and 2.0x

    def get_current_breakpoint(self):
        """Get current responsive breakpoint"""
        if self.screen_width <= self.breakpoints['small']:
            return 'small'
        elif self.screen_width <= self.breakpoints['medium']:
            return 'medium'
        elif self.screen_width <= self.breakpoints['large']:
            return 'large'
        else:
            return 'xlarge'
    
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

    def get_minimum_window_size(self):
        """Calculate minimum window size to ensure all controls are visible"""
        breakpoint = self.get_current_breakpoint()

        if breakpoint == 'small':
            # Small screens: compact layout
            min_width = self.scale_size(1200)
            min_height = self.scale_size(700)
        elif breakpoint == 'medium':
            # Medium screens: standard layout
            min_width = self.scale_size(1400)
            min_height = self.scale_size(800)
        elif breakpoint == 'large':
            # Large screens: comfortable layout
            min_width = self.scale_size(1600)
            min_height = self.scale_size(900)
        else:
            # Extra large screens: spacious layout
            min_width = self.scale_size(1800)
            min_height = self.scale_size(1000)

        # Ensure minimum doesn't exceed available screen space
        max_width = int(self.available_width * 0.95)  # 95% of available width
        max_height = int(self.available_height * 0.95)  # 95% of available height

        min_width = min(min_width, max_width)
        min_height = min(min_height, max_height)

        return min_width, min_height

    def get_optimal_window_size(self):
        """Calculate optimal initial window size"""
        breakpoint = self.get_current_breakpoint()

        if breakpoint == 'small':
            # Small screens: use most of available space
            width = int(self.available_width * 0.90)
            height = int(self.available_height * 0.85)
        elif breakpoint == 'medium':
            # Medium screens: comfortable size
            width = int(self.available_width * 0.85)
            height = int(self.available_height * 0.80)
        elif breakpoint == 'large':
            # Large screens: don't use full space
            width = int(self.available_width * 0.75)
            height = int(self.available_height * 0.75)
        else:
            # Extra large screens: moderate size
            width = int(self.available_width * 0.65)
            height = int(self.available_height * 0.70)

        return width, height

    def should_use_compact_layout(self):
        """Determine if compact layout should be used"""
        return (self.get_current_breakpoint() == 'small' or
                self.available_width < 1400 or
                self.available_height < 800)

    def should_use_vertical_layout(self):
        """Determine if vertical layout should be used for panels"""
        return (self.get_current_breakpoint() == 'small' or
                self.available_width < 1200 or
                self.scale_factor > 1.4)

    def get_responsive_margins(self):
        """Get responsive margins based on screen size"""
        breakpoint = self.get_current_breakpoint()

        if breakpoint == 'small':
            return self.scale_size(5)  # Tight margins for small screens
        elif breakpoint == 'medium':
            return self.scale_size(8)  # Standard margins
        else:
            return self.scale_size(12)  # Generous margins for large screens

    def get_responsive_spacing(self):
        """Get responsive spacing based on screen size"""
        breakpoint = self.get_current_breakpoint()

        if breakpoint == 'small':
            return self.scale_size(3)  # Tight spacing for small screens
        elif breakpoint == 'medium':
            return self.scale_size(5)  # Standard spacing
        else:
            return self.scale_size(8)  # Generous spacing for large screens

    def get_responsive_panel_size(self, base_width, base_height):
        """Get responsive panel size based on screen resolution"""
        breakpoint = self.get_current_breakpoint()

        if breakpoint == 'small':
            # Small screens: reduce panel sizes significantly
            width_factor = 0.8
            height_factor = 0.75
        elif breakpoint == 'medium':
            # Medium screens: standard sizing
            width_factor = 1.0
            height_factor = 1.0
        elif breakpoint == 'large':
            # Large screens: slightly larger panels
            width_factor = 1.1
            height_factor = 1.1
        else:
            # Extra large screens: larger panels for better visibility
            width_factor = 1.2
            height_factor = 1.2

        # Apply DPI scaling and resolution factor
        responsive_width = int(self.scale_size(base_width) * width_factor)
        responsive_height = int(self.scale_size(base_height) * height_factor)

        return responsive_width, responsive_height

    def get_responsive_knob_size(self, base_size=45):
        """Get responsive knob size based on screen resolution"""
        breakpoint = self.get_current_breakpoint()

        if breakpoint == 'small':
            # Small screens: smaller knobs to fit more content
            size_factor = 0.7
        elif breakpoint == 'medium':
            # Medium screens: standard knob size
            size_factor = 1.0
        else:
            # Large screens: larger knobs for better usability
            size_factor = 1.2

        return max(20, int(self.scale_size(base_size) * size_factor))  # Minimum 20px

    def get_responsive_button_size(self, base_width=80, base_height=45):
        """Get responsive button size based on screen resolution"""
        breakpoint = self.get_current_breakpoint()

        if breakpoint == 'small':
            # Small screens: compact buttons
            width_factor = 0.8
            height_factor = 0.8
        elif breakpoint == 'medium':
            # Medium screens: standard button size
            width_factor = 1.0
            height_factor = 1.0
        else:
            # Large screens: larger buttons for better touch targets
            width_factor = 1.1
            height_factor = 1.1

        responsive_width = max(40, int(self.scale_size(base_width) * width_factor))   # Minimum 40px width
        responsive_height = max(25, int(self.scale_size(base_height) * height_factor)) # Minimum 25px height

        return responsive_width, responsive_height

    def get_responsive_font_size(self, base_size, element_type='normal'):
        """Get responsive font size based on screen resolution and element type"""
        breakpoint = self.get_current_breakpoint()

        # Base scaling factors by screen size
        if breakpoint == 'small':
            size_factor = 0.85  # Smaller fonts for small screens
        elif breakpoint == 'medium':
            size_factor = 1.0   # Standard fonts
        elif breakpoint == 'large':
            size_factor = 1.1   # Slightly larger fonts
        else:
            size_factor = 1.2   # Larger fonts for very large screens

        # Additional scaling by element type
        if element_type == 'header':
            type_factor = 1.2
        elif element_type == 'label':
            type_factor = 0.9
        elif element_type == 'button':
            type_factor = 1.0
        else:
            type_factor = 1.0

        # Apply DPI scaling, resolution factor, and type factor
        final_size = int(self.scale_font_size(base_size) * size_factor * type_factor)
        return max(8, final_size)  # Minimum font size of 8px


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
