#!/usr/bin/env python3
"""
Convenience script for running multi-agent floorplan generation system
"""

import sys
import os
from dotenv import load_dotenv

# Ensure environment variables are loaded
load_dotenv()

def check_dependencies():
    """Check if required dependencies are installed"""
    required_packages = [
        'langgraph',
        'langchain_openai', 
        'pydantic',
        'shapely',
        'networkx',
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
        print("❌ Missing the following dependency packages:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\nPlease run: pip install -r requirements.txt")
        return False
    
    return True

def check_api_key():
    """Check if API key is set"""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ OpenAI API key not found!")
        print("Please ensure OPENAI_API_KEY is set in .env file")
        print("Example:")
        print("OPENAI_API_KEY=sk-your-api-key-here")
        return False
    
    if not api_key.startswith("sk-"):
        print("⚠️  API key format may be incorrect, should start with 'sk-'")
        return False
    
    print(f"✅ API key found: {api_key[:20]}...")
    return True

def run_server():
    """Run server"""
    try:
        import uvicorn
        from multiagent import fastapi_app
        
        print("🚀 Starting multi-agent floorplan generation service...")
        print("📍 Service address: http://localhost:8000")
        print("📚 API documentation: http://localhost:8000/docs")
        print("🛑 Press Ctrl+C to stop service")
        print("-" * 50)
        
        uvicorn.run(
            fastapi_app,
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
        
    except KeyboardInterrupt:
        print("\n👋 Service stopped")
    except Exception as e:
        print(f"❌ Error starting service: {e}")
        return False
    
    return True

def test_system():
    """Test system functionality"""
    try:
        from multiagent import create_floorplan_workflow, FloorPlanState, UserRequirements
        
        print("🧪 Testing system components...")
        
        # Test workflow creation
        workflow = create_floorplan_workflow()
        print("✅ Workflow created successfully")
        
        # Test simple request
        test_requirements = UserRequirements(
            total_area=100.0,
            bedrooms=2,
            bathrooms=1,
            kitchen=True,
            entry=True
        )
        
        initial_state = FloorPlanState(
            user_requirements=test_requirements,
            max_revisions=2  # Limit revisions to speed up test
        )
        
        print("🏗️  Running test generation...")
        result = workflow.invoke(initial_state)
        
        print(f"✅ Test complete!")
        print(f"   - Generated room count: {len(result.rooms)}")
        print(f"   - Revision count: {result.revision_count}")
        print(f"   - Remaining issues: {len(result.critiques)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def main():
    """Main function"""
    print("🏠 Multi-Agent Floorplan Generation System")
    print("=" * 40)
    
    # Check dependencies
    if not check_dependencies():
        return 1
    
    # Check API key
    if not check_api_key():
        return 1
    
    # Decide behavior based on command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "test":
            print("\n🧪 Running system test...")
            if test_system():
                print("✅ All tests passed!")
                return 0
            else:
                return 1
                
        elif command == "server":
            print("\n🚀 Starting server...")
            return 0 if run_server() else 1
            
        else:
            print(f"❌ Unknown command: {command}")
            print("Available commands:")
            print("  python run_multiagent.py server  # Start server")
            print("  python run_multiagent.py test    # Run test")
            return 1
    else:
        # Start server by default
        print("\n🚀 Starting server...")
        return 0 if run_server() else 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)