"""
FastAPI Web Interface for Constraint-Based Floorplan Generation
Provides REST API endpoints for the constraint solver system
"""

from typing import List, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import os
import tempfile
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend for server deployment

from constraint_solver import (
    FloorPlanConstraintSolver, RoomRequirement, AdjacencyRule, 
    ConstraintSolverConfig, FinalFloorPlan, visualize_floor_plan, 
    export_floor_plan_json
)

# =============================================================================
# API Data Models
# =============================================================================

class FloorPlanRequest(BaseModel):
    """API request model for floor plan generation"""
    rooms: List[RoomRequirement]
    adjacency_rules: Optional[List[AdjacencyRule]] = None
    config: Optional[ConstraintSolverConfig] = None

class FloorPlanResponse(BaseModel):
    """API response model"""
    success: bool
    floor_plan: Optional[FinalFloorPlan] = None
    error_message: Optional[str] = None
    execution_time: float

class VisualizationRequest(BaseModel):
    """Request model for floor plan visualization"""
    floor_plan: FinalFloorPlan
    format: str = "png"  # png, svg, pdf
    width: int = 12
    height: int = 10

# =============================================================================
# FastAPI Application Setup
# =============================================================================

app = FastAPI(
    title="Constraint-Based Floorplan Generator",
    description="Generate residential floor plans using constraint satisfaction problem solving",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global solver instance
solver = FloorPlanConstraintSolver()

# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Constraint-Based Floorplan Generator API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "generate": "/generate-floorplan/",
            "visualize": "/visualize-floorplan/",
            "export": "/export-floorplan/",
            "health": "/health/"
        }
    }

@app.get("/health/")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "solver": "OR-Tools CP-SAT",
        "version": "1.0.0"
    }

@app.post("/generate-floorplan/", response_model=FloorPlanResponse)
async def generate_floorplan(request: FloorPlanRequest):
    """
    Generate a floor plan using constraint satisfaction problem solving
    
    This endpoint takes room requirements and adjacency rules, then uses
    Google OR-Tools CP-SAT solver to find an optimal layout.
    """
    try:
        import time
        start_time = time.time()
        
        print(f"🏠 Received request for {len(request.rooms)} rooms")
        
        # Use provided config or default
        config = request.config or ConstraintSolverConfig()
        
        # Create solver instance with config
        solver = FloorPlanConstraintSolver(config)
        
        # Generate floor plan
        floor_plan = solver.generate_plan(
            requirements=request.rooms,
            adjacency_rules=request.adjacency_rules
        )
        
        execution_time = time.time() - start_time
        
        print(f"✅ Floor plan generated in {execution_time:.2f}s")
        print(f"   Status: {floor_plan.solver_status}")
        print(f"   Rooms: {len(floor_plan.rooms)}")
        print(f"   Total Area: {floor_plan.total_area:.1f}m²")
        
        return FloorPlanResponse(
            success=True,
            floor_plan=floor_plan,
            execution_time=execution_time
        )
        
    except Exception as e:
        print(f"❌ Error generating floor plan: {e}")
        return FloorPlanResponse(
            success=False,
            error_message=str(e),
            execution_time=time.time() - start_time if 'start_time' in locals() else 0
        )

