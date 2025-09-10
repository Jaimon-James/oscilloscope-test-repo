#portion have no use
#!/usr/bin/env python3
"""
Diagnostic script to identify exe build issues
"""
#portion have no use

import os
import sys
import subprocess
import json
from pathlib import Path

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"🔍 {title}")
    print("=" * 60)

def check_build_exists():
    """Check if build directory and exe exist"""
    print_header("CHECKING BUILD EXISTENCE")
    
    build_path = Path("build/KVOA_v3.0")
    exe_path = build_path / "KVOA.exe"
    
    print(f"📁 Build directory: {build_path}")
    print(f"🎯 Executable path: {exe_path}")
    
    if not build_path.exists():
        print("❌ Build directory does not exist")
        print("💡 Run: python setup.py build")
        return False, None, None
    
    if not exe_path.exists():
        print("❌ KVOA.exe does not exist")
        print("💡 Build may have failed")
        return False, build_path, None
    
    exe_size = exe_path.stat().st_size / (1024 * 1024)
    print(f"✅ KVOA.exe exists ({exe_size:.1f} MB)")
    
    return True, build_path, exe_path

def check_dependencies_in_build(build_path):
    """Check if required dependencies are in build"""
    print_header("CHECKING BUILD DEPENDENCIES")
    
    required_dlls = [
        "python39.dll",
        "python3.dll", 
        "_ctypes.pyd",
        "_socket.pyd"
    ]
    
    required_dirs = [
        "lib",
        "PyQt5"
    ]
    
    required_files = [
        "connect_config.json",
        "oscilloscope_config.json"
    ]
    
    missing_items = []
    
    # Check DLLs
    print("\n📋 Checking DLLs:")
    for dll in required_dlls:
        dll_path = build_path / dll
        if dll_path.exists():
            print(f"✅ {dll}")
        else:
            print(f"❌ {dll} - MISSING")
            missing_items.append(dll)
    
    # Check directories
    print("\n📋 Checking directories:")
    for dir_name in required_dirs:
        dir_path = build_path / dir_name
        if dir_path.exists():
            print(f"✅ {dir_name}/")
        else:
            print(f"❌ {dir_name}/ - MISSING")
            missing_items.append(dir_name)
    
    # Check config files
    print("\n📋 Checking config files:")
    for file_name in required_files:
        file_path = build_path / file_name
        if file_path.exists():
            print(f"✅ {file_name}")
        else:
            print(f"❌ {file_name} - MISSING")
            missing_items.append(file_name)
    
    return missing_items

def test_exe_execution(exe_path):
    """Test if exe can be executed"""
    print_header("TESTING EXE EXECUTION")
    
    print(f"🚀 Testing: {exe_path}")
    
    try:
        # Try to run with timeout and capture output
        result = subprocess.run([
            str(exe_path)
        ], capture_output=True, text=True, timeout=10, cwd=exe_path.parent)
        
        print(f"📊 Return code: {result.returncode}")
        
        if result.stdout:
            print("📋 STDOUT:")
            print(result.stdout)
        
        if result.stderr:
            print("📋 STDERR:")
            print(result.stderr)
        
        if result.returncode == 0:
            print("✅ Exe started successfully (but may have closed)")
        else:
            print(f"❌ Exe failed with return code {result.returncode}")
        
        return result.returncode, result.stdout, result.stderr
        
    except subprocess.TimeoutExpired:
        print("⏰ Exe started but timed out (this might be normal for GUI apps)")
        return 0, "", "Timeout - GUI may be running"
    except FileNotFoundError:
        print("❌ Exe file not found or not executable")
        return -1, "", "File not found"
    except Exception as e:
        print(f"❌ Error running exe: {e}")
        return -1, "", str(e)

def check_python_source():
    """Check if Python source runs correctly"""
    print_header("TESTING PYTHON SOURCE")
    
    try:
        # Test importing main modules
        print("📋 Testing imports:")
        
        import main
        print("✅ main.py imports successfully")
        
        import OSCILOSCOPEV3_Backend
        print("✅ OSCILOSCOPEV3_Backend.py imports successfully")
        
        import display
        print("✅ display.py imports successfully")
        
        import pyqtgraph_display
        print("✅ pyqtgraph_display.py imports successfully")
        
        # Test PyQt5
        from PyQt5.QtWidgets import QApplication
        print("✅ PyQt5 imports successfully")
        
        # Test numpy
        import numpy
        print("✅ numpy imports successfully")
        
        # Test pyqtgraph
        import pyqtgraph
        print("✅ pyqtgraph imports successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Python source error: {e}")
        import traceback
        traceback.print_exc()
        return False

