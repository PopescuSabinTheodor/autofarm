#!/usr/bin/env python3
"""
Test Coordinate Conversion and Click Synchronization
"""

import cv2
import numpy as np
import pyautogui
import time
import json
from inference_sdk import InferenceHTTPClient
import mss
import win32gui

class CoordinateClickTester:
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
        pyautogui.PAUSE = 0.05
        
    def find_game_window(self):
        """Find game window and return its region"""
        def enum_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                window_text = win32gui.GetWindowText(hwnd)
                if window_text:
                    windows.append((hwnd, window_text))
        
        windows = []
        win32gui.EnumWindows(enum_windows_callback, windows)
        
        print("🔍 Available windows:")
        for i, (hwnd, title) in enumerate(windows[:15]):
            print(f"   {i}: {title}")
        
        # Ask user to select window
        try:
            choice = input("\nEnter window number (or press Enter for full screen): ").strip()
            if choice:
                idx = int(choice)
                if 0 <= idx < len(windows):
                    hwnd, title = windows[idx]
                    rect = win32gui.GetWindowRect(hwnd)
                    region = {
                        'left': rect[0],
                        'top': rect[1],
                        'width': rect[2] - rect[0],
                        'height': rect[3] - rect[1]
                    }
                    print(f"✅ Selected: '{title}'")
                    print(f"   Region: {region}")
                    return region
        except:
            pass
        
        print("✅ Using full screen")
        return None
    
    def capture_and_detect(self, region=None):
        """Capture screen and run AI detection"""
        # Capture screen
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
        
        print(f"📸 Captured frame: {frame.shape}")
        cv2.imwrite("test_captured_frame.jpg", frame)
        
        # Run AI detection
        temp_image = "test_ai_input.jpg"
        cv2.imwrite(temp_image, frame)
        
        try:
            result = self.client.run_workflow(
                workspace_name=self.workspace_name,
                workflow_id=self.workflow_id,
                images={"image": temp_image},
                use_cache=True
            )
            
            print(f"🤖 AI API Response received")
            print(f"   Response type: {type(result)}")
            
            # Save raw result for debugging
            with open("test_ai_result.json", "w") as f:
                json.dump(result, f, indent=2, default=str)
            print(f"   Raw result saved to: test_ai_result.json")
            
            # Debug the response structure
            if isinstance(result, list) and len(result) > 0:
                # If result is a list, take the first item
                actual_result = result[0]
                print(f"   Using first item from list: {type(actual_result)}")
            else:
                actual_result = result
            
            return actual_result, frame, region
            
        except Exception as e:
            print(f"❌ AI Detection Error: {e}")
            import traceback
            traceback.print_exc()
            return None, frame, region
    
    def parse_and_convert_coordinates(self, ai_result, region=None):
        """Parse AI results and convert coordinates properly"""
        detections = []
        
        if not ai_result or 'predictions' not in ai_result:
            print("❌ No predictions in AI result")
            return detections
        
        predictions = ai_result['predictions']
        
        if isinstance(predictions, dict) and 'predictions' in predictions:
            detection_list = predictions['predictions']
            print(f"🔍 Found {len(detection_list)} detections")
            
            for i, detection in enumerate(detection_list):
                if isinstance(detection, dict):
                    # Extract raw coordinates (relative to captured image)
                    raw_x = detection.get('x')
                    raw_y = detection.get('y')
                    width = detection.get('width', 50)
                    height = detection.get('height', 50)
                    confidence = detection.get('confidence', 0.0)
                    
                    print(f"\n   Detection {i+1}:")
                    print(f"     Raw coordinates: ({raw_x}, {raw_y})")
                    print(f"     Size: {width}x{height}")
                    print(f"     Confidence: {confidence:.3f}")
                    
                    if raw_x is not None and raw_y is not None:
                        # Convert to screen coordinates
                        if region:
                            # Add region offset to convert to screen coordinates
                            screen_x = int(raw_x + region['left'])
                            screen_y = int(raw_y + region['top'])
                            print(f"     Screen coordinates: ({screen_x}, {screen_y}) [with region offset]")
                        else:
                            # Already screen coordinates if no region
                            screen_x = int(raw_x)
                            screen_y = int(raw_y)
                            print(f"     Screen coordinates: ({screen_x}, {screen_y}) [no offset needed]")
                        
                        # Validate screen coordinates
                        screen_width, screen_height = pyautogui.size()
                        if 0 <= screen_x <= screen_width and 0 <= screen_y <= screen_height:
                            detections.append({
                                'raw_coords': (raw_x, raw_y),
                                'screen_coords': (screen_x, screen_y),
                                'confidence': confidence,
                                'size': (width, height)
                            })
                            print(f"     ✅ Valid detection added")
                        else:
                            print(f"     ❌ Screen coordinates out of bounds: screen={screen_width}x{screen_height}")
        
        print(f"\n📊 Total valid detections: {len(detections)}")
        return detections
    
    def test_shift_right_click_methods(self, detections):
        """Test different Shift+Right click methods"""
        if not detections:
            print("❌ No detections to test")
            return
        
        print(f"\n🖱️ Testing Shift+Right Click Methods")
        print("⚠️ Position mouse safely and press Enter to continue...")
        input()
        
        # Test first detection only
        detection = detections[0]
        screen_x, screen_y = detection['screen_coords']
        confidence = detection['confidence']
        
        print(f"\n🎯 Testing on detection: ({screen_x}, {screen_y}) conf={confidence:.3f}")
        
        methods = [
            ("Method 1: keyDown -> click -> keyUp", self.method1_click),
            ("Method 2: keyDown -> rightClick -> keyUp", self.method2_click),
            ("Method 3: Longer delays", self.method3_click),
            ("Method 4: Multiple key presses", self.method4_click)
        ]
        
        for method_name, method_func in methods:
            print(f"\n🧪 {method_name}")
            print("   Press Enter to test this method (or 's' to skip)...")
            choice = input().strip().lower()
            if choice == 's':
                continue
            
            try:
                # Move to position
                print(f"   Moving to ({screen_x}, {screen_y})...")
                pyautogui.moveTo(screen_x, screen_y, duration=0.5)
                time.sleep(0.2)
                
                # Test the method
                method_func(screen_x, screen_y)
                print("   ✅ Method completed")
                
                time.sleep(2)  # Wait between methods
                
            except Exception as e:
                print(f"   ❌ Method failed: {e}")
    
    def method1_click(self, x, y):
        """Method 1: keyDown -> click(button='right') -> keyUp"""
        pyautogui.keyDown('shift')
        time.sleep(0.1)
        pyautogui.click(x, y, button='right')
        time.sleep(0.1)
        pyautogui.keyUp('shift')
    
    def method2_click(self, x, y):
        """Method 2: keyDown -> rightClick -> keyUp"""
        pyautogui.keyDown('shift')
        time.sleep(0.1)
        pyautogui.rightClick(x, y)
        time.sleep(0.1)
        pyautogui.keyUp('shift')
    
    def method3_click(self, x, y):
        """Method 3: Longer delays"""
        pyautogui.keyDown('shift')
        time.sleep(0.2)  # Longer delay
        pyautogui.rightClick(x, y)
        time.sleep(0.2)  # Longer delay
        pyautogui.keyUp('shift')
    
    def method4_click(self, x, y):
        """Method 4: Multiple key presses for reliability"""
        # Press shift multiple times to ensure it's registered
        pyautogui.keyDown('shift')
        time.sleep(0.05)
        pyautogui.keyDown('shift')  # Double press
        time.sleep(0.1)
        pyautogui.rightClick(x, y)
        time.sleep(0.1)
        pyautogui.keyUp('shift')
        pyautogui.keyUp('shift')  # Double release
    
    def visualize_detections(self, frame, detections, region=None):
        """Create visualization of detections"""
        vis_frame = frame.copy()
        
        for i, detection in enumerate(detections):
            raw_x, raw_y = detection['raw_coords']
            screen_x, screen_y = detection['screen_coords']
            confidence = detection['confidence']
            width, height = detection['size']
            
            # Draw on the captured frame using raw coordinates
            # Draw bounding box
            x1 = int(raw_x - width/2)
            y1 = int(raw_y - height/2)
            x2 = int(raw_x + width/2)
            y2 = int(raw_y + height/2)
            
            cv2.rectangle(vis_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Draw center point
            cv2.circle(vis_frame, (int(raw_x), int(raw_y)), 5, (0, 0, 255), -1)
            
            # Draw label
            label = f"Stone {i+1}: {confidence:.2f}"
            cv2.putText(vis_frame, label, (x1, y1-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Add coordinate info
            coord_text = f"Raw:({raw_x:.0f},{raw_y:.0f}) Screen:({screen_x},{screen_y})"
            cv2.putText(vis_frame, coord_text, (x1, y2+20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
        
        cv2.imwrite("test_detections_visualized.jpg", vis_frame)
        print(f"💾 Visualization saved as: test_detections_visualized.jpg")
        
        return vis_frame
    
    def run_test(self):
        """Run complete coordinate and click test"""
        print("🧪 Coordinate & Click Synchronization Tester")
        print("=" * 50)
        
        # Find game window
        region = self.find_game_window()
        
        # Capture and detect
        print("\n📸 Capturing screen and running AI detection...")
        ai_result, frame, region = self.capture_and_detect(region)
        
        if not ai_result:
            print("❌ Failed to get AI results")
            return
        
        # Parse and convert coordinates
        print("\n🔄 Parsing detections and converting coordinates...")
        detections = self.parse_and_convert_coordinates(ai_result, region)
        
        if not detections:
            print("❌ No valid detections found")
            return
        
        # Create visualization
        print("\n🎨 Creating visualization...")
        self.visualize_detections(frame, detections, region)
        
        # Test click methods
        test_clicks = input("\n🖱️ Test Shift+Right click methods? (y/n): ").lower() == 'y'
        if test_clicks:
            self.test_shift_right_click_methods(detections)
        
        print("\n✅ Test completed!")
        print("Files created:")
        print("   - test_captured_frame.jpg (what was captured)")
        print("   - test_ai_result.json (raw AI response)")
        print("   - test_detections_visualized.jpg (detections with coordinates)")

if __name__ == "__main__":
    tester = CoordinateClickTester()
    tester.run_test()
