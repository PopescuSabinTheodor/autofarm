#!/usr/bin/env python3
"""
Setup script for using Roboflow model via API (cloud-based)
"""

import os
import subprocess
import sys
import requests
import json

def install_roboflow_api():
    """Install Roboflow API package"""
    
    print("📦 Installing Roboflow API package...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "roboflow"])
        print("✅ Roboflow package installed!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install roboflow: {e}")
        return False

def get_api_credentials():
    """Get API credentials from user"""
    
    print("\n🔑 Roboflow API Setup")
    print("=" * 30)
    
    print("To use the API, you need:")
    print("1. Your API key")
    print("2. Your project name") 
    print("3. Your model version")
    
    print("\n📋 How to find these:")
    print("1. Go to your Roboflow project")
    print("2. Click on your model version")
    print("3. Go to 'Deploy' tab")
    print("4. Select 'Python' → 'pip install roboflow'")
    print("5. Copy the example code - it contains all the info!")
    
    print("\nExample code looks like:")
    print("```python")
    print("from roboflow import Roboflow")
    print("rf = Roboflow(api_key='YOUR_API_KEY')")
    print("project = rf.workspace().project('stone-detection-abc123')")
    print("model = project.version(1).model")
    print("```")
    
    api_key = input("\nEnter your API key: ").strip()
    project_name = input("Enter your project name: ").strip()
    version = input("Enter your model version (default: 1): ").strip()
    
    if not version:
        version = "1"
    
    return {
        "api_key": api_key,
        "project_name": project_name,
        "version": int(version)
    }

def create_api_detector():
    """Create API-based detector class"""
    
    detector_code = '''#!/usr/bin/env python3
"""
Roboflow API Stone Detector (cloud-based)
"""

import cv2
import numpy as np
import os
import json
from roboflow import Roboflow

class RoboflowAPIDetector:
    def __init__(self, api_key, project_name, version=1, confidence_threshold=50):
        """
        Initialize Roboflow API detector
        
        Args:
            api_key: Your Roboflow API key
            project_name: Your project name (e.g., 'stone-detection-abc123')
            version: Model version number
            confidence_threshold: Minimum confidence (0-100)
        """
        self.confidence_threshold = confidence_threshold
        
        print(f"🔄 Connecting to Roboflow API...")
        print(f"   Project: {project_name}")
        print(f"   Version: {version}")
        
        try:
            # Initialize Roboflow
            rf = Roboflow(api_key=api_key)
            project = rf.workspace().project(project_name)
            self.model = project.version(version).model
            
            print("✅ Connected to Roboflow API successfully!")
            
        except Exception as e:
            print(f"❌ Failed to connect to Roboflow API: {e}")
            raise
    
    def detect_stones(self, image_path_or_array):
        """
        Detect stones using Roboflow API
        
        Args:
            image_path_or_array: Path to image file OR numpy array
            
        Returns:
            List of detections with format:
            [{'center': (x, y), 'bbox': (x, y, w, h), 'confidence': float}]
        """
        
        try:
            # Handle numpy array input
            if isinstance(image_path_or_array, np.ndarray):
                # Save temporary image
                temp_path = "temp_detection_image.jpg"
                cv2.imwrite(temp_path, image_path_or_array)
                image_input = temp_path
                cleanup_temp = True
            else:
                image_input = image_path_or_array
                cleanup_temp = False
            
            # Run prediction
            prediction = self.model.predict(image_input, confidence=self.confidence_threshold)
            
            # Clean up temporary file
            if cleanup_temp and os.path.exists(temp_path):
                os.remove(temp_path)
            
            # Parse results
            detections = []
            
            if hasattr(prediction, 'json') and 'predictions' in prediction.json:
                for pred in prediction.json['predictions']:
                    # Roboflow returns center coordinates and dimensions
                    center_x = int(pred['x'])
                    center_y = int(pred['y'])
                    width = int(pred['width'])
                    height = int(pred['height'])
                    confidence = pred['confidence']
                    
                    # Convert to bbox format (top-left corner)
                    bbox_x = center_x - width // 2
                    bbox_y = center_y - height // 2
                    
                    detections.append({
                        'center': (center_x, center_y),
                        'bbox': (bbox_x, bbox_y, width, height),
                        'confidence': confidence,
                        'method': 'Roboflow API'
                    })
            
            return detections
            
        except Exception as e:
            print(f"❌ API detection failed: {e}")
            return []
    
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

def load_api_config():
    """Load API configuration from file"""
    
    config_file = "roboflow_config.json"
    
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            return json.load(f)
    else:
        print(f"❌ Config file not found: {config_file}")
        print("Run roboflow_api_setup.py first to create configuration.")
        return None

def test_api_detector():
    """Test the API detector"""
    
    print("🧪 Testing Roboflow API Detector")
    print("=" * 40)
    
    # Load configuration
    config = load_api_config()
    if not config:
        return False
    
    try:
        # Initialize detector
        detector = RoboflowAPIDetector(
            api_key=config['api_key'],
            project_name=config['project_name'],
            version=config['version']
        )
        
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
            cv2.imwrite("debug_api_detections.png", debug_image)
            print("💾 Debug image saved: debug_api_detections.png")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    test_api_detector()
'''
    
    with open("roboflow_api_detector.py", "w") as f:
        f.write(detector_code)
    
    print("✅ Created API detector: roboflow_api_detector.py")

def create_api_bot():
    """Create API-based bot script"""
    
    bot_code = '''#!/usr/bin/env python3
"""
Stone bot using Roboflow API
"""

import cv2
import numpy as np
from mss import mss
import pyautogui
import time
import os

# Import API detector
try:
    from roboflow_api_detector import RoboflowAPIDetector, load_api_config
    API_AVAILABLE = True
except ImportError:
    API_AVAILABLE = False
    print("❌ Roboflow API detector not available")

class RoboflowAPIBot:
    def __init__(self):
        """Initialize API-powered stone bot"""
        
        if not API_AVAILABLE:
            raise ImportError("API detector not available. Run roboflow_api_setup.py first.")
        
        # Load configuration
        config = load_api_config()
        if not config:
            raise ValueError("No API configuration found")
        
        self.detector = RoboflowAPIDetector(
            api_key=config['api_key'],
            project_name=config['project_name'],
            version=config['version']
        )
        
        self.last_detection_time = 0
        self.detection_interval = 2.0  # Slower for API (avoid rate limits)
        self.click_delay = 0.2
        
        print("🤖 Roboflow API Stone Bot initialized!")
    
    def run_detection_loop(self, max_runtime=None):
        """Main detection and clicking loop"""
        
        print("🚀 Starting API stone detection loop...")
        print("⚠️ Note: API calls are slower than local detection")
        print("Press Ctrl+C to stop")
        
        start_time = time.time()
        total_detections = 0
        total_clicks = 0
        api_calls = 0
        
        try:
            while True:
                current_time = time.time()
                
                # Check max runtime
                if max_runtime and (current_time - start_time) > max_runtime:
                    print(f"⏰ Max runtime ({max_runtime}s) reached")
                    break
                
                # Check if it's time for next detection
                if current_time - self.last_detection_time >= self.detection_interval:
                    
                    print("🌐 Making API call...")
                    api_calls += 1
                    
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
                            
                            # Delay between clicks
                            time.sleep(self.click_delay)
                    
                    else:
                        print("🔍 No stones detected")
                
                # Sleep to prevent excessive API calls
                time.sleep(0.5)
                
        except KeyboardInterrupt:
            print("\\n⏹️ Detection loop stopped by user")
        
        # Print statistics
        runtime = time.time() - start_time
        print(f"\\n📊 Session Statistics:")
        print(f"   Runtime: {runtime:.1f} seconds")
        print(f"   API calls: {api_calls}")
        print(f"   Total detections: {total_detections}")
        print(f"   Total clicks: {total_clicks}")
        print(f"   API calls per minute: {(api_calls / runtime * 60):.1f}")

def main():
    """Main function"""
    
    print("🌐 Roboflow API Stone Bot")
    print("=" * 40)
    
    try:
        # Initialize bot
        bot = RoboflowAPIBot()
        
        # Configuration
        print("\\n⚙️ Configuration:")
        runtime = input("Max runtime in seconds (Enter for infinite): ").strip()
        max_runtime = int(runtime) if runtime else None
        
        confidence = input("Confidence threshold (0-100, default 50): ").strip()
        if confidence:
            bot.detector.confidence_threshold = int(confidence)
        
        interval = input("Detection interval in seconds (default 2.0): ").strip()
        if interval:
            bot.detection_interval = float(interval)
        
        print(f"\\n🎮 Starting API bot with:")
        print(f"   Confidence threshold: {bot.detector.confidence_threshold}")
        print(f"   Detection interval: {bot.detection_interval}s")
        print(f"   Max runtime: {max_runtime or 'Infinite'}")
        
        # Start the bot
        bot.run_detection_loop(max_runtime)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
'''
    
    with open("roboflow_api_bot.py", "w") as f:
        f.write(bot_code)
    
    print("✅ Created API bot: roboflow_api_bot.py")

def main():
    print("🌐 Roboflow API Setup")
    print("=" * 30)
    
    # Install API package
    if not install_roboflow_api():
        return
    
    print()
    
    # Get credentials
    credentials = get_api_credentials()
    
    # Save configuration
    config_file = "roboflow_config.json"
    with open(config_file, 'w') as f:
        json.dump(credentials, f, indent=2)
    
    print(f"✅ Configuration saved to: {config_file}")
    
    # Create detector files
    create_api_detector()
    create_api_bot()
    
    print()
    print("🎉 API Setup Complete!")
    print()
    print("📋 Next Steps:")
    print("1. Test with: python roboflow_api_detector.py")
    print("2. Run bot with: python roboflow_api_bot.py")
    print()
    print("⚠️ Note: API has usage limits and requires internet connection")

if __name__ == "__main__":
    main()
