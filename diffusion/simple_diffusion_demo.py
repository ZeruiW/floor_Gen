#!/usr/bin/env python3
"""
Simplified Diffusion Model Demo for Floor Plan Generation
This version works with basic PyTorch without complex dependencies
"""

import os
import json
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image, ImageDraw
from tqdm import tqdm
import random

# Set seeds for reproducibility
torch.manual_seed(42)
np.random.seed(42)
random.seed(42)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {device}")

class SimpleUNet(nn.Module):
    """Simplified UNet for diffusion model"""
    
    def __init__(self, in_channels=3, condition_dim=16):
        super().__init__()
        
        # Condition embedding
        self.condition_embed = nn.Sequential(
            nn.Linear(condition_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.Linear(128, in_channels * 64 * 64)  # Match spatial dimensions
        )
        
        # Encoder
        self.enc1 = self._conv_block(in_channels, 64)
        self.enc2 = self._conv_block(64, 128)
        self.enc3 = self._conv_block(128, 256)
        
        # Bottleneck
        self.bottleneck = self._conv_block(256, 512)
        
        # Decoder
        self.dec3 = self._conv_block(512 + 256, 256)
        self.dec2 = self._conv_block(256 + 128, 128)
        self.dec1 = self._conv_block(128 + 64, 64)
        
        # Output
        self.output = nn.Conv2d(64, in_channels, 1)
        
        # Pooling and upsampling
        self.pool = nn.MaxPool2d(2)
        self.upsample = nn.Upsample(scale_factor=2, mode='bilinear', align_corners=True)
    
    def _conv_block(self, in_ch, out_ch):
        return nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 3, padding=1),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, 3, padding=1),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True)
        )
    
    def forward(self, x, timestep, condition):
        # Embed condition
        cond_embed = self.condition_embed(condition)
        cond_embed = cond_embed.view(x.shape[0], x.shape[1], 64, 64)
        
        # Add condition to input
        if x.shape[-1] != 64:
            x = F.interpolate(x, size=(64, 64), mode='bilinear', align_corners=True)
        x = x + cond_embed
        
        # Encoder
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        e3 = self.enc3(self.pool(e2))
        
        # Bottleneck
        b = self.bottleneck(self.pool(e3))
        
        # Decoder with skip connections
        d3 = self.dec3(torch.cat([self.upsample(b), e3], dim=1))
        d2 = self.dec2(torch.cat([self.upsample(d3), e2], dim=1))
        d1 = self.dec1(torch.cat([self.upsample(d2), e1], dim=1))
        
        output = self.output(d1)
        
        # Resize to match input
        if output.shape[-1] != x.shape[-1]:
            output = F.interpolate(output, size=x.shape[-2:], mode='bilinear', align_corners=True)
        
        return output

class SimpleScheduler:
    """Simplified noise scheduler"""
    
    def __init__(self, num_timesteps=1000, device='cpu'):
        self.num_timesteps = num_timesteps
        self.device = device
        
        # Linear beta schedule
        self.betas = torch.linspace(0.0001, 0.02, num_timesteps, device=device)
        self.alphas = 1 - self.betas
        self.alphas_cumprod = torch.cumprod(self.alphas, dim=0)
    
    def add_noise(self, original, noise, timesteps):
        """Add noise to original images"""
        sqrt_alpha_prod = self.alphas_cumprod[timesteps] ** 0.5
        sqrt_one_minus_alpha_prod = (1 - self.alphas_cumprod[timesteps]) ** 0.5
        
        # Reshape for broadcasting
        sqrt_alpha_prod = sqrt_alpha_prod[:, None, None, None]
        sqrt_one_minus_alpha_prod = sqrt_one_minus_alpha_prod[:, None, None, None]
        
        return sqrt_alpha_prod * original + sqrt_one_minus_alpha_prod * noise
    
    def sample(self, model, shape, condition, num_steps=50):
        """Sample from the model"""
        model.eval()
        
        # Start with random noise
        x = torch.randn(shape, device=device)
        
        # Denoising steps
        for i in tqdm(range(num_steps, 0, -1), desc="Sampling"):
            t = torch.full((shape[0],), i-1, device=device, dtype=torch.long)
            
            with torch.no_grad():
                # Predict noise
                noise_pred = model(x, t, condition)
                
                # Remove noise (simplified)
                if i > 1:
                    noise = torch.randn_like(x)
                    x = x - 0.02 * noise_pred + 0.01 * noise
                else:
                    x = x - 0.02 * noise_pred
        
        model.train()
        return x

