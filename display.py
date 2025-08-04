"""
Display components for the Keltroscope Virtual Oscilloscope.
Contains the main oscilloscope display widget with waveform rendering and FFT visualization.
"""

import math
import time
import threading
import queue
import psutil
import numpy as np
from PyQt5.QtWidgets import QWidget, QSizePolicy
from PyQt5.QtCore import (Qt,  pyqtProperty)
from PyQt5.QtGui import ( QPen, QBrush, QColor, 
                         QPainterPath, QPolygonF)

# Ultra-performance imports
try:
    from PyQt5.QtOpenGL import QOpenGLWidget
    OPENGL_AVAILABLE = True
except ImportError:
    OPENGL_AVAILABLE = False
    QOpenGLWidget = QWidget  # Fallback

import array
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import multiprocessing as mp

from utils import dpi_manager, FONTS

# Backend components removed - ready for new backend implementation


class PainterResourcePool:
    """Object pool for QPainter resources to minimize allocations"""
    
    def __init__(self):
        # Pre-allocated QPen objects for different line styles
        self.pens = {
            'grid_minor': QPen(QColor(0, 120, 0, 30), 1),  # Enhanced visibility
            'grid_major': QPen(QColor(0, 180, 0, 60), 1),  # Enhanced visibility
            'grid_axes': QPen(QColor(0, 255, 0, 120), dpi_manager.scale_size(2)),  # Enhanced visibility
            'cursor': QPen(QColor(255, 255, 255, 150), 1, Qt.DashLine),
            'divider': QPen(QColor(100, 100, 100), dpi_manager.scale_size(1)),
        }
        
        # Pre-allocated QBrush objects
        self.brushes = {
            'background': QBrush(QColor(5, 5, 10)),
            'transparent': QBrush(Qt.NoBrush),
        }
        
        # Pre-allocated QPainterPath objects for reuse
        self.path_pool = []
        self.max_path_pool_size = 10
        
        # Pre-allocated QColor objects for channels
        self.channel_colors = [
            QColor(0, 255, 255),    # CH1: Cyan
            QColor(255, 255, 0),    # CH2: Yellow  
            QColor(255, 0, 255),    # CH3: Magenta
            QColor(0, 255, 0)       # CH4: Green
        ]
        
        # Neon effect pens for each channel (pre-calculated)
        self.neon_pens = {}
        self._initializeNeonPens()
    
    def _initializeNeonPens(self):
        """Pre-calculate neon effect pens for all channels"""
        for i, color in enumerate(self.channel_colors):
            self.neon_pens[f'ch{i}_glow'] = QPen(QColor(color.red(), color.green(), color.blue(), 30), 
                                               dpi_manager.scale_size(6), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            self.neon_pens[f'ch{i}_mid'] = QPen(QColor(color.red(), color.green(), color.blue(), 80), 
                                              dpi_manager.scale_size(3), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            self.neon_pens[f'ch{i}_core'] = QPen(color, dpi_manager.scale_size(2), 
                                               Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    
# Global resource pool instance
resource_pool = PainterResourcePool()
class UltraFastCircularBuffer:
    """Ultra-optimized circular buffer using numpy arrays for maximum performance"""
    
    def __init__(self, max_size):
        self.max_size = max_size
        # Pre-allocate numpy arrays for zero-copy operations
        self.x_buffer = np.zeros(max_size, dtype=np.float32)
        self.y_buffer = np.zeros(max_size, dtype=np.float32)
        self.write_index = 0
        self.size = 0
        self.is_full = False
        
    def append(self, item):
        """Add an item to the circular buffer"""
        x, y = item
        self.x_buffer[self.write_index] = x
        self.y_buffer[self.write_index] = y
        
        if self.size < self.max_size:
            self.size += 1
        else:
            self.is_full = True
            
        self.write_index = (self.write_index + 1) % self.max_size
    
    
            
       
    
    def extend(self, items):
        """Fallback for tuple-based extend"""
        if items:
            x_data = [item[0] for item in items]
            y_data = [item[1] for item in items]
            self.extend_fast(x_data, y_data)
    
    def get_data_fast(self):
        """Get data as numpy arrays for ultra-fast processing"""
        if not self.is_full:
            return self.x_buffer[:self.size], self.y_buffer[:self.size]
        else:
            # Efficiently reorder arrays
            x_ordered = np.concatenate([self.x_buffer[self.write_index:], self.x_buffer[:self.write_index]])
            y_ordered = np.concatenate([self.y_buffer[self.write_index:], self.y_buffer[:self.write_index]])
            return x_ordered, y_ordered
    
    def get_data(self):
        """Get data as list of tuples for compatibility"""
        x_data, y_data = self.get_data_fast()
        return list(zip(x_data, y_data))
    
    def clear(self):
        """Clear the buffer"""
        self.write_index = 0
        self.size = 0
        self.is_full = False
        # Don't zero arrays for performance - just reset indices
    
    def __len__(self):
        return self.size
    
    def __getitem__(self, index):
        if index >= self.size:
            raise IndexError("Index out of range")
        actual_index = index if not self.is_full else (self.write_index + index) % self.max_size
        return (self.x_buffer[actual_index], self.y_buffer[actual_index])

# Backward compatibility alias
CircularBuffer = UltraFastCircularBuffer

class ResponsiveOscilloscopeDisplay(QWidget):
    """DPI-aware main oscilloscope display with waveform"""
    
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(dpi_manager.scale_size(600), dpi_manager.scale_size(400))
        
        self.waveform_data = []
        self.fft_data = []
        self.time_offset = 0
        self.amplitude = 50
        self.frequency = 2
        
        # Proper oscilloscope scale configuration
        self.time_div = 1.0  # Time per division (ms/div)
        self.voltage_div = [1.0, 1.0, 1.0, 1.0]  # Voltage per division for each channel (V/div)
        self.horizontal_divisions = 10  # Number of horizontal divisions
        self.vertical_divisions = 8    # Number of vertical divisions
        
        # Scale factors for proper grid display
        self.pixels_per_time_div = 60  # Pixels per time division
        self.pixels_per_voltage_div = 40  # Pixels per voltage division
        
        # 4-Channel positioning and cursor system
        self.channel_position = {
            'x': [0.0, 0.0, 0.0, 0.0],  # X position offset for each channel (in divisions)
            'y': [0.0, 1.0, -1.0, 2.0]  # Y position offset for each channel (in divisions)
        }
        
        # Cursor system - Individual channel cursors
        self.cursors = {
            'x': [0.0, 0.0, 0.0, 0.0],  # X cursors for each channel (time divisions)
            'y': [0.0, 0.0, 0.0, 0.0]   # Y cursors for each channel (voltage divisions)
        }
        self.cursor_visible = {
            'x': [False, False, False, False],  # X cursor visibility for each channel
            'y': [False, False, False, False]   # Y cursor visibility for each channel
        }
        self.cursor_measurements = {
            'x': [0.0, 0.0, 0.0, 0.0],  # X cursor measurements for each channel
            'y': [0.0, 0.0, 0.0, 0.0]   # Y cursor measurements for each channel
        }
        
        # Saved cursor configurations
        self.saved_cursor_config = None
        
        # Backend data integration
        self.backend_enabled = False
        self.data_source_manager = None
        self.use_backend_data = False
        
        # Ultra-optimized multi-channel support with numpy-based circular buffers
        self.max_waveform_points = 500  # Further reduced for maximum performance
        
        # Math channel (CH5) for math operation results - initialize after max_waveform_points
        self.math_channel_enabled = False
        self.math_channel_data = deque(maxlen=self.max_waveform_points)
        self.math_channel_color = QColor(255, 128, 0)  # Orange for math channel
        self.channel_waveforms = [UltraFastCircularBuffer(self.max_waveform_points) for _ in range(4)]  # 4 channels
        
        # Ultimate performance rendering cache with memory mapping
        self.render_cache = {}
        self.cache_valid = [False] * 4
        self.last_render_hash = [0] * 4
        
        # Pre-allocated drawing arrays for zero-allocation rendering
        self.draw_points_cache = [np.zeros((self.max_waveform_points, 2), dtype=np.float32) for _ in range(4)]
        self.visible_points_cache = [0] * 4
        
        # Ultimate performance: Pre-allocated screen coordinate arrays
        self.screen_coords_cache = [np.zeros((self.max_waveform_points, 2), dtype=np.float32) for _ in range(4)]
        self.polygon_cache = [QPolygonF() for _ in range(4)]
        
        # CRITICAL OPTIMIZATION: QPainterPath cache for eliminating drawPolyline overhead
        self.painter_path_cache = [QPainterPath() for _ in range(4)]
        self.path_cache_valid = [False] * 4
        self.path_cache_hash = [0] * 4
    
    
    