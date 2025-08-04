#!/usr/bin/env python3
"""
Dataset downloader for floor plan datasets
This script helps download and prepare various floor plan datasets for training
"""

import os
import requests
import zipfile
import json
import numpy as np
from pathlib import Path
from tqdm import tqdm
import cv2
from PIL import Image, ImageDraw, ImageFont
import matplotlib.pyplot as plt
import pandas as pd

class FloorPlanDatasetDownloader:
    """Download and prepare floor plan datasets"""
    
    def __init__(self, data_dir="./data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
    def download_file(self, url, filename, chunk_size=8192):
        """Download file with progress bar"""
        response = requests.get(url, stream=True)
        total_size = int(response.headers.get('content-length', 0))
        
        with open(filename, 'wb') as file, tqdm(
            desc=filename.name,
            total=total_size,
            unit='B',
            unit_scale=True,
            unit_divisor=1024,
        ) as pbar:
            for chunk in response.iter_content(chunk_size=chunk_size):
                size = file.write(chunk)
                pbar.update(size)
    
    def download_rplan_sample(self):
        """Download RPLAN dataset sample (mock implementation)"""
        print("📦 Downloading RPLAN dataset sample...")
        
        # Note: RPLAN dataset requires academic access
        # This is a mock implementation - replace with actual dataset URLs
        rplan_dir = self.data_dir / "rplan"
        rplan_dir.mkdir(exist_ok=True)
        
        print("⚠️  RPLAN dataset requires academic access from:")
        print("   http://staff.ustc.edu.cn/~fuxm/projects/DeepLayout/index.html")
        print("   Please download manually and place in:", rplan_dir)
        
        # Create sample data structure documentation
        sample_info = {
            "dataset": "RPLAN",
            "description": "Residential floor plan dataset with 80,000+ samples",
            "structure": {
                "images/": "Floor plan images (PNG format)",
                "annotations/": "Room annotations (JSON format)",
                "metadata.json": "Dataset metadata"
            },
            "download_url": "http://staff.ustc.edu.cn/~fuxm/projects/DeepLayout/index.html",
            "paper": "RPLAN: Learning Layout Patterns for Floor Plan Generation"
        }
        
        with open(rplan_dir / "dataset_info.json", 'w') as f:
            json.dump(sample_info, f, indent=2)
        
        return rplan_dir
    
    def download_lifull_sample(self):
        """Download LIFULL HOME'S dataset sample (mock implementation)"""
        print("📦 Downloading LIFULL HOME'S dataset sample...")
        
        lifull_dir = self.data_dir / "lifull"
        lifull_dir.mkdir(exist_ok=True)
        
        print("⚠️  LIFULL HOME'S dataset requires registration:")
        print("   https://www.nii.ac.jp/dsc/idr/lifull/")
        print("   Please download manually and place in:", lifull_dir)
        
        sample_info = {
            "dataset": "LIFULL HOME'S",
            "description": "Japanese residential floor plan dataset",
            "structure": {
                "floor_plans/": "Floor plan images",
                "annotations/": "Room type annotations",
                "metadata/": "Property metadata"
            },
            "download_url": "https://www.nii.ac.jp/dsc/idr/lifull/",
            "paper": "House-GAN: Relational Generative Adversarial Networks"
        }
        
        with open(lifull_dir / "dataset_info.json", 'w') as f:
            json.dump(sample_info, f, indent=2)
        
        return lifull_dir
    
    def create_cubicasa_sample(self):
        """Create CubiCasa5K dataset sample (mock data)"""
        print("📦 Creating CubiCasa5K sample data...")
        
        cubicasa_dir = self.data_dir / "cubicasa5k"
        cubicasa_dir.mkdir(exist_ok=True)
        
        # Create sample floor plans
        samples_dir = cubicasa_dir / "samples"
        samples_dir.mkdir(exist_ok=True)
        
        print("⚠️  CubiCasa5K dataset is available on request:")
        print("   https://github.com/CubiCasa/CubiCasa5k")
        print("   Creating sample structure in:", cubicasa_dir)
        
        sample_info = {
            "dataset": "CubiCasa5K", 
            "description": "5000 floor plan images with vector annotations",
            "structure": {
                "colorful/": "Colorful floor plan images",
                "high_quality/": "High quality floor plan images", 
                "high_quality_architectural/": "Architectural style images",
                "svg/": "Vector graphics annotations"
            },
            "download_url": "https://github.com/CubiCasa/CubiCasa5k",
            "paper": "CubiCasa5K: A Dataset and an Improved Multi-Task Model"
        }
        
        with open(cubicasa_dir / "dataset_info.json", 'w') as f:
            json.dump(sample_info, f, indent=2)
        
        return cubicasa_dir
    
    def generate_synthetic_dataset(self, num_samples=1000, image_size=256):
        """Generate synthetic floor plan dataset"""
        print(f"🏠 Generating {num_samples} synthetic floor plan samples...")
        
        synthetic_dir = self.data_dir / "synthetic"
        synthetic_dir.mkdir(exist_ok=True)
        
        images_dir = synthetic_dir / "images"
        annotations_dir = synthetic_dir / "annotations"
        images_dir.mkdir(exist_ok=True)
        annotations_dir.mkdir(exist_ok=True)
        
        # Room types and colors
        room_types = [
            'living_room', 'kitchen', 'bedroom', 'bathroom', 'dining_room',
            'study', 'balcony', 'entrance', 'corridor', 'storage'
        ]
        
        room_colors = {
            'living_room': (135, 206, 235),
            'kitchen': (144, 238, 144),
            'bedroom': (255, 182, 193),
            'bathroom': (255, 255, 224),
            'dining_room': (255, 218, 185),
            'study': (221, 160, 221),
            'balcony': (176, 196, 222),
            'entrance': (211, 211, 211),
            'corridor': (245, 245, 245),
            'storage': (255, 239, 213)
        }
        
        dataset_metadata = []
        
        for i in tqdm(range(num_samples), desc="Generating samples"):
            # Random room configuration
            num_room_types = np.random.randint(3, 8)
            selected_types = np.random.choice(room_types, num_room_types, replace=False)
            
            room_config = {}
            rooms_data = []
            
            for room_type in selected_types:
                count = np.random.randint(1, 4)
                room_config[room_type] = count
                
                for j in range(count):
                    rooms_data.append({
                        'type': room_type,
                        'color': room_colors[room_type],
                        'id': f"{room_type}_{j}"
                    })
            
            # Generate floor plan image
            img = Image.new('RGB', (image_size, image_size), 'white')
            draw = ImageDraw.Draw(img)
            
            # Simple grid layout
            grid_size = int(np.ceil(np.sqrt(len(rooms_data))))
            cell_size = image_size // grid_size
            
            room_annotations = []
            
            for idx, room in enumerate(rooms_data[:grid_size*grid_size]):
                row = idx // grid_size
                col = idx % grid_size
                
                # Room position with some randomness
                x1 = col * cell_size + np.random.randint(-10, 10)
                y1 = row * cell_size + np.random.randint(-10, 10)
                x2 = x1 + cell_size + np.random.randint(-20, 20)
                y2 = y1 + cell_size + np.random.randint(-20, 20)
                
                # Ensure bounds
                x1 = max(5, min(x1, image_size-30))
                y1 = max(5, min(y1, image_size-30))
                x2 = max(x1+20, min(x2, image_size-5))
                y2 = max(y1+20, min(y2, image_size-5))
                
                # Draw room
                draw.rectangle([x1, y1, x2, y2], fill=room['color'], outline='black', width=2)
                
                # Add room annotation
                room_annotations.append({
                    'id': room['id'],
                    'type': room['type'],
                    'bbox': [x1, y1, x2, y2],
                    'area': (x2-x1) * (y2-y1),
                    'color': room['color']
                })
                
                # Add text label
                if x2-x1 > 40 and y2-y1 > 20:
                    try:
                        text = room['type'].replace('_', ' ').title()
                        bbox = draw.textbbox((0, 0), text)
                        text_width = bbox[2] - bbox[0]
                        text_height = bbox[3] - bbox[1]
                        text_x = x1 + (x2-x1-text_width)//2
                        text_y = y1 + (y2-y1-text_height)//2
                        draw.text((text_x, text_y), text, fill='black')
                    except:
                        pass
            
            # Save image
            image_filename = f"floorplan_{i:06d}.png"
            img.save(images_dir / image_filename)
            
            # Save annotations
            annotation_data = {
                'image_id': i,
                'image_filename': image_filename,
                'image_size': [image_size, image_size],
                'room_config': room_config,
                'rooms': room_annotations,
                'total_rooms': len(room_annotations),
                'room_types': list(set(room['type'] for room in room_annotations))
            }
            
            annotation_filename = f"floorplan_{i:06d}.json"
            with open(annotations_dir / annotation_filename, 'w') as f:
                json.dump(annotation_data, f, indent=2)
            
            dataset_metadata.append({
                'id': i,
                'image': image_filename,
                'annotation': annotation_filename,
                'room_count': len(room_annotations),
                'room_types': list(room_config.keys())
            })
        
        # Save dataset metadata
        with open(synthetic_dir / "metadata.json", 'w') as f:
            json.dump({
                'dataset_name': 'Synthetic Floor Plans',
                'total_samples': num_samples,
                'image_size': image_size,
                'room_types': room_types,
                'samples': dataset_metadata
            }, f, indent=2)
        
        print(f"✅ Generated {num_samples} synthetic samples in {synthetic_dir}")
        return synthetic_dir
    
    def download_open_datasets(self):
        """Download publicly available floor plan datasets"""
        print("🌐 Downloading open floor plan datasets...")
        
        # Download sample architectural drawings from various sources
        open_dir = self.data_dir / "open_datasets"
        open_dir.mkdir(exist_ok=True)
        
        # Sample floor plan images (these would be real URLs in practice)
        sample_urls = [
            # These are placeholder URLs - replace with actual dataset URLs
            # "https://example.com/floorplan1.png",
            # "https://example.com/floorplan2.png",
        ]
        
        print("⚠️  For real datasets, consider these sources:")
        print("   - Zillow3D Dataset: https://github.com/zillow/zind")
        print("   - ProcTHOR: https://procthor.allenai.org/")
        print("   - AI2-THOR: https://ai2thor.allenai.org/")
        print("   - HouseGAN: https://github.com/ennauata/housegan")
        
        # Create info file
        with open(open_dir / "sources.json", 'w') as f:
            json.dump({
                "note": "Public floor plan datasets",
                "datasets": [
                    {
                        "name": "Zillow Indoor Dataset (ZinD)",
                        "url": "https://github.com/zillow/zind",
                        "description": "Large-scale dataset of indoor spaces"
                    },
                    {
                        "name": "ProcTHOR",
                        "url": "https://procthor.allenai.org/",
                        "description": "Procedurally generated houses"
                    },
                    {
                        "name": "AI2-THOR",
                        "url": "https://ai2thor.allenai.org/",
                        "description": "Interactive environments for AI research"
                    }
                ]
            }, f, indent=2)
        
        return open_dir
    
    def analyze_dataset(self, dataset_dir):
        """Analyze downloaded dataset"""
        dataset_dir = Path(dataset_dir)
        
        if not dataset_dir.exists():
            print(f"Dataset directory not found: {dataset_dir}")
            return
        
        print(f"📊 Analyzing dataset: {dataset_dir.name}")
        
        # Count files
        image_files = list(dataset_dir.rglob("*.png")) + list(dataset_dir.rglob("*.jpg"))
        json_files = list(dataset_dir.rglob("*.json"))
        
        print(f"   Images: {len(image_files)}")
        print(f"   Annotations: {len(json_files)}")
        
        # Analyze metadata if available
        metadata_file = dataset_dir / "metadata.json"
        if metadata_file.exists():
            with open(metadata_file, 'r') as f:
                metadata = json.load(f)
            
            print(f"   Dataset: {metadata.get('dataset_name', 'Unknown')}")
            print(f"   Total samples: {metadata.get('total_samples', 'Unknown')}")
            
            if 'room_types' in metadata:
                print(f"   Room types: {len(metadata['room_types'])}")
                print(f"   Types: {', '.join(metadata['room_types'][:5])}...")
        
        # Show sample images if available
        if image_files:
            print(f"\n📷 Sample images from {dataset_dir.name}:")
            
            sample_images = image_files[:min(4, len(image_files))]
            fig, axes = plt.subplots(1, len(sample_images), figsize=(4*len(sample_images), 4))
            
            if len(sample_images) == 1:
                axes = [axes]
            
            for i, img_path in enumerate(sample_images):
                try:
                    img = Image.open(img_path)
                    axes[i].imshow(img)
                    axes[i].set_title(img_path.name)
                    axes[i].axis('off')
                except Exception as e:
                    axes[i].text(0.5, 0.5, f"Error loading\n{img_path.name}", 
                               ha='center', va='center', transform=axes[i].transAxes)
                    axes[i].axis('off')
            
            plt.tight_layout()
            plt.show()
    
    def prepare_training_data(self):
        """Prepare all data for training"""
        print("🚀 Preparing training data...")
        
        # Download/create all datasets
        datasets = []
        
        # Synthetic data (always available)
        synthetic_dir = self.generate_synthetic_dataset(num_samples=2000)
        datasets.append(synthetic_dir)
        
        # Other datasets (if available)
        rplan_dir = self.download_rplan_sample()
        lifull_dir = self.download_lifull_sample() 
        cubicasa_dir = self.create_cubicasa_sample()
        open_dir = self.download_open_datasets()
        
        datasets.extend([rplan_dir, lifull_dir, cubicasa_dir, open_dir])
        
        # Analyze each dataset
        for dataset_dir in datasets:
            self.analyze_dataset(dataset_dir)
        
        print("\n✅ Data preparation completed!")
        print(f"📁 All datasets stored in: {self.data_dir}")
        print("\n🔄 Next steps:")
        print("   1. Run the Jupyter notebook: floorplan_diffusion_training.ipynb")
        print("   2. Train the diffusion model")
        print("   3. Start the API service: python api_service.py")
        
        return datasets

def main():
    """Main function"""
    print("🏠 Floor Plan Dataset Downloader")
    print("=" * 50)
    
    downloader = FloorPlanDatasetDownloader()
    datasets = downloader.prepare_training_data()
    
    print(f"\n📈 Dataset Summary:")
    print(f"   Total dataset directories: {len(datasets)}")
    print(f"   Storage location: {downloader.data_dir}")
    
    # Create requirements summary
    print(f"\n📋 To continue:")
    print(f"   1. Install requirements: pip install -r requirements.txt")
    print(f"   2. Open Jupyter: jupyter notebook floorplan_diffusion_training.ipynb")
    print(f"   3. Train the model (may take several hours)")
    print(f"   4. Start API: python api_service.py")

if __name__ == "__main__":
    main()