class SimpleFloorPlanDataset(Dataset):
    """Simplified dataset for floor plans"""
    
    def __init__(self, data_dir, transform=None):
        self.data_dir = Path(data_dir)
        self.image_dir = self.data_dir / "images"
        self.annotation_dir = self.data_dir / "annotations"
        
        # Get all image files
        self.image_files = list(self.image_dir.glob("*.png"))
        
        # Room types
        self.room_types = [
            'living_room', 'kitchen', 'bedroom', 'bathroom', 'dining_room',
            'study', 'balcony', 'entrance', 'corridor', 'storage'
        ]
        
        if transform is None:
            self.transform = transforms.Compose([
                transforms.Resize((64, 64)),  # Smaller for demo
                transforms.ToTensor(),
                transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5])
            ])
        else:
            self.transform = transform
    
    def __len__(self):
        return len(self.image_files)
    
    def __getitem__(self, idx):
        # Load image
        image_path = self.image_files[idx]
        image = Image.open(image_path).convert('RGB')
        image = self.transform(image)
        
        # Load annotation
        annotation_path = self.annotation_dir / (image_path.stem + '.json')
        with open(annotation_path, 'r') as f:
            annotation = json.load(f)
        
        # Create condition vector
        condition = torch.zeros(len(self.room_types))
        room_config = annotation.get('room_config', {})
        
        for i, room_type in enumerate(self.room_types):
            condition[i] = room_config.get(room_type, 0)
        
        return {
            'image': image,
            'condition': condition
        }

def train_simple_diffusion():
    """Train simplified diffusion model"""
    
    print("🏠 Starting Simplified Diffusion Training")
    print("=" * 50)
    
    # Configuration
    config = {
        'batch_size': 4,  # Small batch for demo
        'num_epochs': 10,  # Few epochs for demo
        'learning_rate': 1e-4,
        'num_timesteps': 100,  # Fewer timesteps
        'image_size': 64,  # Smaller images
        'condition_dim': 10  # Number of room types
    }
    
    # Create dataset
    data_dir = "./data/synthetic"
    if not Path(data_dir).exists():
        print("❌ Synthetic dataset not found. Please run dataset_downloader.py first")
        return
    
    dataset = SimpleFloorPlanDataset(data_dir)
    dataloader = DataLoader(dataset, batch_size=config['batch_size'], shuffle=True)
    
    print(f"📊 Dataset size: {len(dataset)}")
    print(f"🔄 Batches: {len(dataloader)}")
    
    # Create model and scheduler
    model = SimpleUNet(in_channels=3, condition_dim=config['condition_dim']).to(device)
    scheduler = SimpleScheduler(config['num_timesteps'], device=device)
    optimizer = torch.optim.Adam(model.parameters(), lr=config['learning_rate'])
    
    print(f"🤖 Model parameters: {sum(p.numel() for p in model.parameters()):,}")
    
    # Training loop
    model.train()
    losses = []
    
    for epoch in range(config['num_epochs']):
        epoch_losses = []
        progress_bar = tqdm(dataloader, desc=f"Epoch {epoch+1}/{config['num_epochs']}")
        
        for batch in progress_bar:
            # Move to device
            images = batch['image'].to(device)
            conditions = batch['condition'].to(device)
            
            # Sample random timesteps
            timesteps = torch.randint(0, config['num_timesteps'], (images.shape[0],), device=device)
            
            # Add noise
            noise = torch.randn_like(images)
            noisy_images = scheduler.add_noise(images, noise, timesteps)
            
            # Predict noise
            noise_pred = model(noisy_images, timesteps, conditions)
            
            # Calculate loss
            loss = F.mse_loss(noise_pred, noise)
            
            # Backward pass
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            
            # Track loss
            epoch_losses.append(loss.item())
            losses.append(loss.item())
            
            progress_bar.set_postfix({'loss': f'{loss.item():.4f}'})
        
        avg_loss = np.mean(epoch_losses)
        print(f"Epoch {epoch+1} completed. Average loss: {avg_loss:.4f}")
        
        # Generate sample every few epochs
        if (epoch + 1) % 3 == 0:
            generate_samples(model, scheduler, config, epoch+1)
    
    # Save model
    torch.save({
        'model_state_dict': model.state_dict(),
        'config': config
    }, 'simple_diffusion_model.pt')
    
    print("✅ Training completed!")
    
    # Plot losses
    plt.figure(figsize=(10, 4))
    plt.plot(losses)
    plt.title('Training Loss')
    plt.xlabel('Step')
    plt.ylabel('Loss')
    plt.grid(True)
    plt.savefig('training_loss.png')
    plt.show()
    
    return model, scheduler, config

