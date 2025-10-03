#!/usr/bin/env python3
"""
Stone bot using local Roboflow inference server
"""

from inference_sdk import InferenceHTTPClient
import cv2
import numpy as np
from mss import mss
import pyautogui
import time
import os

class LocalRoboflowBot:
    def __init__(self):
        """Initialize local Roboflow bot"""
        
        print("🤖 Local Roboflow Stone Bot")
        print("=" * 40)
        
        # Initialize client for local server
        self.client = InferenceHTTPClient(
            api_url="http://localhost:9001",  # Local inference server
            api_key=""
        )
        
        self.workspace_name = "metin-iilr2"
        self.workflow_id = "detect-count-and-visualize"
        
        # Bot settings
        self.detection_interval = 1.0
        self.click_delay = 0.1
        
        print("✅ Local client initialized")
        print(f"   Server: http://localhost:9001")
        print(f"   Workspace: {self.workspace_name}")
        print(f"   Workflow: {self.workflow_id}")
    
    def test_connection(self):
        """Test connection to local server"""
        
        print("\n🔍 Testing local server connection...")
        
        try:
            # Capture a test image
            sct = mss()
            screenshot = sct.grab(sct.monitors[1])
            frame = np.array(screenshot)[:, :, :3]
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            # Save temporary image
            test_image = "test_image.jpg"
            cv2.imwrite(test_image, frame)
            
            # Test workflow
            result = self.client.run_workflow(
                workspace_name=self.workspace_name,
                workflow_id=self.workflow_id,
                images={"image": test_image}
            )
            
            # Clean up
            if os.path.exists(test_image):
                os.remove(test_image)
            
            print("✅ Local server connection successful!")
            return True
            
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            print()
            print("💡 Make sure the local server is running:")
            print("   python start_local_server.py")
            print("   OR: inference server start")
            return False
    
    def detect_stones_from_screen(self):
        """Detect stones from screen using local server"""
        
        try:
            # Capture screen
            sct = mss()
            screenshot = sct.grab(sct.monitors[1])
            frame = np.array(screenshot)[:, :, :3]
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            # Save temporary image
            temp_image = "temp_detection.jpg"
            cv2.imwrite(temp_image, frame)
            
            # Run workflow
            result = self.client.run_workflow(
                workspace_name=self.workspace_name,
                workflow_id=self.workflow_id,
                images={"image": temp_image}
            )
            
            # Clean up
            if os.path.exists(temp_image):
                os.remove(temp_image)
            
            # Parse results (this depends on your workflow output format)
            detections = []
            
            # The result format depends on your specific workflow
            # You may need to adjust this based on what your workflow returns
            if result and isinstance(result, list) and len(result) > 0:
                workflow_result = result[0]
                
                # Look for detection results in the workflow output
                if 'predictions' in workflow_result:
                    predictions = workflow_result['predictions']
                    
                    for pred in predictions:
                        # Extract detection info
                        if 'x' in pred and 'y' in pred:
                            center_x = int(pred['x'])
                            center_y = int(pred['y'])
                            width = int(pred.get('width', 50))
                            height = int(pred.get('height', 50))
                            confidence = pred.get('confidence', 0.5)
                            
                            detections.append({
                                'center': (center_x, center_y),
                                'bbox': (center_x - width//2, center_y - height//2, width, height),
                                'confidence': confidence,
                                'method': 'Local Roboflow'
                            })
            
            return detections
            
        except Exception as e:
            print(f"❌ Detection failed: {e}")
            return []
    
    def run_bot(self, max_runtime=None):
        """Run the local stone bot"""
        
        # Test connection first
        if not self.test_connection():
            return
        
        print("\n🚀 Starting Local Stone Detection Bot")
        print("Press Ctrl+C to stop")
        print()
        
        start_time = time.time()
        total_detections = 0
        total_clicks = 0
        last_detection_time = 0
        
        try:
            while True:
                current_time = time.time()
                
                # Check max runtime
                if max_runtime and (current_time - start_time) > max_runtime:
                    print(f"⏰ Max runtime reached")
                    break
                
                # Check if it's time for detection
                if current_time - last_detection_time >= self.detection_interval:
                    
                    print("🔍 Running local detection...")
                    detections = self.detect_stones_from_screen()
                    last_detection_time = current_time
                    
                    if detections:
                        print(f"🎯 Found {len(detections)} stones")
                        total_detections += len(detections)
                        
                        # Click each stone
                        for i, detection in enumerate(detections):
                            center = detection['center']
                            confidence = detection.get('confidence', 0.5)
                            
                            print(f"   Stone {i+1}: confidence={confidence:.3f}, clicking {center}")
                            
                            # Click the stone
                            pyautogui.click(center[0], center[1])
                            total_clicks += 1
                            
                            time.sleep(self.click_delay)
                    
                    else:
                        print("🔍 No stones detected")
                
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            print("\n⏹️ Bot stopped by user")
        
        # Statistics
        runtime = time.time() - start_time
        print(f"\n📊 Session Statistics:")
        print(f"   Runtime: {runtime:.1f} seconds")
        print(f"   Total detections: {total_detections}")
        print(f"   Total clicks: {total_clicks}")
        print(f"   Detections per minute: {(total_detections / runtime * 60):.1f}")

def main():
    """Main function"""
    
    print("🎯 Local Roboflow Stone Bot")
    print("This uses your trained model running on a local server!")
    print()
    
    try:
        bot = LocalRoboflowBot()
        
        # Configuration
        print("\n⚙️ Configuration:")
        runtime = input("Max runtime in seconds (Enter for infinite): ").strip()
        max_runtime = int(runtime) if runtime else None
        
        interval = input("Detection interval in seconds (default 1.0): ").strip()
        if interval:
            bot.detection_interval = float(interval)
        
        print(f"\n🎮 Starting local bot:")
        print(f"   Detection interval: {bot.detection_interval}s")
        print(f"   Max runtime: {max_runtime or 'Infinite'}")
        
        bot.run_bot(max_runtime)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
