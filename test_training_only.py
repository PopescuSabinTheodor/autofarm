#!/usr/bin/env python3
"""
Test ONLY the stone training function to see if it works
"""

import cv2
import numpy as np
import os
import glob

def train_stone_kmeans_test(stone_dataset_dir, debug_mode=True):
    """Test version of the stone training function with extra debugging"""
    
    print(f"🔍 Starting stone training test...")
    print(f"Dataset directory: {stone_dataset_dir}")
    print(f"Debug mode: {debug_mode}")
    
    if not os.path.exists(stone_dataset_dir):
        print(f"❌ Directory '{stone_dataset_dir}' not found")
        return None, None
    else:
        print(f"✅ Directory found")
    
    # Find all image files in the dataset directory
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp']
    stone_images = []
    
    for ext in image_extensions:
        pattern = os.path.join(stone_dataset_dir, ext)
        matches = glob.glob(pattern)
        stone_images.extend(matches)
        print(f"  Pattern {ext}: {len(matches)} files")
    
    if len(stone_images) == 0:
        print(f"❌ No stone images found")
        return None, None
    
    print(f"✅ Found {len(stone_images)} stone images")
    for img in stone_images:
        print(f"  - {os.path.basename(img)}")
    
    print(f"\n🎓 Training stone detection from {len(stone_images)} stone samples...")
    
    # Collect all colors from stone dataset
    all_stone_colors = []
    valid_images = 0
    
    for img_path in stone_images:
        try:
            print(f"\n📷 Processing: {os.path.basename(img_path)}")
            stone_img = cv2.imread(img_path)
            if stone_img is None:
                print(f"  ❌ Could not load image")
                continue
                
            # Convert to HSV
            stone_hsv = cv2.cvtColor(stone_img, cv2.COLOR_BGR2HSV)
            h, w = stone_hsv.shape[:2]
            print(f"  ✅ Loaded: {w}x{h} pixels")
            
            # Sample colors from the entire stone image (every 2nd pixel for performance)
            image_colors = 0
            for y in range(0, h, 2):
                for x in range(0, w, 2):
                    hsv_color = stone_hsv[y, x]
                    # Filter out very dark or very bright pixels (shadows/highlights)
                    if 20 < hsv_color[2] < 240:  # Value between 20-240
                        all_stone_colors.append(hsv_color)
                        image_colors += 1
            
            print(f"  ✅ Extracted {image_colors} valid colors")
            valid_images += 1
                
        except Exception as e:
            print(f"  ❌ Error processing {img_path}: {e}")
            continue
    
    print(f"\n📊 Collection complete:")
    print(f"  Valid images: {valid_images}")
    print(f"  Total colors: {len(all_stone_colors)}")
    
    if len(all_stone_colors) < 100:
        print(f"❌ Not enough stone color data ({len(all_stone_colors)} samples, need 100+)")
        return None, None
    
    print(f"✅ Sufficient color data for training")
    
    # Use K-means to find the main stone color clusters
    print(f"\n🎯 Running K-means clustering...")
    colors_array = np.array(all_stone_colors, dtype=np.float32)
    n_clusters = min(6, max(3, len(all_stone_colors) // 1000))  # 3-6 clusters for stone variations
    print(f"  Clusters: {n_clusters}")
    print(f"  Data shape: {colors_array.shape}")
    
    try:
        # OpenCV K-means
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        _, labels, centers = cv2.kmeans(colors_array, n_clusters, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
        print(f"✅ K-means clustering successful")
    except Exception as e:
        print(f"❌ K-means clustering failed: {e}")
        return None, None
    
    # Count pixels per cluster to get confidence scores
    unique_labels, cluster_counts = np.unique(labels.flatten(), return_counts=True)
    sorted_indices = np.argsort(cluster_counts)[::-1]
    
    # Create stone color profile with confidence scores
    stone_color_profile = []
    for i in sorted_indices:
        cluster_idx = unique_labels[i]
        color = centers[cluster_idx]
        confidence = cluster_counts[i] / len(all_stone_colors)
        stone_color_profile.append({
            'color': color,
            'confidence': confidence,
            'sample_count': cluster_counts[i]
        })
    
    print(f"\n🎨 Stone color profile created:")
    for i, profile in enumerate(stone_color_profile):
        color = profile['color']
        conf = profile['confidence']
        count = profile['sample_count']
        print(f"  Cluster {i+1}: H={color[0]:.1f}, S={color[1]:.1f}, V={color[2]:.1f} (confidence={conf:.3f}, samples={count})")
    
    print(f"\n✅ Training completed successfully!")
    return stone_color_profile, n_clusters

if __name__ == "__main__":
    print("🧪 Testing stone dataset training...")
    profile, clusters = train_stone_kmeans_test("stone_dataset")
    
    if profile is not None:
        print(f"\n🎉 SUCCESS: Training worked with {clusters} clusters!")
    else:
        print(f"\n💥 FAILED: Training did not work")
