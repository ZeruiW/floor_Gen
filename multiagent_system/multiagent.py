"""
Multi-Agent Floorplan Generation System
Building a multi-agent collaborative system using LangGraph framework for residential floorplan generation
"""

from pydantic import BaseModel
from typing import List, Tuple, Dict, Optional, Any
import json
import math
import random
from dataclasses import dataclass
from enum import Enum

# Third-party imports
import networkx as nx
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

# Environment variables
import os
from dotenv import load_dotenv

# LangGraph and LangChain imports
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_openai import ChatOpenAI
# from langchain_google_genai import ChatGoogleGenerativeAI

# Load environment variables
load_dotenv()

# Define workflow state for LangGraph
from typing import TypedDict

class WorkflowState(TypedDict):
    state: "FloorPlanState"

# FastAPI imports
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import uvicorn

# =============================================================================
# Core Data Structures
# =============================================================================

class Point(BaseModel):
    """Point on a 2D plane"""
    x: float
    y: float
    
    def to_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)

class Room(BaseModel):
    """Room definition"""
    id: str
    room_type: str
    polygon: List[Point]  # List of vertices defining room geometry
    connections: List[str] = []  # IDs of other rooms connected to this room
    area: Optional[float] = None
    
    def get_shapely_polygon(self) -> Polygon:
        """Convert to Shapely polygon"""
        coords = [p.to_tuple() for p in self.polygon]
        if len(coords) < 3:
            return Polygon()
        return Polygon(coords)
    
    def calculate_area(self) -> float:
        """Calculate room area"""
        if not self.area:
            poly = self.get_shapely_polygon()
            self.area = poly.area
        return self.area or 0.0

class Critique(BaseModel):
    """Design critique/issue"""
    code: str  # e.g. "INACCESSIBLE_ROOM", "WASTED_SPACE"
    message: str
    offending_room_ids: List[str]
    severity: str = "medium"  # high, medium, low

class UserRequirements(BaseModel):
    """User requirements"""
    total_area: float = 150.0  # Total area
    bedrooms: int = 3
    bathrooms: int = 2
    living_areas: int = 1
    kitchen: bool = True
    garage: bool = False
    entry: bool = True
    special_rooms: List[str] = []  # e.g. ["study", "laundry"]
    building_envelope: List[Point] = []  # Building envelope

class FloorPlanState(BaseModel):
    """Graph node containing entire design state, passed between agents"""
    user_requirements: UserRequirements
    adjacency_graph: Optional[Dict[str, List[str]]] = None
    rooms: List[Room] = []
    critiques: List[Critique] = []
    revision_count: int = 0
    max_revisions: int = 10
    is_complete: bool = False

# =============================================================================
# Agent Implementations
# =============================================================================

