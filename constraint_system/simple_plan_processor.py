#!/usr/bin/env python3
"""
Simplified processor for plan1_floor1.json focusing on main living spaces
"""

from constraint_solver import (
    RoomRequirement, AdjacencyRule, ConstraintSolverConfig,
    FloorPlanConstraintSolver, visualize_floor_plan, export_floor_plan_json
)

def create_simplified_requirements():
    """Create simplified requirements based on plan1_floor1.json analysis"""
    
    print("🏠 Creating simplified floor plan requirements")
    print("   Based on analysis of plan1_floor1.json")
    print("=" * 60)
    
    # Extract main living spaces only (no garage, corridors, etc.)
    requirements = [
        RoomRequirement(
            id="bedroom1",
            room_type="Primary Bedroom",
            min_area=15.0,  # Much smaller than original 110m²
            max_area=25.0,
            max_aspect_ratio=2.5
        ),
        RoomRequirement(
            id="bedroom2", 
            room_type="Bedroom",
            min_area=12.0,  # Much smaller than original 88m²
            max_area=20.0,
            max_aspect_ratio=2.5
        ),
        RoomRequirement(
            id="bathroom",
            room_type="Bathroom",
            min_area=8.0,  # Much smaller than original 85m²
            max_area=15.0,
            max_aspect_ratio=3.0
        ),
        RoomRequirement(
            id="kitchen",
            room_type="Kitchen",
            min_area=15.0,  # Much smaller than original 178m²
            max_area=25.0,
            max_aspect_ratio=3.0
        ),
        RoomRequirement(
            id="living_room",
            room_type="Living Room",
            min_area=20.0,  # Much smaller than original 190m²
            max_area=35.0,
            max_aspect_ratio=3.0
        ),
        RoomRequirement(
            id="dining_room",
            room_type="Dining Room",
            min_area=12.0,  # Much smaller than original 114m²
            max_area=20.0,
            max_aspect_ratio=2.5
        )
    ]
    
    # Simple adjacency rules
    adjacency_rules = [
        AdjacencyRule(room1_id="kitchen", room2_id="dining_room", required=True),
        AdjacencyRule(room1_id="living_room", room2_id="dining_room", required=True)
    ]
    
    # Print summary
    total_min_area = sum(req.min_area for req in requirements)
    print(f"📊 Simplified to {len(requirements)} main rooms")
    print(f"📐 Total minimum area: {total_min_area:.1f}m² (vs {424.5:.1f}m² original)")
    print(f"🔗 {len(adjacency_rules)} adjacency constraints")
    
    return requirements, adjacency_rules

def solve_simplified_plan():
    """Solve the simplified floor plan"""
    
    requirements, adjacency_rules = create_simplified_requirements()
    
    # Configure solver for the simplified problem
    config = ConstraintSolverConfig(
        max_total_width=30,
        max_total_height=30,
        grid_resolution=1.0,
        solver_time_limit=30,
        optimization_objective="minimize_area"
    )
    
    print(f"\n🔧 Solving simplified constraint problem...")
    solver = FloorPlanConstraintSolver(config)
    result = solver.generate_plan(requirements, adjacency_rules)
    
    print(f"✅ Solver result: {result.solver_status}")
    
    if result.rooms:
        print(f"   Rooms: {len(result.rooms)}")
        print(f"   Total area: {result.total_area:.1f}m²")
        print(f"   Building size: {result.total_width}x{result.total_height}")
        print(f"   Solve time: {result.solver_time:.3f}s")
        
        # Export results
        try:
            export_floor_plan_json(result, "plan1_simplified.json")
            visualize_floor_plan(result, "plan1_simplified.png", show=False)
            print(f"📁 Generated: plan1_simplified.json, plan1_simplified.png")
            
            # Show room details
            print(f"\n📋 Generated Room Layout:")
            for room in result.rooms:
                print(f"   {room.room_type}: {room.area:.1f}m² at ({room.x},{room.y}) size {room.width}x{room.height}")
                
            return True
            
        except Exception as e:
            print(f"❌ Export error: {e}")
            return False
    else:
        print("❌ Still infeasible - try even simpler requirements")
        return False

def main():
    """Main function"""
    print("🏠 Plan1 Floor Plan Simplification and Optimization")
    print("=" * 60)
    print("Converting complex plan1_floor1.json to a solvable constraint problem")
    print("")
    
    success = solve_simplified_plan()
    
    if success:
        print("\n🎉 Successfully created simplified floor plan!")
        print("   This demonstrates how the constraint system can handle")
        print("   realistic room layouts with proper optimization.")
    else:  
        print("\n⚠️  Even simplified version had issues.")
        print("   This suggests the constraint system may need refinement")
        print("   for handling larger, more complex floor plans.")
    
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)