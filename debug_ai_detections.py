#!/usr/bin/env python3
"""
Debug AI Detections Script
Helps diagnose detection and clicking issues
"""

import cv2
import numpy as np
import pyautogui
import time
import json
import os
from inference_sdk import InferenceHTTPClient
import mss
import win32gui
import win32con

class DetectionDebugger:
    def __init__(self):
        # Initialize Roboflow client
        self.client = InferenceHTTPClient(
            api_url="https://serverless.roboflow.com",
            api_key=""
        )
        self.workspace_name = "metin-iilr2"
        self.workflow_id = "detect-count-and-visualize"
        
        # Screen capture
        self.sct = mss.mss()
        
        # PyAutoGUI settings
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1
        
    def find_game_window(self):
        """Find the game window"""
        def enum_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                window_text = win32gui.GetWindowText(hwnd)
                if window_text:
                    windows.append((hwnd, window_text))
        
        windows = []
        win32gui.EnumWindows(enum_windows_callback, windows)
        
        print("🔍 Available windows:")
        for i, (hwnd, title) in enumerate(windows[:10]):  # Show first 10
            print(f"   {i}: {title}")
        
        # Look for common game window patterns
        game_keywords = ['metin', 'game', 'client', 'window']
        for hwnd, title in windows:
            for keyword in game_keywords:
                if keyword.lower() in title.lower():
                    rect = win32gui.GetWindowRect(hwnd)
                    print(f"🎮 Found potential game window: '{title}'")
                    print(f"   Position: {rect}")
                    return {
                        'left': rect[0],
                        'top': rect[1], 
                        'width': rect[2] - rect[0],
                        'height': rect[3] - rect[1]
                    }
        
        print("⚠️ No game window found, using full screen")
        return None
    
    def capture_screen(self, region=None):
        """Capture screen or specific region"""
        if region:
            monitor = {
                'left': region['left'],
                'top': region['top'],
                'width': region['width'],
                'height': region['height']
            }
        else:
            monitor = self.sct.monitors[1]  # Primary monitor
        
        screenshot = self.sct.grab(monitor)
        frame = np.array(screenshot)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        return frame
    
    def run_ai_detection(self, frame):
        """Run AI detection and return raw results"""
        # Save temporary image
        temp_image = "debug_detection.jpg"
        cv2.imwrite(temp_image, frame)
        
        try:
            # Run AI workflow
            result = self.client.run_workflow(
                workspace_name=self.workspace_name,
                workflow_id=self.workflow_id,
                images={"image": temp_image},
                use_cache=True
            )
            
            # Save raw result
            with open("debug_raw_result.json", "w") as f:
                json.dump(result, f, indent=2, default=str)
            
            return result
            
        except Exception as e:
            print(f"❌ AI Detection Error: {e}")
            return None
        finally:
            if os.path.exists(temp_image):
                os.remove(temp_image)
    
    def parse_detections(self, ai_result, game_region=None):
        """Parse AI detections with detailed debugging"""
        detections = []
        
        if not ai_result:
            print("❌ No AI result to parse")
            return detections
        
        print(f"\n🔍 AI Result Structure:")
        print(f"   Type: {type(ai_result)}")
        print(f"   Keys: {list(ai_result.keys()) if isinstance(ai_result, dict) else 'Not a dict'}")
        
        # Look for predictions
        if 'predictions' in ai_result:
            predictions = ai_result['predictions']
            print(f"\n📊 Predictions Structure:")
            print(f"   Type: {type(predictions)}")
            
            if isinstance(predictions, dict):
                print(f"   Keys: {list(predictions.keys())}")
                
                # Check for nested predictions
                if 'predictions' in predictions:
                    detection_list = predictions['predictions']
                    print(f"   Found {len(detection_list)} detections in nested predictions")
                    
                    for i, detection in enumerate(detection_list):
                        print(f"\n   Detection {i}:")
                        print(f"     Raw data: {detection}")
                        
                        if isinstance(detection, dict):
                            x = detection.get('x')
                            y = detection.get('y')
                            w = detection.get('width', 50)
                            h = detection.get('height', 50)
                            conf = detection.get('confidence', 0.0)
                            class_name = detection.get('class', 'unknown')
                            
                            print(f"     Parsed: x={x}, y={y}, w={w}, h={h}, conf={conf:.3f}, class={class_name}")
                            
                            # Validate coordinates
                            if (x is not None and y is not None and 
                                isinstance(x, (int, float)) and isinstance(y, (int, float)) and
                                x >= 0 and y >= 0):
                                
                                # Convert to screen coordinates
                                if game_region:
                                    screen_x = int(x + game_region['left'])
                                    screen_y = int(y + game_region['top'])
                                    print(f"     Screen coords: ({screen_x}, {screen_y}) [game region offset applied]")
                                else:
                                    screen_x = int(x)
                                    screen_y = int(y)
                                    print(f"     Screen coords: ({screen_x}, {screen_y}) [no offset]")
                                
                                detections.append({
                                    'center': (screen_x, screen_y),
                                    'bbox': (screen_x - int(w)//2, screen_y - int(h)//2, int(w), int(h)),
                                    'confidence': float(conf),
                                    'class': class_name,
                                    'raw_coords': (x, y)
                                })
                                print(f"     ✅ Added to detections list")
                            else:
                                print(f"     ❌ Invalid coordinates: x={x}, y={y}")
                else:
                    print("   No nested 'predictions' found in predictions dict")
            else:
                print("   Predictions is not a dict")
        else:
            print("❌ No 'predictions' key found in AI result")
        
        print(f"\n📈 Final Results: {len(detections)} valid detections")
        return detections
    
    def visualize_detections(self, frame, detections, game_region=None):
        """Draw detections on frame for visualization"""
        vis_frame = frame.copy()
        
        for i, detection in enumerate(detections):
            center = detection['center']
            bbox = detection['bbox']
            conf = detection['confidence']
            
            # Adjust coordinates for visualization if we have game region
            if game_region:
                # Convert back to frame coordinates for drawing
                vis_x = center[0] - game_region['left']
                vis_y = center[1] - game_region['top']
                vis_bbox = (bbox[0] - game_region['left'], bbox[1] - game_region['top'], bbox[2], bbox[3])
            else:
                vis_x, vis_y = center
                vis_bbox = bbox
            
            # Draw bounding box
            cv2.rectangle(vis_frame, 
                         (vis_bbox[0], vis_bbox[1]), 
                         (vis_bbox[0] + vis_bbox[2], vis_bbox[1] + vis_bbox[3]), 
                         (0, 255, 0), 2)
            
            # Draw center point
            cv2.circle(vis_frame, (vis_x, vis_y), 5, (0, 0, 255), -1)
            
            # Draw label
            label = f"Stone {i+1}: {conf:.2f}"
            cv2.putText(vis_frame, label, (vis_x - 50, vis_y - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        return vis_frame
    
    def test_click_sync(self, detections):
        """Test Shift+Right click synchronization"""
        if not detections:
            print("❌ No detections to test clicking")
            return
        
        print(f"\n🖱️ Testing Shift+Right Click on {len(detections)} detections")
        print("⚠️ Move mouse to safe position and press Enter to continue...")
        input()
        
        for i, detection in enumerate(detections[:3]):  # Test first 3 only
            center = detection['center']
            conf = detection['confidence']
            
            print(f"\n🎯 Testing click {i+1}/3:")
            print(f"   Target: {center}")
            print(f"   Confidence: {conf:.3f}")
            
            try:
                # Move mouse to position
                print(f"   Moving mouse to {center}...")
                pyautogui.moveTo(center[0], center[1], duration=0.5)
                time.sleep(0.2)
                
                # Get current mouse position to verify
                current_pos = pyautogui.position()
                print(f"   Mouse position: {current_pos}")
                
                # Perform Shift+Right click
                print("   Performing Shift+Right click...")
                pyautogui.keyDown('shift')
                time.sleep(0.1)
                pyautogui.rightClick()
                time.sleep(0.1)
                pyautogui.keyUp('shift')
                
                print("   ✅ Click completed")
                time.sleep(1)  # Wait between clicks
                
            except Exception as e:
                print(f"   ❌ Click failed: {e}")
    
    def run_debug_session(self):
        """Run complete debugging session"""
        print("🔧 AI Detection Debugger")
        print("=" * 50)
        
        # Find game window
        game_region = self.find_game_window()
        
        # Capture screen
        print("\n📸 Capturing screen...")
        frame = self.capture_screen(game_region)
        print(f"   Captured frame: {frame.shape}")
        
        # Save captured frame
        cv2.imwrite("debug_captured_frame.jpg", frame)
        print("   Saved as: debug_captured_frame.jpg")
        
        # Run AI detection
        print("\n🤖 Running AI detection...")
        ai_result = self.run_ai_detection(frame)
        
        # Parse detections
        print("\n🔍 Parsing detections...")
        detections = self.parse_detections(ai_result, game_region)
        
        # Visualize detections
        if detections:
            print("\n🎨 Creating visualization...")
            vis_frame = self.visualize_detections(frame, detections, game_region)
            cv2.imwrite("debug_detections_visualized.jpg", vis_frame)
            print("   Saved as: debug_detections_visualized.jpg")
            
            # Test clicking
            test_clicks = input("\n🖱️ Test Shift+Right clicking? (y/n): ").lower() == 'y'
            if test_clicks:
                self.test_click_sync(detections)
        else:
            print("❌ No detections found to visualize")
        
        print("\n✅ Debug session complete!")
        print("Files created:")
        print("   - debug_captured_frame.jpg (what was captured)")
        print("   - debug_raw_result.json (raw AI response)")
        if detections:
            print("   - debug_detections_visualized.jpg (detections drawn)")

if __name__ == "__main__":
    debugger = DetectionDebugger()
    debugger.run_debug_session()
