#!/usr/bin/env python3
"""
Simplified local test - No API dependency, process JSON directly
"""

import json
import os
import math
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def simple_floorplan_optimization(input_file: str):
    """Simple floorplan optimization without using LLM"""
    
    print(f"📂 Processing file: {input_file}")
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Failed to read file: {e}")
        return None
    
    print(f"✅ Successfully loaded, contains {len(data.get('rooms', []))} rooms")
    
    # Analyze existing issues
    issues_found = analyze_floorplan_issues(data)
    
    # Optimize floorplan
    optimized_data = optimize_floorplan(data, issues_found)
    
    return optimized_data

def analyze_floorplan_issues(data):
    """Analyze floorplan issues"""
    print("\n🔍 Analyzing existing issues...")
    
    issues = []
    rooms = data.get('rooms', [])
    
    # Check complex shapes
    for room in rooms:
        corners = room.get('corners', [])
        if len(corners) > 8:
            issues.append({
                'type': 'complex_shape',
                'room_id': room.get('id'),
                'room_label': room.get('label'),
                'vertices': len(corners),
                'message': f"Room {room.get('label')} shape too complex ({len(corners)} vertices)"
            })
    
    # Check room area efficiency
    for room in rooms:
        corners = room.get('corners', [])
        if len(corners) >= 3:
            area, bbox_area = calculate_room_efficiency(corners)
            efficiency = area / bbox_area if bbox_area > 0 else 0
            
            if efficiency < 0.6:
                issues.append({
                    'type': 'low_efficiency',
                    'room_id': room.get('id'),
                    'room_label': room.get('label'),
                    'efficiency': efficiency,
                    'message': f"Room {room.get('label')} low space efficiency ({efficiency:.1%})"
                })
    
    # Check connectivity (simplified version)
    connectivity_issues = check_basic_connectivity(rooms)
    issues.extend(connectivity_issues)
    
    # Display found issues
    if issues:
        print(f"⚠️  Found {len(issues)} issues:")
        for issue in issues:
            print(f"   - {issue['message']}")
    else:
        print("✅ No obvious issues found")
    
    return issues

def calculate_room_efficiency(corners):
    """Calculate room area and efficiency"""
    if len(corners) < 3:
        return 0, 1
    
    # Use shoelace formula to calculate polygon area
    area = 0
    n = len(corners)
    for i in range(n):
        j = (i + 1) % n
        area += corners[i][0] * corners[j][1]
        area -= corners[j][0] * corners[i][1]
    area = abs(area) / 2
    
    # Calculate bounding rectangle area
    xs = [pt[0] for pt in corners]
    ys = [pt[1] for pt in corners]
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)
    bbox_area = width * height
    
    return area, bbox_area

def check_basic_connectivity(rooms):
    """Basic connectivity check"""
    issues = []
    
    # Check if there is an entry
    has_entry = any('entry' in room.get('type', '').lower() for room in rooms)
    
    if not has_entry:
        # Find possible entry rooms
        entry_candidates = []
        for room in rooms:
            room_type = room.get('type', '').lower()
            if any(keyword in room_type for keyword in ['living', 'hall', 'corridor']):
                entry_candidates.append(room.get('label', room.get('type')))
        
        if entry_candidates:
            issues.append({
                'type': 'no_entry',
                'message': f"Missing clear entry, suggest using {entry_candidates[0]} as entry"
            })
        else:
            issues.append({
                'type': 'no_entry',
                'message': "Missing entry room"
            })
    
    # Check for isolated bathrooms (may need to go through other rooms to reach)
    bathrooms = [room for room in rooms if 'bathroom' in room.get('type', '').lower()]
    
    for bathroom in bathrooms:
        # Simplified check: master bathroom should be near master bedroom
        if 'master' in bathroom.get('type', '').lower() or 'primary' in bathroom.get('type', '').lower():
            master_bedrooms = [room for room in rooms if 'master' in room.get('type', '').lower() or 'primary' in room.get('type', '').lower()]
            if not master_bedrooms:
                issues.append({
                    'type': 'bathroom_access',
                    'message': f"Master bathroom {bathroom.get('label')} cannot find corresponding master bedroom"
                })
    
    return issues

