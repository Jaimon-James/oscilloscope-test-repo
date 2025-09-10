#portion have no use
#!/usr/bin/env python3
"""
Diagnostic and Fix Script for Oscilloscope Plotting Issues
This script identifies and fixes common issues preventing data visualization.
"""
#portion have no use

import os
import json
import serial
import serial.tools.list_ports
import struct
import numpy as np
from pathlib import Path

def check_com_ports():
    """Check available COM ports"""
    print("🔍 Checking available COM ports...")
    ports = serial.tools.list_ports.comports()
    available_ports = []
    
    for port in ports:
        try:
            # Try to open the port briefly to verify it's accessible
            with serial.Serial(port.device, timeout=1) as ser:
                available_ports.append(port.device)
                print(f"✅ {port.device}: {port.description}")
        except Exception as e:
            print(f"❌ {port.device}: Not accessible - {e}")
    
    return available_ports

def check_bin_files():
    """Check if binary data files exist and are readable"""
    print("\n🔍 Checking binary data files...")
    bin_dir = Path("bin files")
    
    if not bin_dir.exists():
        print(f"❌ Directory '{bin_dir}' does not exist")
        return False
    
    required_files = ["sine_wave.bin", "square_wave.bin", "triangle_wave.bin"]
    all_good = True
    
    for filename in required_files:
        filepath = bin_dir / filename
        if filepath.exists():
            try:
                # Try to read a few bytes to verify file integrity
                with open(filepath, 'rb') as f:
                    data = f.read(100)  # Read first 100 bytes
                    if len(data) > 0:
                        print(f"✅ {filename}: {len(data)} bytes readable, file size: {filepath.stat().st_size} bytes")
                    else:
                        print(f"⚠️ {filename}: File exists but appears empty")
                        all_good = False
            except Exception as e:
                print(f"❌ {filename}: Cannot read - {e}")
                all_good = False
        else:
            print(f"❌ {filename}: File not found")
            all_good = False
    
    return all_good

def test_file_data_reading():
    """Test reading and parsing binary data files"""
    print("\n🔍 Testing binary data file parsing...")
    bin_dir = Path("bin files")
    
    test_files = [
        ("sine_wave.bin", 8000),
        ("square_wave.bin", 9000), 
        ("triangle_wave.bin", 8000)
    ]
    
    for filename, expected_rate in test_files:
        filepath = bin_dir / filename
        if filepath.exists():
            try:
                with open(filepath, 'rb') as f:
                    # Read first 1000 bytes and try to parse as 16-bit integers
                    raw_data = f.read(1000)
                    if len(raw_data) >= 2:
                        # Try both endianness
                        data_big = struct.unpack(f'>{len(raw_data)//2}h', raw_data[:len(raw_data)//2*2])
                        data_little = struct.unpack(f'<{len(raw_data)//2}h', raw_data[:len(raw_data)//2*2])
                        
                        print(f"✅ {filename}: Successfully parsed {len(data_big)} samples")
                        print(f"   Big Endian range: {min(data_big)} to {max(data_big)}")
                        print(f"   Little Endian range: {min(data_little)} to {max(data_little)}")
                    else:
                        print(f"⚠️ {filename}: File too small to parse")
            except Exception as e:
                print(f"❌ {filename}: Parse error - {e}")

def fix_configuration():
    """Fix configuration issues"""
    print("\n🔧 Fixing configuration...")
    
    # Check current working directory
    cwd = Path.cwd()
    print(f"Current working directory: {cwd}")
    
    config_file = Path("connect_config.json")
    if config_file.exists():
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            print("✅ Configuration file loaded successfully")
            
            # Fix file paths to be relative
            changes_made = False
            for channel_key, channel_config in config.get("channels", {}).items():
                if "file_path" in channel_config:
                    old_path = channel_config["file_path"]
                    if old_path.startswith("C:/") or old_path.startswith("C:\\"):
                        # Convert to relative path
                        new_path = "bin files/" + Path(old_path).name
                        channel_config["file_path"] = new_path
                        changes_made = True
                        print(f"🔧 Fixed {channel_key} file path: {old_path} -> {new_path}")
            
            if changes_made:
                # Save updated configuration
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=4)
                print("✅ Configuration file updated and saved")
            else:
                print("ℹ️ Configuration file is already correct")
                
        except Exception as e:
            print(f"❌ Error fixing configuration: {e}")
    else:
        print(f"❌ Configuration file not found: {config_file}")

def create_test_data():
    """Create test data files if they don't exist"""
    print("\n🔧 Creating test data files...")
    bin_dir = Path("bin files")
    bin_dir.mkdir(exist_ok=True)
    
    # Generate test waveforms
    sample_rate = 8000
    duration = 1.0  # 1 second
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    
    # Sine wave
    sine_wave = np.sin(2 * np.pi * 1000 * t) * 32767 * 0.8  # 1kHz sine
    sine_data = sine_wave.astype(np.int16)
    
    # Square wave  
    square_wave = np.sign(np.sin(2 * np.pi * 500 * t)) * 32767 * 0.8  # 500Hz square
    square_data = square_wave.astype(np.int16)
    
    # Triangle wave
    triangle_wave = 2 * np.arcsin(np.sin(2 * np.pi * 750 * t)) / np.pi * 32767 * 0.8  # 750Hz triangle
    triangle_data = triangle_wave.astype(np.int16)
    
    # Save files
    test_files = [
        ("sine_wave.bin", sine_data),
        ("square_wave.bin", square_data),
        ("triangle_wave.bin", triangle_data)
    ]
    
    for filename, data in test_files:
        filepath = bin_dir / filename
        try:
            # Save as big-endian 16-bit integers
            with open(filepath, 'wb') as f:
                f.write(data.tobytes('C'))  # Use native byte order first
            print(f"✅ Created {filename}: {len(data)} samples, {filepath.stat().st_size} bytes")
        except Exception as e:
            print(f"❌ Error creating {filename}: {e}")

def main():
    """Main diagnostic and fix routine"""
    print("🚀 Oscilloscope Plotting Issue Diagnostic & Fix Tool")
    print("=" * 60)
    
    # Step 1: Check COM ports
    available_ports = check_com_ports()
    
    # Step 2: Check binary files
    files_ok = check_bin_files()
    
    # Step 3: Test file data reading
    test_file_data_reading()
    
    # Step 4: Fix configuration
    fix_configuration()
    
    # Step 5: Create test data if needed
    if not files_ok:
        create_test_data()
    
    print("\n" + "=" * 60)
    print("🎯 SUMMARY & RECOMMENDATIONS:")
    print("=" * 60)
    
    if available_ports:
        print(f"✅ Available COM ports: {', '.join(available_ports)}")
        print("   → You can use COM port data sources")
    else:
        print("⚠️ No accessible COM ports found")
        print("   → Use File data sources instead")
    
    if files_ok:
        print("✅ Binary data files are accessible")
        print("   → File data sources should work")
    else:
        print("⚠️ Some binary data files have issues")
        print("   → Test data files have been created")
    
    print("\n🔧 NEXT STEPS:")
    print("1. Restart the oscilloscope application")
    print("2. Open Configuration dialog")
    print("3. Set channels to use 'File' source type")
    print("4. Verify file paths point to 'bin files/' directory")
    print("5. Enable channels and check for waveform display")
    
    print("\n💡 If issues persist:")
    print("- Check that PyQtGraph is properly installed")
    print("- Verify that the backend data acquisition loop is running")
    print("- Check for any Python exceptions in the console")

if __name__ == "__main__":
    main()
#portion have no use
