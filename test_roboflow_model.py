#!/usr/bin/env python3
"""
Quick test of your Roboflow model
"""

from inference import get_model
import supervision as sv
import cv2
import numpy as np
from mss import mss
import json

def test_your_model():
    """Test your specific Roboflow model"""
    
    print("🧪 Testing Your Roboflow Model")
    print("=" * 40)
    print(f"Model ID: metin-iilr2/metin-vs81t-instant-1")
    
    try:
        # Load your model
        print("🔄 Loading your model...")
        model = get_model(model_id="metin-iilr2/metin-vs81t-instant-1")
        print("✅ Model loaded successfully!")
        
        # Capture screen
        print("📸 Capturing screen...")
        sct = mss()
        screenshot = sct.grab(sct.monitors[1])
        frame = np.array(screenshot)[:, :, :3]  # Remove alpha channel
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)  # Convert to BGR
        
        # Run detection
        print("🔍 Running stone detection...")
        results = model.infer(frame, confidence=0.5)[0]
        
        # Convert to supervision format
        detections = sv.Detections.from_inference(results)
        
        print(f"🎯 Found {len(detections)} stones!")
        
        # Print detection details
        for i in range(len(detections)):
            x1, y1, x2, y2 = detections.xyxy[i]
            confidence = detections.confidence[i]
            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)
            
            print(f"   Stone {i+1}: confidence={confidence:.3f}, center=({center_x}, {center_y})")
        
        # Save debug image
        if len(detections) > 0:
            # Create annotators
            bounding_box_annotator = sv.BoxAnnotator()
            label_annotator = sv.LabelAnnotator()
            
            # Annotate image
            annotated_image = bounding_box_annotator.annotate(
                scene=frame, detections=detections)
            annotated_image = label_annotator.annotate(
                scene=annotated_image, detections=detections)
            
            # Save debug image
            cv2.imwrite("debug_roboflow_test.png", annotated_image)
            print("💾 Debug image saved: debug_roboflow_test.png")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        print("\nPossible issues:")
        print("1. Check internet connection")
        print("2. Verify model ID is correct")
        print("3. Make sure model is deployed in Roboflow")
        return False

if __name__ == "__main__":
    test_your_model()
