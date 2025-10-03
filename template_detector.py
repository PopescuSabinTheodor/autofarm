import cv2
import numpy as np
from mss import mss
from time import time, sleep
import pyautogui
import threading

# Import advanced detectors if available
try:
    from orb_stone_detector import ORBStoneDetector
    ORB_AVAILABLE = True
except ImportError:
    ORB_AVAILABLE = False
    print("⚠️ ORB detector not available")

try:
    from hybrid_stone_detector import HybridStoneDetector
    HYBRID_AVAILABLE = True
except ImportError:
    HYBRID_AVAILABLE = False
    print("⚠️ Hybrid detector not available")

try:
    from ground_stone_detector import GroundStoneDetector
    GROUND_AVAILABLE = True
except ImportError:
    GROUND_AVAILABLE = False
    print("⚠️ Ground detector not available")

try:
    from strict_template_detector import StrictTemplateDetector
    STRICT_AVAILABLE = True
except ImportError:
    STRICT_AVAILABLE = False
    print("⚠️ Strict template detector not available")
import ctypes
from ctypes import wintypes
import win32gui
import win32con
import win32api
import math

def non_max_suppression(boxes, scores, iou_thresh=0.3):
    """Remove overlapping detections to avoid duplicate matches"""
    if len(boxes) == 0:
        return []
    boxes = np.array(boxes, dtype=np.float32)
    scores = np.array(scores, dtype=np.float32)
    idxs = scores.argsort()[::-1]
    picked = []
    while len(idxs) > 0:
        i = idxs[0]
        picked.append(i)
        xx1 = np.maximum(boxes[i,0], boxes[idxs,0])
        yy1 = np.maximum(boxes[i,1], boxes[idxs,1])
        xx2 = np.minimum(boxes[i,2], boxes[idxs,2])
        yy2 = np.minimum(boxes[i,3], boxes[idxs,3])
        w_ = np.maximum(0, xx2-xx1+1)
        h_ = np.maximum(0, yy2-yy1+1)
        inter = w_*h_
        area_i = (boxes[i,2]-boxes[i,0]+1)*(boxes[i,3]-boxes[i,1]+1)
        area_j = (boxes[idxs,2]-boxes[idxs,0]+1)*(boxes[idxs,3]-boxes[idxs,1]+1)
        iou = inter / (area_i + area_j - inter + 1e-9)
        idxs = idxs[iou < iou_thresh]
    return picked

def find_window_at_point(x, y):
    """Find the window handle at the given screen coordinates"""
    return win32gui.WindowFromPoint((x, y))

def get_window_info(hwnd):
    """Get window information"""
    try:
        rect = win32gui.GetWindowRect(hwnd)
        title = win32gui.GetWindowText(hwnd)
        class_name = win32gui.GetClassName(hwnd)
        return {
            'hwnd': hwnd,
            'title': title,
            'class': class_name,
            'rect': rect,
            'left': rect[0],
            'top': rect[1],
            'right': rect[2],
            'bottom': rect[3]
        }
    except:
        return None

def click_detection(detection, monitor_left, monitor_top, click_offset_x=0, click_offset_y=0):
    """Click on a single detection using low-level driver-like input"""
    x, y, w, h, score = detection
    screen_x = monitor_left + x + w // 2 + click_offset_x
    screen_y = monitor_top + y + h // 2 + click_offset_y

    print(f"Clicking detection at ({screen_x}, {screen_y}) - Score: {score:.2f}")

    # Method 1: Low-level raw input injection (bypasses most hooks)
    try:
        import ctypes
        from ctypes import wintypes, Structure, Union, c_long, c_ulong, byref, windll, POINTER
        
        print("Attempting low-level raw input injection...")
        
        # Define structures for raw input
        class RAWINPUTHEADER(Structure):
            _fields_ = [("dwType", wintypes.DWORD),
                       ("dwSize", wintypes.DWORD),
                       ("hDevice", wintypes.HANDLE),
                       ("wParam", wintypes.WPARAM)]
        
        class RAWMOUSE(Structure):
            _fields_ = [("usFlags", wintypes.USHORT),
                       ("usButtonFlags", wintypes.USHORT),
                       ("usButtonData", wintypes.USHORT),
                       ("ulRawButtons", wintypes.ULONG),
                       ("lLastX", c_long),
                       ("lLastY", c_long),
                       ("ulExtraInformation", wintypes.ULONG)]
        
        class RAWINPUT(Structure):
            class _U(Union):
                _fields_ = [("mouse", RAWMOUSE)]
            _anonymous_ = ("u",)
            _fields_ = [("header", RAWINPUTHEADER),
                       ("u", _U)]
        
        # Try to inject raw input (this bypasses SendInput hooks)
        user32 = ctypes.windll.user32
        
        # First, try the most direct approach: SetCursorPos + BlockInput bypass
        try:
            print("Trying direct cursor manipulation with input blocking...")
            
            # Temporarily block input to prevent interference
            user32.BlockInput(True)
            
            # Move cursor directly
            user32.SetCursorPos(int(screen_x), int(screen_y))
            sleep(0.05)
            
            # Unblock input
            user32.BlockInput(False)
            
            # Send click using different method - keybd_event for mouse
            # This is an old API that some games don't monitor as closely
            user32.mouse_event(0x0002, 0, 0, 0, 0)  # LEFTDOWN
            sleep(0.08)
            user32.mouse_event(0x0004, 0, 0, 0, 0)  # LEFTUP
            
            print("Used direct cursor manipulation with input blocking")
            return True
            
        except Exception as e:
            print(f"Direct cursor manipulation failed: {e}")
            
        # Method 1b: Try hardware simulation via device context
        try:
            print("Trying hardware device context simulation...")
            
            # Get device context for the screen
            hdc = user32.GetDC(0)
            
            # Move cursor using device context (lower level)
            user32.SetCursorPos(int(screen_x), int(screen_y))
            sleep(0.05)
            
            # Send mouse messages using different technique
            user32.mouse_event(0x8002, int(screen_x), int(screen_y), 0, 0)  # ABSOLUTE + LEFTDOWN
            sleep(0.08)
            user32.mouse_event(0x8004, int(screen_x), int(screen_y), 0, 0)  # ABSOLUTE + LEFTUP
            
            # Release device context
            user32.ReleaseDC(0, hdc)
            
            print("Used hardware device context simulation")
            return True
            
        except Exception as e:
            print(f"Device context simulation failed: {e}")
        
        # Define Windows structures for SendInput
        class POINT(Structure):
            _fields_ = [("x", c_long), ("y", c_long)]
        
        class MOUSEINPUT(Structure):
            _fields_ = [("dx", c_long),
                       ("dy", c_long),
                       ("mouseData", wintypes.DWORD),
                       ("dwFlags", wintypes.DWORD),
                       ("time", wintypes.DWORD),
                       ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]
        
        class INPUT(Structure):
            class _INPUT(Union):
                _fields_ = [("mi", MOUSEINPUT)]
            _anonymous_ = ("_input",)
            _fields_ = [("type", wintypes.DWORD),
                       ("_input", _INPUT)]
        
        # Constants
        INPUT_MOUSE = 0
        MOUSEEVENTF_MOVE = 0x0001
        MOUSEEVENTF_LEFTDOWN = 0x0002
        MOUSEEVENTF_LEFTUP = 0x0004
        MOUSEEVENTF_ABSOLUTE = 0x8000
        
        user32 = ctypes.windll.user32
        
        # Get screen dimensions for absolute coordinates
        screen_width = user32.GetSystemMetrics(0)
        screen_height = user32.GetSystemMetrics(1)
        
        # Convert to absolute coordinates (0-65535 range)
        abs_x = int((screen_x * 65535) / screen_width)
        abs_y = int((screen_y * 65535) / screen_height)
        
        print(f"Hardware click: Screen coords ({screen_x}, {screen_y}) -> Absolute ({abs_x}, {abs_y})")
        
        # Create input structures
        # Move mouse
        move_input = INPUT()
        move_input.type = INPUT_MOUSE
        move_input.mi.dx = abs_x
        move_input.mi.dy = abs_y
        move_input.mi.mouseData = 0
        move_input.mi.dwFlags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
        move_input.mi.time = 0
        move_input.mi.dwExtraInfo = None
        
        # Mouse down
        down_input = INPUT()
        down_input.type = INPUT_MOUSE
        down_input.mi.dx = abs_x
        down_input.mi.dy = abs_y
        down_input.mi.mouseData = 0
        down_input.mi.dwFlags = MOUSEEVENTF_LEFTDOWN | MOUSEEVENTF_ABSOLUTE
        down_input.mi.time = 0
        down_input.mi.dwExtraInfo = None
        
        # Mouse up
        up_input = INPUT()
        up_input.type = INPUT_MOUSE
        up_input.mi.dx = abs_x
        up_input.mi.dy = abs_y
        up_input.mi.mouseData = 0
        up_input.mi.dwFlags = MOUSEEVENTF_LEFTUP | MOUSEEVENTF_ABSOLUTE
        up_input.mi.time = 0
        up_input.mi.dwExtraInfo = None
        
        # Anti-cheat bypass: Add human-like randomization and timing
        import random
        
        # Random movement approach (humans don't move in straight lines)
        intermediate_x = screen_x + random.randint(-5, 5)
        intermediate_y = screen_y + random.randint(-5, 5)
        
        # Convert intermediate position
        abs_int_x = int((intermediate_x * 65535) / screen_width)
        abs_int_y = int((intermediate_y * 65535) / screen_height)
        
        # Create intermediate move
        intermediate_input = INPUT()
        intermediate_input.type = INPUT_MOUSE
        intermediate_input.mi.dx = abs_int_x
        intermediate_input.mi.dy = abs_int_y
        intermediate_input.mi.mouseData = 0
        intermediate_input.mi.dwFlags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
        intermediate_input.mi.time = 0
        intermediate_input.mi.dwExtraInfo = None
        
        # Send inputs with much slower, human-like movement
        print("Moving mouse slowly to target...")
        
        # Get current mouse position
        current_pos = ctypes.wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(current_pos))
        start_x, start_y = current_pos.x, current_pos.y
        
        # Create smooth movement path with multiple intermediate points
        steps = random.randint(8, 15)  # 8-15 movement steps for smooth motion
        print(f"Moving mouse in {steps} steps from ({start_x}, {start_y}) to ({screen_x}, {screen_y})")
        
        for i in range(steps + 1):
            # Calculate intermediate position
            progress = i / steps
            # Add slight curve to movement (humans don't move in perfect straight lines)
            curve_offset = math.sin(progress * math.pi) * random.randint(-3, 3)
            
            current_x = int(start_x + (screen_x - start_x) * progress + curve_offset)
            current_y = int(start_y + (screen_y - start_y) * progress + curve_offset)
            
            # Convert to absolute coordinates
            abs_current_x = int((current_x * 65535) / screen_width)
            abs_current_y = int((current_y * 65535) / screen_height)
            
            # Create movement input
            step_input = INPUT()
            step_input.type = INPUT_MOUSE
            step_input.mi.dx = abs_current_x
            step_input.mi.dy = abs_current_y
            step_input.mi.mouseData = 0
            step_input.mi.dwFlags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
            step_input.mi.time = 0
            step_input.mi.dwExtraInfo = None
            
            # Send movement step
            user32.SendInput(1, byref(step_input), ctypes.sizeof(INPUT))
            
            # Human-like delay between movements (20-80ms per step)
            step_delay = random.uniform(0.02, 0.08)
            sleep(step_delay)
        
        # Pause before clicking (humans don't click immediately after moving)
        pre_click_delay = random.uniform(0.1, 0.3)
        print(f"Pausing {pre_click_delay:.2f}s before clicking...")
        sleep(pre_click_delay)
        
        # Mouse down with human-like timing variance
        print("Sending mouse down...")
        user32.SendInput(1, byref(down_input), ctypes.sizeof(INPUT))
        
        # Human click duration (varies between 50-150ms)
        click_duration = random.uniform(0.05, 0.15)
        sleep(click_duration)
        
        # Mouse up
        print("Sending mouse up...")
        user32.SendInput(1, byref(up_input), ctypes.sizeof(INPUT))
        
        # Add small random delay after click (humans pause briefly)
        sleep(random.uniform(0.01, 0.03))
        
        print("Used hardware SendInput method - True hardware simulation")
        return True
        
    except Exception as e:
        print(f"Hardware SendInput failed: {e}")
    
    # Method 2: Fallback with slow SetCursorPos movement
    try:
        import ctypes
        user32 = ctypes.windll.user32
        
        print("Fallback: Using slow SetCursorPos movement...")
        
        # Get current position
        current_pos = ctypes.wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(current_pos))
        start_x, start_y = current_pos.x, current_pos.y
        
        # Move cursor slowly in steps
        steps = 10
        print(f"Moving cursor slowly in {steps} steps to ({screen_x}, {screen_y})")
        
        for i in range(steps + 1):
            progress = i / steps
            current_x = int(start_x + (screen_x - start_x) * progress)
            current_y = int(start_y + (screen_y - start_y) * progress)
            
            user32.SetCursorPos(current_x, current_y)
            sleep(random.uniform(0.03, 0.07))  # 30-70ms per step
        
        # Pause before clicking
        sleep(random.uniform(0.15, 0.25))
        
        # Send mouse down/up events at current cursor position
        print("Sending click with mouse_event...")
        user32.mouse_event(0x0002, 0, 0, 0, 0)  # MOUSEEVENTF_LEFTDOWN
        sleep(random.uniform(0.08, 0.15))  # Variable click duration
        user32.mouse_event(0x0004, 0, 0, 0, 0)  # MOUSEEVENTF_LEFTUP
        
        print("Used fallback slow SetCursorPos method")
        return True
        
    except Exception as e:
        print(f"Fallback SetCursorPos failed: {e}")
    
    # Method 2: PyAutoGUI without window focusing
    try:
        # Just move and click, no window manipulation
        print("Trying PyAutoGUI click...")
        pyautogui.moveTo(screen_x, screen_y, duration=0.1)
        sleep(0.1)
        pyautogui.click()
        
        print("Used simple pyautogui click method")
        return True
        
    except Exception as e:
        print(f"PyAutoGUI click failed: {e}")
    
    # Method 3: PyAutoGUI with manual mouse down/up
    try:
        print("Trying PyAutoGUI manual mouse events...")
        pyautogui.moveTo(screen_x, screen_y, duration=0.1)
        sleep(0.1)
        pyautogui.mouseDown(button='left')
        sleep(0.15)  # Longer hold
        pyautogui.mouseUp(button='left')
        
        print("Used pyautogui manual mouse events method")
        return True
        
    except Exception as e:
        print(f"PyAutoGUI manual failed: {e}")
    
    # Method 4: Try double-click as some games require it
    try:
        print("Trying double-click method...")
        pyautogui.moveTo(screen_x, screen_y, duration=0.1)
        sleep(0.1)
        pyautogui.doubleClick()
        
        print("Used double-click method")
        return True
        
    except Exception as e:
        print(f"Double-click failed: {e}")
        
    print("All click methods failed - try running game in fullscreen mode")
    return False

