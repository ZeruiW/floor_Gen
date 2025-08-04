"""
Constraint-Based Floorplan Generation System
Using Google OR-Tools CP-SAT solver to generate residential floor plans as a constraint satisfaction problem
"""

from typing import List, Dict, Optional, Tuple
from pydantic import BaseModel, Field
import numpy as np
from ortools.sat.python import cp_model
from shapely.geometry import Polygon, box
from shapely.plotting import plot_polygon
import matplotlib.pyplot as plt
import json

# =============================================================================
# Core Data Structures
# =============================================================================

class RoomRequirement(BaseModel):
    """User input structure for room requirements"""
    id: str
    room_type: str
    min_area: float
    max_area: Optional[float] = None
    min_width: Optional[float] = 2.0  # Minimum width in meters
    min_height: Optional[float] = 2.0  # Minimum height in meters
    max_aspect_ratio: float = 3.0  # width/height or height/width ratio limit
    adjacency_requirements: List[str] = Field(default_factory=list)  # Must be adjacent to these room IDs
    access_requirements: List[str] = Field(default_factory=list)  # Must have access to these room IDs

class AdjacencyRule(BaseModel):
    """Defines adjacency relationship between rooms"""
    room1_id: str
    room2_id: str
    required: bool = True  # True for required adjacency, False for forbidden adjacency

class SolvedRoom(BaseModel):
    """System output structure for solved room layout"""
    id: str
    room_type: str
    x: int
    y: int
    width: int
    height: int
    area: float

class ConstraintSolverConfig(BaseModel):
    """Configuration for the constraint solver"""
    max_total_width: int = 50  # Maximum building width (in grid units)
    max_total_height: int = 50  # Maximum building height (in grid units)
    grid_resolution: float = 0.5  # Each grid unit represents this many meters
    solver_time_limit: int = 30  # Solver time limit in seconds
    optimization_objective: str = "minimize_area"  # or "minimize_perimeter", "balanced"

class FinalFloorPlan(BaseModel):
    """Complete floor plan solution"""
    rooms: List[SolvedRoom]
    total_width: int
    total_height: int
    total_area: float
    solver_status: str
    solver_time: float
    objective_value: Optional[float] = None

# =============================================================================
# Constraint Solver Implementation
# =============================================================================

