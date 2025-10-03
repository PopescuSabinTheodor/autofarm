#!/usr/bin/env python3
"""
Simple stone detection approach - analyze your dataset to find the best HSV ranges
"""

import cv2
import numpy as np
import os
import glob

def analyze_stone_dataset_simple(stone_dataset_dir):
    """Analyze stone dataset to find optimal HSV ranges (simpler than K-means)"""
    
    if not os.path.exists(stone_dataset_dir):
        print(f"❌ Directory '{stone_dataset_dir}' not found")
        return None
    
    # Find all stone images
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp']
    stone_images = []
    
    for ext in image_extensions:
        stone_images.extend(glob.glob(os.path.join(stone_dataset_dir, ext)))
    
    if len(stone_images) == 0:
        print(f"❌ No stone images found")
        return None
    
    print(f"🔍 Analyzing {len(stone_images)} stone images for optimal HSV ranges...")
    
    # Collect ALL valid stone colors (no clustering, just raw data)
    all_h_values = []
    all_s_values = []
    all_v_values = []
    
    for img_path in stone_images:
        try:
            stone_img = cv2.imread(img_path)
            if stone_img is None:
                continue
                
            # Convert to HSV
            stone_hsv = cv2.cvtColor(stone_img, cv2.COLOR_BGR2HSV)
            h, w = stone_hsv.shape[:2]
            
            print(f"  📷 {os.path.basename(img_path)}: {w}x{h}px")
            
            # Sample colors from entire stone (every pixel)
            for y in range(h):
                for x in range(w):
                    hsv_color = stone_hsv[y, x]
                    h_val, s_val, v_val = hsv_color[0], hsv_color[1], hsv_color[2]
                    
                    # Filter out very dark pixels (shadows) and very bright pixels (highlights)
                    if 30 < v_val < 220 and s_val > 20:  # Must have some color saturation
                        all_h_values.append(h_val)
                        all_s_values.append(s_val)
                        all_v_values.append(v_val)
                        
        except Exception as e:
            print(f"  ❌ Error processing {img_path}: {e}")
            continue
    
    if len(all_h_values) < 1000:
        print(f"❌ Not enough color data: {len(all_h_values)} pixels")
        return None
    
    # Convert to numpy arrays for analysis
    h_array = np.array(all_h_values)
    s_array = np.array(all_s_values)
    v_array = np.array(all_v_values)
    
    print(f"\n📊 Collected {len(all_h_values)} stone color pixels")
    
    # Calculate statistics for each channel
    h_min, h_max = np.min(h_array), np.max(h_array)
    s_min, s_max = np.min(s_array), np.max(s_array)
    v_min, v_max = np.min(v_array), np.max(v_array)
    
    h_mean, h_std = np.mean(h_array), np.std(h_array)
    s_mean, s_std = np.mean(s_array), np.std(s_array)
    v_mean, v_std = np.mean(v_array), np.std(v_array)
    
    # Calculate percentiles for more robust ranges
    h_p10, h_p90 = np.percentile(h_array, [10, 90])
    s_p10, s_p90 = np.percentile(s_array, [10, 90])
    v_p10, v_p90 = np.percentile(v_array, [10, 90])
    
    print(f"\n🎨 Stone Color Analysis:")
    print(f"HUE (H):")
    print(f"  Range: {h_min} - {h_max}")
    print(f"  Mean ± Std: {h_mean:.1f} ± {h_std:.1f}")
    print(f"  10th-90th percentile: {h_p10:.1f} - {h_p90:.1f}")
    
    print(f"SATURATION (S):")
    print(f"  Range: {s_min} - {s_max}")
    print(f"  Mean ± Std: {s_mean:.1f} ± {s_std:.1f}")
    print(f"  10th-90th percentile: {s_p10:.1f} - {s_p90:.1f}")
    
    print(f"VALUE (V):")
    print(f"  Range: {v_min} - {v_max}")
    print(f"  Mean ± Std: {v_mean:.1f} ± {v_std:.1f}")
    print(f"  10th-90th percentile: {v_p10:.1f} - {v_p90:.1f}")
    
    # Create optimal HSV ranges based on percentiles (more robust than min/max)
    # Use 5th-95th percentile for good coverage without outliers
    h_p05, h_p95 = np.percentile(h_array, [5, 95])
    s_p05, s_p95 = np.percentile(s_array, [5, 95])
    v_p05, v_p95 = np.percentile(v_array, [5, 95])
    
    # Add some padding for tolerance
    h_padding = max(5, (h_p95 - h_p05) * 0.1)  # 10% padding or minimum 5
    s_padding = max(10, (s_p95 - s_p05) * 0.1)
    v_padding = max(15, (v_p95 - v_p05) * 0.1)
    
    optimal_lower = [
        max(0, int(h_p05 - h_padding)),
        max(0, int(s_p05 - s_padding)),
        max(0, int(v_p05 - v_padding))
    ]
    
    optimal_upper = [
        min(179, int(h_p95 + h_padding)),
        min(255, int(s_p95 + s_padding)),
        min(255, int(v_p95 + v_padding))
    ]
    
    print(f"\n🎯 OPTIMAL STONE HSV RANGE:")
    print(f"Lower: [{optimal_lower[0]}, {optimal_lower[1]}, {optimal_lower[2]}]")
    print(f"Upper: [{optimal_upper[0]}, {optimal_upper[1]}, {optimal_upper[2]}]")
    
    return {
        'lower': optimal_lower,
        'upper': optimal_upper,
        'stats': {
            'h_mean': h_mean, 'h_std': h_std,
            's_mean': s_mean, 's_std': s_std,
            'v_mean': v_mean, 'v_std': v_std,
            'total_pixels': len(all_h_values)
        }
    }

if __name__ == "__main__":
    print("🧪 Simple Stone Dataset Analysis")
    result = analyze_stone_dataset_simple("stone_dataset")
    
    if result:
        print(f"\n✅ SUCCESS! Found optimal HSV range for your stones.")
        print(f"📋 Copy these values into your detection code:")
        print(f"lower_stone = np.array({result['lower']})")
        print(f"upper_stone = np.array({result['upper']})")
    else:
        print(f"\n❌ Analysis failed")
