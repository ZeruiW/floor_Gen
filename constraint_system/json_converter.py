#!/usr/bin/env python3
"""
Utility to convert existing JSON floor plans to constraint system requirements
"""

import json
from typing import List, Tuple, Dict, Any
from shapely.geometry import Polygon
from constraint_solver import (
    RoomRequirement, AdjacencyRule, ConstraintSolverConfig,
    FloorPlanConstraintSolver, visualize_floor_plan, export_floor_plan_json
)

def calculate_room_area(corners: List[List[float]]) -> float:
    """Calculate area of a room from its corner coordinates"""
    if len(corners) < 3:
        return 0.0
    
    # Create polygon and calculate area
    polygon = Polygon(corners)
    return polygon.area

def calculate_room_dimensions(corners: List[List[float]]) -> Tuple[float, float]:
    """Calculate approximate width and height from corners"""
    if len(corners) < 3:
        return 0.0, 0.0
    
    xs = [corner[0] for corner in corners]
    ys = [corner[1] for corner in corners]
    
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)
    
    return width, height

def convert_json_to_requirements(json_file_path: str) -> Tuple[List[RoomRequirement], List[AdjacencyRule]]:
    """Convert existing JSON floor plan to constraint system requirements"""
    
    with open(json_file_path, 'r') as f:
        data = json.load(f)
    
    requirements = []
    
    # Room type mapping for better categorization
    room_type_mapping = {
        'primary_bedroom': 'Primary Bedroom',
        'secondary_bedroom': 'Bedroom', 
        'full_bathroom': 'Bathroom',
        'kitchen': 'Kitchen',
        'living_room': 'Living Room',
        'dining_room': 'Dining Room',
        'garage': 'Garage',
        'laundry': 'Laundry Room',
        'mudroom': 'Mudroom',
        'stair': 'Stairway',
        'entry': 'Entry',
        'corridor': 'Corridor'
    }
    
    for room in data['rooms']:
        room_id = f"room_{room['id']}"
        room_type = room.get('type', 'Unknown')
        corners = room.get('corners', [])
        
        # Skip corridors and stairs for simplification
        if room_type in ['corridor', 'stair']:
            continue
            
        if len(corners) < 3:
            continue
            
        # Calculate current room properties
        area = calculate_room_area(corners)
        width, height = calculate_room_dimensions(corners)
        
        if area <= 0:
            continue
            
        # Calculate aspect ratio
        aspect_ratio = max(width, height) / min(width, height) if min(width, height) > 0 else 3.0
        
        # Create room requirement with very flexible constraints
        requirement = RoomRequirement(
            id=room_id,
            room_type=room_type_mapping.get(room_type, room_type.title()),
            min_area=max(area * 0.3, 5.0),  # Allow much smaller (70% reduction)
            max_area=area * 2.0,  # Allow much larger
            max_aspect_ratio=min(aspect_ratio * 2.0, 6.0)  # Very flexible aspect ratio
        )
        
        requirements.append(requirement)
        
        print(f"✓ {requirement.room_type}: {area:.1f}m² ({width:.1f}x{height:.1f})")
    
    # Create basic adjacency rules for common room relationships
    adjacency_rules = []
    
    # Find room IDs by type
    room_ids_by_type = {}
    for i, req in enumerate(requirements):
        room_type = req.room_type.lower()
        if room_type not in room_ids_by_type:
            room_ids_by_type[room_type] = []
        room_ids_by_type[room_type].append(req.id)
    
    # Add logical adjacency rules
    kitchen_ids = room_ids_by_type.get('kitchen', [])
    dining_ids = room_ids_by_type.get('dining room', [])
    living_ids = room_ids_by_type.get('living room', [])
    
    # Kitchen should be adjacent to dining room
    for kitchen_id in kitchen_ids:
        for dining_id in dining_ids:
            adjacency_rules.append(AdjacencyRule(
                room1_id=kitchen_id,
                room2_id=dining_id,
                required=True
            ))
    
    # Living room should be adjacent to dining room
    for living_id in living_ids:
        for dining_id in dining_ids:
            adjacency_rules.append(AdjacencyRule(
                room1_id=living_id,
                room2_id=dining_id,
                required=True
            ))
    
    return requirements, adjacency_rules

def optimize_floor_plan(json_file_path: str, output_prefix: str = "optimized") -> bool:
    """Load JSON floor plan and optimize it using constraint system"""
    
    print(f"🏠 Processing floor plan: {json_file_path}")
    print("=" * 60)
    
    # Convert to requirements
    print("\n📋 Converting JSON to constraints...")
    requirements, adjacency_rules = convert_json_to_requirements(json_file_path)
    
    if not requirements:
        print("❌ No valid rooms found in JSON file")
        return False
        
    print(f"✅ Found {len(requirements)} rooms")
    print(f"✅ Created {len(adjacency_rules)} adjacency rules")
    
    # Calculate total area for building size estimation
    total_min_area = sum(req.min_area for req in requirements)
    estimated_width = int((total_min_area ** 0.5) * 2.0)  # Square root + larger buffer
    estimated_height = estimated_width
    
    print(f"📐 Estimated building size: {estimated_width}x{estimated_height}")
    print(f"📊 Total minimum area: {total_min_area:.1f}m²")
    
    # Configure solver with very generous parameters for large buildings
    config = ConstraintSolverConfig(
        max_total_width=max(estimated_width, 80),  # Much larger building
        max_total_height=max(estimated_height, 80),
        grid_resolution=1.0,  # Coarser resolution for feasibility
        solver_time_limit=120,  # Much longer time
        optimization_objective="minimize_area"
    )
    
    # Solve the constraint problem
    print(f"\n🔧 Running constraint solver...")
    solver = FloorPlanConstraintSolver(config)
    result = solver.generate_plan(requirements, adjacency_rules)
    
    print(f"✅ Solver result: {result.solver_status}")
    
    if result.rooms:
        print(f"   Rooms generated: {len(result.rooms)}")
        print(f"   Total area: {result.total_area:.1f}m²")
        print(f"   Building size: {result.total_width}x{result.total_height}")
        print(f"   Solve time: {result.solve_time:.3f}s")
        
        # Export results
        json_output = f"{output_prefix}.json"
        png_output = f"{output_prefix}.png"
        
        try:
            export_floor_plan_json(result, json_output)
            visualize_floor_plan(result, png_output, show=False)
            print(f"📁 Generated files: {json_output}, {png_output}")
            return True
            
        except Exception as e:
            print(f"❌ Export error: {e}")
            return False
    else:
        print("❌ No solution found - constraints may be too restrictive")
        
        # Suggest relaxed parameters
        print("\n💡 Suggestions:")
        print("   - Increase building size limits")
        print("   - Reduce minimum area requirements")
        print("   - Remove some adjacency constraints") 
        print("   - Increase solver time limit")
        
        return False

def main():
    """Main function to demonstrate JSON conversion"""
    
    json_file = "/home/z/Music/floor_Gen/plan1_floor1.json"
    
    print("🏠 JSON Floor Plan Optimizer")
    print("=" * 60)
    
    success = optimize_floor_plan(json_file, "plan1_optimized")
    
    if success:
        print("\n🎉 Floor plan optimization completed successfully!")
        print("   The optimized layout balances your original requirements")
        print("   with mathematical constraints for optimal space usage.")
    else:
        print("\n⚠️  Optimization challenges encountered.")
        print("   The original layout may have complex constraints that")
        print("   require manual adjustment or relaxed parameters.")
    
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)