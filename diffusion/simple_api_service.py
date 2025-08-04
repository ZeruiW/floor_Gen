#!/usr/bin/env python3
"""
Simplified API service for floor plan generation
Works with basic PyTorch without complex dependencies
"""

import os
import io
import base64
import torch
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from PIL import Image, ImageDraw, ImageFont
import uvicorn
from pathlib import Path
import json
from datetime import datetime
import random

app = FastAPI(
    title="Simple Floor Plan Generator API",
    description="Generate floor plans using simplified PyTorch models",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
CONFIG = {
    'model_path': './simple_diffusion_model.pt',
    'device': 'cuda' if torch.cuda.is_available() else 'cpu',
    'room_types': [
        'living_room', 'kitchen', 'bedroom', 'bathroom', 'dining_room',
        'study', 'balcony', 'entrance', 'corridor', 'storage'
    ],
    'room_colors': {
        'living_room': (135, 206, 235),    # Sky blue
        'kitchen': (144, 238, 144),        # Light green
        'bedroom': (255, 182, 193),        # Light pink
        'bathroom': (255, 255, 224),       # Light yellow
        'dining_room': (255, 218, 185),    # Peach
        'study': (221, 160, 221),          # Plum
        'balcony': (176, 196, 222),        # Light steel blue
        'entrance': (211, 211, 211),       # Light gray
        'corridor': (245, 245, 245),       # White smoke
        'storage': (255, 239, 213),        # Papaya whip
    }
}

# Global model instance
generator = None

# Pydantic models
class GenerationRequest(BaseModel):
    room_requirements: Dict[str, int] = Field(..., description="Room requirements as dict")
    seed: Optional[int] = Field(None, description="Random seed for reproducibility")
    return_base64: bool = Field(True, description="Return image as base64 string")

class GenerationResponse(BaseModel):
    success: bool
    message: str
    image_base64: Optional[str] = None
    generation_info: Dict[str, Any]
    room_requirements: Dict[str, int]

class SimpleFloorPlanGenerator:
    """Simplified floor plan generator using rule-based approach"""
    
    def __init__(self):
        self.room_types = CONFIG['room_types']
        self.room_colors = CONFIG['room_colors']
        self.image_size = 256
    
    def generate(self, room_requirements: Dict[str, int], seed: Optional[int] = None):
        """Generate floor plan using rule-based approach"""
        
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)
        
        # Create image
        img = Image.new('RGB', (self.image_size, self.image_size), 'white')
        draw = ImageDraw.Draw(img)
        
        # Collect all rooms
        rooms = []
        for room_type, count in room_requirements.items():
            if room_type in self.room_types and count > 0:
                for i in range(count):
                    rooms.append({
                        'type': room_type,
                        'color': self.room_colors.get(room_type, (200, 200, 200)),
                        'id': f"{room_type}_{i}"
                    })
        
        if not rooms:
            # Return empty floor plan
            return np.array(img)
        
        # Simple grid layout
        grid_size = int(np.ceil(np.sqrt(len(rooms))))
        cell_size = self.image_size // grid_size
        
        # Place rooms in grid
        for i, room in enumerate(rooms):
            if i >= grid_size * grid_size:
                break
                
            row = i // grid_size
            col = i % grid_size
            
            # Base position
            x1 = col * cell_size
            y1 = row * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size
            
            # Add some randomness
            margin = cell_size // 8
            x1 += random.randint(-margin, margin)
            y1 += random.randint(-margin, margin)
            x2 += random.randint(-margin, margin)
            y2 += random.randint(-margin, margin)
            
            # Ensure bounds
            x1 = max(5, min(x1, self.image_size-30))
            y1 = max(5, min(y1, self.image_size-30))
            x2 = max(x1+20, min(x2, self.image_size-5))
            y2 = max(y1+20, min(y2, self.image_size-5))
            
            # Draw room
            draw.rectangle([x1, y1, x2, y2], fill=room['color'], outline='black', width=2)
            
            # Add room label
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
        
        # Add title
        title = f"Floor Plan - {len(rooms)} Rooms"
        draw.text((10, 10), title, fill='black')
        
        # Convert to numpy array
        return np.array(img)

def initialize_generator():
    """Initialize the floor plan generator"""
    global generator
    
    # For now, use rule-based generator
    # In future, load trained model if available
    generator = SimpleFloorPlanGenerator()
    
    model_path = CONFIG['model_path']
    if os.path.exists(model_path):
        print(f"✅ Found trained model: {model_path}")
        # TODO: Load trained model when available
    else:
        print("⚠️  No trained model found, using rule-based generator")
    
    return True