class ArchitectAgent:
    """Architect Agent - converts user requirements to adjacency graph"""
    
    def __init__(self, llm):
        self.llm = llm
    
    def process(self, state: FloorPlanState) -> FloorPlanState:
        """Convert user requirements to room adjacency graph"""
        
        # If adjacency graph already exists, return directly
        if state.adjacency_graph:
            return state
        
        requirements = state.user_requirements
        
        # Build prompt
        prompt = f"""
        As a professional architect, design a room adjacency graph based on the following user requirements.

        User Requirements:
        - Bedrooms: {requirements.bedrooms}
        - Bathrooms: {requirements.bathrooms}
        - Living areas: {requirements.living_areas}
        - Kitchen: {'Yes' if requirements.kitchen else 'No'}
        - Garage: {'Yes' if requirements.garage else 'No'}
        - Entry: {'Yes' if requirements.entry else 'No'}
        - Special rooms: {requirements.special_rooms}
        - Total area: {requirements.total_area} square meters

        Return a JSON adjacency graph in this format:
        {{
            "Kitchen": ["Dining Room", "Living Room"],
            "Master Bedroom": ["Master Bathroom"],
            "Living Room": ["Kitchen", "Dining Room", "Entry"],
            "Entry": ["Living Room"]
        }}

        Design principles:
        1. Kitchen should be adjacent to dining and living areas
        2. Master bedroom should be adjacent to master bathroom
        3. Entry should connect to public areas
        4. Bathrooms should not be passage rooms
        5. Bedrooms should be relatively private
        
        Return only JSON, no other text.
        """

        try:
            response = self.llm.invoke([HumanMessage(content=prompt)])
            adjacency_text = response.content.strip()
            
            # Parse JSON
            if adjacency_text.startswith('```json'):
                adjacency_text = adjacency_text.split('```json')[1].split('```')[0]
            elif adjacency_text.startswith('```'):
                adjacency_text = adjacency_text.split('```')[1].split('```')[0]
            
            adjacency_graph = json.loads(adjacency_text)
            
            # Update state
            state.adjacency_graph = adjacency_graph
            
        except Exception as e:
            print(f"Architect Agent error: {e}")
            # Generate default adjacency graph
            state.adjacency_graph = self._generate_default_adjacency(requirements)
        
        return state
    
    def _generate_default_adjacency(self, req: UserRequirements) -> Dict[str, List[str]]:
        """Generate default adjacency graph"""
        adjacency = {}
        
        if req.entry:
            adjacency["Entry"] = ["Living Room"]
        
        if req.living_areas > 0:
            adjacency["Living Room"] = ["Entry", "Kitchen", "Dining Room"]
        
        if req.kitchen:
            adjacency["Kitchen"] = ["Living Room", "Dining Room"]
            adjacency["Dining Room"] = ["Kitchen", "Living Room"]
        
        # Add bedrooms
        for i in range(req.bedrooms):
            if i == 0:
                room_name = "Master Bedroom"
            else:
                room_name = f"Bedroom {i+1}"
            adjacency[room_name] = []
        
        # Add bathrooms
        for i in range(req.bathrooms):
            if i == 0:
                bathroom_name = "Master Bathroom"
                if "Master Bedroom" in adjacency:
                    adjacency["Master Bedroom"].append(bathroom_name)
                    adjacency[bathroom_name] = ["Master Bedroom"]
            else:
                bathroom_name = f"Bathroom {i+1}"
                adjacency[bathroom_name] = []
        
        return adjacency

