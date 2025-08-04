#!/usr/bin/env python3
"""
Test the multi-agent system without requiring API keys
Uses a mock LLM to demonstrate the workflow
"""

import json
import sys
import os
from typing import List, Dict, Any
from dataclasses import dataclass

# Add parent directory to path to access multiagent module
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from multiagent import (
    FloorPlanState, 
    UserRequirements, 
    Point,
    Room,
    Critique,
    ArchitectAgent,
    LayoutAgent,
    CirculationAgent,
    CritiqueAgent
)

class MockLLM:
    """Mock LLM for testing without API keys"""
    
    def invoke(self, messages):
        """Mock LLM response"""
        message_content = messages[0].content if messages else ""
        
        # Generate a simple adjacency graph based on requirements
        if "adjacency graph" in message_content.lower():
            # Extract requirements from the prompt
            adjacency_response = {
                "Entry": ["Living Room"],
                "Living Room": ["Entry", "Kitchen", "Dining Room"],
                "Kitchen": ["Living Room", "Dining Room"],
                "Dining Room": ["Kitchen", "Living Room"],
                "Master Bedroom": ["Master Bathroom"],
                "Master Bathroom": ["Master Bedroom"],
                "Bedroom 2": [],
                "Bathroom 2": []
            }
            
            return MockResponse(json.dumps(adjacency_response))
        
        return MockResponse("Mock response")

@dataclass
class MockResponse:
    content: str

def test_individual_agents():
    """Test each agent individually"""
    print("🧪 Testing Individual Agents")
    print("=" * 40)
    
    # Create mock LLM
    mock_llm = MockLLM()
    
    # Test requirements
    requirements = UserRequirements(
        total_area=120.0,
        bedrooms=2,
        bathrooms=2,
        living_areas=1,
        kitchen=True,
        garage=False,
        entry=True,
        special_rooms=[]
    )
    
    # Create initial state
    state = FloorPlanState(
        user_requirements=requirements,
        max_revisions=3
    )
    
    print("📋 Initial requirements:")
    print(f"   - Total area: {requirements.total_area} sq m")
    print(f"   - Bedrooms: {requirements.bedrooms}")
    print(f"   - Bathrooms: {requirements.bathrooms}")
    print(f"   - Kitchen: {requirements.kitchen}")
    print(f"   - Entry: {requirements.entry}")
    
    # Test Architect Agent
    print("\n🏗️ Testing Architect Agent...")
    architect = ArchitectAgent(mock_llm)
    state = architect.process(state)
    
    if state.adjacency_graph:
        print("✅ Adjacency graph created:")
        for room, connections in state.adjacency_graph.items():
            print(f"   {room} -> {connections}")
    else:
        print("❌ Failed to create adjacency graph")
        return False
    
    # Test Layout Agent
    print("\n📐 Testing Layout Agent...")
    layout_agent = LayoutAgent(mock_llm)
    state = layout_agent.process(state)
    
    if state.rooms:
        print(f"✅ Layout created with {len(state.rooms)} rooms:")
        for room in state.rooms:
            area = room.calculate_area()
            print(f"   {room.room_type}: {area:.1f} sq m ({len(room.polygon)} vertices)")
    else:
        print("❌ Failed to create room layout")
        return False
    
    # Test Circulation Agent
    print("\n🚶 Testing Circulation Agent...")
    circulation_agent = CirculationAgent()
    original_critique_count = len(state.critiques)
    state = circulation_agent.process(state)
    
    new_critiques = len(state.critiques) - original_critique_count
    print(f"✅ Circulation analysis complete, found {new_critiques} circulation issues")
    
    # Test Critique Agent
    print("\n🔍 Testing Critique Agent...")
    critique_agent = CritiqueAgent()
    original_critique_count = len(state.critiques)
    state = critique_agent.process(state)
    
    new_critiques = len(state.critiques) - original_critique_count
    print(f"✅ Geometric analysis complete, found {new_critiques} geometric issues")
    
    # Show all critiques
    if state.critiques:
        print(f"\n⚠️ Total issues found: {len(state.critiques)}")
        for i, critique in enumerate(state.critiques, 1):
            print(f"   {i}. [{critique.severity.upper()}] {critique.message}")
    else:
        print("\n🎉 No issues found!")
    
    return True

