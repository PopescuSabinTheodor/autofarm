#!/usr/bin/env python3
"""
Better stone detector with lower thresholds to catch all stones
"""

import cv2
import numpy as np
import os
from mss import mss
import time

time.sleep(3)

def better_stone_detection():
    """Better stone detection with lower thresholds"""
    
    # Load the original template
    if not os.path.exists("template.png"):
        print("❌ template.png not found")
        return
    
    template = cv2.imread("template.png", cv2.IMREAD_GRAYSCALE)
    print(f"📏 Template size: {template.shape}")
    
    # Capture screen
    sct = mss()
    monitor = sct.monitors[1]
    frame_bgra = np.array(sct.grab(monitor))
    frame = frame_bgra[:, :, :3]
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    print(f"📺 Screen size: {frame_gray.shape}")
    
    # Test different thresholds to see what works
    test_thresholds = [0.25, 0.3, 0.35, 0.4]
    best_threshold = 0.3
    best_count = 0
    
    print("\n🧪 Testing different thresholds:")
    
    for threshold in test_thresholds:
        total_matches = 0
        
        # Test with a few key scales
        test_scales = [0.7, 0.8, 0.9, 1.0, 1.1]
        
        for scale in test_scales:
            # Scale template
            if scale != 1.0:
                new_w = max(20, int(template.shape[1] * scale))
                new_h = max(20, int(template.shape[0] * scale))
                scaled_template = cv2.resize(template, (new_w, new_h))
            else:
                scaled_template = template
            
            if (scaled_template.shape[0] > frame_gray.shape[0] or 
                scaled_template.shape[1] > frame_gray.shape[1]):
                continue
            
            # Template matching
            result = cv2.matchTemplate(frame_gray, scaled_template, cv2.TM_CCOEFF_NORMED)
            locations = np.where(result >= threshold)
            total_matches += len(locations[0])
        
        print(f"  Threshold {threshold:.2f}: {total_matches} total matches")
        
        # Pick threshold that gives us around 20-40 matches (reasonable for ~30 stones)
        if 20 <= total_matches <= 50 and total_matches > best_count:
            best_threshold = threshold
            best_count = total_matches
    
    print(f"\n🎯 Using threshold: {best_threshold} (expected ~{best_count} matches)")
    
    # Now do the real detection with the best threshold
    scales = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3]
    all_matches = []
    
    for scale in scales:
        # Scale template
        if scale != 1.0:
            new_w = max(20, int(template.shape[1] * scale))
            new_h = max(20, int(template.shape[0] * scale))
            scaled_template = cv2.resize(template, (new_w, new_h))
        else:
            scaled_template = template
        
        if (scaled_template.shape[0] > frame_gray.shape[0] or 
            scaled_template.shape[1] > frame_gray.shape[1]):
            continue
        
        # Template matching
        result = cv2.matchTemplate(frame_gray, scaled_template, cv2.TM_CCOEFF_NORMED)
        
        # Find matches above best threshold
        locations = np.where(result >= best_threshold)
        
        print(f"🔍 Scale {scale:.1f}x: {len(locations[0])} matches above {best_threshold}")
        
        for pt in zip(*locations[::-1]):
            match_x = pt[0] + scaled_template.shape[1] // 2
            match_y = pt[1] + scaled_template.shape[0] // 2
            confidence = result[pt[1], pt[0]]
            
            all_matches.append({
                'center': (match_x, match_y),
                'confidence': confidence,
                'scale': scale
            })
    
    print(f"\n📊 Total raw matches: {len(all_matches)}")
    
    # Sort by confidence
    all_matches.sort(key=lambda x: x['confidence'], reverse=True)
    
    # Less aggressive NMS - allow closer stones since they're scattered
    final_matches = []
    min_distance = 50  # Much smaller distance to allow more stones
    
    for match in all_matches:
        too_close = False
        for existing in final_matches:
            distance = np.sqrt((match['center'][0] - existing['center'][0])**2 + 
                             (match['center'][1] - existing['center'][1])**2)
            if distance < min_distance:
                too_close = True
                break
        
        if not too_close:
            final_matches.append(match)
        
        # Allow more detections to catch all stones
        if len(final_matches) >= 25:  # Increased from 5 to 25
            break
    
    print(f"\n🎯 Final detections after NMS: {len(final_matches)}")
    
    # Show top 10 detections
    for i, match in enumerate(final_matches[:10]):
        print(f"  Stone {i+1}: confidence={match['confidence']:.3f}, scale={match['scale']:.1f}x, pos={match['center']}")
    
    if len(final_matches) > 10:
        print(f"  ... and {len(final_matches) - 10} more stones")
    
    # Draw results
    result_frame = frame.copy()
    for i, match in enumerate(final_matches):
        center = match['center']
        
        # Color code by confidence
        if match['confidence'] > 0.4:
            color = (0, 255, 0)  # Green for high confidence
        elif match['confidence'] > 0.35:
            color = (0, 255, 255)  # Yellow for medium confidence
        else:
            color = (0, 165, 255)  # Orange for lower confidence
        
        cv2.circle(result_frame, center, 15, color, 2)
        cv2.putText(result_frame, f"{match['confidence']:.2f}", 
                   (center[0]-20, center[1]-20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        # Number the first 10
        if i < 10:
            cv2.putText(result_frame, f"{i+1}", 
                       (center[0]-5, center[1]+5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    # Save debug image
    debug_folder = "debug"
    if not os.path.exists(debug_folder):
        os.makedirs(debug_folder)
    cv2.imwrite(os.path.join(debug_folder, 'debug_better_detection.png'), result_frame)
    print(f"💾 Debug image saved: debug/debug_better_detection.png")
    
    return final_matches

if __name__ == "__main__":
    better_stone_detection()
