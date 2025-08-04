# Floorplan Generation System

A comprehensive system for generating and optimizing residential floorplans using multiple approaches.

## 📁 Project Structure

```
floor_Gen/
├── multiagent_system/          # 🤖 Multi-Agent Collaborative System
│   ├── multiagent.py          # Core multi-agent implementation
│   ├── local_test.py          # Local JSON processing
│   ├── simple_local_test.py   # Simplified optimization
│   ├── run_multiagent.py      # Convenient runner script
│   ├── test_api.py            # API testing
│   └── README.md              # Multi-agent documentation
│
├── rule_based_system/         # 📋 Rule-Based Constraint System
│   ├── floorplan_generation_system_design.md
│   └── README.md              # Rule-based documentation
│
├── visualization/             # 🎨 Floorplan Visualization
│   ├── floorplan_generator.py # Image generation script
│   └── README.md              # Visualization documentation
│
├── plan1_floor1.json          # 📄 Original floorplan data
├── optimized_plan1_floor1.json # 📄 Optimized floorplan
└── README.md                  # This file
```

## 🚀 Quick Start

### 1. Multi-Agent System (Recommended)
The most advanced approach using AI agents for collaborative design:

```bash
cd multiagent_system
pip install -r requirements.txt

# Set API key in .env file
echo "OPENAI_API_KEY=your-key-here" > .env

# Process existing floorplan
python local_test.py

# Or run simplified version (no API key needed)
python simple_local_test.py
```

### 2. Visualize Results
```bash
cd visualization
python floorplan_generator.py
```

## 🎯 System Approaches

### 🤖 Multi-Agent System
- **Status**: ✅ Fully Implemented & Working
- **Approach**: AI agents collaborate (Architect → Layout → Circulation → Critique)
- **Features**: Iterative refinement, connectivity analysis, space optimization
- **Use Case**: Complex floorplan generation and optimization

### 📋 Rule-Based System  
- **Status**: 📋 Design Complete
- **Approach**: Explicit architectural rules and constraint validation
- **Features**: Shape complexity limits, adjacency rules, circulation optimization
- **Use Case**: Systematic validation and constraint enforcement

### 🎨 Visualization System
- **Status**: ✅ Fully Implemented
- **Approach**: JSON to PNG/image conversion
- **Features**: Color-coded rooms, labels, legends, high-resolution output
- **Use Case**: Visual inspection and presentation of floorplans

## 📊 Problem Solving

The system addresses common floorplan issues:

| Issue | Multi-Agent Solution | Rule-Based Solution |
|-------|---------------------|-------------------|
| **Unnecessary recesses** | Shape complexity analysis | Polygon vertex limits |
| **Inaccessible rooms** | Connectivity graph validation | Path reachability rules |
| **Wasted space** | Space efficiency optimization | Dead space detection |
| **Poor circulation** | Flow analysis agent | Circulation ratio rules |

## 🔧 Technical Stack

- **Framework**: LangGraph (multi-agent orchestration)
- **AI Models**: OpenAI GPT-3.5-turbo 
- **Geometry**: Shapely (polygon operations)
- **Graphs**: NetworkX (connectivity analysis)
- **Visualization**: Matplotlib (image generation)
- **API**: FastAPI (web interface)
- **Data**: Pydantic (type validation)

## 📈 Results

### Original Floorplan Issues:
- ❌ Complex shapes (11+ vertices)
- ❌ Inaccessible Bedroom 1  
- ❌ Wasted space around Laundry
- ❌ Inefficient Bedroom 2 access

### Multi-Agent Optimization:
- ✅ Generated 6 well-connected rooms
- ✅ Simplified rectangular shapes
- ✅ Logical adjacency relationships
- ✅ 3 iterations of refinement
- ✅ Compatible JSON output format

## 🎯 Usage Examples

### Process Your Own Floorplan
1. Place your JSON file in the root directory
2. Run: `cd multiagent_system && python local_test.py`
3. View results: `cd ../visualization && python floorplan_generator.py`

### API Usage
```bash
cd multiagent_system
python run_multiagent.py server

curl -X POST "http://localhost:8000/generate-floorplan/" \
     -H "Content-Type: application/json" \
     -d '{"bedrooms": 3, "bathrooms": 2, "total_area": 120}'
```

## 🔮 Future Enhancements

- **Multi-floor support**: Extend to multi-story buildings
- **More room types**: Support for specialized rooms
- **Furniture placement**: Add furniture layout optimization
- **Building codes**: Integrate local building regulations
- **3D visualization**: Generate 3D models from floorplans

## 📝 License & Credits

This project demonstrates multiple approaches to computational floorplan generation, combining AI/ML techniques with traditional constraint-based methods for optimal results.