#!/usr/bin/env python3
"""
Setup script for Floor Plan Diffusion Model
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def print_header():
    print("🏠 Floor Plan Diffusion Model Setup")
    print("=" * 50)
    print("Setting up deep learning environment for floor plan generation")
    print()

def check_python_version():
    """Check if Python version is compatible"""
    python_version = sys.version_info
    if python_version < (3, 8):
        print("❌ Python 3.8+ required. Current version:", platform.python_version())
        return False
    
    print("✅ Python version:", platform.python_version())
    return True

def check_gpu():
    """Check GPU availability"""
    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            print(f"✅ GPU available: {gpu_name}")
            print(f"   CUDA version: {torch.version.cuda}")
            return True
        else:
            print("⚠️  No GPU detected. Training will be slow on CPU.")
            return False
    except ImportError:
        print("⚠️  PyTorch not installed yet. Will check GPU after installation.")
        return False

def install_requirements():
    """Install Python requirements"""
    print("\n📦 Installing Python dependencies...")
    
    requirements_file = Path(__file__).parent / "requirements.txt"
    
    if not requirements_file.exists():
        print("❌ requirements.txt not found")
        return False
    
    try:
        # Upgrade pip first
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        
        # Install requirements
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(requirements_file)])
        
        print("✅ Dependencies installed successfully")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def install_pytorch_gpu():
    """Install PyTorch with GPU support"""
    print("\n🔥 Installing PyTorch with GPU support...")
    
    try:
        # Install PyTorch with CUDA support
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "torch", "torchvision", "torchaudio", 
            "--index-url", "https://download.pytorch.org/whl/cu118"
        ])
        
        print("✅ PyTorch with GPU support installed")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install PyTorch GPU: {e}")
        print("   Falling back to CPU version...")
        return False

def setup_directories():
    """Create necessary directories"""
    print("\n📁 Setting up directories...")
    
    directories = [
        "data",
        "data/synthetic", 
        "data/rplan",
        "data/lifull",
        "data/cubicasa5k",
        "checkpoints",
        "samples"
    ]
    
    for dir_name in directories:
        dir_path = Path(dir_name)
        dir_path.mkdir(exist_ok=True)
        print(f"   Created: {dir_name}")
    
    print("✅ Directories created")

def download_sample_data():
    """Download and generate sample data"""
    print("\n🏠 Preparing sample dataset...")
    
    try:
        # Run the dataset downloader
        subprocess.check_call([sys.executable, "dataset_downloader.py"])
        print("✅ Sample dataset prepared")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to prepare dataset: {e}")
        return False

def test_installation():
    """Test if installation is working"""
    print("\n🧪 Testing installation...")
    
    try:
        # Test imports
        import torch
        import torchvision
        import diffusers
        from PIL import Image
        import numpy as np
        
        print("✅ Core libraries imported successfully")
        
        # Test GPU
        if torch.cuda.is_available():
            print(f"✅ GPU test passed: {torch.cuda.get_device_name(0)}")
        else:
            print("⚠️  GPU not available, will use CPU")
        
        # Test diffusers
        from diffusers import UNet2DConditionModel
        print("✅ Diffusers library working")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import test failed: {e}")
        return False

def setup_jupyter():
    """Setup Jupyter notebook"""
    print("\n📓 Setting up Jupyter notebook...")
    
    try:
        # Install Jupyter extensions
        subprocess.check_call([sys.executable, "-m", "pip", "install", "jupyter", "ipywidgets"])
        
        # Enable widgets
        subprocess.check_call([sys.executable, "-m", "jupyter", "nbextension", "enable", "--py", "widgetsnbextension"])
        
        print("✅ Jupyter notebook setup complete")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"⚠️  Jupyter setup failed: {e}")
        return False

def print_next_steps():
    """Print next steps for the user"""
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next Steps:")
    print("   1. Train the model:")
    print("      jupyter notebook floorplan_diffusion_training.ipynb")
    print("      OR")
    print("      python -c \"import nbformat; exec(nbformat.read('floorplan_diffusion_training.ipynb', as_version=4))\"")
    print()
    print("   2. Start the API service:")
    print("      python api_service.py")
    print()
    print("   3. Open the web interface:")
    print("      python -m http.server 8080")
    print("      Then open: http://localhost:8080/web_interface.html")
    print()
    print("⏱️  Expected training time:")
    print("   - GPU (RTX 3080): 2-4 hours")
    print("   - GPU (GTX 1060): 6-8 hours") 
    print("   - CPU: 12-24 hours")
    print()
    print("💡 Tips:")
    print("   - Reduce batch_size if you get CUDA out of memory")
    print("   - Use fewer epochs for faster training (reduce quality)")
    print("   - Check the README.md for detailed documentation")

def main():
    """Main setup function"""
    print_header()
    
    # Check prerequisites
    if not check_python_version():
        sys.exit(1)
    
    # Setup steps
    steps = [
        ("Install Python dependencies", install_requirements),
        ("Setup directories", setup_directories),
        ("Setup Jupyter notebook", setup_jupyter),
        ("Download sample data", download_sample_data),
        ("Test installation", test_installation),
    ]
    
    # Try to install GPU PyTorch if available
    gpu_available = check_gpu()
    if gpu_available or input("\nInstall GPU PyTorch anyway? (y/n): ").lower() == 'y':
        steps.insert(1, ("Install PyTorch GPU", install_pytorch_gpu))
    
    # Execute setup steps
    failed_steps = []
    
    for step_name, step_func in steps:
        try:
            if not step_func():
                failed_steps.append(step_name)
        except Exception as e:
            print(f"❌ {step_name} failed: {e}")
            failed_steps.append(step_name)
    
    # Summary
    if failed_steps:
        print(f"\n⚠️  Setup completed with {len(failed_steps)} issues:")
        for step in failed_steps:
            print(f"   - {step}")
        print("\nYou may need to resolve these issues manually.")
    else:
        print_next_steps()

if __name__ == "__main__":
    main()