class LayoutAgent:
    """Layout Agent - converts adjacency graph to specific room geometric layout"""
    
    def __init__(self, llm):
        self.llm = llm
    
    def process(self, state: FloorPlanState) -> FloorPlanState:
        """Generate or revise room layout based on adjacency graph and critiques"""
        
        if not state.adjacency_graph:
            return state
        
        # Build building envelope
        if not state.user_requirements.building_envelope:
            # Use default rectangular boundary
            total_area = state.user_requirements.total_area
            aspect_ratio = 1.3  # aspect ratio
            width = math.sqrt(total_area * aspect_ratio)
            height = total_area / width
            
            envelope = [
                Point(x=0, y=0),
                Point(x=width, y=0), 
                Point(x=width, y=height),
                Point(x=0, y=height)
            ]
            state.user_requirements.building_envelope = envelope
        
        # If revision, build revision prompt
        revision_prompt = ""
        if state.critiques:
            critique_text = "\n".join([f"- {c.message}" for c in state.critiques])
            revision_prompt = f"\n\nIssues to revise:\n{critique_text}\nPlease improve layout based on these issues."
        
        # Generate layout
        try:
            rooms = self._generate_layout_geometric(state)
            state.rooms = rooms
            
            # Clear processed critiques
            if state.critiques:
                state.critiques = []
                state.revision_count += 1
                
        except Exception as e:
            print(f"Layout Agent error: {e}")
            # Generate simple default layout
            state.rooms = self._generate_simple_layout(state)
        
        return state
    
    def _generate_layout_geometric(self, state: FloorPlanState) -> List[Room]:
        """Generate room layout using geometric approach"""
        rooms = []
        adjacency = state.adjacency_graph
        envelope_points = state.user_requirements.building_envelope
        
        # Create building boundary polygon
        envelope_coords = [p.to_tuple() for p in envelope_points]
        building_polygon = Polygon(envelope_coords)
        building_bounds = building_polygon.bounds
        building_width = building_bounds[2] - building_bounds[0]
        building_height = building_bounds[3] - building_bounds[1]
        
        # Estimate area for each room
        room_areas = self._estimate_room_areas(adjacency, state.user_requirements.total_area)
        
        # Simple grid layout strategy
        grid_cols = 3
        grid_rows = math.ceil(len(adjacency) / grid_cols)
        cell_width = building_width / grid_cols
        cell_height = building_height / grid_rows
        
        room_id = 0
        for i, (room_name, neighbors) in enumerate(adjacency.items()):
            row = i // grid_cols
            col = i % grid_cols
            
            # Calculate room position
            x_start = building_bounds[0] + col * cell_width
            y_start = building_bounds[1] + row * cell_height
            
            # Add some random variation to avoid completely regular layout
            margin = min(cell_width, cell_height) * 0.1
            x_start += random.uniform(-margin, margin)
            y_start += random.uniform(-margin, margin)
            
            # Adjust room size based on area
            area = room_areas.get(room_name, cell_width * cell_height * 0.8)
            aspect_ratio = 1.2 if "Bedroom" in room_name else 1.0
            
            room_width = math.sqrt(area * aspect_ratio)
            room_height = area / room_width
            
            # Ensure room stays within building boundaries
            room_width = min(room_width, cell_width * 0.9)
            room_height = min(room_height, cell_height * 0.9)
            
            # Create room polygon
            room_polygon = [
                Point(x=x_start, y=y_start),
                Point(x=x_start + room_width, y=y_start),
                Point(x=x_start + room_width, y=y_start + room_height),
                Point(x=x_start, y=y_start + room_height)
            ]
            
            room = Room(
                id=f"room_{room_id}",
                room_type=room_name,
                polygon=room_polygon,
                connections=neighbors
            )
            
            rooms.append(room)
            room_id += 1
        
        return rooms
    
    def _estimate_room_areas(self, adjacency: Dict[str, List[str]], total_area: float) -> Dict[str, float]:
        """Estimate area for each room"""
        room_areas = {}
        
        # Define relative size weights for room types
        area_weights = {
            "Living Room": 0.25,
            "Master Bedroom": 0.20,
            "Kitchen": 0.15,
            "Dining Room": 0.12,
            "Master Bathroom": 0.08,
            "Entry": 0.05
        }
        
        total_weight = 0
        for room_name in adjacency.keys():
            weight = area_weights.get(room_name, 0.08)  # Default weight
            room_areas[room_name] = weight
            total_weight += weight
        
        # Normalize and calculate actual areas
        for room_name in room_areas:
            room_areas[room_name] = (room_areas[room_name] / total_weight) * total_area
        
        return room_areas
    
    def _generate_simple_layout(self, state: FloorPlanState) -> List[Room]:
        """Generate simple default layout"""
        rooms = []
        adjacency = state.adjacency_graph or {}
        
        # Simple layout: all rooms are rectangular, arranged in a grid
        room_id = 0
        for room_name in adjacency.keys():
            room = Room(
                id=f"room_{room_id}",
                room_type=room_name,
                polygon=[
                    Point(x=room_id*5, y=0),
                    Point(x=room_id*5+4, y=0),
                    Point(x=room_id*5+4, y=4),
                    Point(x=room_id*5, y=4)
                ],
                connections=adjacency[room_name]
            )
            rooms.append(room)
            room_id += 1
        
        return rooms

