"""
Centralized configuration manager for the oscilloscope application.
Handles atomic saving/loading of configuration files.
"""

import json
import os
import tempfile
import shutil
from typing import Dict, Any

class OscilloscopeConfigManager:
    """
    Centralized configuration manager for the oscilloscope.
    Provides atomic save/load operations and serves as single source of truth.
    """
    
    def __init__(self, config_file_path: str = None):
        """
        Initialize the config manager.
        
        Args:
            config_file_path: Path to the main config file. If None, uses centralized connect_config.json.
        """
        if config_file_path is None:
            config_file_path = os.path.join(os.getcwd(), "connect_config.json")
        
        self.config_file_path = config_file_path
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or return default."""
        try:
            if os.path.exists(self.config_file_path):
                with open(self.config_file_path, 'r') as f:
                    config = json.load(f)
                print(f"Configuration loaded from {self.config_file_path}")
                return config
            else:
                print("No configuration file found, using defaults")
                return self._get_default_config()
        except Exception as e:
            print(f"Error loading configuration: {e}")
            return self._get_default_config()
    
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration for all channels."""
        return {
            "version": "3.0",
            "channels": {
                "channel_0": {
                    "source_type": "Unassigned",
                    "com_port": None,
                    "file_path": "",
                    "sampling_rate": 9000,
                    "bit_depth": "int8",
                    "data_format": "Offset Binary",
                    "endianness": "Little Endian",
                    "enabled": False,
                    "color": "#FF0000"
                },
                "channel_1": {
                    "source_type": "Unassigned",
                    "com_port": None,
                    "file_path": "",
                    "sampling_rate": 9000,
                    "bit_depth": "int8",
                    "data_format": "Offset Binary",
                    "endianness": "Little Endian",
                    "enabled": False,
                    "color": "#00FF00"
                },
                "channel_2": {
                    "source_type": "Unassigned",
                    "com_port": None,
                    "file_path": "",
                    "sampling_rate": 9000,
                    "bit_depth": "int8",
                    "data_format": "Offset Binary",
                    "endianness": "Little Endian",
                    "enabled": False,
                    "color": "#0000FF"
                },
                "channel_3": {
                    "source_type": "Unassigned",
                    "com_port": None,
                    "file_path": "",
                    "sampling_rate": 9000,
                    "bit_depth": "int8",
                    "data_format": "Offset Binary",
                    "endianness": "Little Endian",
                    "enabled": False,
                    "color": "#FFFF00"
                }
            },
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
    
    
    def _atomic_save(self, data: Dict[str, Any], file_path: str) -> bool:
        """
        Atomically save data to file.
        
        Args:
            data: Data to save
            file_path: Target file path
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Create temporary file in same directory
            temp_dir = os.path.dirname(file_path)
            temp_file = None
            
            with tempfile.NamedTemporaryFile(
                mode='w', 
                dir=temp_dir, 
                delete=False,
                suffix='.tmp'
            ) as tf:
                temp_file = tf.name
                json.dump(data, tf, indent=4)
                tf.flush()
                os.fsync(tf.fileno())  # Force write to disk
            
            # Atomic move to final location
            shutil.move(temp_file, file_path)
            print(f"✅ Config saved atomically to {file_path}")
            return True
            
        except Exception as e:
            print(f"❌ Error saving config to {file_path}: {e}")
            if temp_file and os.path.exists(temp_file):
                try:
                    os.unlink(temp_file)
                except:
                    pass
            return False
    
    def get_config(self) -> Dict[str, Any]:
        """Get the current configuration."""
        return self._config.copy()
    
    def get_backend_status(self) -> Dict[str, Any]:
        """Get the current backend status."""
        return self._config.get("backend_status", {
            "is_active": False,
            "last_activation": None,
            "activation_source": "none"
        })
    
    def get_channel(self, channel_index: int) -> Dict[str, Any]:
        """
        Get configuration for a specific channel.
        
        Args:
            channel_index: Channel index (0-3)
            
        Returns:
            Channel configuration dictionary
        """
        channel_key = f"channel_{channel_index}"
        return self._config.get("channels", {}).get(channel_key, {"source_type": "Unassigned"})
    
    def update_channel(self, channel_index: int, channel_config: Dict[str, Any]) -> None:
        """
        Update configuration for a specific channel.
        
        Args:
            channel_index: Channel index (0-3)
            channel_config: New channel configuration
        """
        channel_key = f"channel_{channel_index}"
        
        # Ensure channels dict exists
        if "channels" not in self._config:
            self._config["channels"] = {}
        
        # Update the channel config
        self._config["channels"][channel_key] = channel_config.copy()
        print(f"📡 Updated CH{channel_index + 1} config: {channel_config}")
    
    def update_channel_ui_state(self, channel_index: int, ui_state: Dict[str, Any]) -> None:
        """
        Update UI state for a specific channel (now part of unified config).
        
        Args:
            channel_index: Channel index (0-3)
            ui_state: New UI state (color, enabled)
        """
        channel_key = f"channel_{channel_index}"
        
        # Ensure channels dict exists
        if "channels" not in self._config:
            self._config["channels"] = {}
        
        # Update the channel configuration with UI state
        if channel_key in self._config["channels"]:
            if "color" in ui_state:
                self._config["channels"][channel_key]["color"] = ui_state["color"]
            if "enabled" in ui_state:
                self._config["channels"][channel_key]["enabled"] = ui_state["enabled"]
        
        print(f"🎨 Updated CH{channel_index + 1} UI state: {ui_state}")
    
    def set_channel_enabled(self, channel_index: int, enabled: bool) -> None:
        """
        Enable or disable a channel.
        
        Args:
            channel_index: Channel index (0-3)
            enabled: Whether channel should be enabled
        """
        channel_key = f"channel_{channel_index}"
        
        # Ensure channels dict exists
        if "channels" not in self._config:
            self._config["channels"] = {}
        
        # Update enabled status in unified config
        if channel_key in self._config["channels"]:
            self._config["channels"][channel_key]["enabled"] = enabled
        else:
            # Create default channel if not exists
            default_colors = ["#FF0000", "#00FF00", "#0000FF", "#FFFF00"]
            self._config["channels"][channel_key] = self._get_default_config()["channels"][channel_key].copy()
            self._config["channels"][channel_key]["enabled"] = enabled
        
        print(f"🔧 CH{channel_index + 1} enabled: {enabled}")
    
    def is_channel_enabled(self, channel_index: int) -> bool:
        """
        Check if a channel is enabled.
        
        Args:
            channel_index: Channel index (0-3)
            
        Returns:
            True if channel is enabled, False otherwise
        """
        channel_key = f"channel_{channel_index}"
        return self._config.get("channels", {}).get(channel_key, {}).get("enabled", False)
    
    def get_channel_color(self, channel_index: int) -> str:
        """
        Get the color for a specific channel.
        
        Args:
            channel_index: Channel index (0-3)
            
        Returns:
            Color string (hex format)
        """
        channel_key = f"channel_{channel_index}"
        default_colors = ["#FF0000", "#00FF00", "#0000FF", "#FFFF00"]
        return self._config.get("channels", {}).get(channel_key, {}).get(
            "color", default_colors[channel_index % len(default_colors)]
        )
    
    def save(self) -> bool:
        """
        Save current configuration to centralized file.
        
        Returns:
            True if successful, False otherwise
        """
        # Save unified config
        config_saved = self._atomic_save(self._config, self.config_file_path)
        
        if config_saved:
            print("✅ Configuration saved successfully")
        else:
            print("❌ Error saving configuration")
        
        return config_saved
    
    def reload(self) -> None:
        """Reload configuration from file."""
        self._config = self._load_config()
        print("🔄 Configuration reloaded from file")
    
    def reset_to_defaults(self) -> None:
        """Reset configuration to defaults."""
        self._config = self._get_default_config()
        print("🔄 Configuration reset to defaults")
    
    def get_all_channel_assignments(self) -> Dict[int, Dict[str, Any]]:
        """
        Get all channel assignments in a convenient format.
        
        Returns:
            Dictionary mapping channel index to channel config
        """
        assignments = {}
        for i in range(4):
            assignments[i] = self.get_channel(i)
        return assignments
    
    def clear_channel_assignment(self, channel_index: int) -> None:
        """
        Clear assignment for a specific channel.
        
        Args:
            channel_index: Channel index (0-3)
        """
        default_channel = self._get_default_config()["channels"][f"channel_{channel_index}"]
        self.update_channel(channel_index, default_channel)
        print(f"🔄 CH{channel_index + 1} assignment cleared")