def suggest_fixes(missing_items, exe_result):
    """Suggest fixes based on diagnostic results"""
    print_header("SUGGESTED FIXES")
    
    if missing_items:
        print("🔧 MISSING DEPENDENCIES:")
        for item in missing_items:
            if item.endswith('.dll'):
                print(f"   • {item}: Add to setup.py include_files or install Visual C++ Redistributable")
            elif item.endswith('.pyd'):
                print(f"   • {item}: Add '{item[:-4]}' to packages in setup.py")
            elif item.endswith('.json'):
                print(f"   • {item}: Ensure file exists in source directory")
            else:
                print(f"   • {item}: Check setup.py include_files configuration")
    
    if exe_result[0] != 0:
        print("\n🔧 EXE EXECUTION ISSUES:")
        
        stderr = exe_result[2].lower()
        
        if "importerror" in stderr or "modulenotfounderror" in stderr:
            print("   • Missing Python modules - check setup.py packages list")
            print("   • Try adding missing modules to 'packages' in build_exe_options")
        
        if "dll" in stderr or "library" in stderr:
            print("   • Missing DLL files - install Visual C++ Redistributable")
            print("   • Or set include_msvcr: True in setup.py (already set)")
        
        if "pyqt" in stderr:
            print("   • PyQt5 issue - try different PyQt5 version")
            print("   • pip install PyQt5==5.15.7")
        
        if "display" in stderr or "opengl" in stderr:
            print("   • Graphics driver issue - update graphics drivers")
            print("   • Or disable OpenGL in pyqtgraph settings")
        
        if "permission" in stderr or "access" in stderr:
            print("   • Run as administrator")
            print("   • Check antivirus software")
    
    print("\n🔧 GENERAL FIXES TO TRY:")
    print("   1. Rebuild with verbose output: python setup.py build --verbose")
    print("   2. Try different cx_Freeze version: pip install cx-Freeze==6.13.1")
    print("   3. Add console mode for debugging (change base=None in setup.py)")
    print("   4. Check Windows Event Viewer for detailed error messages")
    print("   5. Run exe from command prompt to see error messages")

def create_debug_setup():
    """Create a debug version of setup.py"""
    print_header("CREATING DEBUG SETUP")
    
    debug_setup = '''from cx_Freeze import setup, Executable
import sys
import os

# DEBUG VERSION - includes console and verbose options
include_files = [
    "connect_config.json",
    "oscilloscope_config.json",
    "OSCILOSCOPEV3_Backend.py",
    "ab_knob.py",
    "config_manager.py", 
    "configuration_dialog.py",
    "display.py",
    "pyqtgraph_display.py",
    "utils.py",
    "widgets.py",
    "about_dialog.py",
    "about_content/",
    "Funnel_Display/"
]

build_exe_options = {
    "packages": [
        "os", "sys", "json", "time", "threading", "queue",
        "PyQt5.QtWidgets", "PyQt5.QtCore", "PyQt5.QtGui",
        "numpy", "scipy", "scipy.signal", "scipy.signal.windows",
        "serial", "serial.tools", "serial.tools.list_ports",
        "psutil", "pyqtgraph", "typing"
    ],
    "include_files": include_files,
    "excludes": [],  # Don't exclude anything for debugging
    "include_msvcr": True,
    "build_exe": "build/KVOA_debug"
}

# CONSOLE MODE for debugging (shows error messages)
base = None  # This will show console window

setup(
    name="KVOA_Debug",
    version="3.0_debug", 
    description="KVOA Debug Version",
    options={"build_exe": build_exe_options},
    executables=[Executable("main.py", base=base, target_name="KVOA_debug.exe")]
)
'''
    
    with open("setup_debug.py", "w") as f:
        f.write(debug_setup)
    
    print("✅ Created setup_debug.py")
    print("💡 Run: python setup_debug.py build")
    print("💡 This will create KVOA_debug.exe with console output")

def main():
    """Main diagnostic function"""
    print_header("KVOA EXE DIAGNOSTIC TOOL")
    
    # Step 1: Check if build exists
    build_exists, build_path, exe_path = check_build_exists()
    
    if not build_exists:
        print("\n❌ Cannot diagnose - build does not exist")
        print("💡 Run the build first: python setup.py build")
        return
    
    # Step 2: Check dependencies in build
    missing_items = check_dependencies_in_build(build_path)
    
    # Step 3: Test exe execution
    exe_result = test_exe_execution(exe_path)
    
    # Step 4: Test Python source
    source_works = check_python_source()
    
    # Step 5: Suggest fixes
    suggest_fixes(missing_items, exe_result)
    
    # Step 6: Create debug setup
    create_debug_setup()
    
    print_header("DIAGNOSTIC SUMMARY")
    
    if not missing_items and exe_result[0] == 0 and source_works:
        print("✅ Everything looks good - exe should be working")
    else:
        print("❌ Issues found:")
        if missing_items:
            print(f"   • Missing {len(missing_items)} dependencies")
        if exe_result[0] != 0:
            print(f"   • Exe execution failed (code {exe_result[0]})")
        if not source_works:
            print("   • Python source has import issues")
    
    print("\n💡 Next steps:")
    print("   1. Try the suggested fixes above")
    print("   2. Build debug version: python setup_debug.py build")
    print("   3. Run debug exe to see detailed error messages")

if __name__ == "__main__":
    main()
#portion have no use
