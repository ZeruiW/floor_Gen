# Multi-Agent Floorplan Generation System 🏠🤖

A sophisticated multi-agent collaborative system for generating and optimizing residential floor plans using LangGraph framework. This system mimics a real-world architecture firm with different AI specialists working together to create optimal floor plan designs.

## 🏗️ System Architecture

The system simulates an architectural design team with four specialized AI agents:

### 🎯 Core Agents

1. **Architect Agent** 🏛️
   - Converts user requirements into room adjacency graphs
   - Defines spatial relationships between rooms
   - Ensures design follows architectural principles

2. **Layout Agent** 📐
   - Translates adjacency graphs into concrete geometric layouts
   - Places rooms within building boundaries
   - Handles design revisions based on feedback

3. **Circulation Agent** 🚶
   - Analyzes room connectivity and flow patterns
   - Ensures all rooms are accessible from entry points
   - Detects circulation issues and dead-end rooms

4. **Critique Agent** 🔍
   - Validates geometric integrity and space efficiency
   - Identifies shape complexity issues
   - Checks for room overlaps and wasted space

### 🔄 Iterative Workflow
```
User Requirements → Architect → Layout → Circulation → Critique
                                 ↑                      ↓
                                 ← ← ← ← Revision ← ← ← ←
```

## 📁 File Structure

### Core System
- `multiagent.py` - Main multi-agent system implementation with LangGraph workflow
- `requirements.txt` - Python dependencies (LangGraph, OpenAI, Shapely, etc.)
- `.env.template` - Environment variables template

### Testing & Running
- `run_multiagent.py` - Convenient runner script with dependency checks
- `test_without_api.py` - **NEW** API-free testing with mock LLM
- `local_test.py` - Local JSON processing (requires OpenAI API key)
- `simple_local_test.py` - Simplified optimization without AI
- `test_api.py` - API testing script with multiple test cases

## 🚀 Quick Start

### 1. Install Dependencies
```bash
cd multiagent_system
pip install -r requirements.txt
```

### 2. Set API Key (Optional for Testing)
Create `.env` file from template:
```bash
cp .env.template .env
# Edit .env and add your OpenAI API key
# The system uses GPT-4o by default for best performance
```

### 3. Run Tests

#### Option A: Test Without API Key (Recommended First)
```bash
# Test all agents with mock LLM - no API key required
python test_without_api.py
```

#### Option B: Full AI-Powered Testing (Requires API Key)
```bash
# Process existing JSON floorplan files
python local_test.py

# Start API server
python run_multiagent.py server

# Test API endpoints (in another terminal)
python test_api.py
```

#### Option C: Simple Optimization (No AI, No API)
```bash
# Geometric optimization without LLM
python simple_local_test.py
```

## ✨ Features

- ✅ **Multi-agent collaborative workflow** - Specialized AI agents work together
- ✅ **Iterative design refinement** - Automatic revision cycles until criteria met
- ✅ **Architectural rule validation** - Ensures designs follow best practices
- ✅ **Space efficiency optimization** - Minimizes wasted space and complex shapes
- ✅ **Connectivity analysis** - Guarantees all rooms are accessible
- ✅ **JSON input/output compatibility** - Works with existing floor plan data
- ✅ **FastAPI web interface** - REST API for integration
- ✅ **Local processing mode** - No internet required for basic optimization
- ✅ **Mock testing capabilities** - Test without API keys

## 📚 API Documentation

### Start Server
```bash
python run_multiagent.py server
# Server runs at http://localhost:8000
# API docs at http://localhost:8000/docs
```

### Endpoints

#### POST `/generate-floorplan/`
Generate optimized floor plan from requirements.

**Request Body:**
```json
{
  "total_area": 150.0,
  "bedrooms": 3,
  "bathrooms": 2,
  "living_areas": 1,
  "kitchen": true,
  "garage": false,
  "entry": true,
  "special_rooms": ["study", "laundry"],
  "max_revisions": 5
}
```

**Response:**
```json
{
  "success": true,
  "floorplan": {
    "rooms": [...],
    "adjacency_graph": {...},
    "revision_count": 2,
    "is_complete": true
  },
  "critiques": [...],
  "summary": {
    "total_rooms": 8,
    "total_area": 147.5,
    "revisions_made": 2,
    "remaining_issues": 0
  }
}
```

