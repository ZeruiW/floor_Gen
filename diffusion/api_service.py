#!/usr/bin/env python3
"""
FastAPI service for floor plan generation using trained diffusion model
"""

import os
import io
import base64
import torch
import numpy as np
from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from PIL import Image
import uvicorn
from pathlib import Path
import json
from datetime import datetime

# Import our generator (when model is trained)
try:
    from floorplan_generator import FloorPlanGenerator, ConditionEmbedder
    MODEL_AVAILABLE = True
except ImportError:
    MODEL_AVAILABLE = False
    print("Warning: Trained model not available. Please train the model first.")

app = FastAPI(
    title="Floor Plan Diffusion API",
    description="Generate floor plans using conditional diffusion models",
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
    'model_path': './floorplan_diffusion_model.pt',
    'device': 'cuda' if torch.cuda.is_available() else 'cpu',
    'room_types': [
        'living_room', 'kitchen', 'bedroom', 'bathroom', 'dining_room',
        'study', 'balcony', 'entrance', 'corridor', 'storage',
        'laundry', 'garage', 'guest_room', 'master_bedroom', 'closet', 'utility'
    ]
}

# Global model instance
generator = None

# Pydantic models
class RoomRequirement(BaseModel):
    room_type: str = Field(..., description="Type of room")
    count: int = Field(..., ge=1, le=10, description="Number of rooms of this type")

class GenerationRequest(BaseModel):
    room_requirements: Dict[str, int] = Field(..., description="Room requirements as dict")
    num_inference_steps: int = Field(50, ge=10, le=200, description="Number of denoising steps")
    seed: Optional[int] = Field(None, description="Random seed for reproducibility")
    return_base64: bool = Field(False, description="Return image as base64 string")

class GenerationResponse(BaseModel):
    success: bool
    message: str
    image_base64: Optional[str] = None
    generation_info: Dict[str, Any]
    room_requirements: Dict[str, int]

class ModelInfo(BaseModel):
    model_available: bool
    device: str
    room_types: List[str]
    model_path: str
    parameters: Optional[int] = None

def initialize_model():
    """Initialize the diffusion model"""
    global generator
    
    if not MODEL_AVAILABLE:
        return False
    
    model_path = CONFIG['model_path']
    if not os.path.exists(model_path):
        print(f"Model file not found: {model_path}")
        return False
    
    try:
        generator = FloorPlanGenerator(model_path, CONFIG['device'])
        print(f"Model loaded successfully on {CONFIG['device']}")
        return True
    except Exception as e:
        print(f"Error loading model: {e}")
        return False

def image_to_base64(image: np.ndarray) -> str:
    """Convert numpy image to base64 string"""
    # Convert to PIL Image
    if image.dtype != np.uint8:
        image = (image * 255).astype(np.uint8)
    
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
    """Initialize model on startup"""
    print("Starting Floor Plan Diffusion API...")
    print(f"Device: {CONFIG['device']}")
    
    if MODEL_AVAILABLE:
        success = initialize_model()
        if success:
            print("✅ Model loaded successfully")
        else:
            print("❌ Failed to load model")
    else:
        print("⚠️  Model training required")

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint"""
    return {
        "message": "Floor Plan Diffusion API",
        "version": "1.0.0",
        "status": "running",
        "model_available": str(generator is not None)
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "model_loaded": generator is not None,
        "device": CONFIG['device']
    }

@app.get("/info", response_model=ModelInfo)
async def get_model_info():
    """Get model information"""
    info = ModelInfo(
        model_available=generator is not None,
        device=CONFIG['device'],
        room_types=CONFIG['room_types'],
        model_path=CONFIG['model_path']
    )
    
    if generator is not None:
        try:
            # Get parameter count from model info
            checkpoint = torch.load(CONFIG['model_path'], map_location='cpu')
            if 'model_info' in checkpoint:
                info.parameters = checkpoint['model_info'].get('total_parameters')
        except:
            pass
    
    return info

@app.get("/room-types")
async def get_room_types():
    """Get available room types"""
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
            detail="Model not available. Please ensure the model is trained and loaded."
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
            num_inference_steps=request.num_inference_steps,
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
                "num_inference_steps": request.num_inference_steps,
                "seed": request.seed,
                "device": CONFIG['device'],
                "image_shape": list(generated_image.shape),
                "timestamp": end_time.isoformat()
            },
            room_requirements=request.room_requirements
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating floor plan: {str(e)}"
        )

@app.post("/generate-image")
async def generate_floor_plan_image(request: GenerationRequest):
    """Generate floor plan and return as image file"""
    
    if generator is None:
        raise HTTPException(
            status_code=503,
            detail="Model not available"
        )
    
    try:
        # Generate floor plan
        generated_image = generator.generate(
            room_requirements=request.room_requirements,
            num_inference_steps=request.num_inference_steps,
            seed=request.seed
        )
        
        # Convert to PIL Image and save to bytes
        if generated_image.dtype != np.uint8:
            generated_image = (generated_image * 255).astype(np.uint8)
        
        pil_image = Image.fromarray(generated_image)
        
        # Save to temporary file
        temp_path = f"temp_floorplan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        pil_image.save(temp_path)
        
        return FileResponse(
            temp_path,
            media_type="image/png",
            filename="generated_floorplan.png",
            background=lambda: os.remove(temp_path) if os.path.exists(temp_path) else None
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating floor plan: {str(e)}"
        )

@app.post("/batch-generate")
async def batch_generate_floor_plans(requests: List[GenerationRequest]):
    """Generate multiple floor plans in batch"""
    
    if generator is None:
        raise HTTPException(
            status_code=503,
            detail="Model not available"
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
                num_inference_steps=request.num_inference_steps,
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

# Example usage endpoints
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
                "master_bedroom": 1,
                "bedroom": 2,
                "bathroom": 2,
                "dining_room": 1,
                "study": 1,
                "laundry": 1
            }
        },
        {
            "name": "Luxury Villa",
            "description": "High-end villa with all amenities",
            "requirements": {
                "living_room": 1,
                "kitchen": 1,
                "master_bedroom": 1,
                "bedroom": 3,
                "bathroom": 3,
                "dining_room": 1,
                "study": 1,
                "guest_room": 1,
                "balcony": 2,
                "garage": 1,
                "storage": 1
            }
        }
    ]
    
    return {"examples": examples}

if __name__ == "__main__":
    print("Starting Floor Plan Diffusion API server...")
    print(f"Model available: {MODEL_AVAILABLE}")
    print(f"Device: {CONFIG['device']}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )