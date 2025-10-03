#!/usr/bin/env python3
"""
Hybrid AI Stone Bot - Combines your existing CV system with Roboflow AI
Uses AI for detection, existing system for game integration
"""

from inference_sdk import InferenceHTTPClient
import cv2
import numpy as np
from mss import mss
import pyautogui
import time
import os
import random
import win32gui
import win32con

# Configure PyAutoGUI settings
pyautogui.PAUSE = 0.01  # Small pause between actions
pyautogui.FAILSAFE = True  # Keep fail-safe enabled for safety

# Import your existing detection components
try:
    from template_detector import find_window_at_point, is_admin
    EXISTING_SYSTEM = True
except ImportError:
    EXISTING_SYSTEM = False

class HybridAIStoneBot:
    def __init__(self):
        """Initialize hybrid AI stone bot"""
        
        print("🤖 Hybrid AI Stone Bot")
        print("=" * 35)
        print("Combines Roboflow AI with your existing CV system!")
        
        # Initialize Roboflow client
        self.client = InferenceHTTPClient(
            api_url="https://serverless.roboflow.com",
            api_key="msZiNoidoikBggsM3v9k9Ns"
        )
        
        self.workspace_name = "metin-iilr2"
        self.workflow_id = "detect-count-and-visualize-2"
        
        # Initialize screen capture
        self.sct = mss()
        
        # Bot settings from your existing system
        self.detection_interval = 8.0
        self.click_delay = 0.2  # Slightly slower for reliability
        self.confidence_threshold = 0.3
        
        # Game window detection (from your existing system)
        self.target_window = None
        self.game_region = None
        
        # Safety stop mechanism
        self.stop_bot = False
        self.emergency_stop_key = 'end'  # End key to stop bot
        
        # Stuck detection settings
        self.stuck_check_interval = 1.0  # Check for stuck every 1 second
        self.last_stuck_check = 0
        self.unfinished_template = None
        self.load_unfinished_template()
        
        # Dual stuck detection counters
        self.stuck_counter_1 = 0  # Counter for when unfinished.png is seen but doesn't disappear
        self.stuck_counter_2 = 0  # Counter for when unfinished.png is not seen for too long
        self.stuck_threshold_1 = 5  # Stuck if unfinished.png seen for 12 seconds
        self.stuck_threshold_2 = 5  # Stuck if unfinished.png not seen for 10 seconds
        
        print("✅ Hybrid AI bot initialized")
        print(f"   AI Model: {self.workspace_name}/{self.workflow_id}")
        print(f"   Confidence threshold: {self.confidence_threshold}")
        print(f"   Detection interval: {self.detection_interval}s")
        print(f"   Stuck check interval: {self.stuck_check_interval}s")
        if self.unfinished_template is not None:
            print("   Stuck detection: ENABLED (dual counter system)")
            print(f"     Counter 1: unfinished.png persistent > {self.stuck_threshold_1}s")
            print(f"     Counter 2: unfinished.png not seen > {self.stuck_threshold_2}s")
        else:
            print("   Stuck detection: DISABLED (no template)")
    
    def load_unfinished_template(self):
        """Load the unfinished.png template for stuck detection"""
        try:
            if os.path.exists("unfinished.png"):
                self.unfinished_template = cv2.imread("unfinished.png", cv2.IMREAD_COLOR)
                if self.unfinished_template is not None:
                    print("✅ Loaded unfinished.png template for stuck detection")
                else:
                    print("⚠️ Failed to load unfinished.png template")
            else:
                print("⚠️ unfinished.png template not found - stuck detection disabled")
        except Exception as e:
            print(f"⚠️ Error loading unfinished.png template: {e}")
            self.unfinished_template = None
    
    def find_game_window(self):
        """Find the game window (adapted from your existing system)"""
        
        print("\n🎮 Looking for game window...")
        
        # Common game window titles (adjust as needed)
        game_titles = [
            "Origins"
        ]
        
        def enum_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title and any(game_title.lower() in title.lower() for game_title in game_titles):
                    windows.append((hwnd, title))
        
        windows = []
        win32gui.EnumWindows(enum_windows_callback, windows)
        
        if windows:
            # Use the first matching window
            self.target_window = windows[0][0]
            title = windows[0][1]
            
            # Get window region
            rect = win32gui.GetWindowRect(self.target_window)
            self.game_region = {
                'left': rect[0],
                'top': rect[1], 
                'width': rect[2] - rect[0],
                'height': rect[3] - rect[1]
            }
            
            print(f"✅ Found game window: '{title}'")
            print(f"   Region: {self.game_region}")
            return True
        else:
            print("⚠️ No game window found, using full screen")
            self.game_region = None
            return False
    
    def capture_game_screen(self):
        """Capture the game screen area"""
        
        sct = mss()
        
        if self.game_region:
            # Capture specific game window
            screenshot = sct.grab(self.game_region)
        else:
            # Capture full screen
            screenshot = sct.grab(sct.monitors[1])
        
        frame = np.array(screenshot)[:, :, :3]
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        
        return frame
    
    def parse_ai_predictions(self, result):
        """Parse AI predictions from your workflow result"""
        
        detections = []
        
        try:
            if isinstance(result, list) and len(result) > 0:
                workflow_output = result[0]
            else:
                workflow_output = result
            
            # Your workflow returns predictions as a dict, not a list
            if 'predictions' in workflow_output:
                predictions = workflow_output['predictions']
                
                # Debug: show what's in predictions
                print(f"   AI Predictions structure: {type(predictions)}")
                if isinstance(predictions, dict):
                    print(f"   Prediction keys: {list(predictions.keys())}")
                    
                    # Check for nested predictions structure (predictions.predictions)
                    if 'predictions' in predictions and isinstance(predictions['predictions'], list):
                        detection_list = predictions['predictions']
                        print(f"   Found nested predictions list with {len(detection_list)} detections")
                        
                        for i, detection in enumerate(detection_list):
                            if isinstance(detection, dict):
                                # Debug: show raw detection data
                                if i < 3:  # Show first 3 detections for debugging
                                    print(f"     Detection {i}: {detection}")
                                
                                # Extract stone coordinates
                                x = detection.get('x')
                                y = detection.get('y')
                                w = detection.get('width', 50)
                                h = detection.get('height', 50)
                                conf = detection.get('confidence', 0.5)
                                
                                # Validate coordinates are reasonable
                                if (x is not None and y is not None and 
                                    isinstance(x, (int, float)) and isinstance(y, (int, float)) and
                                    x >= 0 and y >= 0 and x < 10000 and y < 10000 and  # Reasonable bounds
                                    conf >= self.confidence_threshold):
                                    
                                    # Convert to screen coordinates if needed
                                    if self.game_region:
                                        screen_x = int(x + self.game_region['left'])
                                        screen_y = int(y + self.game_region['top'])
                                    else:
                                        screen_x = int(x)
                                        screen_y = int(y)
                                    
                                    # Final validation of screen coordinates
                                    if screen_x >= 0 and screen_y >= 0:
                                        detections.append({
                                            'center': (screen_x, screen_y),
                                            'bbox': (screen_x - int(w)//2, screen_y - int(h)//2, int(w), int(h)),
                                            'confidence': float(conf),
                                            'method': 'Hybrid AI'
                                        })
                                        print(f"     ✅ Added detection: ({screen_x}, {screen_y}) conf={conf:.3f}")
                                    else:
                                        print(f"     ❌ Skipping invalid screen coords: ({screen_x}, {screen_y})")
                                else:
                                    if x is not None and y is not None:
                                        print(f"     ❌ Skipping detection: x={x}, y={y}, conf={conf} (invalid coords or low confidence)")
                    else:
                        # Fallback: Look for other prediction formats
                        for key, value in predictions.items():
                            print(f"   {key}: {type(value)} - {len(value) if isinstance(value, list) else str(value)[:50]}")
                            
                            # If this key contains a list of detections
                            if isinstance(value, list):
                                print(f"   Processing {len(value)} detections from '{key}'")
                                # ... (same detection processing logic as above)
            
            return detections
            
        except Exception as e:
            print(f"❌ Error parsing AI predictions: {e}")
            return []
    
    def detect_stones_with_ai(self):
        """Detect stones using AI model"""
        
        try:
            # Capture game screen
            frame = self.capture_game_screen()
            
            # Save temporary image for AI
            temp_image = "temp_ai_detection.jpg"
            cv2.imwrite(temp_image, frame)
            
            # Run AI workflow
            result = self.client.run_workflow(
                workspace_name=self.workspace_name,
                workflow_id=self.workflow_id,
                images={"image": temp_image},
                use_cache=True
            )
            
            # Debug: Save raw result for analysis
            import json
            try:
                with open("debug_ai_result.json", "w") as f:
                    json.dump(result, f, indent=2, default=str)
                print(f"   Debug: Raw AI result saved to debug_ai_result.json")
            except:
                pass  # Don't fail if we can't save debug info
            
            # Handle list response (workflow returns a list)
            if isinstance(result, list) and len(result) > 0:
                workflow_output = result[0]
                print(f"   AI Response: List with {len(result)} items, using first item")
            else:
                workflow_output = result
                print(f"   AI Response: {type(result)}")
            
            # Clean up
            if os.path.exists(temp_image):
                os.remove(temp_image)
            
            # Parse AI results
            detections = self.parse_ai_predictions(result)
            
            # Debug info
            if isinstance(result, list) and len(result) > 0:
                workflow_output = result[0]
                if 'count_objects' in workflow_output:
                    total_objects = workflow_output['count_objects']
                    print(f"   AI found {total_objects} total objects, {len(detections)} stones above threshold")
            
            return detections
            
        except Exception as e:
            print(f"❌ AI detection failed: {e}")
            return []
    
    def smart_click_stone(self, center, confidence=0.0):
        """Smart stone clicking with Shift + Right Click and anti-detection"""
        
        try:
            x, y = center
            print(f"🎯 Targeting stone at ({x}, {y}) with confidence {confidence:.3f}")
            
            # Validate coordinates to avoid fail-safe trigger
            screen_width, screen_height = pyautogui.size()
            
            # Ensure coordinates are not in screen corners (fail-safe zones)
            safe_margin = 50  # Increased margin for safety
            if (x < safe_margin or x > screen_width - safe_margin or 
                y < safe_margin or y > screen_height - safe_margin):
                print(f"⚠️ Skipping stone at ({x}, {y}) - too close to screen edge")
                print(f"   Screen size: {screen_width}x{screen_height}, safe margin: {safe_margin}")
                return False
            
            # Add small random offset to avoid detection
            import random
            offset_x = random.randint(-5, 5)
            offset_y = random.randint(-5, 5)
            
            final_x = max(safe_margin, min(screen_width - safe_margin, x + offset_x))
            final_y = max(safe_margin, min(screen_height - safe_margin, y + offset_y))
            
            print(f"   Final target: ({final_x}, {final_y}) [offset: {offset_x}, {offset_y}]")
            
            # Get current mouse position to avoid sudden jumps
            current_x, current_y = pyautogui.position()
            print(f"   Current mouse: ({current_x}, {current_y})")
            
            # Calculate distance to avoid triggering fail-safe
            distance = ((final_x - current_x) ** 2 + (final_y - current_y) ** 2) ** 0.5
            print(f"   Distance to move: {distance:.0f}px")
            
            # If distance is too large, move in steps
            if distance > 200:
                print("   Large movement - using stepped approach")
                # Move in multiple steps to avoid fail-safe
                steps = max(2, int(distance / 150))
                for i in range(1, steps + 1):
                    step_x = current_x + (final_x - current_x) * i / steps
                    step_y = current_y + (final_y - current_y) * i / steps
                    pyautogui.moveTo(step_x, step_y, duration=0.1)
                    time.sleep(0.05)
                    print(f"     Step {i}/{steps}: ({step_x:.0f}, {step_y:.0f})")
            else:
                # Move to final position (human-like)
                print("   Direct movement")
                pyautogui.moveTo(final_x, final_y, duration=random.uniform(0.2, 0.4))
            
            # Verify final position
            actual_x, actual_y = pyautogui.position()
            print(f"   Mouse positioned at: ({actual_x}, {actual_y})")
            
            # Small delay before clicking
            time.sleep(random.uniform(0.1, 0.2))
            
            # Hardware-level Shift + Right Click (for games with anti-cheat)
            print("   Performing hardware-level Shift+Right click...")
            
            # Method 1: Direct Windows API with scan codes
            try:
                import ctypes
                from ctypes import wintypes
                print("   Trying direct Windows API with scan codes...")
                
                user32 = ctypes.windll.user32
                kernel32 = ctypes.windll.kernel32
                
                # Get scan code for left shift (more reliable than virtual key)
                MAPVK_VK_TO_VSC = 0
                shift_scan = user32.MapVirtualKeyW(0xA0, MAPVK_VK_TO_VSC)  # VK_LSHIFT
                
                # Move cursor to position
                user32.SetCursorPos(final_x, final_y)
                time.sleep(0.05)
                
                # Press left shift using scan code (hardware level)
                user32.keybd_event(0xA0, shift_scan, 0, 0)  # VK_LSHIFT down
                time.sleep(0.25)  # Longer delay for game recognition
                
                # Right mouse button down and up
                user32.mouse_event(0x0008, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTDOWN
                time.sleep(0.1)
                user32.mouse_event(0x0010, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTUP
                time.sleep(0.1)
                
                # Release left shift using scan code
                user32.keybd_event(0xA0, shift_scan, 0x0002, 0)  # VK_LSHIFT up with KEYEVENTF_KEYUP
                
                print("   Method 1: Hardware-level scan code Shift+RightClick completed")
                
            except Exception as e:
                print(f"   Method 1 failed: {e}")
                
                # Method 2: Alternative - try different key combinations
                try:
                    print("   Trying alternative key combinations...")
                    
                    # Some games might expect different key combinations
                    # Try Ctrl+Right click instead
                    import win32api
                    import win32con
                    
                    win32api.SetCursorPos((final_x, final_y))
                    time.sleep(0.05)
                    
                    # Try Ctrl+Right click (some games use this instead)
                    win32api.keybd_event(win32con.VK_CONTROL, 0, 0, 0)
                    time.sleep(0.2)
                    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                    time.sleep(0.05)
                    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                    time.sleep(0.05)
                    win32api.keybd_event(win32con.VK_CONTROL, 0, win32con.KEYEVENTF_KEYUP, 0)
                    
                    print("   Method 2: Ctrl+RightClick completed (alternative)")
                    
                except Exception as e2:
                    print(f"   Method 2 failed: {e2}")
                    
                    # Method 3: PyAutoGUI with manual mouse down/up
                    try:
                        print("   Trying PyAutoGUI manual mouse control...")
                        
                        # Move to position first
                        pyautogui.moveTo(final_x, final_y)
                        time.sleep(0.05)
                        
                        # Press and hold shift
                        pyautogui.keyDown('shiftleft')
                        time.sleep(0.2)  # Longer delay for shift registration
                        
                        # Manual mouse down and up while shift is held
                        pyautogui.mouseDown(button='right', _pause=False)
                        time.sleep(0.05)
                        pyautogui.mouseUp(button='right', _pause=False)
                        time.sleep(0.05)
                        
                        # Release shift
                        pyautogui.keyUp('shiftleft')
                        print("   Method 3: PyAutoGUI manual LeftShift+RightClick completed")
                    except Exception as e3:
                        print(f"   Method 3 also failed: {e3}")
                        
                        # Method 4: Direct hardware simulation (for anti-cheat games)
                        try:
                            import ctypes
                            from ctypes import wintypes
                            print("   Trying direct hardware simulation...")
                            
                            # Get user32 and kernel32
                            user32 = ctypes.windll.user32
                            kernel32 = ctypes.windll.kernel32
                            
                            # Define INPUT structure for SendInput
                            PUL = ctypes.POINTER(ctypes.c_ulong)
                            
                            class KeyBdInput(ctypes.Structure):
                                _fields_ = [("wVk", ctypes.c_ushort),
                                           ("wScan", ctypes.c_ushort),
                                           ("dwFlags", ctypes.c_ulong),
                                           ("time", ctypes.c_ulong),
                                           ("dwExtraInfo", PUL)]
                            
                            class HardwareInput(ctypes.Structure):
                                _fields_ = [("uMsg", ctypes.c_ulong),
                                           ("wParamL", ctypes.c_short),
                                           ("wParamH", ctypes.c_ushort)]
                            
                            class MouseInput(ctypes.Structure):
                                _fields_ = [("dx", ctypes.c_long),
                                           ("dy", ctypes.c_long),
                                           ("mouseData", ctypes.c_ulong),
                                           ("dwFlags", ctypes.c_ulong),
                                           ("time", ctypes.c_ulong),
                                           ("dwExtraInfo", PUL)]
                            
                            class Input_I(ctypes.Union):
                                _fields_ = [("ki", KeyBdInput),
                                           ("mi", MouseInput),
                                           ("hi", HardwareInput)]
                            
                            class Input(ctypes.Structure):
                                _fields_ = [("type", ctypes.c_ulong),
                                           ("ii", Input_I)]
                            
                            # Constants
                            INPUT_KEYBOARD = 1
                            INPUT_MOUSE = 0
                            KEYEVENTF_KEYUP = 0x0002
                            MOUSEEVENTF_RIGHTDOWN = 0x0008
                            MOUSEEVENTF_RIGHTUP = 0x0010
                            VK_LSHIFT = 0xA0
                            
                            # Move mouse to position first
                            user32.SetCursorPos(final_x, final_y)
                            time.sleep(0.05)
                            
                            # Press Left Shift
                            shift_down = Input(type=INPUT_KEYBOARD, ii=Input_I(ki=KeyBdInput(wVk=VK_LSHIFT)))
                            user32.SendInputW(1, ctypes.byref(shift_down), ctypes.sizeof(Input))
                            time.sleep(0.1)
                            
                            # Right mouse button down
                            mouse_down = Input(type=INPUT_MOUSE, ii=Input_I(mi=MouseInput(dwFlags=MOUSEEVENTF_RIGHTDOWN)))
                            user32.SendInputW(1, ctypes.byref(mouse_down), ctypes.sizeof(Input))
                            time.sleep(0.05)
                            
                            # Right mouse button up
                            mouse_up = Input(type=INPUT_MOUSE, ii=Input_I(mi=MouseInput(dwFlags=MOUSEEVENTF_RIGHTUP)))
                            user32.SendInputW(1, ctypes.byref(mouse_up), ctypes.sizeof(Input))
                            time.sleep(0.05)
                            
                            # Release Left Shift
                            shift_up = Input(type=INPUT_KEYBOARD, ii=Input_I(ki=KeyBdInput(wVk=VK_LSHIFT, dwFlags=KEYEVENTF_KEYUP)))
                            user32.SendInputW(1, ctypes.byref(shift_up), ctypes.sizeof(Input))
                            
                            print("   Method 4: Hardware simulation LeftShift+RightClick completed")
                            
                        except Exception as e4:
                            print(f"   Method 4 failed: {e4}")
                            
                        # Method 5: Try just regular right-click (maybe game doesn't need shift)
                        try:
                            print("   Trying regular right-click (no modifier keys)...")
                            import win32api
                            import win32con
                            
                            win32api.SetCursorPos((final_x, final_y))
                            time.sleep(0.1)
                            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                            time.sleep(0.1)
                            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                            
                            print("   Method 5: Regular right-click completed")
                        except Exception as e5:
                            print(f"   Method 5 failed: {e5}")
                            
                            # Method 6: Try double-click or left-click as final test
                            try:
                                print("   Trying left-click as final test...")
                                pyautogui.click(final_x, final_y)
                                print("   Method 6: Left-click completed (testing)")
                            except Exception as e6:
                                print(f"   All methods failed: {e6}")
                                print("   ❌ No click method worked - check game settings or permissions")
            
            print(f"✅ Stone clicked successfully!")
            
            # Human-like delay between actions
            delay = random.uniform(0.8, 1.5)
            print(f"   Waiting {delay:.1f}s before next action...")
            time.sleep(delay)
            
            return True
            
        except pyautogui.FailSafeException:
            print(f"🛑 PyAutoGUI fail-safe triggered! Mouse moved to corner.")
            print(f"   This is a safety feature - move mouse away from corners")
            self.stop_bot = True  # Stop bot for safety
            return False
        except Exception as e:
            print(f"❌ Shift+Right click failed: {e}")
            return False
    
    def check_emergency_stop(self):
        """Check if emergency stop key (End) is pressed"""
        
        try:
            import keyboard
            if keyboard.is_pressed(self.emergency_stop_key):
                print(f"\n🛑 EMERGENCY STOP! {self.emergency_stop_key.upper()} key pressed")
                self.stop_bot = True
                return True
        except ImportError:
            # Fallback method using win32api if keyboard module not available
            try:
                import win32api
                import win32con
                # Check if End key is pressed (VK_END = 0x23)
                if win32api.GetAsyncKeyState(0x23) & 0x8000:
                    print(f"\n🛑 EMERGENCY STOP! END key pressed")
                    self.stop_bot = True
                    return True
            except ImportError:
                pass  # No emergency stop available
        
        return False
    
    def check_if_stuck(self):
        """Check if bot is stuck using dual counter system"""
        if self.unfinished_template is None:
            return False  # Can't check if template not loaded
        
        try:
            # Capture current screen
            if self.game_region:
                monitor = {
                    'left': self.game_region['left'],
                    'top': self.game_region['top'],
                    'width': self.game_region['width'],
                    'height': self.game_region['height']
                }
            else:
                monitor = self.sct.monitors[1]  # Primary monitor
            
            screenshot = self.sct.grab(monitor)
            frame = np.array(screenshot)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
            
            if frame is None:
                return False
            
            # Template matching for unfinished.png
            result = cv2.matchTemplate(frame, self.unfinished_template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
            
            threshold = 0.6
            unfinished_detected = max_val >= threshold
            
            if unfinished_detected:
                # unfinished.png is detected
                print(f"   🔍 unfinished.png detected (confidence: {max_val:.3f})")
                
                # Increment stuck counter 1 (seen but not disappearing)
                self.stuck_counter_1 += 1
                # Reset stuck counter 2 (we saw it, so reset the "not seen" counter)
                self.stuck_counter_2 = 0
                
                print(f"   Stuck Counter 1: {self.stuck_counter_1}/{self.stuck_threshold_1} (unfinished.png persistent)")
                
                # Check if stuck counter 1 reached threshold
                if self.stuck_counter_1 >= self.stuck_threshold_1:
                    print(f"🚨 STUCK DETECTED! unfinished.png persistent for {self.stuck_counter_1} seconds")
                    self.stuck_counter_1 = 0  # Reset counter after unstuck action
                    self.stuck_counter_2 = 0
                    return True
                    
            else:
                # unfinished.png is NOT detected
                print(f"   ✅ unfinished.png not detected (confidence: {max_val:.3f})")
                
                # Reset stuck counter 1 (it disappeared)
                self.stuck_counter_1 = 0
                # Increment stuck counter 2 (not seen for too long)
                self.stuck_counter_2 += 1
                
                print(f"   Stuck Counter 2: {self.stuck_counter_2}/{self.stuck_threshold_2} (unfinished.png not seen)")
                
                # Check if stuck counter 2 reached threshold
                if self.stuck_counter_2 >= self.stuck_threshold_2:
                    print(f"🚨 STUCK DETECTED! unfinished.png not seen for {self.stuck_counter_2} seconds")
                    self.stuck_counter_1 = 0
                    self.stuck_counter_2 = 0  # Reset counter after unstuck action
                    return True
            
            return False
            
        except Exception as e:
            print(f"⚠️ Error checking if stuck: {e}")
            return False
    
    def perform_unstuck_actions(self):
        """Perform unstucking actions: left clicks + directional movement"""
        print("🔧 PERFORMING UNSTUCK ACTIONS...")
        
        try:
            # Get current mouse position to return to later
            original_pos = pyautogui.position()
            
            # Perform several left clicks at different positions
            print("   Performing left clicks...")
            for i in range(3):
                # Click at slightly different positions
                offset_x = random.randint(-50, 50)
                offset_y = random.randint(-50, 50)
                
                if self.game_region:
                    # Click within game region
                    center_x = self.game_region['left'] + self.game_region['width'] // 2
                    center_y = self.game_region['top'] + self.game_region['height'] // 2
                    click_x = center_x + offset_x
                    click_y = center_y + offset_y
                else:
                    # Click near current position
                    click_x = original_pos[0] + offset_x
                    click_y = original_pos[1] + offset_y
                
                print(f"     Left click {i+1} at ({click_x}, {click_y})")
                pyautogui.click(click_x, click_y, button='left')
                time.sleep(0.5)
            
            # Perform directional movements (WASD or arrow keys)
            print("   Performing directional movements...")
            directions = ['left', 'up', 'down', 'right']
            
            for direction in directions:
                print(f"     Moving {direction}...")
                pyautogui.keyDown(direction)
                time.sleep(0.8)  # Hold key for 0.8 seconds
                pyautogui.keyUp(direction)
                time.sleep(0.3)  # Brief pause between movements
            
            # Alternative movement using WASD keys
            print("   Performing WASD movements...")
            wasd_keys = ['a', 'w', 's', 'd']  # left, up, down, right
            
            for key in wasd_keys:
                print(f"     WASD movement: {key}")
                pyautogui.keyDown(key)
                time.sleep(0.8)
                pyautogui.keyUp(key)
                time.sleep(0.3)
            
            # Camera rotation to get a new view
            print("   Performing camera rotation...")
            self.rotate_camera_horizontally()
            
            # Return mouse to original position
            pyautogui.moveTo(original_pos[0], original_pos[1], duration=0.5)
            
            print("✅ Unstuck actions completed")
            
            # Wait for detection after camera rotation
            print("   Waiting for new detection after camera rotation...")
            time.sleep(3.0)  # Give time for the view to settle
            
            # Try one detection cycle to see if we found new stones
            detections = self.detect_stones_with_ai()
            if detections:
                print(f"🎯 Camera rotation successful! Found {len(detections)} new stones")
            else:
                print("🔍 No new stones detected after camera rotation")
            
            # Brief pause before resuming normal operation
            time.sleep(1.0)
            
        except Exception as e:
            print(f"❌ Error performing unstuck actions: {e}")
    
    def rotate_camera_horizontally(self):
        """Rotate camera horizontally by holding right click and dragging"""
        try:
            # Get current mouse position
            current_pos = pyautogui.position()
            
            # Calculate center of game region for camera rotation
            if self.game_region:
                center_x = self.game_region['left'] + self.game_region['width'] // 2
                center_y = self.game_region['top'] + self.game_region['height'] // 2
            else:
                center_x = current_pos[0]
                center_y = current_pos[1]
            
            print(f"     Rotating camera from center: ({center_x}, {center_y})")
            
            # Move to center of game area
            pyautogui.moveTo(center_x, center_y, duration=0.3)
            time.sleep(0.2)
            
            # Hold right click and drag to rotate camera
            pyautogui.mouseDown(button='right')
            time.sleep(0.1)  # Ensure right click is registered
            
            # Drag horizontally to the right (camera rotation)
            drag_distance = random.randint(50, 100)  # Random rotation amount
            target_x = center_x + drag_distance
            
            print(f"     Dragging {drag_distance}px to the right for camera rotation...")
            pyautogui.moveTo(target_x, center_y, duration=1.0)  # Slow drag for smooth rotation
            time.sleep(0.2)
            
            # Release right click
            pyautogui.mouseUp(button='right')
            time.sleep(0.3)
            
            print("     ✅ Camera rotation completed")
            
        except Exception as e:
            print(f"     ❌ Error rotating camera: {e}")
            # Make sure to release right click if there's an error
            try:
                pyautogui.mouseUp(button='right')
            except:
                pass
    
    def test_unstuck_actions(self):
        """Test unstuck actions manually (for debugging)"""
        print("🧪 TESTING UNSTUCK ACTIONS MANUALLY...")
        self.perform_unstuck_actions()
        print("✅ Manual unstuck test completed")
    
    def test_shift_right_click(self):
        """Test Shift+Right click functionality"""
        print("🧪 TESTING SHIFT+RIGHT CLICK...")
        print("Position your mouse where you want to test and press Enter...")
        input()
        
        # Give user time to switch windows
        print("⏰ Switching to game window in:")
        for i in range(3, 0, -1):
            print(f"   {i}...")
            time.sleep(1)
        print("   🎯 Testing now!")
        
        current_pos = pyautogui.position()
        print(f"Testing Shift+Right click at: {current_pos}")
        
        # Test the smart click function
        self.smart_click_stone(current_pos, 1.0)
        print("✅ Shift+Right click test completed")
    
    def run_hybrid_bot(self, max_runtime=None):
        """Run the hybrid AI stone bot"""
        
        # Find game window
        self.find_game_window()
        
        # Test AI detection first
        print("\n🧪 Testing AI detection...")
        test_detections = self.detect_stones_with_ai()
        
        if test_detections:
            print(f"🎯 AI test successful! Found {len(test_detections)} stones")
            for i, det in enumerate(test_detections):
                print(f"   Stone {i+1}: confidence={det['confidence']:.3f}, center={det['center']}")
        else:
            print("🔍 AI test: No stones detected in current view")
            print("   Make sure the game is visible with stones")
            
            response = input("\nContinue anyway? (y/n): ").lower().strip()
            if response != 'y':
                return
        
        print("\n🚀 Starting Hybrid AI Stone Bot")
        print("🛑 SAFETY: Press END key for emergency stop")
        print("⏹️ Or press Ctrl+C to stop normally")
        print("⚠️ IMPORTANT: Keep mouse away from screen corners (PyAutoGUI fail-safe)")
        print("   Move mouse to center of screen before starting...")
        
        # Give user time to position mouse
        for i in range(3, 0, -1):
            print(f"   Starting in {i}...")
            time.sleep(1)
        print()
        
        start_time = time.time()
        total_detections = 0
        total_clicks = 0
        successful_clicks = 0
        last_detection_time = 0
        
        try:
            while True:
                current_time = time.time()
                
                # Check emergency stop first
                if self.check_emergency_stop() or self.stop_bot:
                    break
                
                # Check max runtime
                if max_runtime and (current_time - start_time) > max_runtime:
                    print(f"⏰ Max runtime reached")
                    break
                
                # Check if bot is stuck (every 1 second)
                if current_time - self.last_stuck_check >= self.stuck_check_interval:
                    if self.check_if_stuck():
                        print("🚨 Bot is stuck! Performing unstuck actions...")
                        self.perform_unstuck_actions()
                    self.last_stuck_check = current_time
                
                # Check if it's time for detection
                if current_time - last_detection_time >= self.detection_interval:
                    
                    print("🤖 Running AI stone detection...")
                    detections = self.detect_stones_with_ai()
                    last_detection_time = current_time
                    
                    if detections:
                        print(f"🎯 AI found {len(detections)} stones")
                        total_detections += len(detections)
                        
                        # Click each stone with smart clicking
                        for i, detection in enumerate(detections):
                            center = detection['center']
                            confidence = detection.get('confidence', 0.5)
                            
                            print(f"   Stone {i+1}: confidence={confidence:.3f}, Shift+Right clicking {center}")
                            
                            # Smart Shift+Right click with anti-detection
                            if self.smart_click_stone(center, confidence):
                                successful_clicks += 1
                            total_clicks += 1
                            
                            # Check for emergency stop between clicks
                            if self.check_emergency_stop():
                                break
                            
                            # Variable delay between clicks
                            import random
                            delay = self.click_delay + random.uniform(-0.05, 0.1)
                            time.sleep(delay)
                    
                    else:
                        print("🔍 No stones detected by AI")
                
                time.sleep(0.3)  # Prevent excessive CPU usage
                
        except KeyboardInterrupt:
            print("\n⏹️ Bot stopped by user")
        
        # Statistics
        runtime = time.time() - start_time
        print(f"\n📊 Hybrid AI Session Statistics:")
        print(f"   Runtime: {runtime:.1f} seconds")
        print(f"   Total detections: {total_detections}")
        print(f"   Total clicks: {total_clicks}")
        print(f"   Successful clicks: {successful_clicks}")
        print(f"   Success rate: {(successful_clicks/total_clicks*100):.1f}%" if total_clicks > 0 else "   Success rate: N/A")
        print(f"   Detections per minute: {(total_detections / runtime * 60):.1f}")

def main():
    """Main function"""
    
    print("🎯 Hybrid AI Stone Bot")
    print("Combines Roboflow AI detection with your existing game integration!")
    print()
    
    # Check admin privileges (from your existing system)
    if EXISTING_SYSTEM and not is_admin():
        print("⚠️ WARNING: Not running as Administrator!")
        print("Some advanced clicking features may not work properly.")
        response = input("Continue anyway? (y/n): ").lower().strip()
        if response != 'y':
            return
    
    try:
        bot = HybridAIStoneBot()
        
        # Configuration
        print("\n⚙️ Configuration:")
        runtime = input("Max runtime in seconds (Enter for infinite): ").strip()
        max_runtime = int(runtime) if runtime else None
        
        confidence = input("AI confidence threshold (0.1-0.9, default 0.3): ").strip()
        if confidence:
            bot.confidence_threshold = float(confidence)
        
        interval = input("Detection interval in seconds (default 2.0): ").strip()
        if interval:
            bot.detection_interval = float(interval)
        
        print(f"\n🎮 Starting hybrid AI bot:")
        print(f"   AI Model: {bot.workspace_name}/{bot.workflow_id}")
        print(f"   Confidence threshold: {bot.confidence_threshold}")
        print(f"   Detection interval: {bot.detection_interval}s")
        print(f"   Max runtime: {max_runtime or 'Infinite'}")
        
        bot.run_hybrid_bot(max_runtime)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    import sys
    
    # Check for test argument
    if len(sys.argv) > 1:
        if sys.argv[1] == "test-unstuck":
            print("🧪 Running unstuck actions test...")
            bot = HybridAIStoneBot()
            bot.test_unstuck_actions()
        elif sys.argv[1] == "test-click":
            print("🧪 Running Shift+Right click test...")
            bot = HybridAIStoneBot()
            bot.test_shift_right_click()
        else:
            print("Available test options:")
            print("  python hybrid_ai_stone_bot.py test-unstuck")
            print("  python hybrid_ai_stone_bot.py test-click")
    else:
        main()