def generate_samples(model, scheduler, config, epoch):
    """Generate sample images"""
    
    # Sample conditions
    conditions = torch.tensor([
        [1, 1, 1, 1, 0, 0, 0, 0, 0, 0],  # Living room, kitchen, bedroom, bathroom
        [1, 1, 2, 2, 1, 0, 0, 0, 0, 0],  # Family house
        [1, 1, 3, 2, 1, 1, 0, 0, 0, 0],  # Large house
        [2, 1, 1, 1, 1, 0, 1, 1, 0, 0],  # Complex layout
    ], dtype=torch.float32, device=device)
    
    # Generate images
    with torch.no_grad():
        generated = scheduler.sample(
            model, 
            (conditions.shape[0], 3, config['image_size'], config['image_size']), 
            conditions
        )
        
        # Convert to images
        generated = (generated / 2 + 0.5).clamp(0, 1)
        generated = generated.cpu().numpy()
        
        # Plot
        fig, axes = plt.subplots(1, 4, figsize=(16, 4))
        for i, (img, cond) in enumerate(zip(generated, conditions)):
            img = np.transpose(img, (1, 2, 0))
            axes[i].imshow(img)
            axes[i].set_title(f"Sample {i+1}\nRooms: {int(cond.sum())}")
            axes[i].axis('off')
        
        plt.tight_layout()
        plt.savefig(f'samples_epoch_{epoch}.png')
        plt.show()

def main():
    """Main function"""
    print("🏠 Simple Diffusion Model for Floor Plans")
    print("=" * 50)
    print("This is a simplified version that works with basic PyTorch")
    print("For full featured training, resolve the NumPy/diffusers compatibility issue")
    print()
    
    # Check if data exists
    data_dir = Path("./data/synthetic")
    if not data_dir.exists():
        print("⚠️  Synthetic data not found. Creating minimal demo data...")
        create_demo_data()
    
    # Train model
    model, scheduler, config = train_simple_diffusion()
    
    print("\n🎯 Model trained successfully!")
    print("📁 Saved files:")
    print("   - simple_diffusion_model.pt (model weights)")
    print("   - training_loss.png (loss curve)")
    print("   - samples_epoch_*.png (generated samples)")

def create_demo_data():
    """Create minimal demo data for testing"""
    
    data_dir = Path("./data/synthetic")
    images_dir = data_dir / "images"
    annotations_dir = data_dir / "annotations"
    
    images_dir.mkdir(parents=True, exist_ok=True)
    annotations_dir.mkdir(parents=True, exist_ok=True)
    
    # Create a few sample images and annotations
    room_types = ['living_room', 'kitchen', 'bedroom', 'bathroom', 'dining_room']
    colors = [(135, 206, 235), (144, 238, 144), (255, 182, 193), (255, 255, 224), (255, 218, 185)]
    
    for i in range(20):  # Create 20 samples
        # Create simple floor plan image
        img = Image.new('RGB', (256, 256), 'white')
        draw = ImageDraw.Draw(img)
        
        # Random room configuration
        num_rooms = np.random.randint(2, 5)
        room_config = {}
        
        for j in range(num_rooms):
            room_type = room_types[j % len(room_types)]
            room_config[room_type] = 1
            
            # Draw simple rectangle
            x1, y1 = j * 60, j * 50
            x2, y2 = x1 + 100, y1 + 80
            color = colors[j % len(colors)]
            
            draw.rectangle([x1, y1, x2, y2], fill=color, outline='black', width=2)
        
        # Save image
        img.save(images_dir / f"floorplan_{i:06d}.png")
        
        # Save annotation
        annotation = {
            'image_id': i,
            'room_config': room_config,
            'total_rooms': len(room_config)
        }
        
        with open(annotations_dir / f"floorplan_{i:06d}.json", 'w') as f:
            json.dump(annotation, f, indent=2)
    
    print(f"✅ Created 20 demo samples in {data_dir}")

if __name__ == "__main__":
    main()