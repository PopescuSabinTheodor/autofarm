#!/usr/bin/env python3
"""
Test what template matching scores we actually get
"""

import cv2
import numpy as np
import os
import glob
from mss import mss

def test_template_scores():
    """Test template matching scores to find appropriate thresholds"""
    
    # Load one stone template
    stone_dataset_dir = "stone_dataset"
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp']
    stone_images = []
    
    for ext in image_extensions:
        stone_images.extend(glob.glob(os.path.join(stone_dataset_dir, ext)))
    
    if len(stone_images) == 0:
        print("❌ No stone images found")
        return
    
    # Take first stone image
    stone_path = stone_images[0]
    stone_img = cv2.imread(stone_path)
    stone_gray = cv2.cvtColor(stone_img, cv2.COLOR_BGR2GRAY)
    
    print(f"🔍 Testing with template: {os.path.basename(stone_path)}")
    print(f"Template size: {stone_gray.shape}")
    
    # Capture current screen
    sct = mss()
    monitor = sct.monitors[1]
    frame_bgra = np.array(sct.grab(monitor))
    frame = frame_bgra[:, :, :3]
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    print(f"Screen size: {frame_gray.shape}")
    
    # Test different scales
    scales = [0.5, 0.7, 1.0, 1.3, 1.5]
    
    for scale in scales:
        if scale != 1.0:
            new_w = max(15, int(stone_gray.shape[1] * scale))
            new_h = max(15, int(stone_gray.shape[0] * scale))
            scaled_template = cv2.resize(stone_gray, (new_w, new_h))
        else:
            scaled_template = stone_gray
        
        if (scaled_template.shape[0] > frame_gray.shape[0] or 
            scaled_template.shape[1] > frame_gray.shape[1]):
            print(f"❌ Scale {scale:.1f}x too big: {scaled_template.shape}")
            continue
        
        # Template matching
        result = cv2.matchTemplate(frame_gray, scaled_template, cv2.TM_CCOEFF_NORMED)
        
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
        
        print(f"📊 Scale {scale:.1f}x ({scaled_template.shape}): max_score={max_val:.3f}, min_score={min_val:.3f}")
        
        # Find all matches above different thresholds
        thresholds = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
        for threshold in thresholds:
            locations = np.where(result >= threshold)
            count = len(locations[0])
            print(f"  Threshold {threshold:.1f}: {count} matches")
    
    print("\n🎯 Recommended thresholds:")
    print("  - Conservative (few false positives): 0.5-0.6")
    print("  - Balanced: 0.4-0.5") 
    print("  - Liberal (catch more stones): 0.3-0.4")

if __name__ == "__main__":
    test_template_scores()
