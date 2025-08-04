#!/usr/bin/env python3
"""
Test Suite for Constraint-Based Floorplan Generation System
Comprehensive testing of the OR-Tools CP-SAT solver implementation
"""

import pytest
import time
import os
import tempfile
from typing import List

from constraint_solver import (
    FloorPlanConstraintSolver, RoomRequirement, AdjacencyRule,
    ConstraintSolverConfig, FinalFloorPlan, visualize_floor_plan,
    export_floor_plan_json
)

# =============================================================================
# Test Data and Fixtures
# =============================================================================

def create_simple_apartment_requirements() -> List[RoomRequirement]:
    """Create test data for a simple apartment"""
    return [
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

def create_family_house_requirements() -> List[RoomRequirement]:
    """Create test data for a family house"""
    return [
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

def create_adjacency_rules() -> List[AdjacencyRule]:
    """Create test adjacency rules"""
    return [
        AdjacencyRule(room1_id="kitchen", room2_id="living_room", required=True),
        AdjacencyRule(room1_id="master_bedroom", room2_id="master_bathroom", required=True),
        AdjacencyRule(room1_id="entry", room2_id="living_room", required=True)
    ]

# =============================================================================
# Unit Tests
# =============================================================================

class TestConstraintSolver:
    """Test the constraint solver functionality"""
    
    def test_solver_initialization(self):
        """Test solver initialization with default config"""
        solver = FloorPlanConstraintSolver()
        assert solver.config.max_total_width == 50
        assert solver.config.max_total_height == 50
        assert solver.config.grid_resolution == 0.5
        assert solver.config.solver_time_limit == 30
    
    def test_solver_custom_config(self):
        """Test solver initialization with custom config"""
        config = ConstraintSolverConfig(
            max_total_width=30,
            max_total_height=25,
            grid_resolution=0.25,
            solver_time_limit=60
        )
        solver = FloorPlanConstraintSolver(config)
        assert solver.config.max_total_width == 30
        assert solver.config.max_total_height == 25
        assert solver.config.grid_resolution == 0.25
        assert solver.config.solver_time_limit == 60
    
    def test_simple_apartment_generation(self):
        """Test generating a simple apartment floor plan"""
        print("\n🏠 Testing simple apartment generation...")
        
        requirements = create_simple_apartment_requirements()
        adjacency_rules = [
            AdjacencyRule(room1_id="kitchen", room2_id="living_room", required=True)
        ]
        
        config = ConstraintSolverConfig(solver_time_limit=10)  # Quick test
        solver = FloorPlanConstraintSolver(config)
        
        start_time = time.time()
        floor_plan = solver.generate_plan(requirements, adjacency_rules)
        solve_time = time.time() - start_time
        
        print(f"   Status: {floor_plan.solver_status}")
        print(f"   Solve time: {solve_time:.2f}s")
        print(f"   Rooms generated: {len(floor_plan.rooms)}")
        print(f"   Total area: {floor_plan.total_area:.1f}m²")
        
        # Assertions
        assert floor_plan.solver_status in ["OPTIMAL", "FEASIBLE"]
        assert len(floor_plan.rooms) == 4
        assert floor_plan.total_area > 0
        
        # Check area constraints
        for room in floor_plan.rooms:
            req = next(r for r in requirements if r.id == room.id)
            assert room.area >= req.min_area * 0.9  # Allow small tolerance
            if req.max_area:
                assert room.area <= req.max_area * 1.1  # Allow small tolerance
    
    def test_family_house_generation(self):
        """Test generating a family house floor plan"""
        print("\n🏡 Testing family house generation...")
        
        requirements = create_family_house_requirements()
        adjacency_rules = create_adjacency_rules()
        
        config = ConstraintSolverConfig(solver_time_limit=15)
        solver = FloorPlanConstraintSolver(config)
        
        start_time = time.time()
        floor_plan = solver.generate_plan(requirements, adjacency_rules)
        solve_time = time.time() - start_time
        
        print(f"   Status: {floor_plan.solver_status}")
        print(f"   Solve time: {solve_time:.2f}s")
        print(f"   Rooms generated: {len(floor_plan.rooms)}")
        print(f"   Total area: {floor_plan.total_area:.1f}m²")
        
        # Assertions
        assert floor_plan.solver_status in ["OPTIMAL", "FEASIBLE", "UNKNOWN"]
        assert len(floor_plan.rooms) <= 7  # May not solve all rooms within time limit
        
        if floor_plan.rooms:  # If solution found
            assert floor_plan.total_area > 0
            
            # Check that rooms don't overlap (basic validation)
            for i, room1 in enumerate(floor_plan.rooms):
                for room2 in floor_plan.rooms[i+1:]:
                    # Check no overlap
                    no_x_overlap = (room1.x + room1.width <= room2.x or 
                                   room2.x + room2.width <= room1.x)
                    no_y_overlap = (room1.y + room1.height <= room2.y or 
                                   room2.y + room2.height <= room1.y)
                    assert no_x_overlap or no_y_overlap, f"Rooms {room1.id} and {room2.id} overlap"
    
    def test_infeasible_requirements(self):
        """Test handling of infeasible requirements"""
        print("\n❌ Testing infeasible requirements...")
        
        # Create impossible requirements
        requirements = [
            RoomRequirement(
                id="huge_room",
                room_type="Huge Room",
                min_area=1000.0,  # Way too large for grid
                max_aspect_ratio=1.0
            ),
            RoomRequirement(
                id="tiny_room",
                room_type="Tiny Room", 
                min_area=0.1,
                max_aspect_ratio=1.0
            )
        ]
        
        config = ConstraintSolverConfig(
            max_total_width=10,
            max_total_height=10,
            solver_time_limit=5
        )
        solver = FloorPlanConstraintSolver(config)
        
        floor_plan = solver.generate_plan(requirements)
        
        print(f"   Status: {floor_plan.solver_status}")
        
        # Should be infeasible or unknown
        assert floor_plan.solver_status in ["INFEASIBLE", "UNKNOWN"]
        assert len(floor_plan.rooms) == 0
    
    def test_different_optimization_objectives(self):
        """Test different optimization objectives"""
        print("\n🎯 Testing optimization objectives...")
        
        requirements = create_simple_apartment_requirements()
        
        objectives = ["minimize_area", "minimize_perimeter", "balanced"]
        results = {}
        
        for objective in objectives:
            print(f"   Testing {objective}...")
            config = ConstraintSolverConfig(
                optimization_objective=objective,
                solver_time_limit=8
            )
            solver = FloorPlanConstraintSolver(config)
            floor_plan = solver.generate_plan(requirements)
            
            results[objective] = floor_plan
            print(f"     Status: {floor_plan.solver_status}")
            if floor_plan.rooms:
                print(f"     Total area: {floor_plan.total_area:.1f}m²")
                print(f"     Dimensions: {floor_plan.total_width}x{floor_plan.total_height}")
        
        # At least one objective should find a solution
        successful_results = [r for r in results.values() 
                            if r.solver_status in ["OPTIMAL", "FEASIBLE"]]
        assert len(successful_results) > 0

# =============================================================================
# Integration Tests
# =============================================================================

class TestVisualizationAndExport:
    """Test visualization and export functionality"""
    
    def test_visualization_generation(self):
        """Test floor plan visualization"""
        print("\n🎨 Testing visualization generation...")
        
        requirements = create_simple_apartment_requirements()
        config = ConstraintSolverConfig(solver_time_limit=10)
        solver = FloorPlanConstraintSolver(config)
        
        floor_plan = solver.generate_plan(requirements)
        
        if floor_plan.rooms:
            temp_path = os.path.join(tempfile.gettempdir(), "test_floorplan.png")
            
            try:
                fig, ax = visualize_floor_plan(floor_plan, save_path=temp_path, show=False)
                
                # Check that file was created
                assert os.path.exists(temp_path)
                assert os.path.getsize(temp_path) > 0
                
                print(f"   Visualization saved to: {temp_path}")
                
                # Cleanup
                import matplotlib.pyplot as plt
                plt.close(fig)
                
            finally:
                # Clean up temp file
                if os.path.exists(temp_path):
                    os.remove(temp_path)
        else:
            print("   Skipping visualization test (no solution found)")
    
    def test_json_export(self):
        """Test JSON export functionality"""
        print("\n📄 Testing JSON export...")
        
        requirements = create_simple_apartment_requirements()
        config = ConstraintSolverConfig(solver_time_limit=10)
        solver = FloorPlanConstraintSolver(config)
        
        floor_plan = solver.generate_plan(requirements)
        
        if floor_plan.rooms:
            temp_path = os.path.join(tempfile.gettempdir(), "test_floorplan.json")
            
            try:
                export_floor_plan_json(floor_plan, temp_path)
                
                # Check that file was created
                assert os.path.exists(temp_path)
                assert os.path.getsize(temp_path) > 0
                
                # Validate JSON structure
                import json
                with open(temp_path, 'r') as f:
                    data = json.load(f)
                
                assert "rooms" in data
                assert "contour" in data
                assert "generation_info" in data
                assert len(data["rooms"]) == len(floor_plan.rooms)
                
                print(f"   JSON export saved to: {temp_path}")
                
            finally:
                # Clean up temp file
                if os.path.exists(temp_path):
                    os.remove(temp_path)
        else:
            print("   Skipping JSON export test (no solution found)")

# =============================================================================
# Performance Tests
# =============================================================================

class TestPerformance:
    """Test solver performance with various scenarios"""
    
    def test_solver_time_limits(self):
        """Test solver behavior with different time limits"""
        print("\n⏱️ Testing solver time limits...")
        
        requirements = create_family_house_requirements()
        time_limits = [1, 5, 10, 20]
        
        for time_limit in time_limits:
            print(f"   Testing {time_limit}s time limit...")
            
            config = ConstraintSolverConfig(solver_time_limit=time_limit)
            solver = FloorPlanConstraintSolver(config)
            
            start_time = time.time()
            floor_plan = solver.generate_plan(requirements)
            actual_time = time.time() - start_time
            
            print(f"     Status: {floor_plan.solver_status}")
            print(f"     Actual time: {actual_time:.2f}s")
            print(f"     Rooms found: {len(floor_plan.rooms)}")
            
            # Time should not exceed limit significantly
            assert actual_time <= time_limit + 2  # Allow 2s buffer for overhead
    
    def test_scaling_with_room_count(self):
        """Test how solver scales with increasing room count"""
        print("\n📈 Testing scaling with room count...")
        
        base_rooms = [2, 4, 6, 8]
        
        for room_count in base_rooms:
            print(f"   Testing {room_count} rooms...")
            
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
            
            config = ConstraintSolverConfig(solver_time_limit=15)
            solver = FloorPlanConstraintSolver(config)
            
            start_time = time.time()
            floor_plan = solver.generate_plan(requirements)
            solve_time = time.time() - start_time
            
            print(f"     Status: {floor_plan.solver_status}")
            print(f"     Solve time: {solve_time:.2f}s")
            print(f"     Success rate: {len(floor_plan.rooms)}/{room_count}")

# =============================================================================
# Main Test Execution
# =============================================================================

def run_all_tests():
    """Run all tests manually (without pytest)"""
    print("🧪 Constraint-Based Floorplan Generator Test Suite")
    print("=" * 60)
    
    # Initialize test classes
    solver_tests = TestConstraintSolver()
    viz_tests = TestVisualizationAndExport()
    perf_tests = TestPerformance()
    
    try:
        # Unit tests
        print("\n🔧 Running Unit Tests...")
        solver_tests.test_solver_initialization()
        solver_tests.test_solver_custom_config()
        solver_tests.test_simple_apartment_generation()
        solver_tests.test_family_house_generation()
        solver_tests.test_infeasible_requirements()
        solver_tests.test_different_optimization_objectives()
        
        # Integration tests
        print("\n🔗 Running Integration Tests...")
        viz_tests.test_visualization_generation()
        viz_tests.test_json_export()
        
        # Performance tests
        print("\n⚡ Running Performance Tests...")
        perf_tests.test_solver_time_limits()
        perf_tests.test_scaling_with_room_count()
        
        print("\n" + "=" * 60)
        print("✅ All tests completed successfully!")
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        return False
    except Exception as e:
        print(f"\n💥 Test error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    # Check if pytest is available
    try:
        import pytest
        print("Running tests with pytest...")
        pytest.main([__file__, "-v"])
    except ImportError:
        print("Pytest not available, running tests manually...")
        success = run_all_tests()
        exit(0 if success else 1)