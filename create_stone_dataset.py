#!/usr/bin/env python3
"""
Helper script to create stone dataset directory and instructions
"""

import os

def create_stone_dataset_structure():
    """Create the stone dataset directory structure"""
    dataset_dir = "stone_dataset"
    
    # Create directory if it doesn't exist
    if not os.path.exists(dataset_dir):
        os.makedirs(dataset_dir)
        print(f"✅ Created directory: {dataset_dir}")
    else:
        print(f"📁 Directory already exists: {dataset_dir}")
    
    # Create instructions file
    instructions = """# Stone Dataset Instructions

## How to Create Your Stone Dataset:

### 1. Take Screenshots
- Take several screenshots of your game showing different stones
- Save them as PNG or JPG files

### 2. Crop Individual Stones
- Open each screenshot in an image editor (Paint, GIMP, Photoshop, etc.)
- Crop ONLY the stone part (remove background field/sky)
- Try to crop as tightly as possible around each stone
- Save each cropped stone as a separate file

### 3. Naming Convention
- Use descriptive names like:
  - stone1.png
  - stone2.png  
  - pink_stone_large.png
  - pink_stone_small.png
  - etc.

### 4. Recommended Dataset Size
- Minimum: 5-10 different stone crops
- Optimal: 15-30 different stone crops
- Include stones of different:
  - Sizes (small, medium, large)
  - Lighting conditions (bright, dim, shadowed)
  - Angles/perspectives
  - Color variations (different pink shades)

### 5. Quality Tips
- Crop tightly around stones (minimal background)
- Include the full stone shape
- Avoid blurry or very dark images
- Try to get clean, clear stone samples

### 6. File Formats Supported
- PNG (recommended for quality)
- JPG/JPEG
- BMP

## Example Directory Structure:
```
stone_dataset/
├── stone1.png
├── stone2.png
├── pink_crystal_large.png
├── pink_crystal_small.png
├── stone_bright.png
├── stone_shadowed.png
└── ...
```

Once you have your stone dataset ready, run the main script and it will automatically train on your stone samples!
"""
    
    instructions_file = os.path.join(dataset_dir, "README.md")
    with open(instructions_file, 'w') as f:
        f.write(instructions)
    
    print(f"📝 Created instructions: {instructions_file}")
    print()
    print("🎯 Next Steps:")
    print("1. Crop individual stone images from your screenshots")
    print(f"2. Save them in the '{dataset_dir}' directory")
    print("3. Run: python template_detector.py --debug")
    print("4. The system will automatically train on your stone dataset!")

if __name__ == "__main__":
    create_stone_dataset_structure()
