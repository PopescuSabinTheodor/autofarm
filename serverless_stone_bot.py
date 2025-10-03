#!/usr/bin/env python3
"""
Stone bot using Roboflow serverless API - no local server needed!
"""

from inference_sdk import InferenceHTTPClient
import cv2
import numpy as np
from mss import mss
import pyautogui
import time
import os

class ServerlessStoneBot:
    def __init__(self):
        """Initialize serverless Roboflow bot"""
        
        print("🤖 Serverless Roboflow Stone Bot")
        print("=" * 45)
        print("Uses Roboflow serverless API - no local setup needed!")
        
        # Initialize client for serverless API
        self.client = InferenceHTTPClient(
            api_url="https://serverless.roboflow.com",
            api_key=""
        )
        
        self.workspace_name = "metin-iilr2"
        self.workflow_id = "detect-count-and-visualize"
        
        # Bot settings
        self.detection_interval = 2.0  # Slower for API calls
        self.click_delay = 0.1
        
        print("✅ Serverless client initialized")
        print(f"   API: https://serverless.roboflow.com")
        print(f"   Workspace: {self.workspace_name}")
        print(f"   Workflow: {self.workflow_id}")
    
    def test_connection(self):
        """Test connection to serverless API"""
        
        print("\n🔍 Testing serverless API connection...")
        
        try:
            # Capture a test image
            sct = mss()
            screenshot = sct.grab(sct.monitors[1])
            frame = np.array(screenshot)[:, :, :3]
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            # Save temporary image
            test_image = "test_serverless.jpg"
            cv2.imwrite(test_image, frame)
            
            # Test workflow
            result = self.client.run_workflow(
                workspace_name=self.workspace_name,
                workflow_id=self.workflow_id,
                images={"image": test_image},
                use_cache=True
            )
            
            # Clean up
            if os.path.exists(test_image):
                os.remove(test_image)
            
            print("✅ Serverless API connection successful!")
            print(f"   Result type: {type(result)}")
            
            # Debug: show what we got back
            if result:
                print(f"   Result keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
            
            return True, result
            
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False, None
    
    def parse_workflow_result(self, result):
        """Parse the workflow result to extract stone detections"""
        
        detections = []
        
        try:
            # The result structure depends on your specific workflow
            # Let's handle different possible formats
            
            if isinstance(result, list) and len(result) > 0:
                # If result is a list, take the first item
                workflow_output = result[0]
            elif isinstance(result, dict):
                # If result is already a dict
                workflow_output = result
            else:
                print(f"⚠️ Unexpected result format: {type(result)}")
                return []
            
            # Look for detection data in various possible locations
            detection_data = None
            
            # Common locations for detection results
            possible_keys = [
                'predictions', 'detections', 'results', 'objects',
                'output', 'inference_result', 'model_predictions'
            ]
            
            for key in possible_keys:
                if key in workflow_output:
                    detection_data = workflow_output[key]
                    print(f"   Found detections in '{key}': {len(detection_data) if isinstance(detection_data, list) else 'Not a list'}")
                    break
            
            # If we found detection data, parse it
            if detection_data and isinstance(detection_data, list):
                for detection in detection_data:
                    if isinstance(detection, dict):
                        # Extract coordinates - try different formats
                        center_x = detection.get('x', detection.get('center_x', detection.get('cx')))
                        center_y = detection.get('y', detection.get('center_y', detection.get('cy')))
                        width = detection.get('width', detection.get('w', 50))
                        height = detection.get('height', detection.get('h', 50))
                        confidence = detection.get('confidence', detection.get('score', 0.5))
                        
                        if center_x is not None and center_y is not None:
                            detections.append({
                                'center': (int(center_x), int(center_y)),
                                'bbox': (int(center_x - width//2), int(center_y - height//2), int(width), int(height)),
                                'confidence': float(confidence),
                                'method': 'Serverless Roboflow'
                            })
            
            # If no detections found, print debug info
            if not detections:
                print("🔍 Debug: No detections found. Workflow result structure:")
                if isinstance(workflow_output, dict):
                    for key, value in workflow_output.items():
                        print(f"   {key}: {type(value)} - {len(value) if isinstance(value, (list, dict)) else str(value)[:100]}")
            
            return detections
            
        except Exception as e:
            print(f"❌ Error parsing workflow result: {e}")
            return []
    
    def detect_stones_from_screen(self):
        """Detect stones from screen using serverless API"""
        
        try:
            # Capture screen
            sct = mss()
            screenshot = sct.grab(sct.monitors[1])
            frame = np.array(screenshot)[:, :, :3]
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            # Save temporary image
            temp_image = "temp_serverless_detection.jpg"
            cv2.imwrite(temp_image, frame)
            
            # Run workflow
            result = self.client.run_workflow(
                workspace_name=self.workspace_name,
                workflow_id=self.workflow_id,
                images={"image": temp_image},
                use_cache=True
            )
            
            # Clean up
            if os.path.exists(temp_image):
                os.remove(temp_image)
            
            # Parse results
            detections = self.parse_workflow_result(result)
            
            return detections
            
        except Exception as e:
            print(f"❌ Detection failed: {e}")
            return []
    
    def run_bot(self, max_runtime=None):
        """Run the serverless stone bot"""
        
        # Test connection first
        print("\n🔍 Testing your serverless workflow...")
        success, test_result = self.test_connection()
        
        if not success:
            print("\n❌ Cannot connect to serverless API. Check:")
            print("1. Internet connection")
            print("2. API key is correct")
            print("3. Workspace and workflow names are correct")
            return
        
        # Parse test result to see if we get detections
        test_detections = self.parse_workflow_result(test_result)
        
        if test_detections:
            print(f"🎯 Test successful! Found {len(test_detections)} stones in test")
            for i, det in enumerate(test_detections):
                print(f"   Stone {i+1}: confidence={det['confidence']:.3f}, center={det['center']}")
        else:
            print("🔍 Test completed but no stones detected in current screen")
            print("   Make sure the game is visible with some stones")
            
            response = input("\nContinue anyway? (y/n): ").lower().strip()
            if response != 'y':
                return
        
        print("\n🚀 Starting Serverless Stone Detection Bot")
        print("Press Ctrl+C to stop")
        print()
        
        start_time = time.time()
        total_detections = 0
        total_clicks = 0
        last_detection_time = 0
        api_calls = 0
        
        try:
            while True:
                current_time = time.time()
                
                # Check max runtime
                if max_runtime and (current_time - start_time) > max_runtime:
                    print(f"⏰ Max runtime reached")
                    break
                
                # Check if it's time for detection
                if current_time - last_detection_time >= self.detection_interval:
                    
                    print("🌐 Making serverless API call...")
                    api_calls += 1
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
                
                time.sleep(0.5)  # Prevent excessive API calls
                
        except KeyboardInterrupt:
            print("\n⏹️ Bot stopped by user")
        
        # Statistics
        runtime = time.time() - start_time
        print(f"\n📊 Session Statistics:")
        print(f"   Runtime: {runtime:.1f} seconds")
        print(f"   API calls: {api_calls}")
        print(f"   Total detections: {total_detections}")
        print(f"   Total clicks: {total_clicks}")
        print(f"   API calls per minute: {(api_calls / runtime * 60):.1f}")

def main():
    """Main function"""
    
    print("🎯 Serverless Roboflow Stone Bot")
    print("Uses your trained workflow via serverless API!")
    print()
    
    try:
        bot = ServerlessStoneBot()
        
        # Configuration
        print("\n⚙️ Configuration:")
        runtime = input("Max runtime in seconds (Enter for infinite): ").strip()
        max_runtime = int(runtime) if runtime else None
        
        interval = input("Detection interval in seconds (default 2.0): ").strip()
        if interval:
            bot.detection_interval = float(interval)
        
        print(f"\n🎮 Starting serverless bot:")
        print(f"   Workspace: {bot.workspace_name}")
        print(f"   Workflow: {bot.workflow_id}")
        print(f"   Detection interval: {bot.detection_interval}s")
        print(f"   Max runtime: {max_runtime or 'Infinite'}")
        
        bot.run_bot(max_runtime)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
