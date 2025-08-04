#!/usr/bin/env python3
"""
Simple test for the constraint solver to verify basic functionality
"""

from constraint_solver import (
    FloorPlanConstraintSolver, RoomRequirement, AdjacencyRule,
    ConstraintSolverConfig, visualize_floor_plan
)

def test_very_simple_layout():
    """Test with minimal constraints"""
    print("🧪 Testing very simple layout...")
    
    # Very simple requirements - just 2 rooms
    requirements = [
        RoomRequirement(
            id="room1",
            room_type="Room 1",
            min_area=10.0,  # Reduced area requirements
            max_area=50.0,
            max_aspect_ratio=4.0
        ),
        RoomRequirement(
            id="room2", 
            room_type="Room 2",
            min_area=8.0,
            max_area=40.0,
            max_aspect_ratio=4.0
        )
    ]
    
    # Relaxed configuration
    config = ConstraintSolverConfig(
        max_total_width=30,
        max_total_height=30,
        grid_resolution=1.0,  # Larger grid units
        solver_time_limit=10,
        optimization_objective="minimize_perimeter"  # Simpler objective
    )
    
    solver = FloorPlanConstraintSolver(config)
    
    print(f"🔧 Configuration:")
    print(f"   Grid: {config.max_total_width}x{config.max_total_height}")
    print(f"   Resolution: {config.grid_resolution}m per unit")
    print(f"   Rooms: {len(requirements)}")
    
    # Generate without adjacency constraints first
    floor_plan = solver.generate_plan(requirements, [])
    
    print(f"\n📊 Results:")
    print(f"   Status: {floor_plan.solver_status}")
    print(f"   Solve time: {floor_plan.solver_time:.3f}s")
    print(f"   Rooms solved: {len(floor_plan.rooms)}")
    
    if floor_plan.rooms:
        print(f"   Total area: {floor_plan.total_area:.1f}m²")
        print(f"   Building: {floor_plan.total_width}x{floor_plan.total_height}")
        
        for room in floor_plan.rooms:
            print(f"   - {room.room_type}: {room.area:.1f}m² at ({room.x},{room.y}) size {room.width}x{room.height}")
        
        # Try to visualize
        try:
            import matplotlib
            matplotlib.use('Agg')  # Non-interactive backend
            visualize_floor_plan(floor_plan, "simple_test.png", show=False)
            print(f"   Visualization saved: simple_test.png")
        except Exception as e:
            print(f"   Visualization failed: {e}")
        
        return True
    else:
        print("   ❌ No solution found")
        return False

if __name__ == "__main__":
    success = test_very_simple_layout()
    exit(0 if success else 1)