class CirculationAgent:
    """Circulation Analysis Agent - checks room connectivity"""
    
    def process(self, state: FloorPlanState) -> FloorPlanState:
        """Analyze room connectivity, check if all rooms are reachable"""
        
        if not state.rooms:
            return state
        
        # Build connectivity graph
        graph = nx.Graph()
        room_dict = {room.room_type: room for room in state.rooms}
        
        # Add nodes
        for room in state.rooms:
            graph.add_node(room.room_type)
        
        # Add edges (based on connection relationships and geometric adjacency)
        for room in state.rooms:
            for connected_room_type in room.connections:
                if connected_room_type in room_dict:
                    graph.add_edge(room.room_type, connected_room_type)
        
        # Check connectivity
        critiques = []
        
        # Find entry point
        entry_room = None
        for room in state.rooms:
            if "entry" in room.room_type.lower() or "Entry" in room.room_type:
                entry_room = room.room_type
                break
        
        if not entry_room:
            # If no entry found, use first public area
            for room in state.rooms:
                if any(keyword in room.room_type.lower() for keyword in ["living", "kitchen", "dining"]):
                    entry_room = room.room_type
                    break
        
        if entry_room:
            # Check if each room is reachable
            for room in state.rooms:
                if room.room_type != entry_room:
                    try:
                        path = nx.shortest_path(graph, entry_room, room.room_type)
                        
                        # Check if path goes through private rooms (like bathrooms)
                        private_rooms = ["bathroom", "master bathroom"]
                        for intermediate_room in path[1:-1]:  # Exclude start and end points
                            if any(private in intermediate_room.lower() for private in private_rooms):
                                critiques.append(Critique(
                                    code="PRIVATE_ROOM_PASSAGE",
                                    message=f"Reaching {room.room_type} requires passing through private room {intermediate_room}",
                                    offending_room_ids=[room.id, room_dict[intermediate_room].id],
                                    severity="high"
                                ))
                        
                    except nx.NetworkXNoPath:
                        critiques.append(Critique(
                            code="INACCESSIBLE_ROOM", 
                            message=f"Room {room.room_type} cannot be reached from entry",
                            offending_room_ids=[room.id],
                            severity="high"
                        ))
        
        # Check for dead-end rooms
        for room_type in graph.nodes():
            if graph.degree[room_type] == 1 and "bathroom" not in room_type.lower():
                # Non-bathroom dead-end rooms may be problematic
                room_obj = room_dict[room_type]
                critiques.append(Critique(
                    code="DEAD_END_ROOM",
                    message=f"Room {room_type} is a dead end, may affect circulation",
                    offending_room_ids=[room_obj.id],
                    severity="medium"
                ))
        
        # Add new critiques to state
        state.critiques.extend(critiques)
        
        return state

class CritiqueAgent:
    """Critique Agent - checks geometric issues and space waste"""
    
    def process(self, state: FloorPlanState) -> FloorPlanState:
        """Check geometric issues and space efficiency"""
        
        if not state.rooms:
            return state
        
        critiques = []
        
        # Create Shapely polygons for all rooms
        room_polygons = []
        for room in state.rooms:
            poly = room.get_shapely_polygon()
            if poly.is_valid and poly.area > 0:
                room_polygons.append((room, poly))
        
        if not room_polygons:
            return state
        
        # Check 1: Room overlaps
        for i, (room1, poly1) in enumerate(room_polygons):
            for room2, poly2 in room_polygons[i+1:]:
                if poly1.intersects(poly2) and not poly1.touches(poly2):
                    overlap_area = poly1.intersection(poly2).area
                    if overlap_area > 0.1:  # Overlap greater than 0.1 square meters
                        critiques.append(Critique(
                            code="ROOM_OVERLAP",
                            message=f"Room {room1.room_type} and {room2.room_type} overlap by {overlap_area:.1f} square meters",
                            offending_room_ids=[room1.id, room2.id],
                            severity="high"
                        ))
        
        # Check 2: Shape complexity (useless concave corners)
        for room, poly in room_polygons:
            if poly.area > 0:
                # Calculate shape efficiency: ratio of area to minimum bounding rectangle area
                bounds = poly.bounds
                bbox_area = (bounds[2] - bounds[0]) * (bounds[3] - bounds[1])
                shape_efficiency = poly.area / bbox_area if bbox_area > 0 else 0
                
                if shape_efficiency < 0.6:  # Shape efficiency below 60%
                    critiques.append(Critique(
                        code="COMPLEX_SHAPE",
                        message=f"Room {room.room_type} has overly complex shape, space utilization only {shape_efficiency:.1%}",
                        offending_room_ids=[room.id],
                        severity="medium"
                    ))
                
                # Check vertex count
                exterior_coords = list(poly.exterior.coords)
                vertex_count = len(exterior_coords) - 1  # Subtract duplicate closing point
                if vertex_count > 8:
                    critiques.append(Critique(
                        code="TOO_MANY_VERTICES",
                        message=f"Room {room.room_type} has {vertex_count} vertices, shape is overly complex",
                        offending_room_ids=[room.id],
                        severity="medium"
                    ))
        
        # Check 3: Space waste
        if state.user_requirements.building_envelope:
            envelope_coords = [p.to_tuple() for p in state.user_requirements.building_envelope]
            building_poly = Polygon(envelope_coords)
            
            # Calculate union of all rooms
            room_union = unary_union([poly for _, poly in room_polygons])
            
            # Calculate unused space
            unused_space = building_poly.difference(room_union)
            
            if hasattr(unused_space, 'area') and unused_space.area > building_poly.area * 0.1:
                unused_ratio = unused_space.area / building_poly.area
                critiques.append(Critique(
                    code="WASTED_SPACE",
                    message=f"Building has {unused_ratio:.1%} unused space, indicating space waste",
                    offending_room_ids=[],
                    severity="medium"
                ))
        
        # Check 4: Room area reasonableness
        total_area = sum(room.calculate_area() for room in state.rooms)
        expected_area = state.user_requirements.total_area
        
        if abs(total_area - expected_area) > expected_area * 0.2:  # Error exceeds 20%
            critiques.append(Critique(
                code="AREA_MISMATCH",
                message=f"Total room area {total_area:.1f} differs too much from required {expected_area:.1f}",
                offending_room_ids=[],
                severity="medium"
            ))
        
        # Add critiques to state
        state.critiques.extend(critiques)
        
        return state