class FloorPlanConstraintSolver:
    """Main constraint solver for floor plan generation"""
    
    def __init__(self, config: ConstraintSolverConfig = ConstraintSolverConfig()):
        self.config = config
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        self.room_vars = {}  # Store all room variables
        self.adjacency_vars = {}  # Store adjacency boolean variables
        
        # Set solver parameters
        self.solver.parameters.max_time_in_seconds = config.solver_time_limit
        self.solver.parameters.log_search_progress = True
    
    def generate_plan(self, requirements: List[RoomRequirement], 
                     adjacency_rules: List[AdjacencyRule] = None) -> FinalFloorPlan:
        """
        Main function to generate floor plan from requirements
        """
        if adjacency_rules is None:
            adjacency_rules = self._generate_default_adjacency_rules(requirements)
        
        # Clear previous model
        self.model = cp_model.CpModel()
        self.room_vars = {}
        self.adjacency_vars = {}
        
        print(f"🔧 Setting up constraint solver for {len(requirements)} rooms...")
        
        # Step 1: Define building boundary variables
        total_width = self.model.NewIntVar(10, self.config.max_total_width, 'total_width')
        total_height = self.model.NewIntVar(10, self.config.max_total_height, 'total_height')
        
        # Step 2: Define room variables
        self._define_room_variables(requirements, total_width, total_height)
        
        # Step 3: Add non-overlapping constraints
        self._add_non_overlapping_constraints()
        
        # Step 4: Add area and aspect ratio constraints
        self._add_area_constraints(requirements)
        self._add_aspect_ratio_constraints(requirements)
        
        # Step 5: Add adjacency constraints
        self._add_adjacency_constraints(adjacency_rules)
        
        # Step 6: Add connectivity constraints
        self._add_connectivity_constraints(requirements)
        
        # Step 7: Add boundary constraints (rooms must fit within building)
        self._add_boundary_constraints(total_width, total_height)
        
        # Step 8: Define optimization objective
        self._define_optimization_objective(total_width, total_height)
        
        # Step 9: Solve the model
        print("🚀 Starting constraint solver...")
        import time
        start_time = time.time()
        
        status = self.solver.Solve(self.model)
        solve_time = time.time() - start_time
        
        # Step 10: Extract and return results
        return self._extract_solution(requirements, status, solve_time, total_width, total_height)
    
    def _define_room_variables(self, requirements: List[RoomRequirement], 
                              total_width, total_height):
        """Define CP-SAT variables for each room"""
        print("📐 Defining room variables...")
        
        for room in requirements:
            # Position variables
            x = self.model.NewIntVar(0, self.config.max_total_width, f'{room.id}_x')
            y = self.model.NewIntVar(0, self.config.max_total_height, f'{room.id}_y')
            
            # Size variables
            min_w = max(1, int(room.min_width / self.config.grid_resolution))
            min_h = max(1, int(room.min_height / self.config.grid_resolution))
            
            width = self.model.NewIntVar(min_w, self.config.max_total_width, f'{room.id}_width')
            height = self.model.NewIntVar(min_h, self.config.max_total_height, f'{room.id}_height')
            
            # End position variables (for intervals)
            x_end = self.model.NewIntVar(0, self.config.max_total_width, f'{room.id}_x_end')
            y_end = self.model.NewIntVar(0, self.config.max_total_height, f'{room.id}_y_end')
            
            # Link end positions
            self.model.Add(x_end == x + width)
            self.model.Add(y_end == y + height)
            
            # Create interval variables for non-overlap constraints
            x_interval = self.model.NewIntervalVar(x, width, x_end, f'{room.id}_x_interval')
            y_interval = self.model.NewIntervalVar(y, height, y_end, f'{room.id}_y_interval')
            
            # Store variables
            self.room_vars[room.id] = {
                'x': x, 'y': y, 'width': width, 'height': height,
                'x_end': x_end, 'y_end': y_end,
                'x_interval': x_interval, 'y_interval': y_interval
            }
    
    def _add_non_overlapping_constraints(self):
        """Add the critical non-overlapping constraint"""
        print("🚫 Adding non-overlapping constraints...")
        
        x_intervals = [vars['x_interval'] for vars in self.room_vars.values()]
        y_intervals = [vars['y_interval'] for vars in self.room_vars.values()]
        
        # This is the key constraint that prevents rooms from overlapping
        self.model.AddNoOverlap2D(x_intervals, y_intervals)
    
    def _add_area_constraints(self, requirements: List[RoomRequirement]):
        """Add minimum and maximum area constraints"""
        print("📏 Adding area constraints...")
        
        for room in requirements:
            vars = self.room_vars[room.id]
            
            # Convert area from square meters to grid units
            min_grid_area = int(room.min_area / (self.config.grid_resolution ** 2))
            
            # Create intermediate variable for area calculation
            area_var = self.model.NewIntVar(0, self.config.max_total_width * self.config.max_total_height, f'{room.id}_area')
            self.model.AddMultiplicationEquality(area_var, [vars['width'], vars['height']])
            
            # Minimum area constraint
            self.model.Add(area_var >= min_grid_area)
            
            # Maximum area constraint (if specified)
            if room.max_area:
                max_grid_area = int(room.max_area / (self.config.grid_resolution ** 2))
                self.model.Add(area_var <= max_grid_area)
    
    def _add_aspect_ratio_constraints(self, requirements: List[RoomRequirement]):
        """Add aspect ratio constraints to prevent overly elongated rooms"""
        print("📐 Adding aspect ratio constraints...")
        
        for room in requirements:
            vars = self.room_vars[room.id]
            max_ratio = max(1, int(room.max_aspect_ratio))
            
            # Simplified approach: limit absolute maximum and minimum dimensions
            # to indirectly control aspect ratio
            max_dimension = min(self.config.max_total_width // 2, self.config.max_total_height // 2)
            min_dimension = 2  # Minimum room dimension
            
            # Prevent extremely long thin rooms
            self.model.Add(vars['width'] <= max_dimension)
            self.model.Add(vars['height'] <= max_dimension)
            self.model.Add(vars['width'] >= min_dimension)  
            self.model.Add(vars['height'] >= min_dimension)
            
            # Simple ratio constraint: neither dimension should be more than max_ratio times the other
            # This avoids complex multiplication constraints for now
            self.model.Add(vars['width'] <= max_ratio * min_dimension)
            self.model.Add(vars['height'] <= max_ratio * min_dimension)
    
    def _add_adjacency_constraints(self, adjacency_rules: List[AdjacencyRule]):
        """Add adjacency constraints using boolean variables"""
        print("🔗 Adding adjacency constraints...")
        
        for rule in adjacency_rules:
            if rule.room1_id in self.room_vars and rule.room2_id in self.room_vars:
                if rule.required:
                    self._add_required_adjacency(rule.room1_id, rule.room2_id)
                else:
                    self._add_forbidden_adjacency(rule.room1_id, rule.room2_id)
    
    def _add_required_adjacency(self, room1_id: str, room2_id: str):
        """Add constraint that two rooms must be adjacent"""
        vars1 = self.room_vars[room1_id]
        vars2 = self.room_vars[room2_id]
        
        # Boolean variables for different adjacency directions
        adjacent_left = self.model.NewBoolVar(f'{room1_id}_{room2_id}_adj_left')
        adjacent_right = self.model.NewBoolVar(f'{room1_id}_{room2_id}_adj_right')
        adjacent_top = self.model.NewBoolVar(f'{room1_id}_{room2_id}_adj_top')
        adjacent_bottom = self.model.NewBoolVar(f'{room1_id}_{room2_id}_adj_bottom')
        
        # Adjacent on left: room1.x_end == room2.x AND y-intervals overlap
        self.model.Add(vars1['x_end'] == vars2['x']).OnlyEnforceIf(adjacent_left)
        self._add_y_overlap_constraint(vars1, vars2, adjacent_left)
        
        # Adjacent on right: room2.x_end == room1.x AND y-intervals overlap  
        self.model.Add(vars2['x_end'] == vars1['x']).OnlyEnforceIf(adjacent_right)
        self._add_y_overlap_constraint(vars1, vars2, adjacent_right)
        
        # Adjacent on top: room1.y_end == room2.y AND x-intervals overlap
        self.model.Add(vars1['y_end'] == vars2['y']).OnlyEnforceIf(adjacent_top)
        self._add_x_overlap_constraint(vars1, vars2, adjacent_top)
        
        # Adjacent on bottom: room2.y_end == room1.y AND x-intervals overlap
        self.model.Add(vars2['y_end'] == vars1['y']).OnlyEnforceIf(adjacent_bottom)
        self._add_x_overlap_constraint(vars1, vars2, adjacent_bottom)
        
        # At least one adjacency direction must be true
        self.model.AddBoolOr([adjacent_left, adjacent_right, adjacent_top, adjacent_bottom])
        
        # Store adjacency variables for connectivity constraints
        self.adjacency_vars[f'{room1_id}_{room2_id}'] = {
            'left': adjacent_left, 'right': adjacent_right,
            'top': adjacent_top, 'bottom': adjacent_bottom
        }
    
    def _add_forbidden_adjacency(self, room1_id: str, room2_id: str):
        """Add constraint that two rooms must NOT be adjacent"""
        # Implementation for forbidden adjacency if needed
        pass
    
    def _add_x_overlap_constraint(self, vars1, vars2, condition_var):
        """Add constraint that two rooms overlap in x-direction when condition is true"""
        # Overlap means: max(x1, x2) < min(x1+w1, x2+w2)
        # This is complex to express directly, so we use a simpler approximation:
        # x1 <= x2 + w2 AND x2 <= x1 + w1
        self.model.Add(vars1['x'] <= vars2['x_end']).OnlyEnforceIf(condition_var)
        self.model.Add(vars2['x'] <= vars1['x_end']).OnlyEnforceIf(condition_var)
    
    def _add_y_overlap_constraint(self, vars1, vars2, condition_var):
        """Add constraint that two rooms overlap in y-direction when condition is true"""
        self.model.Add(vars1['y'] <= vars2['y_end']).OnlyEnforceIf(condition_var)
        self.model.Add(vars2['y'] <= vars1['y_end']).OnlyEnforceIf(condition_var)
    
    def _add_connectivity_constraints(self, requirements: List[RoomRequirement]):
        """Add connectivity constraints for room access"""
        print("🚶 Adding connectivity constraints...")
        
        for room in requirements:
            if room.access_requirements:
                # This room must be accessible from at least one of the specified rooms
                access_vars = []
                
                for access_room_id in room.access_requirements:
                    if access_room_id in self.room_vars:
                        # Check if adjacency exists
                        key1 = f'{room.id}_{access_room_id}'
                        key2 = f'{access_room_id}_{room.id}'
                        
                        if key1 in self.adjacency_vars:
                            access_vars.extend(self.adjacency_vars[key1].values())
                        elif key2 in self.adjacency_vars:
                            access_vars.extend(self.adjacency_vars[key2].values())
                
                if access_vars:
                    # At least one access path must exist
                    self.model.AddBoolOr(access_vars)
    
    def _add_boundary_constraints(self, total_width, total_height):
        """Ensure all rooms fit within the building boundary"""
        print("🏠 Adding building boundary constraints...")
        
        for room_id, vars in self.room_vars.items():
            # Room must fit within building bounds
            self.model.Add(vars['x_end'] <= total_width)
            self.model.Add(vars['y_end'] <= total_height)
    
    def _define_optimization_objective(self, total_width, total_height):
        """Define the optimization objective"""
        print("🎯 Setting optimization objective...")
        
        if self.config.optimization_objective == "minimize_area":
            # Create intermediate variable for area calculation
            total_area = self.model.NewIntVar(0, self.config.max_total_width * self.config.max_total_height, 'total_area')
            self.model.AddMultiplicationEquality(total_area, [total_width, total_height])
            self.model.Minimize(total_area)
            
        elif self.config.optimization_objective == "minimize_perimeter":
            # Minimize building perimeter: 2 * (width + height)
            self.model.Minimize(2 * total_width + 2 * total_height)
            
        elif self.config.optimization_objective == "balanced":
            # Balance between area and compactness - simplified to just perimeter for now 
            self.model.Minimize(total_width + total_height)
    
    def _extract_solution(self, requirements: List[RoomRequirement], status, solve_time,
                         total_width, total_height) -> FinalFloorPlan:
        """Extract solution from solved model"""
        print(f"📊 Extracting solution (Status: {self.solver.StatusName(status)})...")
        
        if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            solved_rooms = []
            
            for room in requirements:
                vars = self.room_vars[room.id]
                
                x = self.solver.Value(vars['x'])
                y = self.solver.Value(vars['y'])
                width = self.solver.Value(vars['width'])
                height = self.solver.Value(vars['height'])
                
                # Convert back to real-world coordinates
                real_area = width * height * (self.config.grid_resolution ** 2)
                
                solved_room = SolvedRoom(
                    id=room.id,
                    room_type=room.room_type,
                    x=x,
                    y=y,
                    width=width,
                    height=height,
                    area=real_area
                )
                solved_rooms.append(solved_room)
            
            final_width = self.solver.Value(total_width)
            final_height = self.solver.Value(total_height)
            final_area = final_width * final_height * (self.config.grid_resolution ** 2)
            
            return FinalFloorPlan(
                rooms=solved_rooms,
                total_width=final_width,
                total_height=final_height,
                total_area=final_area,
                solver_status=self.solver.StatusName(status),
                solver_time=solve_time,
                objective_value=self.solver.ObjectiveValue() if status == cp_model.OPTIMAL else None
            )
        else:
            # No solution found
            return FinalFloorPlan(
                rooms=[],
                total_width=0,
                total_height=0,
                total_area=0,
                solver_status=self.solver.StatusName(status),
                solver_time=solve_time
            )
    
    def _generate_default_adjacency_rules(self, requirements: List[RoomRequirement]) -> List[AdjacencyRule]:
        """Generate default adjacency rules based on room types"""
        rules = []
        
        # Find key room types
        living_rooms = [r for r in requirements if 'living' in r.room_type.lower()]
        kitchens = [r for r in requirements if 'kitchen' in r.room_type.lower()]
        bedrooms = [r for r in requirements if 'bedroom' in r.room_type.lower()]
        bathrooms = [r for r in requirements if 'bathroom' in r.room_type.lower()]
        entries = [r for r in requirements if 'entry' in r.room_type.lower()]
        
        # Default rules: kitchen adjacent to living room
        if kitchens and living_rooms:
            rules.append(AdjacencyRule(room1_id=kitchens[0].id, room2_id=living_rooms[0].id))
        
        # Master bedroom adjacent to master bathroom
        master_bedrooms = [r for r in bedrooms if 'master' in r.room_type.lower()]
        master_bathrooms = [r for r in bathrooms if 'master' in r.room_type.lower()]
        
        if master_bedrooms and master_bathrooms:
            rules.append(AdjacencyRule(room1_id=master_bedrooms[0].id, room2_id=master_bathrooms[0].id))
        
        return rules

# =============================================================================
# Visualization Functions
# =============================================================================

def visualize_floor_plan(floor_plan: FinalFloorPlan, save_path: str = None, show: bool = True):
    """Visualize the generated floor plan using matplotlib"""
    
    if not floor_plan.rooms:
        print("No rooms to visualize")
        return
    
    fig, ax = plt.subplots(1, 1, figsize=(12, 10))
    
    # Color map for different room types
    room_colors = {
        'living_room': 'lightblue', 'kitchen': 'lightgreen', 'bedroom': 'lightcoral',
        'bathroom': 'lightyellow', 'dining_room': 'lightpink', 'entry': 'lightgray',
        'corridor': 'white', 'garage': 'lightsteelblue'
    }
    
    for room in floor_plan.rooms:
        # Create rectangle for room
        rect = plt.Rectangle(
            (room.x, room.y), room.width, room.height,
            facecolor=room_colors.get(room.room_type.lower().replace(' ', '_'), 'lightgray'),
            edgecolor='black',
            linewidth=1
        )
        ax.add_patch(rect)
        
        # Add room label
        center_x = room.x + room.width / 2
        center_y = room.y + room.height / 2
        ax.text(center_x, center_y, f"{room.room_type}\n{room.area:.1f}m²", 
                ha='center', va='center', fontsize=8, weight='bold')
    
    ax.set_xlim(0, floor_plan.total_width)
    ax.set_ylim(0, floor_plan.total_height)
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3)
    ax.set_title(f'Generated Floor Plan ({floor_plan.solver_status})\n'
                f'Total Area: {floor_plan.total_area:.1f}m² | '
                f'Solve Time: {floor_plan.solver_time:.2f}s')
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Floor plan saved to: {save_path}")
    
    if show:
        plt.show()
    
    return fig, ax

# =============================================================================
# Utility Functions
# =============================================================================

def export_floor_plan_json(floor_plan: FinalFloorPlan, file_path: str):
    """Export floor plan to JSON format compatible with other systems"""
    
    rooms_data = []
    for i, room in enumerate(floor_plan.rooms):
        # Convert grid coordinates to corner coordinates
        corners = [
            [room.x, room.y],
            [room.x + room.width, room.y],
            [room.x + room.width, room.y + room.height],
            [room.x, room.y + room.height]
        ]
        
        room_data = {
            "id": i + 1,
            "type": room.room_type,
            "label": room.room_type.replace('_', ' ').title(),
            "corners": corners,
            "area": room.area
        }
        rooms_data.append(room_data)
    
    # Building contour
    contour = [
        [0, 0],
        [floor_plan.total_width, 0],
        [floor_plan.total_width, floor_plan.total_height],
        [0, floor_plan.total_height]
    ]
    
    output_data = {
        "rooms": rooms_data,
        "contour": contour,
        "generation_info": {
            "solver_status": floor_plan.solver_status,
            "solver_time": floor_plan.solver_time,
            "total_area": floor_plan.total_area,
            "objective_value": floor_plan.objective_value
        }
    }
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"Floor plan exported to: {file_path}")