#portion have no use
#!/usr/bin/env python3
"""
Build script for the Keltron Virtual Oscilloscope Application (KVOA)
Automates the build process with proper dependency checking and optimization
"""
#portion have no use

import os
import sys
import subprocess
import shutil
import time
from pathlib import Path

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"🔧 {title}")
    print("=" * 60)

def print_step(step, description):
    """Print a formatted step"""
    print(f"\n📋 STEP {step}: {description}")
    print("-" * 40)

def check_dependencies():
    """Check if all required dependencies are installed"""
    print_step(1, "Checking Dependencies")
    
    required_packages = [
        "cx_Freeze",
        "PyQt5", 
        "numpy",
        "scipy",
        "pyqtgraph",
        "pyserial",
        "psutil"
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == "pyserial":
                import serial
            else:
                __import__(package)
            print(f"✅ {package} - OK")
        except ImportError:
            print(f"❌ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n❌ Missing packages: {', '.join(missing_packages)}")
        print("Install them with: pip install " + " ".join(missing_packages))
        return False
    
    print("\n✅ All dependencies are installed!")
    return True

def clean_build_directory():
    """Clean previous build artifacts"""
    print_step(2, "Cleaning Build Directory")
    
    build_dirs = ["build", "dist", "__pycache__"]
    
    for build_dir in build_dirs:
        if os.path.exists(build_dir):
            try:
                shutil.rmtree(build_dir)
                print(f"✅ Removed {build_dir}/")
            except Exception as e:
                print(f"⚠️  Could not remove {build_dir}/: {e}")
        else:
            print(f"✅ {build_dir}/ does not exist")
    
    # Clean .pyc files
    for root, dirs, files in os.walk("."):
        for file in files:
            if file.endswith(".pyc"):
                try:
                    os.remove(os.path.join(root, file))
                except:
                    pass
    
    print("\n✅ Build directory cleaned!")

def verify_source_files():
    """Verify all source files exist"""
    print_step(3, "Verifying Source Files")
    
    required_files = [
        "main.py",
        "setup.py",
        "OSCILOSCOPEV3_Backend.py",
        "display.py",
        "pyqtgraph_display.py",
        "utils.py",
        "widgets.py",
        "ab_knob.py",
        "config_manager.py",
        "configuration_dialog.py",
        "about_dialog.py",
        "connect_config.json",
        "oscilloscope_config.json"
    ]
    
    required_dirs = [
        "about_content",
        "Funnel_Display"
    ]
    
    missing_files = []
    
    # Check files
    for file in required_files:
        if os.path.exists(file):
            print(f"✅ {file}")
        else:
            print(f"❌ {file} - MISSING")
            missing_files.append(file)
    
    # Check directories
    for dir_name in required_dirs:
        if os.path.exists(dir_name):
            print(f"✅ {dir_name}/")
        else:
            print(f"❌ {dir_name}/ - MISSING")
            missing_files.append(dir_name)
    
    if missing_files:
        print(f"\n❌ Missing files/directories: {', '.join(missing_files)}")
        return False
    
    print("\n✅ All source files verified!")
    return True

def run_build():
    """Run the cx_Freeze build process"""
    print_step(4, "Building Application")
    
    try:
        # Run the build command
        print("🔧 Running: python setup.py build")
        result = subprocess.run([
            sys.executable, "setup.py", "build"
        ], capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print("✅ Build completed successfully!")
            print("\n📋 Build Output:")
            print(result.stdout)
            return True
        else:
            print("❌ Build failed!")
            print("\n📋 Error Output:")
            print(result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Build timed out after 5 minutes")
        return False
    except Exception as e:
        print(f"❌ Build error: {e}")
        return False

def verify_build():
    """Verify the build was successful"""
    print_step(5, "Verifying Build")
    
    build_path = Path("build/KVOA_v3.0")
    exe_path = build_path / "KVOA.exe"
    
    if not build_path.exists():
        print("❌ Build directory not found")
        return False
    
    if not exe_path.exists():
        print("❌ KVOA.exe not found")
        return False
    
    # Check file size (should be reasonable)
    exe_size = exe_path.stat().st_size / (1024 * 1024)  # MB
    print(f"✅ KVOA.exe created ({exe_size:.1f} MB)")
    
    # List important files in build directory
    important_files = [
        "KVOA.exe",
        "python39.dll",
        "connect_config.json",
        "oscilloscope_config.json"
    ]
    
    for file in important_files:
        file_path = build_path / file
        if file_path.exists():
            print(f"✅ {file}")
        else:
            print(f"⚠️  {file} - Missing (may be optional)")
    
    print(f"\n✅ Build verification complete!")
    print(f"📁 Build location: {build_path.absolute()}")
    return True

def create_distribution():
    """Create a distribution package"""
    print_step(6, "Creating Distribution Package")
    
    build_path = Path("build/KVOA_v3.0")
    dist_path = Path("dist")
    
    if not build_path.exists():
        print("❌ Build directory not found")
        return False
    
    # Create dist directory
    dist_path.mkdir(exist_ok=True)
    
    # Create timestamped distribution
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    dist_name = f"KVOA_v3.0_{timestamp}"
    final_dist_path = dist_path / dist_name
    
    try:
        # Copy build to distribution
        shutil.copytree(build_path, final_dist_path)
        print(f"✅ Distribution created: {final_dist_path}")
        
        # Create a simple batch file to run the application
        batch_content = f"""@echo off
cd /d "%~dp0"
KVOA.exe
pause
"""
        batch_path = final_dist_path / "Run_KVOA.bat"
        with open(batch_path, 'w') as f:
            f.write(batch_content)
        print(f"✅ Run script created: Run_KVOA.bat")
        
        return True
        
    except Exception as e:
        print(f"❌ Distribution creation failed: {e}")
        return False

def main():
    """Main build process"""
    print_header("KELTRON VIRTUAL OSCILLOSCOPE APPLICATION (KVOA) BUILD SCRIPT")
    
    print("🚀 Building KVOA v3.0 with Advanced FFT & Trigger System")
    print("📅 Features: Professional FFT Analysis, Advanced Trigger System, PyQtGraph Performance")
    
    # Step 1: Check dependencies
    if not check_dependencies():
        print("\n❌ BUILD FAILED: Missing dependencies")
        return 1
    
    # Step 2: Clean build directory
    clean_build_directory()
    
    # Step 3: Verify source files
    if not verify_source_files():
        print("\n❌ BUILD FAILED: Missing source files")
        return 1
    
    # Step 4: Run build
    if not run_build():
        print("\n❌ BUILD FAILED: Build process error")
        return 1
    
    # Step 5: Verify build
    if not verify_build():
        print("\n❌ BUILD FAILED: Build verification error")
        return 1
    
    # Step 6: Create distribution
    if not create_distribution():
        print("\n⚠️  BUILD SUCCEEDED but distribution creation failed")
        return 0
    
    print_header("BUILD COMPLETED SUCCESSFULLY!")
    print("✅ KVOA v3.0 has been built successfully!")
    print("📁 Check the 'dist/' directory for the distribution package")
    print("🚀 Run 'Run_KVOA.bat' to start the application")
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
#portion have no use