@app.post("/visualize-floorplan/")
async def visualize_floorplan_endpoint(request: VisualizationRequest):
    """
    Generate visualization image of a floor plan
    Returns the image file as response
    """
    try:
        # Create temporary file
        temp_dir = tempfile.gettempdir()
        temp_filename = f"floorplan_{hash(str(request.floor_plan))}.{request.format}"
        temp_path = os.path.join(temp_dir, temp_filename)
        
        # Generate visualization
        fig, ax = visualize_floor_plan(
            request.floor_plan, 
            save_path=temp_path, 
            show=False
        )
        
        # Close the figure to free memory
        import matplotlib.pyplot as plt
        plt.close(fig)
        
        # Return file response
        return FileResponse(
            temp_path,
            media_type=f"image/{request.format}",
            filename=f"floorplan.{request.format}"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Visualization error: {str(e)}")

@app.post("/export-floorplan/")
async def export_floorplan_endpoint(floor_plan: FinalFloorPlan):
    """
    Export floor plan to JSON format compatible with other systems
    Returns JSON file as response
    """
    try:
        # Create temporary file
        temp_dir = tempfile.gettempdir()
        temp_filename = f"floorplan_{hash(str(floor_plan))}.json"
        temp_path = os.path.join(temp_dir, temp_filename)
        
        # Export to JSON
        export_floor_plan_json(floor_plan, temp_path)
        
        # Return file response
        return FileResponse(
            temp_path,
            media_type="application/json",
            filename="floorplan.json"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export error: {str(e)}")

@app.get("/examples/")
async def get_examples():
    """Get example room requirements for testing"""
    examples = {
        "simple_apartment": {
            "rooms": [
                {
                    "id": "living_room",
                    "room_type": "Living Room",
                    "min_area": 20.0,
                    "max_area": 35.0,
                    "max_aspect_ratio": 2.0
                },
                {
                    "id": "bedroom",
                    "room_type": "Bedroom", 
                    "min_area": 12.0,
                    "max_area": 20.0,
                    "max_aspect_ratio": 2.0
                },
                {
                    "id": "kitchen",
                    "room_type": "Kitchen",
                    "min_area": 8.0,
                    "max_area": 15.0,
                    "max_aspect_ratio": 3.0,
                    "adjacency_requirements": ["living_room"]
                },
                {
                    "id": "bathroom",
                    "room_type": "Bathroom",
                    "min_area": 4.0,
                    "max_area": 8.0,
                    "max_aspect_ratio": 2.0
                }
            ],
            "adjacency_rules": [
                {
                    "room1_id": "kitchen",
                    "room2_id": "living_room",
                    "required": True
                }
            ]
        },
        
        "family_house": {
            "rooms": [
                {
                    "id": "living_room",
                    "room_type": "Living Room",
                    "min_area": 25.0,
                    "max_area": 40.0,
                    "max_aspect_ratio": 2.0
                },
                {
                    "id": "kitchen",
                    "room_type": "Kitchen",
                    "min_area": 12.0,
                    "max_area": 20.0,
                    "max_aspect_ratio": 2.5
                },
                {
                    "id": "master_bedroom",
                    "room_type": "Master Bedroom",
                    "min_area": 16.0,
                    "max_area": 25.0,
                    "max_aspect_ratio": 2.0
                },
                {
                    "id": "bedroom_2",
                    "room_type": "Bedroom 2",
                    "min_area": 10.0,
                    "max_area": 16.0,
                    "max_aspect_ratio": 2.0
                },
                {
                    "id": "master_bathroom",
                    "room_type": "Master Bathroom",
                    "min_area": 6.0,
                    "max_area": 10.0,
                    "max_aspect_ratio": 2.0
                },
                {
                    "id": "bathroom_2",
                    "room_type": "Bathroom 2",
                    "min_area": 4.0,
                    "max_area": 7.0,
                    "max_aspect_ratio": 2.0
                },
                {
                    "id": "entry",
                    "room_type": "Entry",
                    "min_area": 3.0,
                    "max_area": 8.0,
                    "max_aspect_ratio": 3.0
                }
            ],
            "adjacency_rules": [
                {
                    "room1_id": "kitchen",
                    "room2_id": "living_room",
                    "required": True
                },
                {
                    "room1_id": "master_bedroom",
                    "room2_id": "master_bathroom",
                    "required": True
                },
                {
                    "room1_id": "entry",
                    "room2_id": "living_room",
                    "required": True
                }
            ]
        }
    }
    
    return examples

@app.get("/solver-config/")
async def get_solver_config():
    """Get default solver configuration options"""
    return {
        "default_config": ConstraintSolverConfig().dict(),
        "optimization_objectives": [
            "minimize_area",
            "minimize_perimeter", 
            "balanced"
        ],
        "grid_resolution_options": [0.1, 0.25, 0.5, 1.0],
        "time_limit_range": {
            "min": 5,
            "max": 300,
            "default": 30
        }
    }

# =============================================================================
# Background Tasks and Cleanup
# =============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize the application on startup"""
    print("🚀 Constraint-Based Floorplan Generator API starting up...")
    print("📐 OR-Tools CP-SAT solver initialized")
    print("🌐 API documentation available at /docs")

@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown"""
    print("👋 Constraint-Based Floorplan Generator API shutting down...")

def cleanup_temp_files():
    """Clean up temporary visualization files"""
    temp_dir = tempfile.gettempdir()
    for filename in os.listdir(temp_dir):
        if filename.startswith("floorplan_") and (
            filename.endswith(".png") or 
            filename.endswith(".json") or 
            filename.endswith(".svg")
        ):
            try:
                os.remove(os.path.join(temp_dir, filename))
            except:
                pass

# =============================================================================
# Main Application Entry Point
# =============================================================================

if __name__ == "__main__":
    print("🏠 Constraint-Based Floorplan Generator")
    print("=" * 50)
    
    # Start the FastAPI server
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )