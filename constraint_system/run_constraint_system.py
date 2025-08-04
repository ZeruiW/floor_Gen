#!/usr/bin/env python3
"""
Runner script for the Constraint-Based Floorplan Generation System
Convenient script to run tests, start server, or generate example floor plans
"""

import os
import sys
import argparse
import time
from typing import List

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from constraint_solver import (
    FloorPlanConstraintSolver, RoomRequirement, AdjacencyRule,
    ConstraintSolverConfig, visualize_floor_plan, export_floor_plan_json
)

def check_dependencies():
    """Check if required dependencies are installed"""
    required_packages = [
        'ortools',
        'pydantic', 
        'shapely',
        'matplotlib',
        'fastapi',
        'uvicorn'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\n💡 Install with: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies installed")
    return True

def run_tests():
    """Run the test suite"""
    print("🧪 Running Constraint Solver Test Suite")
    print("=" * 50)
    
    try:
        from test_constraint_solver import run_all_tests
        success = run_all_tests()
        return success
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return False

def start_server():
    """Start the FastAPI development server"""
    print("🚀 Starting Constraint-Based Floorplan Generator API Server")
    print("=" * 60)
    
    try:
        import uvicorn
        from api_server import app
        
        print("📍 Server will be available at:")
        print("   🌐 API: http://localhost:8000")
        print("   📚 Docs: http://localhost:8000/docs") 
        print("   📖 ReDoc: http://localhost:8000/redoc")
        print("\n🛑 Press Ctrl+C to stop the server")
        print("-" * 50)
        
        uvicorn.run(
            "api_server:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
        
    except KeyboardInterrupt:
        print("\n👋 Server stopped")
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        return False
    
    return True

def generate_example(example_type: str = "apartment"):
    """Generate an example floor plan"""
    print(f"🏠 Generating {example_type} floor plan example")
    print("=" * 50)
    
    # Define example requirements
    if example_type == "apartment":
        requirements = [
            RoomRequirement(
                id="living_room",
                room_type="Living Room",
                min_area=20.0,
                max_area=35.0,
                max_aspect_ratio=2.0
            ),
            RoomRequirement(
                id="bedroom",
                room_type="Bedroom", 
                min_area=12.0,
                max_area=20.0,
                max_aspect_ratio=2.0
            ),
            RoomRequirement(
                id="kitchen",
                room_type="Kitchen",
                min_area=8.0,
                max_area=15.0,
                max_aspect_ratio=3.0
            ),
            RoomRequirement(
                id="bathroom",
                room_type="Bathroom",
                min_area=4.0,
                max_area=8.0,
                max_aspect_ratio=2.0
            )
        ]
        
        adjacency_rules = [
            AdjacencyRule(room1_id="kitchen", room2_id="living_room", required=True)
        ]
        
    elif example_type == "house":
        requirements = [
            RoomRequirement(
                id="living_room",
                room_type="Living Room",
                min_area=25.0,
                max_area=40.0,
                max_aspect_ratio=2.0
            ),
            RoomRequirement(
                id="kitchen",
                room_type="Kitchen",
                min_area=12.0,
                max_area=20.0,
                max_aspect_ratio=2.5
            ),
            RoomRequirement(
                id="master_bedroom",
                room_type="Master Bedroom",
                min_area=16.0,
                max_area=25.0,
                max_aspect_ratio=2.0
            ),
            RoomRequirement(
                id="bedroom_2",
                room_type="Bedroom 2",
                min_area=10.0,
                max_area=16.0,
                max_aspect_ratio=2.0
            ),
            RoomRequirement(
                id="master_bathroom",
                room_type="Master Bathroom",
                min_area=6.0,
                max_area=10.0,
                max_aspect_ratio=2.0
            ),
            RoomRequirement(
                id="bathroom_2",
                room_type="Bathroom 2",
                min_area=4.0,
                max_area=7.0,
                max_aspect_ratio=2.0
            ),
            RoomRequirement(
                id="entry",
                room_type="Entry",
                min_area=3.0,
                max_area=8.0,
                max_aspect_ratio=3.0
            )
        ]
        
        adjacency_rules = [
            AdjacencyRule(room1_id="kitchen", room2_id="living_room", required=True),
            AdjacencyRule(room1_id="master_bedroom", room2_id="master_bathroom", required=True),
            AdjacencyRule(room1_id="entry", room2_id="living_room", required=True)
        ]
    
    else:
        print(f"❌ Unknown example type: {example_type}")
        return False
    
    # Configure solver with more relaxed parameters
    config = ConstraintSolverConfig(
        max_total_width=40,
        max_total_height=40,
        grid_resolution=1.0,  # 1 meter per grid unit for simplicity
        solver_time_limit=30,
        optimization_objective="minimize_perimeter"  # Simpler objective
    )
    
    # Generate floor plan
    print(f"🔧 Setting up constraint solver...")
    print(f"   Rooms: {len(requirements)}")
    print(f"   Adjacency rules: {len(adjacency_rules)}")
    print(f"   Time limit: {config.solver_time_limit}s")
    
    solver = FloorPlanConstraintSolver(config)
    
    print("🚀 Starting constraint solving...")
    start_time = time.time()
    
    floor_plan = solver.generate_plan(requirements, adjacency_rules)
    
    solve_time = time.time() - start_time
    
    # Display results
    print(f"\n📊 Results:")
    print(f"   Status: {floor_plan.solver_status}")
    print(f"   Solve time: {solve_time:.2f}s")
    print(f"   Rooms generated: {len(floor_plan.rooms)}")
    
    if floor_plan.rooms:
        print(f"   Total area: {floor_plan.total_area:.1f}m²")
        print(f"   Building dimensions: {floor_plan.total_width}x{floor_plan.total_height} grid units")
        
        print(f"\n🏠 Room Details:")
        for room in floor_plan.rooms:
            print(f"   - {room.room_type}: {room.area:.1f}m² at ({room.x},{room.y}) size {room.width}x{room.height}")
        
        # Generate visualization
        output_prefix = f"{example_type}_floorplan"
        
        try:
            print(f"\n🎨 Generating visualization...")
            fig, ax = visualize_floor_plan(
                floor_plan, 
                save_path=f"{output_prefix}.png", 
                show=False
            )
            import matplotlib.pyplot as plt
            plt.close(fig)
            print(f"   Saved: {output_prefix}.png")
        except Exception as e:
            print(f"   ⚠️ Visualization failed: {e}")
        
        # Export JSON
        try:
            print(f"📄 Exporting JSON...")
            export_floor_plan_json(floor_plan, f"{output_prefix}.json")
            print(f"   Saved: {output_prefix}.json")
        except Exception as e:
            print(f"   ⚠️ JSON export failed: {e}")
            
        print(f"\n✅ {example_type.title()} floor plan generated successfully!")
        
    else:
        print(f"\n❌ No solution found within time limit")
        print("💡 Try increasing solver_time_limit or relaxing constraints")
    
    return len(floor_plan.rooms) > 0

def run_benchmark():
    """Run performance benchmarks"""
    print("⚡ Running Constraint Solver Benchmarks")
    print("=" * 50)
    
    test_cases = [
        ("Small Apartment", 4, 10),
        ("Medium House", 6, 20),
        ("Large House", 8, 30)
    ]
    
    results = []
    
    for name, room_count, time_limit in test_cases:
        print(f"\n🔬 Testing {name} ({room_count} rooms, {time_limit}s limit)...")
        
        # Generate requirements
        requirements = []
        for i in range(room_count):
            requirements.append(
                RoomRequirement(
                    id=f"room_{i+1}",
                    room_type=f"Room {i+1}",
                    min_area=8.0 + i * 2,
                    max_area=15.0 + i * 3,
                    max_aspect_ratio=2.0
                )
            )
        
        config = ConstraintSolverConfig(solver_time_limit=time_limit)
        solver = FloorPlanConstraintSolver(config)
        
        start_time = time.time()
        floor_plan = solver.generate_plan(requirements)
        actual_time = time.time() - start_time
        
        success_rate = len(floor_plan.rooms) / room_count
        
        result = {
            'name': name,
            'room_count': room_count,
            'time_limit': time_limit,
            'actual_time': actual_time,
            'status': floor_plan.solver_status,
            'rooms_solved': len(floor_plan.rooms),
            'success_rate': success_rate,
            'total_area': floor_plan.total_area if floor_plan.rooms else 0
        }
        
        results.append(result)
        
        print(f"   Status: {result['status']}")
        print(f"   Time: {result['actual_time']:.2f}s")
        print(f"   Success: {result['rooms_solved']}/{result['room_count']} ({result['success_rate']:.1%})")
        if result['total_area'] > 0:
            print(f"   Area: {result['total_area']:.1f}m²")
    
    # Summary
    print(f"\n📈 Benchmark Summary:")
    print(f"{'Test Case':<15} {'Rooms':<6} {'Time':<8} {'Success':<10} {'Status':<10}")
    print("-" * 55)
    
    for result in results:
        print(f"{result['name']:<15} {result['room_count']:<6} "
              f"{result['actual_time']:<8.2f} {result['success_rate']:<10.1%} "
              f"{result['status']:<10}")
    
    return True

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Constraint-Based Floorplan Generation System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_constraint_system.py test              # Run test suite
  python run_constraint_system.py server            # Start API server
  python run_constraint_system.py example apartment # Generate apartment
  python run_constraint_system.py example house     # Generate house
  python run_constraint_system.py benchmark         # Run benchmarks
        """
    )
    
    parser.add_argument(
        'command',
        choices=['test', 'server', 'example', 'benchmark', 'check'],
        help='Command to execute'
    )
    
    parser.add_argument(
        'subcommand',
        nargs='?',
        help='Subcommand (e.g., apartment, house for example command)'
    )
    
    args = parser.parse_args()
    
    print("🏠 Constraint-Based Floorplan Generation System")
    print("=" * 50)
    
    # Check dependencies first
    if not check_dependencies():
        return 1
    
    success = False
    
    if args.command == 'check':
        print("✅ System check completed successfully!")
        success = True
        
    elif args.command == 'test':
        success = run_tests()
        
    elif args.command == 'server':
        success = start_server()
        
    elif args.command == 'example':
        example_type = args.subcommand or 'apartment'
        if example_type not in ['apartment', 'house']:
            print(f"❌ Unknown example type: {example_type}")
            print("💡 Available types: apartment, house")
            return 1
        success = generate_example(example_type)
        
    elif args.command == 'benchmark':
        success = run_benchmark()
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())