# =============================================================================
# LangGraph Workflow Construction
# =============================================================================

def create_floorplan_workflow():
    """Create floorplan generation workflow"""
    
    # Check API key
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Please set OPENAI_API_KEY in .env file")
    
    # Initialize LLM (using OpenAI here, can also switch to Google Gemini)
    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),  # Default to gpt-4o for best performance
        temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.7")),
        max_tokens=int(os.getenv("OPENAI_MAX_TOKENS", "2000")),
        api_key=os.getenv("OPENAI_API_KEY")
    )
    
    # Create agent instances
    architect = ArchitectAgent(llm)
    layout_agent = LayoutAgent(llm)
    circulation_agent = CirculationAgent()
    critique_agent = CritiqueAgent()
    
    # Define node functions
    def architect_node(state: WorkflowState) -> WorkflowState:
        """Architect node"""
        print("Architect analyzing requirements...")
        result = architect.process(state["state"])
        return {"state": result}
    
    def layout_node(state: WorkflowState) -> WorkflowState:
        """Layout node"""
        print("Layout agent designing room layout...")
        result = layout_agent.process(state["state"])
        return {"state": result}
    
    def circulation_node(state: WorkflowState) -> WorkflowState:
        """Circulation analysis node"""
        print("Circulation agent checking connectivity...")
        result = circulation_agent.process(state["state"])
        return {"state": result}
    
    def critique_node(state: WorkflowState) -> WorkflowState:
        """Critique node"""
        print("Critic checking design issues...")
        result = critique_agent.process(state["state"])
        return {"state": result}
    
    def should_continue(state: WorkflowState) -> str:
        """Decide whether to continue revision"""
        current_state = state["state"]
        
        # Check if maximum revisions reached
        if current_state.revision_count >= current_state.max_revisions:
            print(f"Reached maximum revisions ({current_state.max_revisions}), stopping")
            current_state.is_complete = True
            return "end"
        
        # Check for high severity issues
        high_severity_critiques = [c for c in current_state.critiques if c.severity == "high"]
        
        if high_severity_critiques:
            print(f"Found {len(high_severity_critiques)} high severity issues, revision needed")
            return "layout"  # Return to layout node for revision
        
        # Check for medium severity issues
        medium_severity_critiques = [c for c in current_state.critiques if c.severity == "medium"]
        
        if medium_severity_critiques and current_state.revision_count < current_state.max_revisions // 2:
            print(f"Found {len(medium_severity_critiques)} medium issues, attempting revision")
            return "layout"
        
        # No serious issues, complete design
        print("Design complete, no serious issues")
        current_state.is_complete = True
        return "end"
    
    # Create state graph
    workflow = StateGraph(WorkflowState)
    
    # Add nodes
    workflow.add_node("architect", architect_node)
    workflow.add_node("layout", layout_node)
    workflow.add_node("circulation", circulation_node)
    workflow.add_node("critique", critique_node)
    
    # Set entry point
    workflow.set_entry_point("architect")
    
    # Add edges
    workflow.add_edge("architect", "layout")
    workflow.add_edge("layout", "circulation") 
    workflow.add_edge("circulation", "critique")
    
    # Add conditional edges: decision after critique node
    workflow.add_conditional_edges(
        "critique",
        should_continue,
        {
            "layout": "layout",  # Need revision, return to layout
            "end": END  # Complete design
        }
    )
    
    # Compile graph
    app = workflow.compile()
    
    return app

