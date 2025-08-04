#!/usr/bin/env python3
"""
Local test for multi-agent floorplan generation system
Process JSON files directly, not through API
"""

import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import system components
from multiagent import (
    FloorPlanState, 
    UserRequirements, 
    create_floorplan_workflow,
    Point
)

def load_existing_floorplan(json_file: str):
    """Load existing floorplan JSON file"""
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"📂 Loading floorplan file: {json_file}")
        print(f"   Number of rooms: {len(data.get('rooms', []))}")
        
        # Analyze existing room types
        room_types = [room.get('type', 'unknown') for room in data.get('rooms', [])]
        print(f"   Room types: {', '.join(set(room_types))}")
        
        return data
        
    except FileNotFoundError:
        print(f"❌ File does not exist: {json_file}")
        return None
    except json.JSONDecodeError as e:
        print(f"❌ JSON parsing error: {e}")
        return None
    except Exception as e:
        print(f"❌ Error loading file: {e}")
        return None

def analyze_existing_floorplan(floorplan_data):
    """Analyze issues in existing floorplan"""
    if not floorplan_data:
        return
    
    print("\n🔍 Analyzing existing floorplan issues...")
    print("-" * 40)
    
    rooms = floorplan_data.get('rooms', [])
    
    # Analyze room type distribution
    room_type_count = {}
    for room in rooms:
        room_type = room.get('type', 'unknown')
        room_type_count[room_type] = room_type_count.get(room_type, 0) + 1
    
    print("📊 Room type statistics:")
    for room_type, count in room_type_count.items():
        print(f"   {room_type}: {count}")
    
    # Check original issues
    issues = []
    
    # Check complex shapes
    for room in rooms:
        corners = room.get('corners', [])
        if len(corners) > 8:
            issues.append(f"Room {room.get('label', room.get('id'))} shape too complex ({len(corners)} vertices)")
    
    # Check area
    total_area = 0
    for room in rooms:
        corners = room.get('corners', [])
        if len(corners) >= 3:
            # Simple polygon area calculation (shoelace formula)
            area = 0
            n = len(corners)
            for i in range(n):
                j = (i + 1) % n
                area += corners[i][0] * corners[j][1]
                area -= corners[j][0] * corners[i][1]
            area = abs(area) / 2
            total_area += area
    
    print(f"\n📐 Total area: {total_area:.1f} square meters")
    
    if issues:
        print("\n⚠️ Issues found:")
        for issue in issues:
            print(f"   - {issue}")
    else:
        print("\n✅ No obvious geometric issues found")

def create_user_requirements_from_existing(floorplan_data):
    """Infer user requirements from existing floorplan"""
    if not floorplan_data:
        return None
    
    rooms = floorplan_data.get('rooms', [])
    
    # Count room types
    bedrooms = 0
    bathrooms = 0
    has_kitchen = False
    has_living = False
    has_garage = False
    has_entry = False
    special_rooms = []
    
    for room in rooms:
        room_type = room.get('type', '').lower()
        
        if 'bedroom' in room_type:
            bedrooms += 1
        elif 'bathroom' in room_type:
            bathrooms += 1
        elif 'kitchen' in room_type:
            has_kitchen = True
        elif 'living' in room_type:
            has_living = True
        elif 'garage' in room_type:
            has_garage = True
        elif 'entry' in room_type:
            has_entry = True
        elif room_type not in ['corridor', 'stair']:
            special_rooms.append(room_type)
    
    # Calculate total area
    total_area = 0
    contour = floorplan_data.get('contour', [])
    if contour and len(contour) >= 3:
        # Use contour to calculate building area
        area = 0
        n = len(contour)
        for i in range(n):
            j = (i + 1) % n
            area += contour[i][0] * contour[j][1]
            area -= contour[j][0] * contour[i][1]
        total_area = abs(area) / 2
    
    if total_area == 0:
        total_area = 150.0  # Default area
    
    # Create building envelope
    building_envelope = []
    if contour:
        building_envelope = [Point(x=pt[0], y=pt[1]) for pt in contour]
    
    requirements = UserRequirements(
        total_area=total_area,
        bedrooms=bedrooms,
        bathrooms=bathrooms,
        living_areas=1 if has_living else 1,
        kitchen=has_kitchen,
        garage=has_garage,
        entry=has_entry,
        special_rooms=list(set(special_rooms)),
        building_envelope=building_envelope
    )
    
    print(f"\n📋 Inferred user requirements:")
    print(f"   Total area: {total_area:.1f} square meters")
    print(f"   Bedrooms: {bedrooms}")
    print(f"   Bathrooms: {bathrooms}")
    print(f"   Kitchen: {'Yes' if has_kitchen else 'No'}")
    print(f"   Garage: {'Yes' if has_garage else 'No'}")
    print(f"   Entry: {'Yes' if has_entry else 'No'}")
    if special_rooms:
        print(f"   Special rooms: {', '.join(special_rooms)}")
    
    return requirements

def run_multiagent_generation(requirements: UserRequirements, max_revisions: int = 5):
    """Run multi-agent generation system"""
    try:
        print(f"\n🤖 Starting multi-agent system...")
        print("-" * 40)
        
        # Create workflow
        workflow = create_floorplan_workflow()
        
        # Create initial state
        initial_state = FloorPlanState(
            user_requirements=requirements,
            max_revisions=max_revisions
        )
        
        print("🚀 Starting generation of optimized floorplan...")
        
        # Run workflow
        result = workflow.invoke({"state": initial_state})
        final_state = result.get("state", result) if isinstance(result, dict) else result
        
        print(f"\n✅ Generation complete!")
        print(f"   Number of rooms: {len(final_state.rooms)}")
        print(f"   Revision count: {final_state.revision_count}")
        print(f"   Remaining issues: {len(final_state.critiques)}")
        
        # Show remaining issues
        if final_state.critiques:
            print(f"\n⚠️ Remaining issues:")
            for critique in final_state.critiques:
                print(f"   - [{critique.severity.upper()}] {critique.message}")
        else:
            print(f"\n🎉 No issues found, perfect design!")
        
        return final_state
        
    except Exception as e:
        print(f"❌ Error during generation: {e}")
        import traceback
        traceback.print_exc()
        return None

def export_result_to_json(final_state: FloorPlanState, output_file: str):
    """Export results to JSON file"""
    try:
        # Convert room data to JSON format
        rooms_data = []
        for i, room in enumerate(final_state.rooms):
            # Convert polygon coordinates
            corners = [[p.x, p.y] for p in room.polygon]
            
            room_data = {
                "id": i + 1,
                "type": room.room_type,
                "label": room.room_type.replace('_', ' ').title(),
                "corners": corners
            }
            rooms_data.append(room_data)
        
        # Create building contour
        contour = []
        if final_state.user_requirements.building_envelope:
            contour = [[p.x, p.y] for p in final_state.user_requirements.building_envelope]
        
        # Create output data
        output_data = {
            "rooms": rooms_data,
            "contour": contour,
            "generation_info": {
                "revision_count": final_state.revision_count,
                "remaining_critiques": len(final_state.critiques),
                "adjacency_graph": final_state.adjacency_graph
            }
        }
        
        # Save file
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Results saved to: {output_file}")
        return True
        
    except Exception as e:
        print(f"❌ Error saving file: {e}")
        return False

def main():
    """Main function"""
    print("🏠 Multi-Agent Floorplan Local Generation Test")
    print("=" * 50)
    
    # Check API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ Please set OPENAI_API_KEY in .env file")
        return 1
    
    # Select input file
    json_files = [f for f in os.listdir('.') if f.endswith('.json')]
    
    if not json_files:
        print("❌ No JSON files found in current directory")
        return 1
    
    print("📁 Found the following JSON files:")
    for i, file in enumerate(json_files, 1):
        print(f"   {i}. {file}")
    
    # Use first JSON file or let user choose
    if len(json_files) == 1:
        selected_file = json_files[0]
        print(f"\n📂 Auto-selected: {selected_file}")
    else:
        try:
            choice = int(input(f"\nPlease select file (1-{len(json_files)}): ")) - 1
            if 0 <= choice < len(json_files):
                selected_file = json_files[choice]
            else:
                print("❌ Invalid selection")
                return 1
        except (ValueError, KeyboardInterrupt):
            selected_file = json_files[0]  # Default to first choice
            print(f"Using default file: {selected_file}")
    
    # Load existing floorplan
    existing_data = load_existing_floorplan(selected_file)
    if not existing_data:
        return 1
    
    # Analyze existing floorplan
    analyze_existing_floorplan(existing_data)
    
    # Infer requirements from existing data
    requirements = create_user_requirements_from_existing(existing_data)
    if not requirements:
        print("❌ Unable to infer user requirements")
        return 1
    
    # Run multi-agent generation
    final_state = run_multiagent_generation(requirements, max_revisions=3)
    if not final_state:
        return 1
    
    # Export results
    output_file = f"optimized_{selected_file}"
    if export_result_to_json(final_state, output_file):
        print(f"\n🎯 Optimization complete!")
        print(f"   Original file: {selected_file}")
        print(f"   Optimized file: {output_file}")
        print(f"   Can use floorplan_generator.py to visualize results")
    
    return 0

if __name__ == "__main__":
    import sys
    exit_code = main()
    sys.exit(exit_code)