def image_to_base64(image: np.ndarray) -> str:
    """Convert numpy image to base64 string"""
    if image.dtype != np.uint8:
        image = image.astype(np.uint8)
    
    pil_image = Image.fromarray(image)
    
    # Save to bytes
    buffer = io.BytesIO()
    pil_image.save(buffer, format='PNG')
    buffer.seek(0)
    
    # Encode to base64
    img_base64 = base64.b64encode(buffer.getvalue()).decode()
    return img_base64

@app.on_event("startup")
async def startup_event():
    """Initialize generator on startup"""
    print("Starting Simple Floor Plan Generator API...")
    print(f"Device: {CONFIG['device']}")
    
    success = initialize_generator()
    if success:
        print("✅ Generator initialized")
    else:
        print("❌ Failed to initialize generator")

@app.get("/")
async def root():
    return {
        "message": "Simple Floor Plan Generator API",
        "version": "1.0.0",
        "status": "running",
        "generator_available": str(generator is not None)
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "generator_loaded": generator is not None,
        "device": CONFIG['device']
    }

@app.get("/room-types")
async def get_room_types():
    return {
        "room_types": CONFIG['room_types'],
        "count": len(CONFIG['room_types'])
    }

@app.post("/generate", response_model=GenerationResponse)
async def generate_floor_plan(request: GenerationRequest):
    """Generate a floor plan based on room requirements"""
    
    if generator is None:
        raise HTTPException(
            status_code=503,
            detail="Generator not available"
        )
    
    # Validate room requirements
    invalid_rooms = []
    for room_type in request.room_requirements.keys():
        if room_type not in CONFIG['room_types']:
            invalid_rooms.append(room_type)
    
    if invalid_rooms:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid room types: {invalid_rooms}. Valid types: {CONFIG['room_types']}"
        )
    
    try:
        # Generate floor plan
        start_time = datetime.now()
        
        generated_image = generator.generate(
            room_requirements=request.room_requirements,
            seed=request.seed
        )
        
        end_time = datetime.now()
        generation_time = (end_time - start_time).total_seconds()
        
        # Convert to base64 if requested
        image_base64 = None
        if request.return_base64:
            image_base64 = image_to_base64(generated_image)
        
        response = GenerationResponse(
            success=True,
            message="Floor plan generated successfully",
            image_base64=image_base64,
            generation_info={
                "generation_time_seconds": generation_time,
                "seed": request.seed,
                "device": CONFIG['device'],
                "image_shape": list(generated_image.shape),
                "timestamp": end_time.isoformat(),
                "generator_type": "rule_based"  # or "ml_model" when available
            },
            room_requirements=request.room_requirements
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating floor plan: {str(e)}"
        )

@app.get("/examples")
async def get_examples():
    """Get example room requirements"""
    examples = [
        {
            "name": "Small Apartment",
            "description": "Basic apartment layout",
            "requirements": {
                "living_room": 1,
                "kitchen": 1,
                "bedroom": 1,
                "bathroom": 1
            }
        },
        {
            "name": "Family House",
            "description": "Family-friendly house layout",
            "requirements": {
                "living_room": 1,
                "kitchen": 1,
                "bedroom": 2,
                "bathroom": 2,
                "dining_room": 1
            }
        },
        {
            "name": "Large House",
            "description": "Spacious house with multiple rooms",
            "requirements": {
                "living_room": 1,
                "kitchen": 1,
                "bedroom": 3,
                "bathroom": 2,
                "dining_room": 1,
                "study": 1
            }
        },
        {
            "name": "Office Space",
            "description": "Simple office layout",
            "requirements": {
                "entrance": 1,
                "corridor": 1,
                "study": 3,
                "bathroom": 1,
                "storage": 1
            }
        }
    ]
    
    return {"examples": examples}

@app.post("/batch-generate")
async def batch_generate_floor_plans(requests: List[GenerationRequest]):
    """Generate multiple floor plans in batch"""
    
    if generator is None:
        raise HTTPException(
            status_code=503,
            detail="Generator not available"
        )
    
    if len(requests) > 10:
        raise HTTPException(
            status_code=400,
            detail="Maximum 10 requests allowed in batch"
        )
    
    results = []
    
    for i, request in enumerate(requests):
        try:
            # Generate floor plan
            generated_image = generator.generate(
                room_requirements=request.room_requirements,
                seed=request.seed
            )
            
            # Convert to base64
            image_base64 = image_to_base64(generated_image)
            
            results.append({
                "index": i,
                "success": True,
                "image_base64": image_base64,
                "room_requirements": request.room_requirements
            })
            
        except Exception as e:
            results.append({
                "index": i,
                "success": False,
                "error": str(e),
                "room_requirements": request.room_requirements
            })
    
    return {
        "results": results,
        "total_requests": len(requests),
        "successful": sum(1 for r in results if r["success"]),
        "failed": sum(1 for r in results if not r["success"])
    }

if __name__ == "__main__":
    print("Starting Simple Floor Plan Generator API server...")
    print(f"Device: {CONFIG['device']}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )