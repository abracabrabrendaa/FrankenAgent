#!/usr/bin/env python3
"""
GPU Diagnostic Script
Helps troubleshoot CUDA detection issues on Windows
"""

import os
import sys
import subprocess
from dotenv import load_dotenv

load_dotenv()

def check_nvidia_driver():
    """Check if NVIDIA drivers are installed and working"""
    print("🔍 Checking NVIDIA Driver Status...")
    
    try:
        # Try to run nvidia-smi
        result = subprocess.run(['nvidia-smi'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("✅ NVIDIA driver working (nvidia-smi successful)")
            print("📊 Driver output:")
            print(result.stdout[:500] + "..." if len(result.stdout) > 500 else result.stdout)
            return True
        else:
            print("❌ nvidia-smi failed")
            print(f"   Error: {result.stderr}")
            return False
    except FileNotFoundError:
        print("❌ nvidia-smi not found - NVIDIA driver may not be installed")
        return False
    except subprocess.TimeoutExpired:
        print("❌ nvidia-smi timed out - driver may be unresponsive")
        return False
    except Exception as e:
        print(f"❌ Error running nvidia-smi: {e}")
        return False

def check_cuda_installation():
    """Check CUDA installation"""
    print("\n🔍 Checking CUDA Installation...")
    
    # Check common CUDA paths
    cuda_paths = [
        r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA",
        r"C:\CUDA",
        os.environ.get("CUDA_PATH"),
        os.environ.get("CUDA_HOME")
    ]
    
    cuda_found = False
    for path in cuda_paths:
        if path and os.path.exists(path):
            print(f"✅ CUDA found at: {path}")
            cuda_found = True
            
            # Check for CUDA version
            try:
                version_file = os.path.join(path, "version.txt")
                if os.path.exists(version_file):
                    with open(version_file, 'r') as f:
                        version = f.read().strip()
                        print(f"   Version: {version}")
            except:
                pass
    
    if not cuda_found:
        print("❌ CUDA installation not found in common locations")
        print("   Check if CUDA Toolkit is installed")
    
    return cuda_found

def check_pytorch_cuda():
    """Check PyTorch CUDA support"""
    print("\n🔍 Checking PyTorch CUDA Support...")
    
    try:
        import torch
        print(f"✅ PyTorch version: {torch.__version__}")
        
        # Check CUDA availability
        cuda_available = torch.cuda.is_available()
        print(f"✅ CUDA available: {cuda_available}")
        
        if cuda_available:
            # Get CUDA version safely
            try:
                cuda_version = torch.cuda
                print(f"✅ CUDA version: {cuda_version}")
            except:
                print("✅ CUDA version: Available but version info not accessible")
            
            try:
                cudnn_version = torch.backends.cudnn.version()
                print(f"✅ cuDNN version: {cudnn_version}")
            except:
                print("✅ cuDNN version: Available but version info not accessible")
                
            print(f"✅ GPU count: {torch.cuda.device_count()}")
            
            # Check current device
            current_device = torch.cuda.current_device()
            gpu_name = torch.cuda.get_device_name(current_device)
            gpu_memory = torch.cuda.get_device_properties(current_device).total_memory / 1024**3
            
            print(f"✅ Current GPU: {gpu_name}")
            print(f"✅ GPU Memory: {gpu_memory:.1f} GB")
            
            # Test CUDA operations
            try:
                x = torch.randn(1000, 1000).cuda()
                y = torch.randn(1000, 1000).cuda()
                z = torch.mm(x, y)
                print("✅ CUDA operations working")
            except Exception as e:
                print(f"❌ CUDA operations failed: {e}")
                
        else:
            print("❌ CUDA not available in PyTorch")
            print("   This could mean:")
            print("   - PyTorch was installed without CUDA support")
            print("   - CUDA version mismatch")
            print("   - Environment variable issues")
            
    except ImportError:
        print("❌ PyTorch not installed")
        return False
    except Exception as e:
        print(f"❌ Error checking PyTorch: {e}")
        return False
    
    return cuda_available

def check_environment_variables():
    """Check relevant environment variables"""
    print("\n🔍 Checking Environment Variables...")
    
    env_vars = [
        "CUDA_PATH",
        "CUDA_HOME", 
        "PATH",
        "LD_LIBRARY_PATH"
    ]
    
    for var in env_vars:
        value = os.environ.get(var)
        if value:
            print(f"✅ {var}: {value}")
        else:
            print(f"❌ {var}: Not set")

def check_python_packages():
    """Check installed Python packages"""
    print("\n🔍 Checking Python Packages...")
    
    packages = [
        "torch",
        "torchvision", 
        "torchaudio",
        "numpy"
    ]
    
    for package in packages:
        try:
            import importlib
            module = importlib.import_module(package)
            version = getattr(module, '__version__', 'unknown')
            print(f"✅ {package}: {version}")
        except ImportError:
            print(f"❌ {package}: Not installed")

def check_system_info():
    """Check basic system information"""
    print("\n🔍 Checking System Information...")
    
    try:
        import platform
        print(f"✅ OS: {platform.system()} {platform.release()}")
        print(f"✅ Python: {platform.python_version()}")
        print(f"✅ Architecture: {platform.machine()}")
        
        if platform.system() == "Windows":
            print(f"✅ Windows Version: {platform.version()}")
            
    except Exception as e:
        print(f"❌ Error getting system info: {e}")

def main():
    """Run all diagnostics"""
    print("🧪 GPU Diagnostic Tool")
    print("=" * 60)
    
    # Run all checks
    check_system_info()
    check_nvidia_driver()
    check_cuda_installation()
    check_pytorch_cuda()
    check_environment_variables()
    check_python_packages()
    
    print("\n" + "=" * 60)
    print("📋 Summary and Recommendations:")
    
    # Provide recommendations based on findings
    try:
        import torch
        if torch.cuda.is_available():
            print("🎉 Your GPU setup looks good!")
            print("   PyTorch can detect and use your GPU")
        else:
            print("⚠️  GPU not detected by PyTorch")
            print("\n🔧 Common fixes:")
            print("   1. Reinstall PyTorch with CUDA support:")
            print("      pip uninstall torch torchvision torchaudio")
            print("      pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118")
            print("   2. Check NVIDIA driver installation")
            print("   3. Verify CUDA Toolkit installation")
            print("   4. Restart your terminal/IDE after installation")
    except ImportError:
        print("❌ PyTorch not installed")
        print("   Install with: pip install torch torchvision torchaudio")
    
    print("\n💡 If issues persist, try:")
    print("   1. Restart your computer")
    print("   2. Update NVIDIA drivers")
    print("   3. Check Windows updates")

if __name__ == "__main__":
    main()
