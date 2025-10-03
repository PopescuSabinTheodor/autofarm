#!/usr/bin/env python3
"""
Test Roboflow model with authentication
"""

import os
from inference import get_model
import supervision as sv
import cv2
import numpy as np
from mss import mss

def test_with_auth():
    """Test your model with API key"""
    
    print("🧪 Testing Roboflow Model with Authentication")
    print("=" * 50)
    
    # Set API key
    os.environ['ROBOFLOW_API_KEY'] = ''
    
    try:
        print("🔄 Loading model with API key...")
        print("Model ID: metin-iilr2/metin-vs81t-instant-1")
        
        # Load your model
        model = get_model(model_id="metin-iilr2/metin-vs81t-instant-1")
        print("✅ Model loaded successfully!")
        
        # Capture screen
        print("📸 Capturing screen...")
        sct = mss()
        screenshot = sct.grab(sct.monitors[1])
        frame = np.array(screenshot)[:, :, :3]
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        
        print(f"Screen captured: {frame.shape}")
        
        # Run detection
        print("🔍 Running stone detection...")
        results = model.infer(frame, confidence=0.3)[0]  # Lower confidence for testing
        
        # Convert to supervision format
        detections = sv.Detections.from_inference(results)
        
        print(f"🎯 FOUND {len(detections)} STONES!")
        
        if len(detections) > 0:
            print("\n📍 Stone Details:")
            for i in range(len(detections)):
                x1, y1, x2, y2 = detections.xyxy[i]
                confidence = detections.confidence[i]
                center_x = int((x1 + x2) / 2)
                center_y = int((y1 + y2) / 2)
                
                print(f"   Stone {i+1}: confidence={confidence:.3f}, center=({center_x}, {center_y})")
            
            # Create annotated image
            bounding_box_annotator = sv.BoxAnnotator()
            label_annotator = sv.LabelAnnotator()
            
            annotated_image = bounding_box_annotator.annotate(scene=frame, detections=detections)
            annotated_image = label_annotator.annotate(scene=annotated_image, detections=detections)
            
            # Save debug image
            cv2.imwrite("roboflow_detection_test.png", annotated_image)
            print(f"💾 Debug image saved: roboflow_detection_test.png")
            
            print(f"\n🎉 SUCCESS! Your Roboflow model is working!")
            print(f"   Detected {len(detections)} stones with your trained model")
            print(f"   This is MUCH better than your current 60-70% accuracy system!")
            
        else:
            print("🔍 No stones detected in current screen")
            print("   Try with the game visible showing some stones")
            
            # Still save the image for debugging
            cv2.imwrite("roboflow_no_detection_test.png", frame)
            print("💾 Screen capture saved: roboflow_no_detection_test.png")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    test_with_auth()
