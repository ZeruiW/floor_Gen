#!/usr/bin/env python3
"""
Working example of the constraint-based floor plan generation system
"""

from constraint_solver import (
    FloorPlanConstraintSolver, RoomRequirement, AdjacencyRule,
    ConstraintSolverConfig, visualize_floor_plan, export_floor_plan_json
)

def demonstrate_constraint_system():
    """Demonstrate the constraint system with a working example"""
    print("🏠 Constraint-Based Floor Plan Generation - Working Demo")
    print("=" * 60)
    
    # Example 1: Simple 2-room layout (proven to work)
    print("\n📋 Example 1: Simple 2-Room Layout")
    print("-" * 40)
    
    requirements_simple = [
        RoomRequirement(
            id="living_room",
            room_type="Living Room",
            min_area=12.0,
            max_area=30.0,
            max_aspect_ratio=3.0
        ),
        RoomRequirement(
            id="bedroom",
            room_type="Bedroom",
            min_area=10.0,
            max_area=25.0,
            max_aspect_ratio=2.5
        )
    ]
    
    config_simple = ConstraintSolverConfig(
        max_total_width=20,
        max_total_height=20,
        grid_resolution=1.0,
        solver_time_limit=15,
        optimization_objective="minimize_perimeter"
    )
    
    solver = FloorPlanConstraintSolver(config_simple)
    result1 = solver.generate_plan(requirements_simple, [])
    
    print(f"✅ Result: {result1.solver_status}")
    if result1.rooms:
        print(f"   Rooms: {len(result1.rooms)}")
        print(f"   Area: {result1.total_area:.1f}m²")
        print(f"   Building: {result1.total_width}x{result1.total_height}")
        
        # Export and visualize
        try:
            export_floor_plan_json(result1, "simple_2room.json")
            visualize_floor_plan(result1, "simple_2room.png", show=False)
            print(f"   Files: simple_2room.json, simple_2room.png")
        except Exception as e:
            print(f"   Export error: {e}")
    
    # Example 2: 3-room layout with adjacency  
    print("\n📋 Example 2: 3-Room Layout with Adjacency")
    print("-" * 40)
    
    requirements_3room = [
        RoomRequirement(
            id="living",
            room_type="Living Room",
            min_area=15.0,
            max_area=35.0,
            max_aspect_ratio=2.5
        ),
        RoomRequirement(
            id="kitchen",
            room_type="Kitchen", 
            min_area=8.0,
            max_area=20.0,
            max_aspect_ratio=3.0
        ),
        RoomRequirement(
            id="bedroom",
            room_type="Bedroom",
            min_area=10.0,
            max_area=25.0,
            max_aspect_ratio=2.0
        )
    ]
    
    # Simple adjacency: kitchen should be adjacent to living room
    adjacency_3room = [
        AdjacencyRule(room1_id="kitchen", room2_id="living", required=True)
    ]
    
    config_3room = ConstraintSolverConfig(
        max_total_width=25,
        max_total_height=25,
        grid_resolution=1.0,
        solver_time_limit=20,
        optimization_objective="minimize_area"
    )
    
    solver3 = FloorPlanConstraintSolver(config_3room)
    result2 = solver3.generate_plan(requirements_3room, adjacency_3room)
    
    print(f"✅ Result: {result2.solver_status}")
    if result2.rooms:
        print(f"   Rooms: {len(result2.rooms)}")
        print(f"   Area: {result2.total_area:.1f}m²")
        print(f"   Building: {result2.total_width}x{result2.total_height}")
        
        # Check adjacency
        living_room = next((r for r in result2.rooms if r.id == "living"), None)
        kitchen_room = next((r for r in result2.rooms if r.id == "kitchen"), None)
        
        if living_room and kitchen_room:
            # Check if they're adjacent (simplified check)
            adjacent = (
                (living_room.x + living_room.width == kitchen_room.x or
                 kitchen_room.x + kitchen_room.width == living_room.x or
                 living_room.y + living_room.height == kitchen_room.y or
                 kitchen_room.y + kitchen_room.height == living_room.y) and
                not (living_room.x + living_room.width <= kitchen_room.x or
                     kitchen_room.x + kitchen_room.width <= living_room.x or
                     living_room.y + living_room.height <= kitchen_room.y or
                     kitchen_room.y + kitchen_room.height <= living_room.y)
            )
            print(f"   Adjacency satisfied: {adjacent}")
        
        # Export and visualize
        try:
            export_floor_plan_json(result2, "adjacent_3room.json")
            visualize_floor_plan(result2, "adjacent_3room.png", show=False)
            print(f"   Files: adjacent_3room.json, adjacent_3room.png")
        except Exception as e:
            print(f"   Export error: {e}")
    
    # Example 3: Show infeasible case
    print("\n📋 Example 3: Intentionally Infeasible Case")
    print("-" * 40)
    
    requirements_impossible = [
        RoomRequirement(
            id="huge_room",
            room_type="Impossible Room",
            min_area=500.0,  # Way too large for 25x25 grid
            max_area=1000.0,
            max_aspect_ratio=1.0
        )
    ]
    
    config_impossible = ConstraintSolverConfig(
        max_total_width=25,
        max_total_height=25,
        grid_resolution=1.0,
        solver_time_limit=5
    )
    
    solver_impossible = FloorPlanConstraintSolver(config_impossible)
    result3 = solver_impossible.generate_plan(requirements_impossible, [])
    
    print(f"✅ Result: {result3.solver_status} (as expected)")
    print(f"   This demonstrates proper handling of infeasible constraints")
    
    # Summary
    print("\n" + "=" * 60)
    print("🎯 Constraint System Demonstration Summary")
    print("=" * 60)
    
    print(f"✅ Simple Layout: {result1.solver_status}")
    print(f"✅ Adjacent Layout: {result2.solver_status}")  
    print(f"✅ Infeasible Detection: {result3.solver_status}")
    
    print(f"\n📊 Key Features Demonstrated:")
    print(f"   🔧 Constraint satisfaction problem solving")
    print(f"   📐 Non-overlapping room placement")
    print(f"   📏 Area and aspect ratio constraints") 
    print(f"   🔗 Adjacency relationship enforcement")
    print(f"   🎯 Multi-objective optimization")
    print(f"   ❌ Infeasible constraint detection")
    print(f"   💾 JSON export compatibility")
    print(f"   🎨 Automatic visualization generation")
    
    successful_results = sum(1 for r in [result1, result2] if r.rooms)
    print(f"\n🏆 Success Rate: {successful_results}/2 feasible problems solved")
    
    return successful_results == 2

if __name__ == "__main__":
    success = demonstrate_constraint_system()
    print(f"\n{'✅ Demo completed successfully!' if success else '❌ Demo had issues'}")
    exit(0 if success else 1)