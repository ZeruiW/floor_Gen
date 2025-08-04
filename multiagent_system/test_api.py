#!/usr/bin/env python3
"""
Test script for multi-agent floorplan generation API
"""

import requests
import json
import time

def test_floorplan_generation():
    """Test floorplan generation API"""
    
    # API endpoint
    url = "http://localhost:8000/generate-floorplan/"
    
    # Test request data
    test_cases = [
        {
            "name": "Simple Two Bedroom One Living Room",
            "data": {
                "total_area": 80.0,
                "bedrooms": 2,
                "bathrooms": 1,
                "living_areas": 1,
                "kitchen": True,
                "garage": False,
                "entry": True,
                "special_rooms": [],
                "max_revisions": 3
            }
        },
        {
            "name": "Standard Three Bedroom Two Living Room",
            "data": {
                "total_area": 120.0,
                "bedrooms": 3,
                "bathrooms": 2,
                "living_areas": 1,
                "kitchen": True,
                "garage": True,
                "entry": True,
                "special_rooms": ["study"],
                "max_revisions": 5
            }
        },
        {
            "name": "Large Four Bedroom Layout",
            "data": {
                "total_area": 180.0,
                "bedrooms": 4,
                "bathrooms": 3,
                "living_areas": 2,
                "kitchen": True,
                "garage": True,
                "entry": True,
                "special_rooms": ["study", "laundry"],
                "max_revisions": 5
            }
        }
    ]
    
    print("🧪 Starting API test...")
    print("=" * 50)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📋 Test case {i}: {test_case['name']}")
        print("-" * 30)
        
        try:
            # Send request
            print("📤 Sending request...")
            start_time = time.time()
            
            response = requests.post(
                url,
                json=test_case['data'],
                headers={"Content-Type": "application/json"},
                timeout=120  # 2 minute timeout
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            print(f"⏱️  Request duration: {duration:.1f} seconds")
            print(f"📊 Status code: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get("success"):
                    floorplan = result["floorplan"]
                    summary = result["summary"]
                    critiques = result["critiques"]
                    
                    print("✅ Generation successful!")
                    print(f"   🏠 Room count: {summary['total_rooms']}")
                    print(f"   📐 Total area: {summary['total_area']:.1f} square meters")
                    print(f"   🔄 Revision count: {summary['revisions_made']}")
                    print(f"   ⚠️  Remaining issues: {summary['remaining_issues']}")
                    
                    if critiques:
                        print("   📝 Main issues:")
                        for critique in critiques[:3]:  # Show only first 3 issues
                            print(f"      - {critique['message']}")
                    
                    # Display room types
                    room_types = [room['room_type'] for room in floorplan['rooms']]
                    print(f"   🏢 Room types: {', '.join(room_types)}")
                    
                else:
                    print("❌ Generation failed")
                    print(f"   Reason: {result}")
            else:
                print(f"❌ Request failed: {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error details: {error_detail}")
                except:
                    print(f"   Response content: {response.text}")
                    
        except requests.exceptions.Timeout:
            print("⏰ Request timeout (>2 minutes)")
        except requests.exceptions.ConnectionError:
            print("🔌 Connection failed - Please ensure server is running")
            print("   Run command: python run_multiagent.py server")
            break
        except Exception as e:
            print(f"❌ Test error: {e}")
    
    print("\n" + "=" * 50)
    print("🏁 Test complete!")

def test_server_status():
    """Test server status"""
    try:
        response = requests.get("http://localhost:8000/", timeout=5)
        if response.status_code == 200:
            print("✅ Server is running")
            result = response.json()
            print(f"   Version: {result.get('version', 'Unknown')}")
            return True
        else:
            print(f"❌ Server response error: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Unable to connect to server")
        print("   Please run: python run_multiagent.py server")
        return False
    except Exception as e:
        print(f"❌ Error checking server status: {e}")
        return False

def main():
    """Main function"""
    print("🏠 Multi-Agent Floorplan Generation API Test")
    print("=" * 40)
    
    # Check server status
    print("🔍 Checking server status...")
    if not test_server_status():
        return 1
    
    # Run tests
    test_floorplan_generation()
    
    return 0

if __name__ == "__main__":
    import sys
    exit_code = main()
    sys.exit(exit_code)