def optimize_floorplan(data, issues):
    """Optimize floorplan"""
    print("\n🔧 Starting optimization...")
    
    optimized_data = json.deepcopy(data)
    rooms = optimized_data.get('rooms', [])
    
    optimization_count = 0
    
    # Handle complex shape issues
    for issue in issues:
        if issue['type'] == 'complex_shape':
            room_id = issue['room_id']
            room = next((r for r in rooms if r.get('id') == room_id), None)
            
            if room:
                print(f"🔨 Simplifying room {room.get('label')} shape...")
                simplified_corners = simplify_room_shape(room.get('corners', []))
                room['corners'] = simplified_corners
                optimization_count += 1
    
    # Handle low efficiency shapes
    for issue in issues:
        if issue['type'] == 'low_efficiency':
            room_id = issue['room_id']
            room = next((r for r in rooms if r.get('id') == room_id), None)
            
            if room and issue['efficiency'] < 0.5:
                print(f"🔨 Reshaping room {room.get('label')} to rectangle...")
                rectangular_corners = make_room_rectangular(room.get('corners', []))
                room['corners'] = rectangular_corners
                optimization_count += 1
    
    print(f"✅ Optimization complete, handled {optimization_count} issues")
    
    return optimized_data

def simplify_room_shape(corners):
    """Simplify room shape, reduce vertex count"""
    if len(corners) <= 4:
        return corners
    
    # Find main rectangular boundaries
    xs = [pt[0] for pt in corners]
    ys = [pt[1] for pt in corners]
    
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    
    # Return simple rectangle
    return [
        [min_x, min_y],
        [max_x, min_y], 
        [max_x, max_y],
        [min_x, max_y]
    ]

def make_room_rectangular(corners):
    """Convert room to rectangle"""
    if len(corners) < 3:
        return corners
    
    # Calculate original area
    original_area, _ = calculate_room_efficiency(corners)
    
    # Calculate boundaries
    xs = [pt[0] for pt in corners]
    ys = [pt[1] for pt in corners]
    
    center_x = sum(xs) / len(xs)
    center_y = sum(ys) / len(ys)
    
    # Calculate appropriate rectangle dimensions based on area
    aspect_ratio = 1.3  # Golden ratio
    width = math.sqrt(original_area * aspect_ratio)
    height = original_area / width
    
    # Create centered rectangle
    half_width = width / 2
    half_height = height / 2
    
    return [
        [center_x - half_width, center_y - half_height],
        [center_x + half_width, center_y - half_height],
        [center_x + half_width, center_y + half_height],
        [center_x - half_width, center_y + half_height]
    ]

def export_optimized_floorplan(data, output_file):
    """Export optimized floorplan"""
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"💾 Optimization results saved to: {output_file}")
        return True
    except Exception as e:
        print(f"❌ Save failed: {e}")
        return False

def main():
    """Main function"""
    print("🏠 Simplified Floorplan Optimization Tool")
    print("=" * 40)
    
    # Find JSON files
    json_files = [f for f in os.listdir('.') if f.endswith('.json') and not f.startswith('optimized_')]
    
    if not json_files:
        print("❌ No JSON files found in current directory")
        return 1
    
    print("📁 Found the following JSON files:")
    for i, file in enumerate(json_files, 1):
        print(f"   {i}. {file}")
    
    # Process each file or let user choose
    if len(json_files) == 1:
        selected_file = json_files[0] 
        print(f"\n📂 Processing file: {selected_file}")
        
        # Optimize floorplan
        optimized_data = simple_floorplan_optimization(selected_file)
        
        if optimized_data:
            output_file = f"optimized_{selected_file}"
            if export_optimized_floorplan(optimized_data, output_file):
                print(f"\n🎯 Optimization complete!")
                print(f"   Original file: {selected_file}")
                print(f"   Optimized file: {output_file}")
                print(f"\n📊 You can use the following commands to view results:")
                print(f"   python floorplan_generator.py  # Generate original image")
                print(f"   # Then modify script to use {output_file}")
        
        return 0
    else:
        print("\nChoose processing method:")
        print("1. Process all files")
        print("2. Select specific file")
        
        try:
            choice = input("Please choose (1 or 2): ").strip()
            
            if choice == "1":
                # Process all files
                for file in json_files:
                    print(f"\n{'='*20}")
                    optimized_data = simple_floorplan_optimization(file)
                    if optimized_data:
                        output_file = f"optimized_{file}"
                        export_optimized_floorplan(optimized_data, output_file)
                        
            elif choice == "2":
                # Select specific file
                file_choice = int(input(f"Please select file (1-{len(json_files)}): ")) - 1
                if 0 <= file_choice < len(json_files):
                    selected_file = json_files[file_choice]
                    optimized_data = simple_floorplan_optimization(selected_file)
                    if optimized_data:
                        output_file = f"optimized_{selected_file}"
                        export_optimized_floorplan(optimized_data, output_file)
                else:
                    print("❌ Invalid selection")
                    return 1
            else:
                print("❌ Invalid selection")
                return 1
                
        except (ValueError, KeyboardInterrupt):
            print("\n👋 Operation cancelled")
            return 0
    
    print(f"\n🎉 Processing complete!")
    return 0

if __name__ == "__main__":
    import sys
    exit_code = main()
    sys.exit(exit_code)