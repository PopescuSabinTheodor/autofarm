#!/usr/bin/env python3
"""
Setup script for running Roboflow model locally
"""

import os
import subprocess
import sys
import requests
import zipfile
from pathlib import Path

def install_requirements():
    """Install required packages for local YOLO model"""
    
    requirements = [
        "ultralytics",  # YOLOv8/YOLOv11
        "torch",        # PyTorch
        "torchvision",  # Computer vision
        "pillow",       # Image processing
        "opencv-python", # Already have this
        "numpy"         # Already have this
    ]
    
    print("📦 Installing required packages for local YOLO model...")
    
    for package in requirements:
        try:
            print(f"   Installing {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        except subprocess.CalledProcessError as e:
            print(f"   ⚠️ Failed to install {package}: {e}")
            print(f"   Try manually: pip install {package}")
    
    print("✅ Package installation complete!")

def download_roboflow_model():
    """Guide user through downloading their Roboflow model"""
    
    print("\n🔽 How to Download Your Roboflow Model:")
    print("=" * 50)
    
    print("1. Go to your Roboflow project dashboard")
    print("2. Click on your trained model version")
    print("3. Click 'Export Dataset'")
    print("4. Choose format: 'YOLOv8' or 'YOLOv5 PyTorch'")
    print("5. Select 'Download ZIP'")
    print("6. Extract the ZIP file to this folder")
    
    print("\n📁 Expected folder structure after extraction:")
    print("roboflow_model/")
    print("├── train/")
    print("│   ├── images/")
    print("│   └── labels/")
    print("├── valid/")
    print("│   ├── images/")
    print("│   └── labels/")
    print("├── test/ (optional)")
    print("├── data.yaml")
    print("└── README.roboflow.txt")
    
    model_dir = input("\nEnter the path to your extracted model folder (default: roboflow_model): ").strip()
    if not model_dir:
        model_dir = "roboflow_model"
    
    return model_dir

def create_local_detector():
    """Create local YOLO detector class"""
    
    detector_code = '''#!/usr/bin/env python3
"""
Local YOLO Stone Detector using downloaded Roboflow model
"""

import cv2
import numpy as np
from ultralytics import YOLO
import os
from pathlib import Path

class LocalYOLODetector:
    def __init__(self, model_path="roboflow_model/weights/best.pt", confidence_threshold=0.5):
        """
        Initialize local YOLO detector
        
        Args:
            model_path: Path to your downloaded .pt model file
            confidence_threshold: Minimum confidence for detections (0.0-1.0)
        """
        self.confidence_threshold = confidence_threshold
        
        # Load the model
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        print(f"🔄 Loading YOLO model from: {model_path}")
        self.model = YOLO(model_path)
        print("✅ YOLO model loaded successfully!")
        
    def detect_stones(self, image):
        """
        Detect stones in an image
        
        Args:
            image: OpenCV image (BGR format)
            
        Returns:
            List of detections with format:
            [{'center': (x, y), 'bbox': (x, y, w, h), 'confidence': float}]
        """
        
        # Run inference
        results = self.model(image, conf=self.confidence_threshold, verbose=False)
        
        detections = []
        
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    # Get coordinates (xyxy format)
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = box.conf[0].cpu().numpy()
                    
                    # Convert to center and bbox format
                    center_x = int((x1 + x2) / 2)
                    center_y = int((y1 + y2) / 2)
                    width = int(x2 - x1)
                    height = int(y2 - y1)
                    
                    detections.append({
                        'center': (center_x, center_y),
                        'bbox': (int(x1), int(y1), width, height),
                        'confidence': float(confidence),
                        'method': 'YOLO'
                    })
        
        return detections
    
    def detect_stones_from_screen(self, screen_region=None):
        """
        Detect stones from screen capture
        
        Args:
            screen_region: (x, y, width, height) or None for full screen
            
        Returns:
            List of detections
        """
        from mss import mss
        
        sct = mss()
        
        if screen_region:
            monitor = {
                "top": screen_region[1],
                "left": screen_region[0], 
                "width": screen_region[2],
                "height": screen_region[3]
            }
        else:
            monitor = sct.monitors[1]  # Primary monitor
        
        # Capture screen
        screenshot = sct.grab(monitor)
        frame = np.array(screenshot)[:, :, :3]  # Remove alpha channel
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)  # Convert to BGR
        
        return self.detect_stones(frame)
    
    def draw_detections(self, image, detections):
        """
        Draw detection boxes on image
        
        Args:
            image: OpenCV image
            detections: List of detections from detect_stones()
            
        Returns:
            Image with drawn detections
        """
        result_image = image.copy()
        
        for detection in detections:
            center = detection['center']
            bbox = detection['bbox']
            confidence = detection['confidence']
            
            # Draw bounding box
            x, y, w, h = bbox
            cv2.rectangle(result_image, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Draw center point
            cv2.circle(result_image, center, 5, (0, 0, 255), -1)
            
            # Draw confidence text
            text = f"{confidence:.2f}"
            cv2.putText(result_image, text, (x, y - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        return result_image

def test_local_detector():
    """Test the local detector"""
    
    print("🧪 Testing Local YOLO Detector")
    print("=" * 40)
    
    try:
        # Initialize detector
        detector = LocalYOLODetector()
        
        # Test with screen capture
        print("📸 Capturing screen and detecting stones...")
        detections = detector.detect_stones_from_screen()
        
        print(f"🎯 Found {len(detections)} stones:")
        for i, det in enumerate(detections):
            print(f"   Stone {i+1}: confidence={det['confidence']:.3f}, center={det['center']}")
        
        # Save debug image if any detections
        if detections:
            from mss import mss
            sct = mss()
            screenshot = sct.grab(sct.monitors[1])
            frame = np.array(screenshot)[:, :, :3]
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            debug_image = detector.draw_detections(frame, detections)
            cv2.imwrite("debug_yolo_detections.png", debug_image)
            print("💾 Debug image saved: debug_yolo_detections.png")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    test_local_detector()
'''
    
    with open("local_yolo_detector.py", "w") as f:
        f.write(detector_code)
    
    print("✅ Created local detector: local_yolo_detector.py")

def create_integration_script():
    """Create script to integrate YOLO with existing system"""
    
    integration_code = '''#!/usr/bin/env python3
"""
Integration script: Replace existing detection with YOLO model
"""

import cv2
import numpy as np
from mss import mss
import pyautogui
import time
import os

# Import your new YOLO detector
try:
    from local_yolo_detector import LocalYOLODetector
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("❌ YOLO detector not available")

# Import existing system components
try:
    from template_detector import find_window_at_point, is_admin
    EXISTING_SYSTEM = True
except ImportError:
    EXISTING_SYSTEM = False

class YOLOStoneBot:
    def __init__(self, model_path="roboflow_model/weights/best.pt"):
        """Initialize YOLO-powered stone bot"""
        
        if not YOLO_AVAILABLE:
            raise ImportError("YOLO detector not available. Run roboflow_local_setup.py first.")
        
        self.detector = LocalYOLODetector(model_path, confidence_threshold=0.5)
        self.last_detection_time = 0
        self.detection_interval = 1.0  # Detect every 1 second
        self.click_delay = 0.1  # Delay between clicks
        
        print("🤖 YOLO Stone Bot initialized!")
    
    def run_detection_loop(self, max_runtime=None):
        """
        Main detection and clicking loop
        
        Args:
            max_runtime: Maximum runtime in seconds (None for infinite)
        """
        
        print("🚀 Starting YOLO stone detection loop...")
        print("Press Ctrl+C to stop")
        
        start_time = time.time()
        total_detections = 0
        total_clicks = 0
        
        try:
            while True:
                current_time = time.time()
                
                # Check max runtime
                if max_runtime and (current_time - start_time) > max_runtime:
                    print(f"⏰ Max runtime ({max_runtime}s) reached")
                    break
                
                # Check if it's time for next detection
                if current_time - self.last_detection_time >= self.detection_interval:
                    
                    # Detect stones
                    detections = self.detector.detect_stones_from_screen()
                    self.last_detection_time = current_time
                    
                    if detections:
                        print(f"🎯 Found {len(detections)} stones")
                        total_detections += len(detections)
                        
                        # Click on each stone
                        for i, detection in enumerate(detections):
                            center = detection['center']
                            confidence = detection['confidence']
                            
                            print(f"   Clicking stone {i+1} at {center} (confidence: {confidence:.3f})")
                            
                            # Click the stone
                            pyautogui.click(center[0], center[1])
                            total_clicks += 1
                            
                            # Small delay between clicks
                            time.sleep(self.click_delay)
                    
                    else:
                        print("🔍 No stones detected")
                
                # Small sleep to prevent excessive CPU usage
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            print("\\n⏹️ Detection loop stopped by user")
        
        # Print statistics
        runtime = time.time() - start_time
        print(f"\\n📊 Session Statistics:")
        print(f"   Runtime: {runtime:.1f} seconds")
        print(f"   Total detections: {total_detections}")
        print(f"   Total clicks: {total_clicks}")
        print(f"   Detections per minute: {(total_detections / runtime * 60):.1f}")
        print(f"   Clicks per minute: {(total_clicks / runtime * 60):.1f}")

def main():
    """Main function"""
    
    print("🎯 YOLO Stone Bot - Advanced Detection")
    print("=" * 50)
    
    # Check admin privileges
    if EXISTING_SYSTEM and not is_admin():
        print("⚠️ WARNING: Not running as Administrator!")
        print("Some clicking features may not work properly.")
        response = input("Continue anyway? (y/n): ").lower().strip()
        if response != 'y':
            return
    
    # Check model file
    model_path = "roboflow_model/weights/best.pt"
    if not os.path.exists(model_path):
        print(f"❌ Model file not found: {model_path}")
        print("Please download your Roboflow model first!")
        print("Run: python roboflow_local_setup.py")
        return
    
    try:
        # Initialize bot
        bot = YOLOStoneBot(model_path)
        
        # Configuration
        print("\\n⚙️ Configuration:")
        runtime = input("Max runtime in seconds (Enter for infinite): ").strip()
        max_runtime = int(runtime) if runtime else None
        
        confidence = input("Confidence threshold (0.1-0.9, default 0.5): ").strip()
        if confidence:
            bot.detector.confidence_threshold = float(confidence)
        
        interval = input("Detection interval in seconds (default 1.0): ").strip()
        if interval:
            bot.detection_interval = float(interval)
        
        print(f"\\n🎮 Starting bot with:")
        print(f"   Confidence threshold: {bot.detector.confidence_threshold}")
        print(f"   Detection interval: {bot.detection_interval}s")
        print(f"   Max runtime: {max_runtime or 'Infinite'}")
        
        # Start the bot
        bot.run_detection_loop(max_runtime)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Make sure you've set up the YOLO detector properly.")

if __name__ == "__main__":
    main()
'''
    
    with open("yolo_stone_bot.py", "w") as f:
        f.write(integration_code)
    
    print("✅ Created YOLO integration: yolo_stone_bot.py")

def main():
    print("🤖 Roboflow Local Model Setup")
    print("=" * 40)
    
    print("This will help you set up your Roboflow model to run locally.")
    print()
    
    # Install requirements
    install_req = input("Install required packages? (y/n): ").lower().strip()
    if install_req == 'y':
        install_requirements()
    
    print()
    
    # Guide model download
    download_roboflow_model()
    
    print()
    
    # Create detector files
    create_local_detector()
    create_integration_script()
    
    print()
    print("🎉 Setup Complete!")
    print()
    print("📋 Next Steps:")
    print("1. Download your model from Roboflow (see instructions above)")
    print("2. Extract to 'roboflow_model/' folder")
    print("3. Test with: python local_yolo_detector.py")
    print("4. Run bot with: python yolo_stone_bot.py")
    print()
    print("💡 Your YOLO model will be much more accurate than the current system!")

if __name__ == "__main__":
    main()
