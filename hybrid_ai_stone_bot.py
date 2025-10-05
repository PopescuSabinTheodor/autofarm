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
        self.batch_size = 5  # Number of targets to select and click per detection cycle
        self.use_adaptive_clicking = True  # Use re-detection to handle character movement
        self.instant_clicking = False  # Remove all delays for maximum speed
        self.ultra_instant = False  # Ultra instant mode - zero delays, no movement compensation
        self.coordinate_compensation = True  # Calculate movement offset instead of re-detection
        self.movement_factor = 0.1  # How much coordinates shift based on character movement (0.0-1.0)
        self.shift_held = False  # Track if shift key is currently held down
        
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
    
    def calculate_stone_proximity(self, detection):
        """Calculate stone proximity score (higher = closer/better target)"""
        center = detection['center']
        bbox = detection['bbox']
        confidence = detection['confidence']
        
        x, y = center
        _, _, width, height = bbox
        
        # Get screen dimensions for calculations
        screen_width, screen_height = pyautogui.size()
        
        # Method 1: Size-based proximity (larger stones are closer)
        stone_area = width * height
        max_area = (screen_width * 0.2) * (screen_height * 0.2)  # Assume max stone is 20% of screen
        size_score = min(stone_area / max_area, 1.0) * 100
        
        # Method 2: Distance from bottom-center of screen (closer to bottom = closer to player)
        center_x = screen_width / 2
        bottom_y = screen_height * 0.8  # Consider bottom 80% as "close"
        
        # Distance from bottom-center point
        distance_from_bottom_center = ((x - center_x) ** 2 + (y - bottom_y) ** 2) ** 0.5
        max_distance = ((screen_width/2) ** 2 + (screen_height * 0.2) ** 2) ** 0.5
        distance_score = max(0, (1 - (distance_from_bottom_center / max_distance))) * 100
        
        # Method 3: Y-position score (lower Y = farther, higher Y = closer to player)
        # In most games, stones at bottom of screen are closer
        y_score = (y / screen_height) * 50
        
        # Combined proximity score
        proximity_score = (size_score * 0.4) + (distance_score * 0.4) + (y_score * 0.2) + (confidence * 50)
        
        return proximity_score
    
    def select_best_targets(self, detections, max_targets=5):
        """Select the best targets based on proximity and sort them"""
        if not detections:
            return []
        
        # Calculate proximity scores for all detections
        scored_detections = []
        for detection in detections:
            proximity_score = self.calculate_stone_proximity(detection)
            scored_detections.append({
                **detection,
                'proximity_score': proximity_score
            })
        
        # Sort by proximity score (highest first = closest stones)
        scored_detections.sort(key=lambda x: x['proximity_score'], reverse=True)
        
        # Take top N targets
        best_targets = scored_detections[:max_targets]
        
        print(f"🎯 Selected {len(best_targets)} best targets from {len(detections)} detections:")
        for i, target in enumerate(best_targets, 1):
            center = target['center']
            bbox = target['bbox']
            print(f"   {i}. Score: {target['proximity_score']:.1f}, Size: {bbox[2]}x{bbox[3]}, Pos: {center}, Conf: {target['confidence']:.3f}")
        
        # Debug: Show all detections if batch size is not met
        if len(best_targets) < max_targets and len(detections) > len(best_targets):
            print(f"⚠️ DEBUG: Only selected {len(best_targets)} targets but {len(detections)} detections available")
            print(f"   Max targets requested: {max_targets}")
            print(f"   All detections:")
            for i, det in enumerate(detections, 1):
                center = det['center']
                bbox = det['bbox']
                print(f"     {i}. Pos: {center}, Size: {bbox[2]}x{bbox[3]}, Conf: {det['confidence']:.3f}")
        
        return best_targets
    
    def hold_shift_key(self):
        """Hold the shift key down for the entire detection cycle"""
        if not self.shift_held:
            try:
                import ctypes
                user32 = ctypes.windll.user32
                
                # Get scan code for left shift
                MAPVK_VK_TO_VSC = 0
                shift_scan = user32.MapVirtualKeyW(0xA0, MAPVK_VK_TO_VSC)  # VK_LSHIFT
                
                # Press and hold shift key
                user32.keybd_event(0xA0, shift_scan, 0, 0)  # VK_LSHIFT down
                self.shift_held = True
                print("🔑 Shift key held down for detection cycle")
                
            except Exception as e:
                print(f"❌ Failed to hold shift key: {e}")
                self.shift_held = False
    
    def release_shift_key(self):
        """Release the shift key"""
        if self.shift_held:
            try:
                import ctypes
                user32 = ctypes.windll.user32
                
                # Get scan code for left shift
                MAPVK_VK_TO_VSC = 0
                shift_scan = user32.MapVirtualKeyW(0xA0, MAPVK_VK_TO_VSC)  # VK_LSHIFT
                
                # Release shift key
                user32.keybd_event(0xA0, shift_scan, 0x0002, 0)  # VK_LSHIFT up with KEYEVENTF_KEYUP
                self.shift_held = False
                print("🔑 Shift key released")
                
            except Exception as e:
                print(f"❌ Failed to release shift key: {e}")
                self.shift_held = False
    
    def batch_click_stones(self, targets):
        """Perform batch clicking of selected targets with movement compensation"""
        if not targets:
            return 0
        
        successful_clicks = 0
        print(f"🚀 Starting adaptive batch click sequence for {len(targets)} targets...")
        
        # Strategy 1: Click closest targets first to minimize movement
        # (targets are already sorted by proximity score)
        
        for i, target in enumerate(targets, 1):
            center = target['center']
            confidence = target.get('confidence', 0.5)
            score = target.get('proximity_score', 0)
            
            print(f"   Target {i}/{len(targets)}: Score={score:.1f}, Conf={confidence:.3f}, Clicking {center}")
            
            # Smart Shift+Right click with anti-detection
            if self.smart_click_stone(center, confidence):
                successful_clicks += 1
                print(f"   ✅ Target {i} clicked successfully")
                
                # After first click, character starts moving - use shorter delays
                if i == 1:
                    print("   📍 Character movement initiated, switching to rapid clicking mode")
                    
            else:
                print(f"   ❌ Target {i} click failed")
            
            # Check for emergency stop between clicks
            if self.check_emergency_stop():
                print("   🛑 Emergency stop detected, aborting batch click")
                break
            
            # Configurable delay system
            if not self.instant_clicking and i == 1 and i < len(targets):
                # Minimal delay after first click to let character start moving (only if not instant mode)
                time.sleep(0.1)
            # Otherwise no delays - maximum speed clicking
        
        print(f"🎯 Batch click completed: {successful_clicks}/{len(targets)} successful")
        return successful_clicks
    
    def adaptive_batch_click_stones(self, targets):
        """Alternative: Re-detect positions between clicks to handle movement"""
        if not targets:
            return 0
        
        successful_clicks = 0
        print(f"🚀 Starting adaptive batch click with re-detection...")
        
        # Click first target normally
        if targets:
            first_target = targets[0]
            center = first_target['center']
            confidence = first_target.get('confidence', 0.5)
            score = first_target.get('proximity_score', 0)
            
            print(f"   Primary target: Score={score:.1f}, Conf={confidence:.3f}, Clicking {center}")
            
            if self.smart_click_stone(center, confidence):
                successful_clicks += 1
                print(f"   ✅ Primary target clicked successfully")
                
                # Wait for character to start moving (only if not instant mode)
                if not self.instant_clicking:
                    time.sleep(0.3)
                else:
                    time.sleep(0.1)  # Minimal delay even in instant mode for re-detection
                
                # Quick re-detection for remaining targets
                print("   🔄 Re-detecting remaining targets after movement...")
                updated_detections = self.detect_stones_with_ai()
                
                if updated_detections and len(updated_detections) > 0:
                    # Select best remaining targets (fewer since we already got one)
                    remaining_targets = self.select_best_targets(updated_detections, max_targets=min(4, len(targets)-1))
                    
                    # Rapid click remaining targets
                    for i, target in enumerate(remaining_targets, 2):
                        center = target['center']
                        confidence = target.get('confidence', 0.5)
                        score = target.get('proximity_score', 0)
                        
                        print(f"   Target {i}: Score={score:.1f}, Conf={confidence:.3f}, Clicking {center}")
                        
                        if self.smart_click_stone(center, confidence):
                            successful_clicks += 1
                            print(f"   ✅ Target {i} clicked successfully")
                        
                        # Check for emergency stop
                        if self.check_emergency_stop():
                            break
                        
                        # No delay for maximum speed clicking
                        # Removed all delays for instant clicking
                else:
                    print("   ⚠️ No targets found in re-detection")
            else:
                print(f"   ❌ Primary target click failed")
        
        print(f"🎯 Adaptive batch click completed: {successful_clicks} successful")
        return successful_clicks
    
    def coordinate_compensation_batch_click(self, targets):
        """Batch click with coordinate compensation based on character movement"""
        if not targets:
            return 0
        
        successful_clicks = 0
        print(f"🚀 Starting coordinate compensation batch click for {len(targets)} targets...")
        
        if self.instant_clicking:
            # True instant mode: Click all targets with zero delays
            print("   ⚡ INSTANT MODE: Clicking all targets with zero delays")
            
            # Click all targets as fast as possible
            for i, target in enumerate(targets, 1):
                center = target['center']
                confidence = target.get('confidence', 0.5)
                score = target.get('proximity_score', 0)
                
                print(f"   Target {i}/{len(targets)}: Score={score:.1f}, Conf={confidence:.3f}, Clicking {center}")
                
                if self.smart_click_stone(center, confidence):
                    successful_clicks += 1
                    print(f"   ✅ Target {i} clicked successfully")
                else:
                    print(f"   ❌ Target {i} click failed")
                
                # Check for emergency stop (only check, no delay)
                if self.check_emergency_stop():
                    print("   🛑 Emergency stop detected, aborting batch click")
                    break
                
                # ZERO delay between clicks - maximum speed
                # No time.sleep() calls in instant mode
        
        else:
            # Compensation mode: Calculate movement offset after first click
            if targets:
                # Click first target and record position
                first_target = targets[0]
                initial_center = first_target['center']
                confidence = first_target.get('confidence', 0.5)
                score = first_target.get('proximity_score', 0)
                
                print(f"   Primary target: Score={score:.1f}, Conf={confidence:.3f}, Clicking {initial_center}")
                
                # Record mouse position before click
                initial_mouse_pos = pyautogui.position()
                
                if self.smart_click_stone(initial_center, confidence):
                    successful_clicks += 1
                    print(f"   ✅ Primary target clicked successfully")
                    
                    # Wait for character to start moving
                    time.sleep(0.2)
                    
                    # Calculate movement offset by checking current mouse/screen position
                    # In most games, the character moves toward the clicked position
                    # We can estimate the movement direction and distance
                    
                    # For remaining targets, apply coordinate compensation
                    if len(targets) > 1:
                        print("   📐 Calculating coordinate compensation for remaining targets...")
                        
                        # Estimate movement vector (simplified approach)
                        # Assume character moves toward first target, affecting all coordinates
                        movement_factor = self.movement_factor  # Use configured movement factor
                        
                        for i, target in enumerate(targets[1:], 2):
                            original_center = target['center']
                            confidence = target.get('confidence', 0.5)
                            score = target.get('proximity_score', 0)
                            
                            # Calculate compensated coordinates
                            # Estimate how much the world has shifted based on character movement
                            dx = (initial_center[0] - original_center[0]) * movement_factor
                            dy = (initial_center[1] - original_center[1]) * movement_factor
                            
                            compensated_x = int(original_center[0] + dx)
                            compensated_y = int(original_center[1] + dy)
                            compensated_center = (compensated_x, compensated_y)
                            
                            print(f"   Target {i}/{len(targets)}: Score={score:.1f}, Conf={confidence:.3f}")
                            print(f"     Original: {original_center} → Compensated: {compensated_center}")
                            
                            if self.smart_click_stone(compensated_center, confidence):
                                successful_clicks += 1
                                print(f"   ✅ Target {i} clicked successfully")
                            else:
                                print(f"   ❌ Target {i} click failed")
                            
                            # Check for emergency stop
                            if self.check_emergency_stop():
                                print("   🛑 Emergency stop detected, aborting batch click")
                                break
                else:
                    print(f"   ❌ Primary target click failed")
        
        print(f"🎯 Coordinate compensation batch click completed: {successful_clicks}/{len(targets)} successful")
        return successful_clicks
    
    def ultra_instant_batch_click(self, targets):
        """Ultra instant batch clicking - zero delays, maximum speed"""
        if not targets:
            return 0
        
        successful_clicks = 0
        print(f"🚀 ULTRA INSTANT MODE: Clicking {len(targets)} targets with ZERO delays")
        print(f"   DEBUG: Received {len(targets)} targets for batch clicking")
        
        # Click all targets as fast as humanly possible
        for i, target in enumerate(targets, 1):
            center = target['center']
            confidence = target.get('confidence', 0.5)
            score = target.get('proximity_score', 0)
            
            print(f"   Target {i}/{len(targets)}: Score={score:.1f}, Conf={confidence:.3f}, Clicking {center}")
            
            if self.ultra_fast_click(center, confidence):
                successful_clicks += 1
                print(f"   ✅ Target {i} clicked successfully")
            else:
                print(f"   ❌ Target {i} click failed")
            
            # Only check for emergency stop, no delays whatsoever
            if self.check_emergency_stop():
                print("   🛑 Emergency stop detected, aborting ultra instant click")
                break
        
        print(f"⚡ ULTRA INSTANT BATCH COMPLETED: {successful_clicks}/{len(targets)} successful")
        return successful_clicks
    
    def ultra_fast_click(self, center, confidence=0.0):
        """Ultra fast clicking with absolute minimum delays - shift key is held globally"""
        try:
            x, y = center
            print(f"⚡ ULTRA FAST: Targeting ({x}, {y}) conf={confidence:.3f}")
            
            # Validate coordinates
            screen_width, screen_height = pyautogui.size()
            safe_margin = 50
            if (x < safe_margin or x > screen_width - safe_margin or 
                y < safe_margin or y > screen_height - safe_margin):
                print(f"⚠️ Skipping unsafe coordinates: ({x}, {y})")
                return False
            
            # Minimal random offset
            import random
            offset_x = random.randint(-3, 3)
            offset_y = random.randint(-3, 3)
            
            final_x = max(safe_margin, min(screen_width - safe_margin, x + offset_x))
            final_y = max(safe_margin, min(screen_height - safe_margin, y + offset_y))
            
            # ULTRA FAST: Direct Windows API - shift key is already held globally
            try:
                import ctypes
                user32 = ctypes.windll.user32
                
                # INSTANT: Move cursor and click with minimal delay for mouse positioning
                user32.SetCursorPos(final_x, final_y)
                
                # Small delay to ensure mouse reaches position
                time.sleep(0.01)  # 10ms delay for mouse positioning
                
                # Right click instantly (shift key is already held)
                user32.mouse_event(0x0008, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTDOWN
                user32.mouse_event(0x0010, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTUP
                
                print("   ⚡ ULTRA FAST: RightClick completed (shift held globally)")
                return True
                
            except Exception as e:
                print(f"   Ultra fast method failed: {e}")
                return False
            
        except Exception as e:
            print(f"❌ Ultra fast click failed: {e}")
            return False
    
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
            
            # ULTRA FAST: Direct Windows API - shift key is already held globally
            try:
                import ctypes
                user32 = ctypes.windll.user32
                
                # INSTANT: Move cursor and click with minimal delay for mouse positioning
                user32.SetCursorPos(final_x, final_y)
                
                # Small delay to ensure mouse reaches position
                time.sleep(0.01)  # 10ms delay for mouse positioning
                
                # Right click instantly (shift key is already held globally)
                user32.mouse_event(0x0008, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTDOWN
                user32.mouse_event(0x0010, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTUP
                
                print("   ✅ ULTRA FAST: RightClick completed (shift held globally)")
                return True
                
            except Exception as e:
                print(f"   Ultra fast method failed: {e}")
                
                # Fallback: Try alternative methods with minimal delays
                try:
                    import win32api
                    import win32con
                    
                    # Fast fallback
                    win32api.SetCursorPos((final_x, final_y))
                    win32api.keybd_event(win32con.VK_LSHIFT, 0, 0, 0)
                    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                    win32api.keybd_event(win32con.VK_LSHIFT, 0, win32con.KEYEVENTF_KEYUP, 0)
                    
                    print("   ✅ FALLBACK: Fast Shift+RightClick completed")
                    return True
                    
                except Exception as e2:
                    print(f"   All methods failed: {e2}")
                    return False
            
            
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
        
        # Release shift key during unstuck actions
        self.release_shift_key()
        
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
                    
                    # Hold shift key for the entire detection cycle
                    self.hold_shift_key()
                    
                    print("🤖 Running AI stone detection...")
                    detections = self.detect_stones_with_ai()
                    last_detection_time = current_time
                    
                    if detections:
                        print(f"🎯 AI found {len(detections)} stones")
                        total_detections += len(detections)
                        
                        # Select best targets based on proximity (closest stones)
                        best_targets = self.select_best_targets(detections, max_targets=self.batch_size)
                        
                        if best_targets:
                            # Choose clicking strategy based on configuration
                            if self.ultra_instant:
                                # Ultra instant mode - zero delays, maximum speed
                                batch_successful = self.ultra_instant_batch_click(best_targets)
                            elif self.coordinate_compensation:
                                # Use coordinate compensation method (most efficient)
                                batch_successful = self.coordinate_compensation_batch_click(best_targets)
                            elif self.use_adaptive_clicking:
                                # Use adaptive clicking with re-detection
                                batch_successful = self.adaptive_batch_click_stones(best_targets)
                            else:
                                # Use standard batch clicking
                                batch_successful = self.batch_click_stones(best_targets)
                            
                            successful_clicks += batch_successful
                            total_clicks += len(best_targets)
                            
                            # Release shift key after batch clicking
                            self.release_shift_key()
                            
                            # Check for emergency stop after batch
                            if self.check_emergency_stop():
                                break
                    
                    else:
                        print("🔍 No stones detected by AI")
                        # Release shift key when no stones detected
                        self.release_shift_key()
                
                time.sleep(0.3)  # Prevent excessive CPU usage
                
        except KeyboardInterrupt:
            print("\n⏹️ Bot stopped by user")
        
        # Always release shift key when bot stops
        self.release_shift_key()
        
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
        
        batch_size = input("Batch size - targets per detection (default 5): ").strip()
        if batch_size:
            bot.batch_size = int(batch_size)
        
        adaptive = input("Use adaptive clicking to handle movement? (y/n, default y): ").strip().lower()
        if adaptive == 'n':
            bot.use_adaptive_clicking = False
        
        instant = input("Use instant clicking (no delays)? (y/n, default n): ").strip().lower()
        if instant == 'y':
            bot.instant_clicking = True
        
        # Choose clicking method
        print("\nClicking methods:")
        print("1. Coordinate compensation (recommended) - calculates movement offset")
        print("2. Adaptive re-detection - re-runs AI after first click")
        print("3. Standard batch - basic batch clicking")
        print("4. ULTRA INSTANT - zero delays, maximum speed (no movement compensation)")
        method = input("Choose method (1/2/3/4, default 1): ").strip()
        
        if method == '2':
            bot.coordinate_compensation = False
            bot.use_adaptive_clicking = True
        elif method == '3':
            bot.coordinate_compensation = False
            bot.use_adaptive_clicking = False
        elif method == '4':
            bot.ultra_instant = True
            bot.coordinate_compensation = False
            bot.use_adaptive_clicking = False
            bot.instant_clicking = True
        # else: keep coordinate_compensation = True (default)
        
        if bot.coordinate_compensation and not bot.instant_clicking:
            movement = input("Movement compensation factor (0.0-1.0, default 0.1): ").strip()
            if movement:
                bot.movement_factor = float(movement)
        
        print(f"\n🎮 Starting hybrid AI bot:")
        print(f"   AI Model: {bot.workspace_name}/{bot.workflow_id}")
        print(f"   Confidence threshold: {bot.confidence_threshold}")
        print(f"   Detection interval: {bot.detection_interval}s")
        print(f"   Batch size: {bot.batch_size} targets")
        
        if bot.ultra_instant:
            method_name = "ULTRA INSTANT (Zero Delays)"
        elif bot.coordinate_compensation:
            method_name = "Coordinate Compensation"
            if bot.instant_clicking:
                method_name += " (Instant)"
            else:
                method_name += f" (Factor: {bot.movement_factor})"
        elif bot.use_adaptive_clicking:
            method_name = "Adaptive Re-detection"
        else:
            method_name = "Standard Batch"
        
        print(f"   Clicking method: {method_name}")
        print(f"   Instant clicking: {'Enabled' if bot.instant_clicking else 'Disabled'}")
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
