import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Polygon
import numpy as np

def load_floorplan(json_file):
    """Load floorplan data from JSON file"""
    with open(json_file, 'r') as f:
        return json.load(f)

def get_room_color(room_type):
    """Return color for each room type"""
    color_map = {
        'primary_bedroom': '#FFB6C1',
        'secondary_bedroom': '#FFC0CB',
        'full_bathroom': '#87CEEB',
        'kitchen': '#98FB98',
        'living_room': '#F0E68C',
        'dining_room': '#DDA0DD',
        'garage': '#D3D3D3',
        'laundry': '#B0C4DE',
        'mudroom': '#F5DEB3',
        'stair': '#A0A0A0',
        'entry': '#FFEFD5',
        'corridor': '#F5F5F5'
    }
    return color_map.get(room_type, '#FFFFFF')

def generate_floorplan_image(json_file, output_file='floorplan.png'):
    """Generate floorplan image from JSON data"""
    data = load_floorplan(json_file)
    
    fig, ax = plt.subplots(1, 1, figsize=(16, 12))
    
    # Draw building contour
    if 'contour' in data:
        contour_points = np.array(data['contour'])
        contour_polygon = Polygon(contour_points, fill=False, edgecolor='black', linewidth=3)
        ax.add_patch(contour_polygon)
    
    # Draw rooms
    for room in data['rooms']:
        corners = np.array(room['corners'])
        room_type = room.get('type', 'unknown')
        room_label = room.get('label', f"Room {room['id']}")
        
        # Create room polygon
        room_polygon = Polygon(corners, facecolor=get_room_color(room_type), 
                             edgecolor='black', linewidth=1, alpha=0.7)
        ax.add_patch(room_polygon)
        
        # Add room label
        centroid_x = np.mean(corners[:, 0])
        centroid_y = np.mean(corners[:, 1])
        
        ax.text(centroid_x, centroid_y, room_label, 
                ha='center', va='center', fontsize=8, fontweight='bold',
                bbox=dict(boxstyle="round,pad=0.3", facecolor='white', alpha=0.8))
    
    # Set equal aspect ratio and adjust limits
    ax.set_aspect('equal')
    
    # Get bounds from contour or rooms
    all_points = []
    if 'contour' in data:
        all_points.extend(data['contour'])
    else:
        for room in data['rooms']:
            all_points.extend(room['corners'])
    
    all_points = np.array(all_points)
    margin = 2
    ax.set_xlim(all_points[:, 0].min() - margin, all_points[:, 0].max() + margin)
    ax.set_ylim(all_points[:, 1].min() - margin, all_points[:, 1].max() + margin)
    
    # Keep y-axis normal with origin at bottom-left
    # ax.invert_yaxis()  # Removed to keep (0,0) at bottom-left
    
    # Add grid and labels
    ax.grid(True, alpha=0.3)
    ax.set_xlabel('Distance (feet)', fontsize=12)
    ax.set_ylabel('Distance (feet)', fontsize=12)
    ax.set_title('Floor Plan', fontsize=16, fontweight='bold')
    
    # Create legend
    room_types = list(set(room.get('type', 'unknown') for room in data['rooms']))
    legend_elements = [patches.Patch(facecolor=get_room_color(rt), 
                                   edgecolor='black', label=rt.replace('_', ' ').title()) 
                      for rt in sorted(room_types)]
    ax.legend(handles=legend_elements, loc='upper left', bbox_to_anchor=(1.02, 1))
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.show()
    
    print(f"Floorplan saved as {output_file}")

if __name__ == "__main__":
    generate_floorplan_image('plan1_floor1.json')