#!/usr/bin/env python3
"""
Quick test script to see the stone dataset training results
"""

import cv2
import numpy as np
import os
import glob

def test_stone_dataset():
    """Test the stone dataset and show what colors are detected"""
    stone_dataset_dir = "stone_dataset"
    
    if not os.path.exists(stone_dataset_dir):
        print(f"❌ Directory '{stone_dataset_dir}' not found")
        return
    
    # Find all image files
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp']
    stone_images = []
    
    for ext in image_extensions:
        stone_images.extend(glob.glob(os.path.join(stone_dataset_dir, ext)))
    
    if len(stone_images) == 0:
        print(f"❌ No stone images found in '{stone_dataset_dir}'")
        return
    
    print(f"🎓 Found {len(stone_images)} stone samples:")
    for img_path in stone_images:
        print(f"  - {os.path.basename(img_path)}")
    
    print(f"\n📊 Analyzing stone colors...")
    
    # Collect all colors from stone dataset
    all_stone_colors = []
    valid_images = 0
    
    for img_path in stone_images:
        try:
            stone_img = cv2.imread(img_path)
            if stone_img is None:
                print(f"  ⚠️ Could not load: {os.path.basename(img_path)}")
                continue
                
            # Convert to HSV
            stone_hsv = cv2.cvtColor(stone_img, cv2.COLOR_BGR2HSV)
            h, w = stone_hsv.shape[:2]
            
            # Sample colors from the entire stone image
            stone_colors_sample = []
            for y in range(0, h, 2):
                for x in range(0, w, 2):
                    hsv_color = stone_hsv[y, x]
                    # Filter out very dark or very bright pixels
                    if 20 < hsv_color[2] < 240:
                        all_stone_colors.append(hsv_color)
                        stone_colors_sample.append(hsv_color)
            
            valid_images += 1
            
            # Show basic stats for this image
            if len(stone_colors_sample) > 0:
                sample_array = np.array(stone_colors_sample)
                h_mean = np.mean(sample_array[:, 0])
                s_mean = np.mean(sample_array[:, 1])
                v_mean = np.mean(sample_array[:, 2])
                print(f"  ✅ {os.path.basename(img_path)}: {w}x{h}px, {len(stone_colors_sample)} colors, avg HSV=({h_mean:.1f}, {s_mean:.1f}, {v_mean:.1f})")
            else:
                print(f"  ⚠️ {os.path.basename(img_path)}: No valid colors found")
                
        except Exception as e:
            print(f"  ❌ Error processing {img_path}: {e}")
            continue
    
    if len(all_stone_colors) < 100:
        print(f"\n❌ Not enough stone color data ({len(all_stone_colors)} samples)")
        return
    
    print(f"\n📈 Total: {len(all_stone_colors)} color samples from {valid_images} stone images")
    
    # Use K-means to find the main stone color clusters
    colors_array = np.array(all_stone_colors, dtype=np.float32)
    n_clusters = min(6, max(3, len(all_stone_colors) // 1000))
    
    print(f"🎯 Running K-means clustering with {n_clusters} clusters...")
    
    # OpenCV K-means
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(colors_array, n_clusters, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
    
    # Count pixels per cluster
    unique_labels, cluster_counts = np.unique(labels.flatten(), return_counts=True)
    sorted_indices = np.argsort(cluster_counts)[::-1]
    
    print(f"\n🎨 Stone color clusters (sorted by frequency):")
    for i in sorted_indices:
        cluster_idx = unique_labels[i]
        color = centers[cluster_idx]
        confidence = cluster_counts[i] / len(all_stone_colors)
        print(f"  Cluster {cluster_idx+1}: H={color[0]:.1f}, S={color[1]:.1f}, V={color[2]:.1f} (confidence={confidence:.3f}, samples={cluster_counts[i]})")
    
    print(f"\n✅ Stone dataset training would be successful!")
    print(f"💡 The system will use these {n_clusters} color clusters to detect stones in the game.")

if __name__ == "__main__":
    test_stone_dataset()