def test_simple_workflow():
    """Test the complete workflow with mock data"""
    print("\n🤖 Testing Complete Workflow")
    print("=" * 40)
    
    # Create test requirements
    requirements = UserRequirements(
        total_area=100.0,
        bedrooms=2,
        bathrooms=1,
        living_areas=1,
        kitchen=True,
        garage=False,
        entry=True,
        special_rooms=[]
    )
    
    initial_state = FloorPlanState(
        user_requirements=requirements,
        max_revisions=2
    )
    
    # Mock LLM
    mock_llm = MockLLM()
    
    # Simulate the workflow steps
    print("🚀 Starting workflow simulation...")
    
    # Step 1: Architect
    print("\n1️⃣ Architect Agent...")
    architect = ArchitectAgent(mock_llm)
    state = architect.process(initial_state)
    print(f"   Created adjacency graph with {len(state.adjacency_graph or {})} rooms")
    
    # Step 2: Layout (first iteration)
    print("\n2️⃣ Layout Agent (initial)...")
    layout_agent = LayoutAgent(mock_llm)
    state = layout_agent.process(state)
    print(f"   Generated {len(state.rooms)} room layouts")
    
    # Step 3: Circulation analysis
    print("\n3️⃣ Circulation Agent...")
    circulation_agent = CirculationAgent()
    state = circulation_agent.process(state)
    circulation_issues = len([c for c in state.critiques if "INACCESSIBLE" in c.code or "CIRCULATION" in c.code])
    print(f"   Found {circulation_issues} circulation issues")
    
    # Step 4: Critique analysis
    print("\n4️⃣ Critique Agent...")
    critique_agent = CritiqueAgent()
    state = critique_agent.process(state)
    geometric_issues = len([c for c in state.critiques if c.code in ["COMPLEX_SHAPE", "WASTED_SPACE", "ROOM_OVERLAP"]])
    print(f"   Found {geometric_issues} geometric issues")
    
    # Step 5: Revision if needed
    total_high_issues = len([c for c in state.critiques if c.severity == "high"])
    if total_high_issues > 0 and state.revision_count < state.max_revisions:
        print(f"\n🔄 Revision needed ({total_high_issues} high severity issues)")
        print("5️⃣ Layout Agent (revision)...")
        state = layout_agent.process(state)
        print(f"   Revision {state.revision_count} completed")
        
        # Re-analyze after revision
        state = circulation_agent.process(state)
        state = critique_agent.process(state)
    
    # Final results
    print(f"\n📊 Final Results:")
    print(f"   Rooms generated: {len(state.rooms)}")
    print(f"   Total revisions: {state.revision_count}")
    print(f"   Remaining issues: {len(state.critiques)}")
    print(f"   High severity issues: {len([c for c in state.critiques if c.severity == 'high'])}")
    
    # Calculate total area
    total_area = sum(room.calculate_area() for room in state.rooms)
    print(f"   Total room area: {total_area:.1f} sq m")
    print(f"   Target area: {requirements.total_area} sq m")
    print(f"   Area efficiency: {(total_area/requirements.total_area)*100:.1f}%")
    
    return state

def export_test_result(state: FloorPlanState, filename: str):
    """Export test results to JSON"""
    try:
        rooms_data = []
        for i, room in enumerate(state.rooms):
            corners = [[p.x, p.y] for p in room.polygon]
            room_data = {
                "id": i + 1,
                "type": room.room_type,
                "label": room.room_type.replace('_', ' ').title(),
                "corners": corners,
                "area": room.calculate_area()
            }
            rooms_data.append(room_data)
        
        # Building envelope
        contour = []
        if state.user_requirements.building_envelope:
            contour = [[p.x, p.y] for p in state.user_requirements.building_envelope]
        
        output_data = {
            "rooms": rooms_data,
            "contour": contour,
            "generation_info": {
                "revision_count": state.revision_count,
                "remaining_critiques": len(state.critiques),
                "adjacency_graph": state.adjacency_graph,
                "critiques": [
                    {
                        "code": c.code,
                        "message": c.message,
                        "severity": c.severity,
                        "offending_rooms": c.offending_room_ids
                    } for c in state.critiques
                ]
            }
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Test results saved to: {filename}")
        return True
        
    except Exception as e:
        print(f"❌ Error saving results: {e}")
        return False

def main():
    """Main test function"""
    print("🏠 Multi-Agent Floorplan Generation - API-Free Test")
    print("=" * 60)
    
    print("This test demonstrates the multi-agent system without requiring API keys.")
    print("It uses mock LLM responses to show the complete workflow.\n")
    
    # Test individual agents
    success = test_individual_agents()
    if not success:
        print("❌ Individual agent tests failed")
        return 1
    
    # Test complete workflow
    final_state = test_simple_workflow()
    if not final_state:
        print("❌ Workflow test failed")
        return 1
    
    # Export results
    export_test_result(final_state, "test_multiagent_result.json")
    
    print("\n" + "=" * 60)
    print("🎉 All tests completed successfully!")
    print("\nNext steps:")
    print("1. Set up OPENAI_API_KEY in .env file for full functionality")
    print("2. Run 'python run_multiagent.py server' to start the API server")
    print("3. Run 'python test_api.py' to test the full API")
    print("4. Use the visualization tools to see the generated floor plans")
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)