#### GET `/`
Get API status and available endpoints.

## 💻 Usage Examples

### Python API Usage
```python
from multiagent import create_floorplan_workflow, FloorPlanState, UserRequirements

# Create requirements
requirements = UserRequirements(
    total_area=120.0,
    bedrooms=2,
    bathrooms=1,
    kitchen=True,
    entry=True
)

# Create workflow and run
workflow = create_floorplan_workflow()
initial_state = FloorPlanState(
    user_requirements=requirements,
    max_revisions=5
)

result = workflow.invoke({"state": initial_state})
print(f"Generated {len(result.rooms)} rooms with {result.revision_count} revisions")
```

### cURL API Request
```bash
curl -X POST "http://localhost:8000/generate-floorplan/" \
     -H "Content-Type: application/json" \
     -d '{
       "total_area": 120.0,
       "bedrooms": 3,
       "bathrooms": 2,
       "kitchen": true,
       "max_revisions": 5
     }'
```

### Process Existing JSON File
```python
# Using local_test.py to optimize existing floor plans
python local_test.py  # Will automatically detect JSON files in directory
```

## 🔄 System Workflow

```
┌─────────────────┐    ┌─────────────┐    ┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│ User            │───▶│ Architect   │───▶│ Layout      │───▶│ Circulation  │───▶│ Critique    │
│ Requirements    │    │ Agent       │    │ Agent       │    │ Agent        │    │ Agent       │
└─────────────────┘    └─────────────┘    └─────────────┘    └──────────────┘    └─────────────┘
                                                   ▲                                      │
                                                   │◄─────────────────────────────────────┘
                                                   │        Revision Loop
                                                   │     (if issues found)
```

## 📊 Output Format

The system generates optimized floor plan JSON files with:

- **Room Data**: Geometric polygons, types, areas, connections
- **Building Envelope**: Outer boundary definition
- **Adjacency Graph**: Room relationship mapping  
- **Generation Metadata**: Revision count, issues found/resolved
- **Quality Metrics**: Space efficiency, connectivity analysis

**Sample Output Structure:**
```json
{
  "rooms": [
    {
      "id": "room_1",
      "room_type": "Living Room", 
      "polygon": [[0,0], [10,0], [10,8], [0,8]],
      "connections": ["Kitchen", "Entry"],
      "area": 80.0
    }
  ],
  "contour": [[0,0], [15,0], [15,12], [0,12]],
  "generation_info": {
    "revision_count": 2,
    "remaining_critiques": 0,
    "adjacency_graph": {"Living Room": ["Kitchen", "Entry"]}
  }
}
```

## 🔧 Troubleshooting

### Common Issues

1. **"Missing OpenAI API Key"**
   ```bash
   # Copy template and add your key
   cp .env.template .env
   # Edit .env file and add: OPENAI_API_KEY=sk-your-key-here
   # System uses GPT-4o by default for best performance
   ```

2. **"Module not found" errors**
   ```bash
   # Install dependencies
   pip install -r requirements.txt
   ```

3. **"No JSON files found"**
   ```bash
   # Copy sample files from parent directory
   cp ../plan1_floor1.json .
   ```

4. **API connection errors**
   ```bash
   # Start server in one terminal
   python run_multiagent.py server
   
   # Test in another terminal  
   python test_api.py
   ```

5. **Model configuration**
   ```bash
   # To use different models, edit .env file:
   # OPENAI_MODEL=gpt-4o        # Best performance (recommended)
   # OPENAI_MODEL=gpt-4o-mini   # Cost-efficient alternative
   # OPENAI_MODEL=gpt-4-turbo   # Alternative high-performance model
   ```

### Testing Without API Keys
Use the mock testing system to verify functionality:
```bash
python test_without_api.py
```

This runs the complete workflow with mock LLM responses, perfect for:
- ✅ System integration testing
- ✅ CI/CD pipelines  
- ✅ Development without API costs
- ✅ Demonstrating capabilities

## 🔗 Integration

This system is compatible with:
- **Visualization System** (`../visualization/`) - Render generated floor plans
- **Rule-Based System** (`../rule_based_system/`) - Compare optimization approaches
- **External APIs** - JSON input/output for integration with CAD tools