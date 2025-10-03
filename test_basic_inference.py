#!/usr/bin/env python3
"""
Test basic inference with a public model first
"""

import os
from inference import get_model

def test_basic_model():
    """Test with a basic public model first"""
    
    print("🧪 Testing Basic Inference")
    print("=" * 30)
    
    try:
        # Test with a public model first
        print("🔄 Loading public YOLOv8n model...")
        model = get_model(model_id="yolov8n-640")
        print("✅ Public model loaded successfully!")
        
        # Test with a URL image
        print("🔍 Testing with sample image...")
        image = "https://media.roboflow.com/inference/people-walking.jpg"
        results = model.infer(image)
        
        print(f"🎯 Detection successful! Found {len(results)} result(s)")
        
        return True
        
    except Exception as e:
        print(f"❌ Basic test failed: {e}")
        return False

def test_your_model():
    """Test your specific model"""
    
    print("\n🎯 Testing Your Stone Model")
    print("=" * 35)
    
    # Set API key
    os.environ['ROBOFLOW_API_KEY'] = ''
    
    try:
        print("🔄 Loading your stone model...")
        print("Model ID: metin-iilr2/metin-vs81t-instant-1")
        
        model = get_model(model_id="metin-iilr2/metin-vs81t-instant-1")
        print("✅ Your model loaded successfully!")
        
        # Test with screen capture
        from mss import mss
        import numpy as np
        import cv2
        
        print("📸 Capturing screen...")
        sct = mss()
        screenshot = sct.grab(sct.monitors[1])
        frame = np.array(screenshot)[:, :, :3]
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        
        print("🔍 Running stone detection...")
        results = model.infer(frame, confidence=0.3)
        
        print(f"🎯 SUCCESS! Your model works!")
        print(f"   Results: {len(results)} detection(s)")
        
        # Save a test image
        cv2.imwrite("test_screen_capture.png", frame)
        print("💾 Screen capture saved: test_screen_capture.png")
        
        return True
        
    except Exception as e:
        print(f"❌ Your model test failed: {e}")
        return False

if __name__ == "__main__":
    # Test basic model first
    basic_success = test_basic_model()
    
    if basic_success:
        # Test your model
        your_success = test_your_model()
        
        if your_success:
            print("\n🎉 BOTH TESTS PASSED!")
            print("Your Roboflow model is ready to use!")
        else:
            print("\n⚠️ Basic model works, but your model has issues")
    else:
        print("\n❌ Basic inference not working - check installation")
