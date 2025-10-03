#!/usr/bin/env python3
"""
Debug NMS to see what's happening with stone detection
"""

import cv2
import numpy as np
import os
from mss import mss
import time

time.sleep(3)

def debug_nms_detection():
    """Debug NMS stone detection"""
    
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
    
    # Use the known good parameters
    threshold = 0.4
    scales = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3]  # Test all scales
    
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
        
        print(f"🔍 Testing scale {scale}x: template size {scaled_template.shape}")
        
        # Template matching
        result = cv2.matchTemplate(frame_gray, scaled_template, cv2.TM_CCOEFF_NORMED)
        
        # Find all matches above threshold
        locations = np.where(result >= threshold)
        
        print(f"    Found {len(locations[0])} matches above {threshold}")
        
        for pt in zip(*locations[::-1]):
            match_x = pt[0] + scaled_template.shape[1] // 2
            match_y = pt[1] + scaled_template.shape[0] // 2
            confidence = result[pt[1], pt[0]]
            
            all_matches.append({
                'center': (match_x, match_y),
                'confidence': confidence,
                'scale': scale
            })
    
    print(f"📊 Found {len(all_matches)} raw matches")
    
    # Sort by confidence
    all_matches.sort(key=lambda x: x['confidence'], reverse=True)
    
    # Show all matches before NMS
    print("\n🎯 All matches before NMS:")
    for i, match in enumerate(all_matches):
        print(f"  Match {i+1}: confidence={match['confidence']:.3f}, pos={match['center']}")
    
    # Test different NMS distances
    test_distances = [30, 40, 50, 60, 80, 100]
    
    print(f"\n🧪 Testing different NMS distances:")
    
    best_distance = 40
    best_count = 0
    
    for min_distance in test_distances:
        final_matches = []
        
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
        
        print(f"  Distance {min_distance}px: {len(final_matches)} stones remain")
        
        # Pick distance that keeps most stones (aim for 15-25)
        if 15 <= len(final_matches) <= 30 and len(final_matches) > best_count:
            best_distance = min_distance
            best_count = len(final_matches)
    
    print(f"\n🎯 Best NMS distance: {best_distance}px (keeps {best_count} stones)")
    
    # Apply best NMS
    final_matches = []
    for match in all_matches:
        too_close = False
        for existing in final_matches:
            distance = np.sqrt((match['center'][0] - existing['center'][0])**2 + 
                             (match['center'][1] - existing['center'][1])**2)
            if distance < best_distance:
                too_close = True
                break
        
        if not too_close:
            final_matches.append(match)
    
    print(f"\n🎯 Final detections: {len(final_matches)}")
    for i, match in enumerate(final_matches):
        print(f"  Stone {i+1}: confidence={match['confidence']:.3f}, pos={match['center']}")
    
    # Draw results - show both raw and final
    result_frame = frame.copy()
    
    # Draw all raw matches in red (small circles)
    for match in all_matches:
        center = match['center']
        cv2.circle(result_frame, center, 8, (0, 0, 255), 1)  # Small red circles
    
    # Draw final matches in green (larger circles with numbers)
    for i, match in enumerate(final_matches):
        center = match['center']
        cv2.circle(result_frame, center, 20, (0, 255, 0), 3)  # Large green circles
        cv2.putText(result_frame, f"{i+1}", 
                   (center[0]-8, center[1]+8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(result_frame, f"{match['confidence']:.2f}", 
                   (center[0]-25, center[1]-25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    
    # Add legend
    cv2.putText(result_frame, f"Red: {len(all_matches)} raw matches", 
               (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    cv2.putText(result_frame, f"Green: {len(final_matches)} final stones", 
               (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.putText(result_frame, f"NMS distance: {best_distance}px", 
               (20, 130), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    # Save debug image
    debug_folder = "debug"
    if not os.path.exists(debug_folder):
        os.makedirs(debug_folder)
    cv2.imwrite(os.path.join(debug_folder, 'debug_nms_analysis.png'), result_frame)
    print(f"💾 Debug image saved: debug/debug_nms_analysis.png")
    
    return final_matches

if __name__ == "__main__":
    debug_nms_detection()
