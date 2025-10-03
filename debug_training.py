#!/usr/bin/env python3
"""
Debug script to test if stone dataset training is working
"""

import cv2
import numpy as np
import os
import glob

def debug_stone_training():
    """Debug the stone training function"""
    stone_dataset_dir = "stone_dataset"
    
    print(f"🔍 Debugging stone dataset training...")
    print(f"Looking for directory: {stone_dataset_dir}")
    print(f"Current working directory: {os.getcwd()}")
    
    # Check if directory exists
    if not os.path.exists(stone_dataset_dir):
        print(f"❌ Directory '{stone_dataset_dir}' not found!")
        return
    else:
        print(f"✅ Directory '{stone_dataset_dir}' found!")
    
    # List directory contents
    try:
        contents = os.listdir(stone_dataset_dir)
        print(f"📁 Directory contents: {len(contents)} items")
        for item in contents:
            print(f"  - {item}")
    except Exception as e:
        print(f"❌ Error listing directory: {e}")
        return
    
    # Find image files
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp']
    stone_images = []
    
    for ext in image_extensions:
        pattern = os.path.join(stone_dataset_dir, ext)
        matches = glob.glob(pattern)
        print(f"🔍 Pattern '{pattern}' found {len(matches)} files")
        stone_images.extend(matches)
    
    if len(stone_images) == 0:
        print(f"❌ No stone images found!")
        return
    else:
        print(f"✅ Found {len(stone_images)} stone images:")
        for img in stone_images:
            print(f"  - {img}")
    
    # Test loading images
    valid_images = 0
    total_colors = 0
    
    for img_path in stone_images[:3]:  # Test first 3 images
        try:
            print(f"\n🖼️ Testing image: {img_path}")
            stone_img = cv2.imread(img_path)
            
            if stone_img is None:
                print(f"  ❌ Could not load image")
                continue
            
            h, w, c = stone_img.shape
            print(f"  ✅ Loaded: {w}x{h} pixels, {c} channels")
            
            # Convert to HSV
            stone_hsv = cv2.cvtColor(stone_img, cv2.COLOR_BGR2HSV)
            print(f"  ✅ Converted to HSV")
            
            # Sample colors
            colors_count = 0
            for y in range(0, h, 2):
                for x in range(0, w, 2):
                    hsv_color = stone_hsv[y, x]
                    if 20 < hsv_color[2] < 240:  # Value filter
                        colors_count += 1
            
            print(f"  ✅ Extracted {colors_count} valid colors")
            total_colors += colors_count
            valid_images += 1
            
        except Exception as e:
            print(f"  ❌ Error processing image: {e}")
            continue
    
    print(f"\n📊 Summary:")
    print(f"  Valid images: {valid_images}")
    print(f"  Total colors: {total_colors}")
    
    if total_colors >= 100:
        print(f"✅ Training should work! (Need minimum 100 colors, have {total_colors})")
    else:
        print(f"❌ Not enough color data for training (need 100+, have {total_colors})")
    
    # Test K-means if we have enough data
    if total_colors >= 100:
        print(f"\n🎯 K-means would create {min(6, max(3, total_colors // 1000))} clusters")

if __name__ == "__main__":
    debug_stone_training()
