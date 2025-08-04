#!/usr/bin/env python3
"""
Test import script for diffusion dependencies
"""

import sys
print("Python version:", sys.version)

try:
    import numpy as np
    print(f"✅ NumPy {np.__version__}")
except ImportError as e:
    print(f"❌ NumPy import failed: {e}")

try:
    import torch
    print(f"✅ PyTorch {torch.__version__}")
    if torch.cuda.is_available():
        print(f"   GPU: {torch.cuda.get_device_name(0)}")
    else:
        print("   CPU only")
except ImportError as e:
    print(f"❌ PyTorch import failed: {e}")

try:
    from diffusers import UNet2DConditionModel, DDPMScheduler
    print("✅ Diffusers imported successfully")
except ImportError as e:
    print(f"❌ Diffusers import failed: {e}")

try:
    from PIL import Image
    print("✅ PIL imported successfully")
except ImportError as e:
    print(f"❌ PIL import failed: {e}")

try:
    import matplotlib.pyplot as plt
    print("✅ Matplotlib imported successfully")
except ImportError as e:
    print(f"❌ Matplotlib import failed: {e}")

print("\n🧪 Creating a simple test model...")
try:
    model = UNet2DConditionModel(
        sample_size=64,
        in_channels=3,
        out_channels=3,
        layers_per_block=1,
        block_out_channels=(32, 64),
        down_block_types=("CrossAttnDownBlock2D", "DownBlock2D"),
        up_block_types=("UpBlock2D", "CrossAttnUpBlock2D"),
        cross_attention_dim=8,
    )
    print(f"✅ Test model created: {sum(p.numel() for p in model.parameters()):,} parameters")
except Exception as e:
    print(f"❌ Model creation failed: {e}")

print("\n✅ Import test completed!")