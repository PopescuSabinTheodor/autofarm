#!/usr/bin/env python3
"""
Simple, working stone detector with reasonable thresholds
"""

import cv2
import numpy as np
import os
from mss import mss
import time


time.sleep(3)

def simple_stone_detection():
    """Simple stone detection with the original template.png"""
    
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
    
    # Simple template matching with multiple scales
    scales = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2]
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
        
        # Find matches above 0.4 threshold
        locations = np.where(result >= 0.4)
        
        print(f"🔍 Scale {scale:.1f}x: {len(locations[0])} matches above 0.4")
        
        for pt in zip(*locations[::-1]):
            match_x = pt[0] + scaled_template.shape[1] // 2
            match_y = pt[1] + scaled_template.shape[0] // 2
            confidence = result[pt[1], pt[0]]
            
            all_matches.append({
                'center': (match_x, match_y),
                'confidence': confidence,
                'scale': scale
            })
    
    # Sort by confidence
    all_matches.sort(key=lambda x: x['confidence'], reverse=True)
    
    # Simple NMS - remove matches too close to each other
    final_matches = []
    for match in all_matches:
        too_close = False
        for existing in final_matches:
            distance = np.sqrt((match['center'][0] - existing['center'][0])**2 + 
                             (match['center'][1] - existing['center'][1])**2)
            if distance < 100:  # 100 pixel minimum distance
                too_close = True
                break
        
        if not too_close:
            final_matches.append(match)
        
        if len(final_matches) >= 5:  # Max 5 detections
            break
    
    print(f"\n🎯 Final detections: {len(final_matches)}")
    for i, match in enumerate(final_matches):
        print(f"  Stone {i+1}: confidence={match['confidence']:.3f}, scale={match['scale']:.1f}x, pos={match['center']}")
    
    # Draw results
    result_frame = frame.copy()
    for i, match in enumerate(final_matches):
        center = match['center']
        cv2.circle(result_frame, center, 20, (0, 255, 0), 3)
        cv2.putText(result_frame, f"{match['confidence']:.2f}", 
                   (center[0]-30, center[1]-30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
    # Save debug image
    debug_folder = "debug"
    if not os.path.exists(debug_folder):
        os.makedirs(debug_folder)
    cv2.imwrite(os.path.join(debug_folder, 'debug_simple_detection.png'), result_frame)
    print(f"💾 Debug image saved: debug/debug_simple_detection.png")

if __name__ == "__main__":
    simple_stone_detection()