def color_distance_hsv(color1, color2):
    """Calculate color distance in HSV space"""
    h1, s1, v1 = int(color1[0]), int(color1[1]), int(color1[2])
    h2, s2, v2 = int(color2[0]), int(color2[1]), int(color2[2])
    
    # Handle hue wraparound (0-179 in OpenCV)
    dh = min(abs(h1 - h2), 180 - abs(h1 - h2))
    ds = abs(s1 - s2)
    dv = abs(v1 - v2)
    
    # Weighted distance (hue is most important for color matching)
    distance = (dh * 2.0 + ds + dv) / 4.0
    return distance

def create_dataset_optimized_mask(frame, debug_mode=False):
    """Create a mask using HSV ranges optimized from your stone dataset"""
    frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    # TODO: Replace these with values from simple_stone_detection.py analysis
    # These are placeholder values - run the analysis script to get your optimal ranges
    lower_stone = np.array([140, 40, 50])   # Replace with your dataset analysis results
    upper_stone = np.array([170, 255, 200]) # Replace with your dataset analysis results
    
    # Create mask using your dataset-optimized range
    mask = cv2.inRange(frame_hsv, lower_stone, upper_stone)
    
    # Clean up the mask
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)   # Remove small noise
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # Fill small holes
    
    if debug_mode:
        print(f"Dataset-optimized stone mask:")
        print(f"  HSV Range: H={lower_stone[0]}-{upper_stone[0]}, S={lower_stone[1]}-{upper_stone[1]}, V={lower_stone[2]}-{upper_stone[2]}")
    
    return mask

def create_pink_stone_mask(frame, debug_mode=False):
    """Create a mask specifically for pink/magenta crystalline stones"""
    frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, w = frame_hsv.shape[:2]
    
    # Define HSV ranges for pink/magenta stones
    # Pink/magenta typically has hue around 140-170 (in OpenCV 0-179 range)
    # High saturation and moderate to high value
    
    # Range 1: Pink/magenta stones
    lower_pink1 = np.array([140, 80, 80])   # Lower pink range
    upper_pink1 = np.array([170, 255, 255])  # Upper pink range
    
    # Range 2: More reddish pink stones (wraparound case)
    lower_pink2 = np.array([170, 80, 80])   # Reddish pink
    upper_pink2 = np.array([179, 255, 255])  # Max hue
    
    # Range 3: Purple-pink stones
    lower_pink3 = np.array([120, 80, 80])   # Purple-pink
    upper_pink3 = np.array([140, 255, 255])  # Pink
    
    # Create masks for each range
    mask1 = cv2.inRange(frame_hsv, lower_pink1, upper_pink1)
    mask2 = cv2.inRange(frame_hsv, lower_pink2, upper_pink2)
    mask3 = cv2.inRange(frame_hsv, lower_pink3, upper_pink3)
    
    # Combine all masks
    mask = cv2.bitwise_or(mask1, mask2)
    mask = cv2.bitwise_or(mask, mask3)
    
    # Clean up the mask with morphological operations
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)   # Remove small noise
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # Fill small holes
    
    if debug_mode:
        print(f"Pink stone mask ranges:")
        print(f"  Range 1: H={lower_pink1[0]}-{upper_pink1[0]}, S={lower_pink1[1]}-{upper_pink1[1]}, V={lower_pink1[2]}-{upper_pink1[2]}")
        print(f"  Range 2: H={lower_pink2[0]}-{upper_pink2[0]}, S={lower_pink2[1]}-{upper_pink2[1]}, V={lower_pink2[2]}-{upper_pink2[2]}")
        print(f"  Range 3: H={lower_pink3[0]}-{upper_pink3[0]}, S={lower_pink3[1]}-{upper_pink3[1]}, V={lower_pink3[2]}-{upper_pink3[2]}")
    
    return mask

def create_flexible_mask(frame, template_colors_hsv, color_tolerance):
    """Create a mask based on color similarity to template colors using vectorized operations"""
    frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, w = frame_hsv.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    
    # Use OpenCV's inRange for much faster color matching
    tolerance_h = int(color_tolerance * 179 / 100)  # Hue tolerance
    tolerance_sv = int(color_tolerance * 255 / 100)  # Saturation/Value tolerance
    
    for template_color in template_colors_hsv:
        h_val, s_val, v_val = int(template_color[0]), int(template_color[1]), int(template_color[2])
        
        # Create HSV ranges with wraparound handling for hue
        if h_val - tolerance_h < 0:
            # Handle hue wraparound (e.g., red colors)
            lower1 = np.array([0, max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper1 = np.array([h_val + tolerance_h, min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            lower2 = np.array([179 + (h_val - tolerance_h), max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper2 = np.array([179, min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            
            mask1 = cv2.inRange(frame_hsv, lower1, upper1)
            mask2 = cv2.inRange(frame_hsv, lower2, upper2)
            color_mask = cv2.bitwise_or(mask1, mask2)
        elif h_val + tolerance_h > 179:
            # Handle hue wraparound (e.g., red colors)
            lower1 = np.array([max(0, h_val - tolerance_h), max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper1 = np.array([179, min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            lower2 = np.array([0, max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper2 = np.array([(h_val + tolerance_h) - 179, min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            
            mask1 = cv2.inRange(frame_hsv, lower1, upper1)
            mask2 = cv2.inRange(frame_hsv, lower2, upper2)
            color_mask = cv2.bitwise_or(mask1, mask2)
        else:
            # Normal case, no wraparound
            lower = np.array([max(0, h_val - tolerance_h), max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper = np.array([min(179, h_val + tolerance_h), min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            color_mask = cv2.inRange(frame_hsv, lower, upper)
        
        # Add this color mask to the overall mask
        mask = cv2.bitwise_or(mask, color_mask)
    
    # Clean up the mask with morphological operations
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # Fill small holes
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)   # Remove small noise
    
    return mask

def train_stone_kmeans(stone_dataset_dir, debug_mode=False):
    """Train K-means clustering using a dataset of cropped stone images"""
    import os
    import glob
    
    if debug_mode:
        print(f"🔍 Training function called with directory: {stone_dataset_dir}")
        print(f"🔍 Current working directory: {os.getcwd()}")
        print(f"🔍 Directory exists: {os.path.exists(stone_dataset_dir)}")
    
    if not os.path.exists(stone_dataset_dir):
        if debug_mode:
            print(f"❌ Stone dataset directory '{stone_dataset_dir}' not found")
        return None, None
    
    # Find all image files in the dataset directory
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp']
    stone_images = []
    
    for ext in image_extensions:
        stone_images.extend(glob.glob(os.path.join(stone_dataset_dir, ext)))
    
    if len(stone_images) == 0:
        if debug_mode:
            print(f"No stone images found in '{stone_dataset_dir}'")
        return None, None
    
    print(f"🎓 Training stone detection from {len(stone_images)} stone samples...")
    
    # Collect all colors from stone dataset
    all_stone_colors = []
    valid_images = 0
    
    for img_path in stone_images:
        try:
            stone_img = cv2.imread(img_path)
            if stone_img is None:
                continue
                
            # Convert to HSV
            stone_hsv = cv2.cvtColor(stone_img, cv2.COLOR_BGR2HSV)
            h, w = stone_hsv.shape[:2]
            
            # Sample colors from the entire stone image (every 2nd pixel for performance)
            for y in range(0, h, 2):
                for x in range(0, w, 2):
                    hsv_color = stone_hsv[y, x]
                    # Filter out very dark or very bright pixels (shadows/highlights)
                    if 20 < hsv_color[2] < 240:  # Value between 20-240
                        all_stone_colors.append(hsv_color)
            
            valid_images += 1
            
            if debug_mode:
                print(f"  Processed {os.path.basename(img_path)}: {w}x{h} pixels")
                
        except Exception as e:
            if debug_mode:
                print(f"  Error processing {img_path}: {e}")
            continue
    
    if len(all_stone_colors) < 100:
        print(f"⚠️ Not enough stone color data ({len(all_stone_colors)} samples)")
        return None, None
    
    print(f"📊 Collected {len(all_stone_colors)} color samples from {valid_images} stone images")
    
    # Use K-means to find the main stone color clusters
    colors_array = np.array(all_stone_colors, dtype=np.float32)
    n_clusters = min(6, max(3, len(all_stone_colors) // 1000))  # 3-6 clusters for stone variations
    
    # OpenCV K-means
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(colors_array, n_clusters, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
    
    # Count pixels per cluster to get confidence scores
    unique_labels, cluster_counts = np.unique(labels.flatten(), return_counts=True)
    sorted_indices = np.argsort(cluster_counts)[::-1]
    
    # Create stone color profile with confidence scores
    stone_color_profile = []
    for i in sorted_indices:
        cluster_idx = unique_labels[i]
        color = centers[cluster_idx]
        confidence = cluster_counts[i] / len(all_stone_colors)
        stone_color_profile.append({
            'color': color,
            'confidence': confidence,
            'sample_count': cluster_counts[i]
        })
    
    if debug_mode:
        print(f"🎯 Stone color profile (K-means clusters):")
        for i, profile in enumerate(stone_color_profile):
            color = profile['color']
            conf = profile['confidence']
            count = profile['sample_count']
            print(f"  Cluster {i+1}: H={color[0]:.1f}, S={color[1]:.1f}, V={color[2]:.1f} (confidence={conf:.3f}, samples={count})")
    
    return stone_color_profile, n_clusters

def create_trained_stone_mask(frame, stone_color_profile, debug_mode=False):
    """Create a mask using the trained stone color profile"""
    if stone_color_profile is None:
        return None
        
    frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, w = frame_hsv.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    
    # Create mask for each stone color cluster with confidence-based tolerance
    for cluster_idx, profile in enumerate(stone_color_profile):
        color = profile['color']
        confidence = profile['confidence']
        
        # Higher confidence = tighter tolerance, lower confidence = looser tolerance
        base_tolerance_h = 15  # Reduced base tolerance
        base_tolerance_sv = 40  # Reduced base tolerance
        
        # Adjust tolerance based on confidence (more confident = more strict)
        # confidence 0.5 → multiplier 1.0, confidence 0.3 → multiplier 1.2, confidence 0.8 → multiplier 0.7
        confidence_multiplier = max(0.6, min(1.4, 1.5 - confidence))
        tolerance_h = int(base_tolerance_h * confidence_multiplier)  # Range: 9-21
        tolerance_sv = int(base_tolerance_sv * confidence_multiplier)  # Range: 24-56
        
        h_val, s_val, v_val = int(color[0]), int(color[1]), int(color[2])
        
        # Create HSV ranges with wraparound handling for hue
        if h_val - tolerance_h < 0:
            # Handle hue wraparound
            lower1 = np.array([0, max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper1 = np.array([h_val + tolerance_h, min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            lower2 = np.array([179 + (h_val - tolerance_h), max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper2 = np.array([179, min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            
            mask1 = cv2.inRange(frame_hsv, lower1, upper1)
            mask2 = cv2.inRange(frame_hsv, lower2, upper2)
            color_mask = cv2.bitwise_or(mask1, mask2)
        elif h_val + tolerance_h > 179:
            # Handle hue wraparound
            lower1 = np.array([max(0, h_val - tolerance_h), max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper1 = np.array([179, min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            lower2 = np.array([0, max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper2 = np.array([(h_val + tolerance_h) - 179, min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            
            mask1 = cv2.inRange(frame_hsv, lower1, upper1)
            mask2 = cv2.inRange(frame_hsv, lower2, upper2)
            color_mask = cv2.bitwise_or(mask1, mask2)
        else:
            # Normal case, no wraparound
            lower = np.array([max(0, h_val - tolerance_h), max(0, s_val - tolerance_sv), max(0, v_val - tolerance_sv)])
            upper = np.array([min(179, h_val + tolerance_h), min(255, s_val + tolerance_sv), min(255, v_val + tolerance_sv)])
            color_mask = cv2.inRange(frame_hsv, lower, upper)
        
        # Add this color mask to the overall mask (simple OR, no weighting)
        # Confidence is already handled through tolerance adjustment
        mask = cv2.bitwise_or(mask, color_mask)
        
        if debug_mode:
            print(f"  Applied cluster: H={h_val}, S={s_val}, V={v_val}, confidence={confidence:.3f}, tolerance_h={tolerance_h}, tolerance_sv={tolerance_sv}")
            # Save individual cluster mask for debugging
            import os
            debug_folder = "debug"
            if not os.path.exists(debug_folder):
                os.makedirs(debug_folder)
            cv2.imwrite(os.path.join(debug_folder, f"debug_trained_cluster_{cluster_idx + 1}.png"), color_mask)
    
    # Clean up the mask with morphological operations
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)   # Remove small noise
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # Fill small holes
    
    return mask

def analyze_stone_shape(contour, debug_mode=False):
    """Analyze if a contour has stone-like characteristics (vs sky/clouds)"""
    area = cv2.contourArea(contour)
    if area < 50:  # Too small to analyze
        return False, 0.0
    
    # Get basic measurements
    x, y, w, h = cv2.boundingRect(contour)
    aspect_ratio = w / h if h > 0 else 0
    
    # Calculate perimeter and compactness
    perimeter = cv2.arcLength(contour, True)
    if perimeter == 0:
        return False, 0.0
    
    # Compactness (circularity) - stones are roughly compact, clouds are irregular
    compactness = 4 * np.pi * area / (perimeter * perimeter)
    
    # Calculate solidity (area vs convex hull area)
    hull = cv2.convexHull(contour)
    hull_area = cv2.contourArea(hull)
    solidity = area / hull_area if hull_area > 0 else 0
    
    # Calculate extent (area vs bounding box area)
    bbox_area = w * h
    extent = area / bbox_area if bbox_area > 0 else 0
    
    # Stone vs Sky/Cloud characteristics:
    # STONES: compact, solid, fill bounding box, reasonable aspect ratio
    # SKY/CLOUDS: irregular, wispy, don't fill bounding box, can be very elongated
    
    shape_score = 0.0
    
    # Compactness score (stones are more compact than clouds)
    if 0.4 <= compactness <= 0.9:  # Good compactness for stones
        shape_score += 0.3
    elif 0.3 <= compactness <= 0.95:  # Acceptable
        shape_score += 0.2
    elif compactness < 0.2:  # Very irregular (likely clouds)
        shape_score -= 0.2
    
    # Solidity score (stones are solid, clouds have gaps)
    if solidity >= 0.85:  # Very solid (stone-like)
        shape_score += 0.3
    elif solidity >= 0.75:  # Reasonably solid
        shape_score += 0.2
    elif solidity < 0.6:  # Too many gaps (cloud-like)
        shape_score -= 0.2
    
    # Extent score (stones fill their bounding box, clouds don't)
    if 0.6 <= extent <= 0.95:  # Good fill ratio
        shape_score += 0.25
    elif 0.5 <= extent <= 0.98:  # Acceptable
        shape_score += 0.15
    elif extent < 0.4:  # Poor fill (likely elongated cloud)
        shape_score -= 0.2
    
    # Aspect ratio score (stones are roughly square-ish, clouds can be very elongated)
    if 0.7 <= aspect_ratio <= 1.5:  # Good stone proportions
        shape_score += 0.15
    elif 0.5 <= aspect_ratio <= 2.0:  # Acceptable
        shape_score += 0.1
    elif aspect_ratio < 0.3 or aspect_ratio > 3.0:  # Too elongated (likely cloud)
        shape_score -= 0.3
    
    is_stone_like = shape_score >= 0.4  # Need good overall characteristics
    
    if debug_mode:
        status = "✅ STONE-LIKE" if is_stone_like else "❌ REJECTED"
        print(f"    {status}: compact={compactness:.3f}, solid={solidity:.3f}, extent={extent:.3f}, aspect={aspect_ratio:.3f}, score={shape_score:.3f}")
    
    return is_stone_like, max(0.0, shape_score)

def find_similar_objects(mask, template_area, template_aspect_ratio, size_tolerance, min_area, max_area, debug_mode=False):
    """Find objects in the mask that are similar in size and shape to the template"""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    objects = []
    min_template_area = template_area * (1 - size_tolerance)
    max_template_area = template_area * (1 + size_tolerance)
    
    if debug_mode:
        print(f"Shape analysis: examining {len(contours)} contours...")
    
    for i, contour in enumerate(contours):
        area = cv2.contourArea(contour)
        
        # Filter by absolute size limits first
        if area < min_area or area > max_area:
            if debug_mode:
                print(f"  Contour {i+1}: area={area:.0f} - rejected (size: {min_area}-{max_area})")
            continue
        
        # CRITICAL: Shape analysis to distinguish stones from sky/clouds
        is_stone_like, shape_score = analyze_stone_shape(contour, debug_mode)
        
        if not is_stone_like:
            if debug_mode:
                print(f"  Contour {i+1}: area={area:.0f} - rejected (not stone-like shape)")
            continue
            
        # Filter by relative size to template
        if area < min_template_area or area > max_template_area:
            if debug_mode:
                print(f"  Contour {i+1}: area={area:.0f} - rejected (template size: {min_template_area:.0f}-{max_template_area:.0f})")
            continue
        
        # Get bounding rectangle
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = w / h if h > 0 else 0
        
        # Check aspect ratio similarity (allow some variation)
        aspect_diff = abs(aspect_ratio - template_aspect_ratio) / template_aspect_ratio if template_aspect_ratio > 0 else 0
        if aspect_diff > 0.7:  # Allow 70% aspect ratio variation (increased tolerance)
            if debug_mode:
                print(f"  Contour {i+1}: area={area:.0f} - rejected (aspect ratio: {aspect_ratio:.2f} vs {template_aspect_ratio:.2f})")
            continue
        
        # Calculate similarity score combining area, aspect ratio, and shape
        area_similarity = 1.0 - abs(area - template_area) / template_area if template_area > 0 else 0.5
        aspect_similarity = 1.0 - aspect_diff
        
        # Shape score is most important for distinguishing stones from sky/clouds
        similarity = (0.5 * shape_score) + (0.3 * area_similarity) + (0.2 * aspect_similarity)
        
        objects.append({
            'bbox': (x, y, w, h),
            'area': area,
            'center': (x + w//2, y + h//2),
            'similarity': similarity,
            'shape_score': shape_score,
            'aspect_ratio': aspect_ratio,
            'method': 'shape_filtered'
        })
        
        if debug_mode:
            print(f"  ✅ Contour {i+1}: area={area:.0f}, shape_score={shape_score:.3f}, similarity={similarity:.3f}")
    
    # Sort by similarity score (best first)
    objects.sort(key=lambda obj: obj['similarity'], reverse=True)
    
    if debug_mode:
        print(f"Shape filtering result: {len(objects)} stone-like objects found")
    
    return objects

def template_match_detection(frame, template, threshold):
    """Traditional template matching as fallback"""
    # Convert to grayscale for template matching
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
    
    # Template matching
    result = cv2.matchTemplate(frame_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    
    # Find matches above threshold
    locations = np.where(result >= threshold)
    
    objects = []
    h, w = template_gray.shape
    
    for y, x in zip(locations[0], locations[1]):
        score = result[y, x]
        objects.append({
            'bbox': (x, y, w, h),
            'area': w * h,
            'center': (x + w//2, y + h//2),
            'similarity': float(score),
            'method': 'template'
        })
    
    # Sort by similarity score
    objects.sort(key=lambda obj: obj['similarity'], reverse=True)
    
    return objects

def check_if_unfinished_disappeared(frame, click_area, unfinished_template, threshold=0.6):
    """Check if the unfinished indicator has disappeared (stone is done)"""
    try:
        # Extract region around where we clicked
        x, y, w, h = click_area
        
        # Get template dimensions
        template_h, template_w = unfinished_template.shape[:2]
        
        # Calculate required margins to ensure search area is larger than template
        min_margin_w = max(50, template_w // 2)  # At least half template width
        min_margin_h = max(50, template_h // 2)  # At least half template height
        
        # Expand the search area to be larger than the template
        search_x = max(0, x - min_margin_w)
        search_y = max(0, y - min_margin_h)
        search_x_end = min(frame.shape[1], x + w + min_margin_w)
        search_y_end = min(frame.shape[0], y + h + min_margin_h)
        
        search_w = search_x_end - search_x
        search_h = search_y_end - search_y
        
        # Ensure search area is at least as large as template
        if search_w < template_w or search_h < template_h:
            print(f"Search area ({search_w}x{search_h}) too small for template ({template_w}x{template_h}) - using full frame")
            # Use full frame if search area is too small
            search_region = frame
            search_x, search_y = 0, 0
        else:
            search_region = frame[search_y:search_y + search_h, search_x:search_x + search_w]
        
        if search_region.size == 0:
            return 'unknown'
        
        print(f"Searching in region: {search_region.shape[1]}x{search_region.shape[0]} for template: {template_w}x{template_h}")
        
        # Template matching for unfinished state only
        unfinished_result = cv2.matchTemplate(search_region, unfinished_template, cv2.TM_CCOEFF_NORMED)
        
        # Get max score
        unfinished_score = np.max(unfinished_result)
        
        print(f"Unfinished indicator score: {unfinished_score:.3f} (threshold: {threshold})")
        
        # If unfinished score is low, the indicator has disappeared (stone is done)
        if unfinished_score < threshold:
            return 'completed'  # Unfinished indicator disappeared
        else:
            return 'working'    # Still working on the stone
            
    except Exception as e:
        print(f"Error checking unfinished indicator: {e}")
        return 'unknown'

def wait_for_complete_stone_cycle(frame_capture_func, click_area, unfinished_template, max_wait_time=30, stuck_timeout=20, debug_mode=False):
    """Wait for complete stone cycle: appear → disappear, with stuck detection"""
    if debug_mode:
        print("🔄 Monitoring complete stone cycle (appear → disappear)...")
    else:
        print("⏳ Waiting for stone completion...")
    
    start_time = time()
    check_interval = 0.5  # Check every 500ms
    
    # Phase 1: Wait for unfinished indicator to APPEAR (stone starts working)
    if debug_mode:
        print("📍 Phase 1: Waiting for unfinished indicator to appear...")
    appear_timeout = 10  # Max 10 seconds to appear
    
    unfinished_appeared = False
    while time() - start_time < appear_timeout:
        frame = frame_capture_func()
        status = check_if_unfinished_disappeared(frame, click_area, unfinished_template)
        
        elapsed = time() - start_time
        
        if status == 'working':
            if debug_mode:
                print(f"✅ Unfinished indicator appeared! Stone started working (elapsed: {elapsed:.1f}s)")
            unfinished_appeared = True
            break
        elif status == 'unknown':
            if debug_mode:
                print(f"⚠️  Cannot detect area clearly (elapsed: {elapsed:.1f}s)")
        else:
            if debug_mode:
                print(f"⏳ Waiting for stone to start working... (elapsed: {elapsed:.1f}s)")
            
        sleep(check_interval)
    else:
        # Unfinished indicator never appeared - character is likely stuck or wrong detection
        if debug_mode:
            print("🚫 Unfinished indicator never appeared after 10s - character likely stuck or wrong stone detected")
        else:
            print("🚫 Character can't reach stone - trying movement")
        return 'stuck_no_indicator'  # Special return value for this case
    
    # Phase 2: Wait for unfinished indicator to DISAPPEAR (stone completes)
    if debug_mode:
        print("📍 Phase 2: Waiting for unfinished indicator to disappear...")
    disappear_start = time()
    stuck_warning_shown = False
    
    while time() - disappear_start < max_wait_time:
        frame = frame_capture_func()
        status = check_if_unfinished_disappeared(frame, click_area, unfinished_template)
        
        elapsed = time() - disappear_start
        total_elapsed = time() - start_time
        
        # Check for stuck timeout - if unfinished indicator persists too long
        if status == 'working' and elapsed >= stuck_timeout:
            if not stuck_warning_shown:
                print(f"⚠️  Character might be stuck (working for {elapsed:.0f}s)")
                stuck_warning_shown = True
            
            # If we've been stuck for the timeout period, trigger fallback
            if elapsed >= stuck_timeout:
                print(f"🚫 Character stuck - triggering fallback!")
                return 'stuck'  # Special return value to indicate stuck condition
        
        if status == 'completed':
            if debug_mode:
                print(f"✅ Unfinished indicator disappeared! Stone cycle completed in {total_elapsed:.1f}s total")
            else:
                print(f"✅ Stone completed in {total_elapsed:.0f}s")
            return 'completed'
        elif status == 'unknown' and elapsed > 5:
            if debug_mode:
                print("⚠️  Lost track of unfinished indicator - assuming completed")
            return 'completed'
        elif status == 'working':
            if elapsed < stuck_timeout and debug_mode:  # Only show progress if not stuck and in debug
                print(f"⏳ Stone still working... (phase 2 elapsed: {elapsed:.1f}s)")
            
        sleep(check_interval)
    
    if debug_mode:
        print(f"⏰ Timeout after {max_wait_time}s - assuming stone completed")
    else:
        print("⏰ Stone completion timeout")
    return 'timeout'

def is_same_location(pos1, pos2, threshold=30):
    """Check if two positions are within threshold distance"""
    x1, y1 = pos1
    x2, y2 = pos2
    distance = ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5
    return distance <= threshold

def add_to_detection_history(detection_history, x, y, current_time, max_size=5):
    """Add detection to history and maintain max size"""
    detection_history.append((x, y, current_time))
    # Keep only the most recent detections
    if len(detection_history) > max_size:
        detection_history.pop(0)

def check_if_stuck(detection_history, x, y, current_time, distance_threshold=30, time_threshold=60):
    """Check if we're stuck clicking on the same area repeatedly"""
    if len(detection_history) < 2:
        return False, None
    
    # Check how many recent detections are in the same area
    same_area_count = 0
    earliest_same_time = current_time
    
    for hist_x, hist_y, hist_time in detection_history:
        if is_same_location((x, y), (hist_x, hist_y), distance_threshold):
            same_area_count += 1
            earliest_same_time = min(earliest_same_time, hist_time)
    
    # If we have multiple detections in same area
    if same_area_count >= 2:
        time_stuck = current_time - earliest_same_time
        if time_stuck > time_threshold:
            return True, time_stuck
    
    return False, None

def find_alternative_detection(objects, detection_history, distance_threshold=30, debug_mode=False, screen_center=None):
    """Find an alternative detection that's not in our recent history, prioritizing proximity"""
    if debug_mode:
        print(f"🔍 Searching for alternatives among {len(objects)} detections...")
        print(f"📝 Detection history has {len(detection_history)} stuck locations to avoid")
    
    # Collect valid alternatives (not in stuck history)
    valid_alternatives = []
    
    for i, obj in enumerate(objects):
        x, y, w, h = obj['bbox']
        center_x, center_y = x + w//2, y + h//2
        
        # Check if this detection is too close to recent history
        too_close = False
        min_stuck_distance = float('inf')
        
        for hist_x, hist_y, hist_time in detection_history:
            distance = ((center_x - hist_x) ** 2 + (center_y - hist_y) ** 2) ** 0.5
            min_stuck_distance = min(min_stuck_distance, distance)
            
            if is_same_location((center_x, center_y), (hist_x, hist_y), distance_threshold):
                too_close = True
                if debug_mode:
                    print(f"❌ Detection #{i+1} at ({center_x}, {center_y}) too close to stuck location ({hist_x}, {hist_y}) - distance: {distance:.1f}px")
                break
        
        if not too_close:
            # Calculate distance from screen center if provided
            screen_distance = 0
            if screen_center:
                screen_x, screen_y = screen_center
                screen_distance = ((center_x - screen_x) ** 2 + (center_y - screen_y) ** 2) ** 0.5
            
            valid_alternatives.append({
                'obj': obj,
                'index': i,
                'center': (center_x, center_y),
                'screen_distance': screen_distance,
                'min_stuck_distance': min_stuck_distance
            })
    
    if not valid_alternatives:
        if debug_mode:
            print("❌ No alternative detections found - all are too close to stuck locations")
        return None
    
    # Sort by proximity to screen center (closest first)
    if screen_center:
        valid_alternatives.sort(key=lambda x: x['screen_distance'])
    else:
        # If no screen center provided, sort by distance from stuck areas (furthest first)
        valid_alternatives.sort(key=lambda x: x['min_stuck_distance'], reverse=True)
    
    # Return the best alternative
    best_alternative = valid_alternatives[0]
    obj = best_alternative['obj']
    center_x, center_y = best_alternative['center']
    
    if debug_mode:
        if screen_center:
            print(f"✅ Found closest alternative at ({center_x}, {center_y}) - screen distance: {best_alternative['screen_distance']:.1f}px, similarity: {obj['similarity']:.3f}")
        else:
            print(f"✅ Found alternative at ({center_x}, {center_y}) - similarity: {obj['similarity']:.3f}, min distance from stuck areas: {best_alternative['min_stuck_distance']:.1f}px")
    else:
        print(f"🎯 Using alternative stone (similarity: {obj['similarity']:.3f})")
    
    return obj

def random_movement_exploration(sct, monitor, debug_mode=False):
    """Perform random camera movements to help character navigate around obstacles"""
    try:
        import ctypes
        import random
        
        print("🎮 Performing random movement exploration...")
        
        user32 = ctypes.windll.user32
        screen_width = user32.GetSystemMetrics(0)
        screen_height = user32.GetSystemMetrics(1)
        center_x = screen_width // 2
        center_y = screen_height // 2
        
        # Perform 3-5 random movements
        num_movements = random.randint(3, 5)
        if debug_mode:
            print(f"🔄 Executing {num_movements} random camera movements...")
        
        for movement in range(num_movements):
            if debug_mode:
                print(f"Movement {movement + 1}/{num_movements}")
            
            # For random exploration, occasionally add WASD movement
            if random.random() < 0.6:  # 60% chance to add physical movement
                movement_keys = ['w', 'a', 's', 'd']
                chosen_key = random.choice(movement_keys)
                key_duration = random.uniform(0.5, 1.0)
                
                if debug_mode:
                    print(f"  Adding '{chosen_key.upper()}' movement for {key_duration:.1f}s")
                
                # Start key press
                send_key_press(chosen_key, key_duration, debug_mode)
                sleep(0.1)  # Small delay between key and mouse
            
            # Move to center
            user32.SetCursorPos(center_x, center_y)
            sleep(0.1)
            
            # Generate random movement direction and distance
            # Random angle between 0 and 360 degrees with emphasis on varied directions
            angle = random.uniform(0, 360)
            distance = random.randint(80, 180)
            
            # For better unsticking, occasionally use more extreme Y movements
            if random.random() < 0.3:  # 30% chance for more vertical movement
                # Emphasize up/down movement
                if random.random() < 0.5:
                    angle = random.uniform(45, 135)   # Up directions
                else:
                    angle = random.uniform(225, 315)  # Down directions
                distance = random.randint(100, 200)   # Larger distance for vertical
            
            # Calculate end position
            import math
            end_x = center_x + int(distance * math.cos(math.radians(angle)))
            end_y = center_y + int(distance * math.sin(math.radians(angle)))
            
            # Clamp to screen bounds but allow more Y movement
            end_x = max(100, min(screen_width - 100, end_x))
            end_y = max(50, min(screen_height - 50, end_y))  # More Y range
            
            if debug_mode:
                print(f"  Dragging from center to ({end_x}, {end_y}) - angle: {angle:.0f}°, distance: {distance}px")
            
            # Hold right click and drag
            user32.mouse_event(0x0008, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTDOWN
            sleep(0.05)
            
            # Smooth drag to end position
            steps = random.randint(10, 20)
            for i in range(steps):
                progress = i / (steps - 1)
                current_x = int(center_x + (end_x - center_x) * progress)
                current_y = int(center_y + (end_y - center_y) * progress)
                user32.SetCursorPos(current_x, current_y)
                sleep(random.uniform(0.02, 0.05))
            
            # Release right click
            user32.mouse_event(0x0010, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTUP
            
            # Short pause between movements
            sleep(random.uniform(0.2, 0.5))
            
            # Quick detection check after each movement
            if movement < num_movements - 1:  # Don't check on last movement
                frame = np.array(sct.grab(monitor))[:, :, :3]
                if debug_mode:
                    print(f"  Movement {movement + 1} complete - pausing briefly...")
                sleep(random.uniform(0.3, 0.8))
        
        # Return to center
        user32.SetCursorPos(center_x, center_y)
        print("✅ Random movement completed")
        return True
        
    except Exception as e:
        print(f"Failed random movement exploration: {e}")
        return False

def send_key_press(key_code, duration=1.0, debug_mode=False):
    """Send a key press for specified duration"""
    try:
        import ctypes
        from ctypes import wintypes
        
        # Define key codes
        key_codes = {
            'w': 0x57,  # W key
            'a': 0x41,  # A key  
            's': 0x53,  # S key
            'd': 0x44   # D key
        }
        
        if key_code.lower() not in key_codes:
            return False
            
        vk_code = key_codes[key_code.lower()]
        
        # Key down
        ctypes.windll.user32.keybd_event(vk_code, 0, 0, 0)
        if debug_mode:
            print(f"  Pressing '{key_code.upper()}' key for {duration:.1f}s...")
        
        # Hold for duration
        sleep(duration)
        
        # Key up
        ctypes.windll.user32.keybd_event(vk_code, 0, 2, 0)  # KEYEVENTF_KEYUP = 2
        
        return True
        
    except Exception as e:
        if debug_mode:
            print(f"Failed to send key press: {e}")
        return False

def turn_left_in_game(reason="no detections", debug_mode=False):
    """Right-click and turn left with optional vertical movement and WASD keys for unstucking"""
    try:
        import ctypes
        import random
        import math
        
        if reason == "stuck":
            if debug_mode:
                print("🔄 Character appears stuck - rotating and moving to find new stones...")
            else:
                print("🔄 Rotating and moving to unstick character...")
        else:
            if debug_mode:
                print("🔄 No detections for 20 seconds - turning left to look around...")
            else:
                print("🔄 Looking around for stones...")
        
        user32 = ctypes.windll.user32
        
        # Get screen center for camera control
        screen_width = user32.GetSystemMetrics(0)
        screen_height = user32.GetSystemMetrics(1)
        center_x = screen_width // 2
        center_y = screen_height // 2
        
        # Move to center of screen
        user32.SetCursorPos(center_x, center_y)
        sleep(0.1)
        
        # For stuck situations, add physical movement with WASD keys
        if reason == "stuck":
            # Choose a random movement key
            movement_keys = ['w', 'a', 's', 'd']
            chosen_key = random.choice(movement_keys)
            movement_duration = random.uniform(0.8, 1.2)  # 0.8-1.2 seconds
            
            if debug_mode:
                print(f"Adding physical movement: '{chosen_key.upper()}' key for {movement_duration:.1f}s")
            
            # Start the key press (will run for specified duration)
            key_success = send_key_press(chosen_key, movement_duration, debug_mode)
            
            # Small delay to let movement start
            sleep(0.2)
        
        # Right mouse button down for camera rotation
        user32.mouse_event(0x0008, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTDOWN
        sleep(0.1)
        
        if reason == "stuck":
            # Enhanced movement for stuck situations - include Y-axis movement
            # Generate random direction with both X and Y components
            angle = random.uniform(180, 360)  # Prefer left-side angles but include up/down
            base_distance = random.randint(120, 200)
            
            # Calculate X and Y components
            end_x = center_x + int(base_distance * math.cos(math.radians(angle)))
            end_y = center_y + int(base_distance * math.sin(math.radians(angle)))
            
            # Clamp to reasonable screen bounds
            end_x = max(center_x - 300, min(center_x + 100, end_x))  # Prefer left movement
            end_y = max(center_y - 150, min(center_y + 150, end_y))  # Allow up/down movement
            
            if debug_mode:
                print(f"Enhanced stuck rotation: angle={angle:.0f}°, moving to ({end_x}, {end_y})")
            
            # Smooth movement to end position
            steps = random.randint(15, 25)
            for i in range(steps):
                progress = i / (steps - 1)
                current_x = int(center_x + (end_x - center_x) * progress)
                current_y = int(center_y + (end_y - center_y) * progress)
                user32.SetCursorPos(current_x, current_y)
                sleep(random.uniform(0.02, 0.05))
                
        else:
            # Normal horizontal turn for regular detection
            turn_distance = random.randint(80, 150)
            steps = 15
            
            if debug_mode:
                print(f"Normal horizontal turn: {turn_distance}px left")
            
            for i in range(steps):
                progress = i / steps
                current_x = int(center_x - (turn_distance * progress))
                user32.SetCursorPos(current_x, center_y)
                sleep(0.03)
        
        # Right mouse button up
        user32.mouse_event(0x0010, 0, 0, 0, 0)  # MOUSEEVENTF_RIGHTUP
        
        # Move cursor back to center
        user32.SetCursorPos(center_x, center_y)
        
        # Wait a moment for any movement to complete
        if reason == "stuck":
            sleep(0.3)  # Give time for character movement to finish
        
        if debug_mode:
            print(f"✅ Camera rotation and movement completed - continuing detection...")
        else:
            print("✅ Rotation and movement completed")
        return True
        
    except Exception as e:
        print(f"Failed camera rotation and movement: {e}")
        return False

def is_admin():
    """Check if script is running with administrator privileges"""
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def main():
    # Check for administrator privileges
    if not is_admin():
        print("⚠️  WARNING: Script is not running as Administrator!")
        print("🔧 For best results with anti-cheat bypass, run as Administrator:")
        print("   1. Right-click PowerShell → 'Run as administrator'")
        print("   2. Navigate to your folder and run the script")
        print("   3. Some advanced clicking methods require admin privileges")
        print()
        
        response = input("Continue anyway? (y/n): ").lower().strip()
        if response != 'y':
            print("Exiting. Please restart as Administrator for full functionality.")
            return
        print()
    else:
        print("✅ Running with Administrator privileges - Full functionality enabled!")
        print()
    
    # Configuration
    template_path = "template.png"  # You will need to create this
    stone_dataset_dir = "stone_dataset"  # Directory containing cropped stone images
    # Detection parameters - Direct HSV approach for pink crystalline stones
    use_flexible_detection = True   # Enable color-based detection for pink stones
    use_template_fallback = True   # Fall back to template matching if flexible fails
    use_strict_detection = True    # Use strict template matching (RECOMMENDED - camera angle independent)
    use_ground_detection = False   # Use ground-level detection (fails with camera movement)
    use_hybrid_detection = False   # Use hybrid color+template detection (detects sky stones)
    use_orb_detection = False      # Use ORB feature matching (can be inaccurate for localization)
    use_stone_dataset = False      # Use trained stone dataset for K-means (disabled - too complex)
    use_dataset_optimized = False  # Use simple HSV ranges optimized from your dataset
    use_direct_pink_detection = True  # Use hardcoded pink HSV ranges instead of template extraction
    template_threshold = 0.3  # Lower threshold since scores were around 0.32
    orb_confidence_threshold = 0.1  # ORB confidence threshold (lower than template matching)
    size_tolerance = 0.7  # Allow larger size variation due to 3D perspective
    min_area = 100  # Allow smaller distant stones
    max_area = 30000  # Allow larger close stones
    click_delay = 10  # Base seconds to wait between individual clicks (will be randomized)
    
    # Debug mode - set to True for verbose logging or pass --debug as argument
    import sys
    DEBUG_MODE = '--debug' in sys.argv or False  # Enable with: python template_detector.py --debug
    
    # Create debug folder if it doesn't exist
    debug_folder = "debug"
    import os
    if DEBUG_MODE and not os.path.exists(debug_folder):
        os.makedirs(debug_folder)
        print(f"📁 Created debug folder: {debug_folder}")
    
    if DEBUG_MODE:
        print("🐛 DEBUG MODE ENABLED - Verbose logging active")
        print("   Use 'python template_detector.py' for clean output")
    else:
        print("ℹ️  Running in normal mode - use '--debug' flag for detailed logging")
    
    # Click offset adjustments (positive = right/down, negative = left/up)
    click_offset_x = 0  # Horizontal offset in pixels
    click_offset_y = 0  # Vertical offset in pixels
    
    # Search region (None = search entire screen)
    # Format: (x, y, width, height) or None for full screen
    search_region = None  # Example: (100, 100, 1200, 800) to search only that area
    
    # Disable pyautogui failsafe for smoother operation
    pyautogui.FAILSAFE = True  # Move mouse to corner to stop
    
    # Check if template exists
    try:
        template = cv2.imread(template_path, cv2.IMREAD_COLOR)
        if template is None:
            print(f"Error: Could not load template image {template_path}")
            print("Please create a template.png file with the object you want to detect")
            return
            
        # Try to load whole template for better K-means clustering
        whole_template = cv2.imread("whole_template.png", cv2.IMREAD_COLOR)
        if whole_template is None:
            print("Warning: Could not load whole_template.png, using original template method")
            use_whole_template = False
        else:
            use_whole_template = True
            print("✅ Using whole_template.png for comprehensive K-means clustering")
            
    except Exception as e:
        print(f"Error loading template: {e}")
        return
    
    # Load stone completion state template (only unfinished needed)
    try:
        unfinished_template = cv2.imread("unfinished.png", cv2.IMREAD_COLOR)
        
        if unfinished_template is None:
            print("⚠️  Warning: Could not load unfinished.png")
            print("Smart completion monitoring will be disabled - using fixed delays")
            use_completion_monitoring = False
        else:
            print(f"✅ Loaded unfinished template: unfinished.png ({unfinished_template.shape[1]}x{unfinished_template.shape[0]})")
            print("🎯 Will monitor for unfinished indicator to disappear (safer method)")
            use_completion_monitoring = True
            finished_template = None  # Not needed anymore
    except Exception as e:
        print(f"Warning: Error loading unfinished template: {e}")
        use_completion_monitoring = False
    
    # Analyze template to separate stone colors from field colors
    template_hsv = cv2.cvtColor(template, cv2.COLOR_BGR2HSV)
    h_temp, w_temp = template.shape[:2]
    
    if use_whole_template:
        # COMPREHENSIVE APPROACH: Use whole screenshot for proper K-means clustering
        print("🎯 Analyzing whole template for comprehensive color separation...")
        
        whole_hsv = cv2.cvtColor(whole_template, cv2.COLOR_BGR2HSV)
        h_whole, w_whole = whole_template.shape[:2]
        
        # Sample colors from the whole image (every 4th pixel for performance)
        all_colors = []
        for y in range(0, h_whole, 4):
            for x in range(0, w_whole, 4):
                hsv_color = whole_hsv[y, x]
                all_colors.append(hsv_color)
        
        print(f"Sampled {len(all_colors)} colors from {w_whole}x{h_whole} whole template")
        
        # Use K-means to separate into major color groups (sky, field, stones, trees, etc.)
        colors_array = np.array(all_colors, dtype=np.float32)
        n_clusters = min(8, max(4, len(all_colors) // 1000))  # 4-8 clusters for different scene elements
        
        # OpenCV K-means
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        _, labels, centers = cv2.kmeans(colors_array, n_clusters, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
        
        # Count pixels per cluster to identify what each represents
        unique_labels, cluster_counts = np.unique(labels.flatten(), return_counts=True)
        sorted_indices = np.argsort(cluster_counts)[::-1]
        sorted_clusters = [(unique_labels[i], cluster_counts[i]) for i in sorted_indices]
        
        if DEBUG_MODE:
            print(f"Found {n_clusters} color clusters in whole template:")
            for i, (cluster_idx, count) in enumerate(sorted_clusters):
                color = centers[cluster_idx]
                percentage = (count / len(all_colors)) * 100
                print(f"  Cluster {i+1}: H={color[0]:.1f}, S={color[1]:.1f}, V={color[2]:.1f} ({percentage:.1f}% of image)")
        
        # Now identify which colors from the small template match stone colors
        # Sample from center of small template
        center_x, center_y = w_temp // 2, h_temp // 2
        center_radius_x = int(w_temp * 0.3)
        center_radius_y = int(h_temp * 0.3)
        
        template_center_colors = []
        for y in range(max(0, center_y - center_radius_y), min(h_temp, center_y + center_radius_y), 2):
            for x in range(max(0, center_x - center_radius_x), min(w_temp, center_x + center_radius_x), 2):
                hsv_color = template_hsv[y, x]
                template_center_colors.append(hsv_color)
        
        # Find which clusters from whole template best match the small template center
        stone_colors_hsv = []
        for template_color in template_center_colors:
            best_cluster_idx = -1
            min_distance = float('inf')
            
            for i, cluster_color in enumerate(centers):
                # Calculate color distance in HSV space
                h_dist = min(abs(template_color[0] - cluster_color[0]), 
                           180 - abs(template_color[0] - cluster_color[0]))  # Hue wraparound
                s_dist = abs(template_color[1] - cluster_color[1])
                v_dist = abs(template_color[2] - cluster_color[2])
                distance = (h_dist * 2) + s_dist + v_dist  # Weight hue more heavily
                
                if distance < min_distance:
                    min_distance = distance
                    best_cluster_idx = i
            
            # Add the best matching cluster if it's not already added and distance is reasonable
            if min_distance < 80 and best_cluster_idx != -1:  # Reasonable color match
                cluster_color = centers[best_cluster_idx]
                # Check if we already have this cluster
                is_duplicate = False
                for existing_color in stone_colors_hsv:
                    if np.linalg.norm(cluster_color - existing_color) < 20:
                        is_duplicate = True
                        break
                
                if not is_duplicate:
                    stone_colors_hsv.append(cluster_color)
        
        if DEBUG_MODE:
            print(f"Identified {len(stone_colors_hsv)} stone color clusters from template matching:")
            for i, color in enumerate(stone_colors_hsv):
                print(f"  Stone color {i+1}: H={color[0]:.1f}, S={color[1]:.1f}, V={color[2]:.1f}")
    
    else:
        # FALLBACK: Use center region sampling from small template
        print("⚠️ Using fallback method - center region sampling from small template")
        
        center_x, center_y = w_temp // 2, h_temp // 2
        center_radius_x = int(w_temp * 0.3)
        center_radius_y = int(h_temp * 0.3)
        
        stone_colors = []
        for y in range(max(0, center_y - center_radius_y), min(h_temp, center_y + center_radius_y), 2):
            for x in range(max(0, center_x - center_radius_x), min(w_temp, center_x + center_radius_x), 2):
                hsv_color = template_hsv[y, x]
                stone_colors.append(hsv_color)
        
        # Use K-means to find the main stone colors
        colors_array = np.array(stone_colors, dtype=np.float32)
        n_clusters = min(4, max(2, len(stone_colors) // 50))
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        _, labels, centers = cv2.kmeans(colors_array, n_clusters, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
        
        stone_colors_hsv = [center for center in centers]
    
    # Train K-means from stone dataset if available
    stone_color_profile = None
    if use_stone_dataset:
        print(f"🎓 Attempting to train from stone dataset: {stone_dataset_dir}")
        try:
            stone_color_profile, trained_clusters = train_stone_kmeans(stone_dataset_dir, DEBUG_MODE)
            if stone_color_profile is not None:
                print(f"✅ Successfully trained stone detection from dataset ({trained_clusters} clusters)")
            else:
                print("⚠️ Stone dataset training failed, using template-based detection")
        except Exception as e:
            print(f"❌ Error during stone dataset training: {e}")
            stone_color_profile = None
    
    # Calculate stone area based on center region colors
    stone_mask = np.zeros((h_temp, w_temp), dtype=np.uint8)
    for stone_color in stone_colors_hsv:
        # Create mask for this stone color
        tolerance_h = 15  # Hue tolerance
        tolerance_sv = 50  # Saturation/Value tolerance
        
        lower = np.array([max(0, stone_color[0] - tolerance_h), 
                         max(0, stone_color[1] - tolerance_sv), 
                         max(0, stone_color[2] - tolerance_sv)])
        upper = np.array([min(179, stone_color[0] + tolerance_h), 
                         min(255, stone_color[1] + tolerance_sv), 
                         min(255, stone_color[2] + tolerance_sv)])
        
        color_mask = cv2.inRange(template_hsv, lower, upper)
        stone_mask = cv2.bitwise_or(stone_mask, color_mask)
    
    # Calculate stone properties
    stone_contours, _ = cv2.findContours(stone_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if stone_contours:
        largest_contour = max(stone_contours, key=cv2.contourArea)
        stone_area = cv2.contourArea(largest_contour)
        x, y, w, h = cv2.boundingRect(largest_contour)
        stone_aspect_ratio = w / h if h > 0 else 1.0
    else:
        stone_area = w_temp * h_temp * 0.3  # Fallback estimate
        stone_aspect_ratio = 1.0
    
    print(f"Template analyzed: {w_temp}x{h_temp} pixels")
    if use_whole_template:
        print(f"Whole template method: {len(stone_colors_hsv)} stone colors identified from comprehensive analysis")
    else:
        print(f"Fallback method: center region sampling")
    print(f"Stone colors (HSV): {[tuple(map(int, color)) for color in stone_colors_hsv]}")
    print(f"Estimated stone area: {stone_area:.0f} pixels (vs template: {w_temp * h_temp})")
    print(f"Size tolerance: {size_tolerance*100}%, Using direct pink detection: {use_direct_pink_detection}")
    
    # Save debug images to see what's happening
    print("Saving debug images...")
    cv2.imwrite(os.path.join(debug_folder, "debug_template.png"), template)
    cv2.imwrite(os.path.join(debug_folder, "debug_template_hsv.png"), template_hsv)
    
    if use_whole_template:
        # Save whole template analysis
        cv2.imwrite(os.path.join(debug_folder, "debug_whole_template.png"), whole_template)
        cv2.imwrite(os.path.join(debug_folder, "debug_whole_template_hsv.png"), whole_hsv)
        
        # Create debug image showing identified stone colors in whole template
        debug_whole = whole_template.copy()
        stone_mask_whole = np.zeros((h_whole, w_whole), dtype=np.uint8)
        for stone_color in stone_colors_hsv:
            # Create mask for this stone color in whole template
            tolerance_h, tolerance_sv = 15, 50
            lower = np.array([max(0, stone_color[0] - tolerance_h), 
                             max(0, stone_color[1] - tolerance_sv), 
                             max(0, stone_color[2] - tolerance_sv)])
            upper = np.array([min(179, stone_color[0] + tolerance_h), 
                             min(255, stone_color[1] + tolerance_sv), 
                             min(255, stone_color[2] + tolerance_sv)])
            color_mask = cv2.inRange(whole_hsv, lower, upper)
            stone_mask_whole = cv2.bitwise_or(stone_mask_whole, color_mask)
        
        cv2.imwrite(os.path.join(debug_folder, "debug_whole_template_stone_mask.png"), stone_mask_whole)
        print(f"Debug images saved to {debug_folder}/: debug_template.png, debug_whole_template.png, debug_whole_template_stone_mask.png")
    else:
        # Create debug image showing the center region we sample from
        debug_template = template.copy()
        center_x, center_y = w_temp // 2, h_temp // 2
        center_radius_x = int(w_temp * 0.3)
        center_radius_y = int(h_temp * 0.3)
        cv2.rectangle(debug_template, 
                     (center_x - center_radius_x, center_y - center_radius_y),
                     (center_x + center_radius_x, center_y + center_radius_y),
                     (0, 255, 0), 2)  # Green rectangle
        cv2.imwrite(os.path.join(debug_folder, "debug_template_center_region.png"), debug_template)
        print(f"Debug images saved to {debug_folder}/: debug_template.png, debug_template_center_region.png")
    
    # Save the stone mask from template analysis
    cv2.imwrite(os.path.join(debug_folder, "debug_stone_mask.png"), stone_mask)
    
    # Setup screen capture
    sct = mss()
    monitor = sct.monitors[1]  # Primary monitor
    monitor_left = monitor.get('left', 0)
    monitor_top = monitor.get('top', 0)
    
    # Adjust monitor settings for search region if specified
    if search_region:
        region_x, region_y, region_w, region_h = search_region
        monitor = {
            'left': monitor_left + region_x,
            'top': monitor_top + region_y,
            'width': region_w,
            'height': region_h
        }
        print(f"Search region: {region_x}, {region_y}, {region_w}x{region_h}")
    else:
        print(f"Searching full monitor: {monitor['width']}x{monitor['height']}")
    
    print("Starting stone detection... Press Ctrl+C to quit")
    print("Move mouse to top-left corner to stop (pyautogui failsafe)")
    print("Note: This will scan once, detect stones, click them, then wait 10 seconds")
    print("")
    print("💡 IMPORTANT TIPS FOR BETTER CLICKING:")
    print("1. Run the game in FULLSCREEN mode for better click detection")
    print("2. Make sure the game window is active and visible")
    print("3. Disable any overlays (Discord, Steam, etc.)")
    print("4. Try running this script as Administrator if clicks still don't work")
    print("5. Check that Windows mouse settings don't have acceleration enabled")
    print("")
    
    last_scan_time = 0
    last_detection_time = 0  # Track when we last found something
    scan_count = 0
    no_detection_threshold = 20  # Seconds before turning left
    
    # Detection history to prevent getting stuck on same stone
    detection_history = []  # List of (x, y, timestamp) tuples
    max_history_size = 5  # Keep track of last 5 detections
    stuck_distance_threshold = 30  # Pixels - if detection is within this distance, consider it "same spot"
    stuck_time_threshold = 90  # Seconds - if stuck on same area for this long, force rotation (increased from 60)
    
    # Advanced stuck detection for random movement
    consecutive_stuck_attempts = 0  # Count how many times we tried alternatives/rotations
    max_stuck_attempts = 2  # After 2 failed attempts, do random movement exploration
    last_random_movement_time = 0  # Track when we last did random movement
    
    try:
        while True:
            current_time = time()
            
            # Anti-cheat bypass: Randomize timing to avoid pattern detection
            import random
            randomized_delay = click_delay + random.uniform(0, 2)  # +0-2 seconds variation (10-12 seconds)
            
            # Check if we should turn left due to no detections
            if (last_detection_time > 0 and 
                current_time - last_detection_time >= no_detection_threshold and
                current_time - last_scan_time >= 2):  # Don't interrupt ongoing scans
                
                print(f"⏰ No detections for {no_detection_threshold} seconds - time to look around!")
                
                # If we've been without detections for a very long time, do random movement
                if current_time - last_detection_time > (no_detection_threshold * 3) and (current_time - last_random_movement_time) > 180:
                    print(f"🎮 Performing advanced navigation (no stones for {int(current_time - last_detection_time)}s)")
                    movement_success = random_movement_exploration(sct, monitor, DEBUG_MODE)
                    
                    if movement_success:
                        # Clear detection history after random movement - coordinates are completely invalid
                        detection_history.clear()
                        last_random_movement_time = current_time
                        last_detection_time = current_time  # Reset the timer
                        last_scan_time = current_time - randomized_delay + 3  # Resume scanning in 3 seconds
                        print("Navigation completed - position memory cleared - resuming scan...")
                        continue
                
                # Normal turn left
                turn_success = turn_left_in_game("no detections", DEBUG_MODE)
                
                if turn_success:
                    # Clear detection history after camera turn - coordinates become invalid
                    detection_history.clear()
                    # Reset timers after turning
                    last_detection_time = current_time
                    last_scan_time = current_time - randomized_delay + 2  # Resume scanning in 2 seconds
                    if DEBUG_MODE:
                        print("Cleared detection history after camera turn")
                    print("Resuming detection in 2 seconds...")
                    continue
            
            # Only scan if enough time has passed since last scan
            if current_time - last_scan_time >= randomized_delay:
                scan_count += 1
                if DEBUG_MODE:
                    print(f"\n=== SCAN {scan_count} ===")
                else:
                    print(f"🔍 Scanning for stones... (scan #{scan_count})")
                
                # Capture screen
                frame_bgra = np.array(sct.grab(monitor))
                frame = frame_bgra[:, :, :3]  # BGR

                objects = []
                
                # Try strict detection first (camera angle independent)
                if use_strict_detection and STRICT_AVAILABLE:
                    print("Using strict template matching detection...")
                    if 'strict_detector' not in locals():
                        strict_detector = StrictTemplateDetector(stone_dataset_dir, DEBUG_MODE)
                    
                    strict_detections = strict_detector.detect_stones(frame, strict_threshold=0.3, very_strict_threshold=0.5)
                    
                    # Convert strict detections to our object format
                    for detection in strict_detections:
                        center_x, center_y = detection['center']
                        bbox_x, bbox_y, bbox_w, bbox_h = detection['bbox']
                        area = bbox_w * bbox_h
                        
                        objects.append({
                            'bbox': (bbox_x, bbox_y, bbox_w, bbox_h),
                            'center': (center_x, center_y),
                            'area': area,
                            'similarity': detection['confidence'],
                            'shape_score': 1.0,  # Strict detections are template-based
                            'aspect_ratio': bbox_w / bbox_h if bbox_h > 0 else 1.0,
                            'method': 'Strict',
                            'template': detection['template'],
                            'scale': detection.get('scale', 1.0),
                            'rotation': detection.get('rotation', 0),
                            'very_confident': detection.get('very_confident', False)
                        })
                    
                    if DEBUG_MODE and len(strict_detections) > 0:
                        # Save debug image with strict detections
                        debug_frame = strict_detector.draw_detections(frame, strict_detections)
                        cv2.imwrite(os.path.join(debug_folder, f"debug_strict_scan_{scan_count}.png"), debug_frame)
                
                # Try ground detection if strict didn't work
                elif use_ground_detection and GROUND_AVAILABLE:
                    print("Using ground-level stone detection...")
                    if 'ground_detector' not in locals():
                        ground_detector = GroundStoneDetector(stone_dataset_dir, DEBUG_MODE)
                    
                    ground_detections = ground_detector.detect_stones(frame, template_threshold=0.4)
                    
                    # Convert ground detections to our object format
                    for detection in ground_detections:
                        center_x, center_y = detection['center']
                        bbox_x, bbox_y, bbox_w, bbox_h = detection['bbox']
                        area = bbox_w * bbox_h
                        
                        objects.append({
                            'bbox': (bbox_x, bbox_y, bbox_w, bbox_h),
                            'center': (center_x, center_y),
                            'area': area,
                            'similarity': detection['confidence'],
                            'shape_score': 1.0,  # Ground detections are template-based
                            'aspect_ratio': bbox_w / bbox_h if bbox_h > 0 else 1.0,
                            'method': 'Ground',
                            'template': detection['template'],
                            'scale': detection.get('scale', 1.0)
                        })
                    
                    if DEBUG_MODE and len(ground_detections) > 0:
                        # Save debug image with ground detections
                        debug_frame = ground_detector.draw_detections(frame, ground_detections)
                        cv2.imwrite(os.path.join(debug_folder, f"debug_ground_scan_{scan_count}.png"), debug_frame)
                
                # Try hybrid detection if ground didn't work
                elif use_hybrid_detection and HYBRID_AVAILABLE:
                    print("Using hybrid color+template detection...")
                    if 'hybrid_detector' not in locals():
                        hybrid_detector = HybridStoneDetector(stone_dataset_dir, DEBUG_MODE)
                    
                    hybrid_detections = hybrid_detector.detect_stones(frame, min_template_score=0.4)
                    
                    # Convert hybrid detections to our object format
                    for detection in hybrid_detections:
                        center_x, center_y = detection['center']
                        bbox_x, bbox_y, bbox_w, bbox_h = detection['bbox']
                        area = bbox_w * bbox_h
                        
                        objects.append({
                            'bbox': (bbox_x, bbox_y, bbox_w, bbox_h),
                            'center': (center_x, center_y),
                            'area': area,
                            'similarity': detection['confidence'],
                            'shape_score': 1.0,  # Hybrid detections are shape + color validated
                            'aspect_ratio': bbox_w / bbox_h if bbox_h > 0 else 1.0,
                            'method': 'Hybrid',
                            'template': detection['template'],
                            'scale': detection.get('scale', 1.0)
                        })
                    
                    if DEBUG_MODE and len(hybrid_detections) > 0:
                        # Save debug image with hybrid detections
                        debug_frame = hybrid_detector.draw_detections(frame, hybrid_detections)
                        cv2.imwrite(os.path.join(debug_folder, f"debug_hybrid_scan_{scan_count}.png"), debug_frame)
                
                # Try ORB detection if hybrid didn't work
                elif use_orb_detection and ORB_AVAILABLE:
                    print("Using ORB feature matching detection...")
                    if 'orb_detector' not in locals():
                        orb_detector = ORBStoneDetector(stone_dataset_dir, DEBUG_MODE)
                    
                    orb_detections = orb_detector.detect_stones(frame)
                    
                    # Convert ORB detections to our object format
                    for detection in orb_detections:
                        center_x, center_y = detection['center']
                        bbox_x, bbox_y, bbox_w, bbox_h = detection['bbox']
                        area = bbox_w * bbox_h  # Calculate area from bounding box
                        
                        objects.append({
                            'bbox': (bbox_x, bbox_y, bbox_w, bbox_h),
                            'center': (center_x, center_y),
                            'area': area,
                            'similarity': detection['confidence'],
                            'shape_score': 1.0,  # ORB detections are inherently shape-based
                            'aspect_ratio': bbox_w / bbox_h if bbox_h > 0 else 1.0,
                            'method': 'ORB',
                            'matches': detection['matches'],
                            'template': detection['template']
                        })
                    
                    if DEBUG_MODE and len(orb_detections) > 0:
                        # Save debug image with ORB detections
                        debug_frame = orb_detector.draw_detections(frame, orb_detections)
                        cv2.imwrite(os.path.join(debug_folder, f"debug_orb_scan_{scan_count}.png"), debug_frame)
                
                # Try flexible detection if ORB didn't work or isn't enabled
                elif use_flexible_detection:
                    # Priority order: 1) Dataset-optimized, 2) Trained dataset, 3) Direct pink, 4) Template-based
                    if use_dataset_optimized:
                        print("Using dataset-optimized HSV detection...")
                        mask = create_dataset_optimized_mask(frame, DEBUG_MODE)
                    elif use_stone_dataset and stone_color_profile is not None:
                        print("Using trained stone dataset detection...")
                        mask = create_trained_stone_mask(frame, stone_color_profile, DEBUG_MODE)
                    elif use_direct_pink_detection:
                        print("Using direct pink stone detection...")
                        mask = create_pink_stone_mask(frame, DEBUG_MODE)
                    else:
                        print("Using template-based color detection...")
                        # Create flexible mask based on stone colors (excluding field)
                        template_color_tolerance = 25  # Fixed tolerance for template-based detection
                        mask = create_flexible_mask(frame, stone_colors_hsv, template_color_tolerance)
                    
                    # Save debug mask to see what colors are being detected
                    cv2.imwrite(os.path.join(debug_folder, f"debug_mask_scan_{scan_count}.png"), mask)
                    
                    # Debug mask analysis
                    white_pixels = np.sum(mask == 255)
                    total_pixels = mask.shape[0] * mask.shape[1]
                    if DEBUG_MODE:
                        print(f"Debug: Mask has {white_pixels} white pixels out of {total_pixels} total ({white_pixels/total_pixels*100:.1f}%)")
                    else:
                        print(f"Debug: Mask has {white_pixels} white pixels out of {total_pixels} total")
                    
                    # Find objects similar to stone
                    objects = find_similar_objects(mask, stone_area, stone_aspect_ratio, 
                                                 size_tolerance, min_area, max_area, DEBUG_MODE)
                    
                
                # If flexible detection is disabled or found nothing, try template matching
                if (not use_flexible_detection or len(objects) == 0) and use_template_fallback:
                    print("Flexible detection found nothing, trying template matching...")
                    
                    # Test template matching with debug output
                    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
                    result = cv2.matchTemplate(frame_gray, template_gray, cv2.TM_CCOEFF_NORMED)
                    
                    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
                    print(f"Template matching - Max score: {max_val:.3f}, Min score: {min_val:.3f}")
                    print(f"Best match location: {max_loc}")
                    
                    # Save debug image with template matching result
                    debug_frame = frame.copy()
                    h, w = template_gray.shape
                    if max_val >= template_threshold:
                        cv2.rectangle(debug_frame, max_loc, (max_loc[0] + w, max_loc[1] + h), (0, 255, 0), 2)
                        cv2.putText(debug_frame, f"Score: {max_val:.3f}", (max_loc[0], max_loc[1] - 10),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                    cv2.imwrite(os.path.join(debug_folder, f"debug_template_match_scan_{scan_count}.png"), debug_frame)
                    
                    template_objects = template_match_detection(frame, template, template_threshold)
                    
                    # Apply non-max suppression to template results
                    if len(template_objects) > 0:
                        boxes = [[obj['bbox'][0], obj['bbox'][1], 
                                obj['bbox'][0] + obj['bbox'][2], obj['bbox'][1] + obj['bbox'][3]] 
                               for obj in template_objects]
                        scores = [obj['similarity'] for obj in template_objects]
                        keep_indices = non_max_suppression(boxes, scores, 0.3)
                        objects = [template_objects[i] for i in keep_indices]
                        print(f"Template matching found {len(objects)} objects")
                
                # Adjust coordinates if using search region
                if search_region:
                    region_x, region_y, _, _ = search_region
                    for obj in objects:
                        x, y, w, h = obj['bbox']
                        obj['bbox'] = (x + region_x, y + region_y, w, h)
                        obj['center'] = (x + region_x + w//2, y + region_y + h//2)
                
                detection_method = objects[0].get('method', 'flexible') if objects else 'none'
                if DEBUG_MODE:
                    print(f"Found {len(objects)} stone-like objects using {detection_method} detection")
                else:
                    if len(objects) > 0:
                        print(f"Found {len(objects)} stone{'s' if len(objects) != 1 else ''}")
                    else:
                        print("No stones detected")
                
                # Click on the best stone (prioritize similarity over 2D distance in 3D game)
                if len(objects) > 0:
                    # Filter objects by minimum similarity threshold (different for each method)
                    if len(objects) > 0 and objects[0].get('method') == 'ORB':
                        min_similarity_threshold = orb_confidence_threshold  # Lower threshold for ORB
                        threshold_name = "confidence"
                    else:
                        min_similarity_threshold = 0.3  # Higher threshold for color-based methods
                        threshold_name = "similarity"
                    
                    valid_objects = [obj for obj in objects if obj.get('similarity', 0) >= min_similarity_threshold]
                    
                    if not valid_objects:
                        if DEBUG_MODE:
                            print(f"⚠️  No objects meet minimum {threshold_name} threshold of {min_similarity_threshold}")
                            print("Falling back to best available object")
                        valid_objects = objects  # Fall back to all objects if none meet threshold
                    
                    # Sort by similarity (best first)
                    valid_objects.sort(key=lambda obj: obj.get('similarity', 0), reverse=True)
                    
                    # For 3D games, prioritize similarity over screen position
                    # Screen center proximity is misleading in 3D environments
                    best_obj = valid_objects[0]  # Highest similarity
                    x, y, w, h = best_obj['bbox']
                    center_x, center_y = x + w//2, y + h//2
                    
                    # Calculate distance for display purposes only
                    screen_center_x = frame.shape[1] // 2
                    screen_center_y = frame.shape[0] // 2
                    closest_distance = ((center_x - screen_center_x) ** 2 + (center_y - screen_center_y) ** 2) ** 0.5
                    
                    if DEBUG_MODE:
                        print(f"Selected highest similarity stone: {best_obj.get('similarity', 0):.3f}")
                        for i, obj in enumerate(valid_objects[:3]):  # Show top 3
                            obj_x, obj_y, obj_w, obj_h = obj['bbox']
                            obj_center_x, obj_center_y = obj_x + obj_w//2, obj_y + obj_h//2
                            obj_distance = ((obj_center_x - screen_center_x) ** 2 + (obj_center_y - screen_center_y) ** 2) ** 0.5
                            selected = "👉" if i == 0 else "  "
                            shape_score = obj.get('shape_score', 0)
                            method = obj.get('method', 'unknown')
                            
                            if method == 'ORB':
                                matches = obj.get('matches', 0)
                                template = obj.get('template', 'unknown')
                                print(f"{selected} Stone {i+1}: confidence={obj.get('similarity', 0):.3f}, matches={matches}, template={template}, pos=({obj_center_x}, {obj_center_y})")
                            elif method == 'Hybrid':
                                template = obj.get('template', 'unknown')
                                scale = obj.get('scale', 1.0)
                                print(f"{selected} Stone {i+1}: confidence={obj.get('similarity', 0):.3f}, template={template}, scale={scale:.2f}x, pos=({obj_center_x}, {obj_center_y})")
                            elif method == 'Ground':
                                template = obj.get('template', 'unknown')
                                scale = obj.get('scale', 1.0)
                                print(f"{selected} Stone {i+1}: confidence={obj.get('similarity', 0):.3f}, template={template}, scale={scale:.2f}x, pos=({obj_center_x}, {obj_center_y}) [GROUND]")
                            elif method == 'Strict':
                                template = obj.get('template', 'unknown')
                                scale = obj.get('scale', 1.0)
                                rotation = obj.get('rotation', 0)
                                very_confident = obj.get('very_confident', False)
                                confidence_marker = "⭐" if very_confident else ""
                                print(f"{selected} Stone {i+1}: confidence={obj.get('similarity', 0):.3f}{confidence_marker}, template={template}, scale={scale:.1f}x, rot={rotation}°, pos=({obj_center_x}, {obj_center_y}) [STRICT]")
                            else:
                                print(f"{selected} Stone {i+1}: similarity={obj.get('similarity', 0):.3f}, shape={shape_score:.3f}, screen_pos=({obj_center_x}, {obj_center_y}), distance={obj_distance:.1f}px")
                    
                    best_score = best_obj.get('similarity', 0)  # For compatibility
                    
                    if DEBUG_MODE:
                        print(f"🎯 Best stone at ({center_x}, {center_y}) - similarity: {best_obj['similarity']:.3f} (screen distance: {closest_distance:.1f}px)")
                    
                    # Check if we're stuck on the same location OR if we have recent stuck attempts
                    is_stuck, stuck_time = check_if_stuck(detection_history, center_x, center_y, current_time, 
                                                        stuck_distance_threshold, stuck_time_threshold)
                    
                    # Also check if this is too close to any recent stuck location (less aggressive avoidance)
                    too_close_to_stuck = False
                    if len(detection_history) > 0:
                        for hist_x, hist_y, hist_time in detection_history:
                            if is_same_location((center_x, center_y), (hist_x, hist_y), stuck_distance_threshold):
                                time_since_stuck = current_time - hist_time
                                if time_since_stuck < 30:  # Only avoid for 30 seconds, not 2 minutes
                                    too_close_to_stuck = True
                                    if DEBUG_MODE:
                                        print(f"⚠️  Best stone too close to recent stuck location ({hist_x}, {hist_y}) - stuck {time_since_stuck:.1f}s ago")
                                    break
                    
                    # Only trigger stuck behavior if we have a genuine stuck situation
                    if is_stuck or (too_close_to_stuck and consecutive_stuck_attempts > 0):
                        if is_stuck:
                            print(f"🚫 Genuinely stuck on same area for {stuck_time:.0f}s - looking for alternative...")
                        else:
                            print(f"🚫 Avoiding recent problem area - looking for alternative...")
                        
                        consecutive_stuck_attempts += 1
                        
                        # Try to find alternative detection FIRST (prioritize proximity)
                        screen_center = (screen_center_x, screen_center_y)
                        alternative_obj = find_alternative_detection(objects, detection_history, stuck_distance_threshold, DEBUG_MODE, screen_center)
                        
                        if alternative_obj:
                            # Use alternative detection - don't do any movement, just use the alternative
                            best_obj = alternative_obj
                            x, y, w, h = best_obj['bbox']
                            center_x, center_y = x + w//2, y + h//2
                            # Reset stuck counter since we found alternative
                            consecutive_stuck_attempts = max(0, consecutive_stuck_attempts - 1)
                            if DEBUG_MODE:
                                print("✅ Using alternative - no movement needed")
                        else:
                            # No alternative found - only now do movement and rotation
                            if DEBUG_MODE:
                                print("❌ No alternative stones found - trying movement and rotation...")
                            
                            print("🎮 No alternatives available - trying movement and rotation...")
                            
                            # Add WASD movement only if we're genuinely stuck (not just avoiding)
                            if is_stuck:
                                import random
                                movement_keys = ['w', 'a', 's', 'd']
                                chosen_key = random.choice(movement_keys)
                                movement_duration = random.uniform(1.0, 1.5)
                                
                                if DEBUG_MODE:
                                    print(f"Stuck movement: '{chosen_key.upper()}' key for {movement_duration:.1f}s")
                                else:
                                    print(f"Moving '{chosen_key.upper()}' to unstick...")
                                
                                # Execute the key press
                                key_success = send_key_press(chosen_key, movement_duration, DEBUG_MODE)
                                sleep(0.5)  # Let movement take effect
                            
                            # Always do camera rotation when no alternatives
                            if DEBUG_MODE:
                                print("Performing camera rotation to find new stones...")
                            else:
                                print("🔄 Looking for new stones...")
                                
                            turn_success = turn_left_in_game("stuck", DEBUG_MODE)
                            
                            if turn_success:
                                # ALWAYS clear detection history after any movement (camera or WASD)
                                # because coordinates become invalid when character/camera moves
                                detection_history.clear()
                                if DEBUG_MODE:
                                    print("Cleared detection history after movement - coordinates are now invalid")
                                else:
                                    print("Cleared position memory after movement")
                                last_scan_time = current_time - randomized_delay + 2  # Resume in 2 seconds
                                print("Rotation completed - resuming scan...")
                                continue
                            else:
                                if DEBUG_MODE:
                                    print("Camera rotation failed")
                                last_scan_time = current_time
                                continue
                    else:
                        # Reset stuck counter when we're not stuck and not near stuck areas
                        if consecutive_stuck_attempts > 0:
                            if DEBUG_MODE:
                                print(f"✅ Found good stone away from stuck areas - resetting stuck counter (was {consecutive_stuck_attempts})")
                            consecutive_stuck_attempts = 0
                    
                    detection = (x, y, w, h, best_obj['similarity'])
                    
                    if DEBUG_MODE:
                        print(f"Clicking best stone - Similarity: {best_obj['similarity']:.3f}, Area: {best_obj['area']:.0f} (screen distance: {closest_distance:.1f}px)")
                        print(f"Available stones: {len(objects)} (position: {center_x}, {center_y})")
                    else:
                        print(f"🎯 Clicking best stone (similarity: {best_obj['similarity']:.2f})")
                    
                    # Add to detection history before clicking
                    add_to_detection_history(detection_history, center_x, center_y, current_time, max_history_size)
                    
                    # Click on the chosen stone
                    success = click_detection(detection, monitor_left, monitor_top, click_offset_x, click_offset_y)
                    
                    # Update last detection time since we found something
                    last_detection_time = current_time
                    
                    if success and use_completion_monitoring:
                        if DEBUG_MODE:
                            print("🔄 Using smart completion monitoring instead of fixed delay...")
                        
                        # Create a function to capture frames for monitoring
                        def capture_frame():
                            frame_data = np.array(sct.grab(monitor))[:, :, :3]
                            return frame_data
                        
                        # Wait for complete stone cycle (appear → disappear)
                        click_area = (x, y, w, h)
                        completion_result = wait_for_complete_stone_cycle(
                            capture_frame, click_area, unfinished_template, max_wait_time=30, stuck_timeout=20, debug_mode=DEBUG_MODE
                        )
                        
                        if completion_result == 'completed':
                            if DEBUG_MODE:
                                print("Stone completed - ready for immediate next scan!")
                            # Set scan time to trigger immediate next scan
                            last_scan_time = current_time - randomized_delay - 1
                        elif completion_result == 'stuck' or completion_result == 'stuck_no_indicator':
                            if completion_result == 'stuck_no_indicator':
                                print("🚫 Character can't reach stone - triggering immediate movement!")
                            else:
                                print("🚫 Character stuck - triggering fallback!")
                            
                            # Increment stuck counter and add current position to history
                            consecutive_stuck_attempts += 1
                            add_to_detection_history(detection_history, center_x, center_y, current_time, max_history_size)
                            
                            # Always do WASD movement if unfinished indicator never appeared
                            # Otherwise only do it after multiple stuck attempts
                            should_do_movement = (completion_result == 'stuck_no_indicator') or (consecutive_stuck_attempts >= 2)
                            
                            if should_do_movement:
                                if completion_result == 'stuck_no_indicator':
                                    print("🎮 Character can't reach stone - trying movement and rotation...")
                                else:
                                    print("🎮 Character stuck during completion - trying movement...")
                                
                                # Add WASD movement
                                import random
                                movement_keys = ['w', 'a', 's', 'd']
                                chosen_key = random.choice(movement_keys)
                                movement_duration = random.uniform(1.0, 1.5)
                                
                                if DEBUG_MODE:
                                    print(f"Completion stuck movement: '{chosen_key.upper()}' key for {movement_duration:.1f}s")
                                else:
                                    print(f"Moving '{chosen_key.upper()}' to unstick...")
                                
                                # Execute the key press
                                key_success = send_key_press(chosen_key, movement_duration, DEBUG_MODE)
                                sleep(0.5)  # Let movement take effect
                            else:
                                if DEBUG_MODE:
                                    print("First completion timeout - trying rotation only")
                            
                            # Check if we should do random movement exploration
                            if consecutive_stuck_attempts >= max_stuck_attempts and (current_time - last_random_movement_time) > 120:
                                print(f"🎮 Performing advanced navigation...")
                                
                                # Perform random movement exploration
                                movement_success = random_movement_exploration(sct, monitor, DEBUG_MODE)
                                
                                if movement_success:
                                    # Reset counters and clear history after random movement
                                    consecutive_stuck_attempts = 0
                                    detection_history.clear()
                                    last_random_movement_time = current_time
                                    last_scan_time = current_time - randomized_delay + 3  # Resume in 3 seconds
                                    print("Navigation completed - resuming scan...")
                                    continue
                                else:
                                    print("Navigation failed - trying rotation")
                            
                            # Always do rotation when stuck during completion monitoring (with additional WASD)
                            print("🔄 Rotating to find different stones...")
                            turn_success = turn_left_in_game("stuck", DEBUG_MODE)
                            
                            if turn_success:
                                # ALWAYS clear detection history after movement - coordinates become invalid
                                detection_history.clear()
                                if DEBUG_MODE:
                                    print("Cleared detection history after completion movement - coordinates are now invalid")
                                else:
                                    print("Cleared position memory after movement")
                                last_scan_time = current_time - randomized_delay + 3  # Resume in 3 seconds
                                print("Rotation completed - resuming scan...")
                                continue
                            else:
                                # If rotation fails, still continue with delay to avoid infinite loop
                                if DEBUG_MODE:
                                    print("Rotation failed - using normal delay")
                                last_scan_time = current_time
                        else:  # timeout or other result
                            if DEBUG_MODE:
                                print("Completion monitoring timeout - using normal delay")
                            last_scan_time = current_time
                    else:
                        if not use_completion_monitoring:
                            if DEBUG_MODE:
                                print(f"Completion monitoring disabled - waiting {randomized_delay:.1f} seconds before next scan...")
                        else:
                            if DEBUG_MODE:
                                print(f"Click failed - waiting {randomized_delay:.1f} seconds before next scan...")
                        last_scan_time = current_time
                        
                else:
                    if DEBUG_MODE:
                        print(f"No stones detected. Waiting {randomized_delay:.1f} seconds before next scan...")
                    # No need to print anything in normal mode - already handled above
                    
                    # Initialize last_detection_time on first run if no detections yet
                    if last_detection_time == 0:
                        last_detection_time = current_time
                    
                    last_scan_time = current_time
                
                # Add small random delay even after detection to break patterns
                sleep(random.uniform(0.1, 0.5))
            
            # Small delay to prevent excessive CPU usage while waiting
            sleep(1)
            
    except KeyboardInterrupt:
        print("\nDetection stopped by user")
    except Exception as e:
        print(f"Error: {e}")
    
    print("Script ended")

if __name__ == "__main__":
    main()
