# Floorplan Visualization System

This folder contains tools for visualizing floorplan JSON files as images.

## Files

- `floorplan_generator.py` - Main visualization script

## Features

- ✅ Reads JSON floorplan files
- ✅ Renders room polygons with different colors by type
- ✅ Adds room labels at centroids
- ✅ Shows building envelope/contour
- ✅ Creates color-coded legend
- ✅ Proper coordinate system (0,0 at bottom-left)
- ✅ High-resolution output (300 DPI)

## Usage

### Basic Usage
```bash
cd visualization
python floorplan_generator.py
```

### Customize Input File
Edit the script to change input file:
```python
if __name__ == "__main__":
    generate_floorplan_image('your_floorplan.json')
```

### Output
- Generates `floorplan.png` image
- Shows interactive plot window
- Prints confirmation message

## Room Type Color Mapping

- **Primary Bedroom**: Light Pink (#FFB6C1)
- **Secondary Bedroom**: Pink (#FFC0CB)
- **Bathroom**: Sky Blue (#87CEEB)
- **Kitchen**: Light Green (#98FB98)
- **Living Room**: Khaki (#F0E68C)
- **Dining Room**: Plum (#DDA0DD)
- **Garage**: Light Gray (#D3D3D3)
- **Laundry**: Light Steel Blue (#B0C4DE)
- **Mudroom**: Beige (#F5DEB3)
- **Stair**: Gray (#A0A0A0)
- **Entry**: Papaya Whip (#FFEFD5)
- **Corridor**: White Smoke (#F5F5F5)

## Dependencies

```bash
pip install matplotlib numpy shapely
```

## JSON Format

Compatible with floorplan JSON files containing:
```json
{
  "rooms": [
    {
      "id": 1,
      "type": "kitchen",
      "label": "Kitchen 1",
      "corners": [[x1, y1], [x2, y2], ...]
    }
  ],
  "contour": [[x1, y1], [x2, y2], ...]
}
```

## Integration

Works with output from:
- Multi-Agent System (`../multiagent_system/`)
- Original floorplan JSON files
- Any compatible JSON floorplan format