# =============================================================================
# FastAPI Application
# =============================================================================

# Create FastAPI application
fastapi_app = FastAPI(
    title="Multi-Agent Floorplan Generator",
    description="Generate residential floorplans using multi-agent system",
    version="1.0.0"
)

# Create workflow instance
floorplan_workflow = create_floorplan_workflow()

class FloorplanRequest(BaseModel):
    """Floorplan generation request"""
    total_area: float = 150.0
    bedrooms: int = 3
    bathrooms: int = 2
    living_areas: int = 1
    kitchen: bool = True
    garage: bool = False
    entry: bool = True
    special_rooms: List[str] = []
    max_revisions: int = 5

@fastapi_app.post("/generate-floorplan/")
async def generate_floorplan(request: FloorplanRequest):
    """API endpoint for generating floorplans"""
    
    try:
        # Create user requirements
        user_requirements = UserRequirements(
            total_area=request.total_area,
            bedrooms=request.bedrooms,
            bathrooms=request.bathrooms,
            living_areas=request.living_areas,
            kitchen=request.kitchen,
            garage=request.garage,
            entry=request.entry,
            special_rooms=request.special_rooms
        )
        
        # Create initial state
        initial_state = FloorPlanState(
            user_requirements=user_requirements,
            max_revisions=request.max_revisions
        )
        
        print("Starting floorplan generation...")
        
        # Run workflow
        final_state = floorplan_workflow.invoke(initial_state)
        
        # Prepare response
        response = {
            "success": True,
            "floorplan": {
                "rooms": [room.dict() for room in final_state.rooms],
                "adjacency_graph": final_state.adjacency_graph,
                "revision_count": final_state.revision_count,
                "is_complete": final_state.is_complete
            },
            "critiques": [critique.dict() for critique in final_state.critiques],
            "summary": {
                "total_rooms": len(final_state.rooms),
                "total_area": sum(room.calculate_area() for room in final_state.rooms),
                "revisions_made": final_state.revision_count,
                "remaining_issues": len(final_state.critiques)
            }
        }
        
        return JSONResponse(content=response)
        
    except Exception as e:
        print(f"Error generating floorplan: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate floorplan: {str(e)}")

@fastapi_app.get("/")
async def root():
    """Root path"""
    return {
        "message": "Multi-Agent Floorplan Generator API",
        "version": "1.0.0",
        "endpoints": {
            "generate": "/generate-floorplan/",
            "docs": "/docs"
        }
    }

# =============================================================================
# Main Program Entry
# =============================================================================

if __name__ == "__main__":
    print("Multi-agent floorplan generation system starting...")
    
    # Can run tests here
    test_request = FloorplanRequest(
        total_area=120.0,
        bedrooms=2,
        bathrooms=1,
        kitchen=True,
        entry=True,
        max_revisions=3
    )
    
    # Run API server
    uvicorn.run(
        "multiagent:fastapi_app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )