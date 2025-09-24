import cv2
import numpy as np
from mss import mss
from time import time, sleep
import pyautogui
import threading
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

def find_similar_objects(mask, template_area, template_aspect_ratio, size_tolerance, min_area, max_area):
    """Find objects in the mask that are similar in size and shape to the template"""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    objects = []
    min_template_area = template_area * (1 - size_tolerance)
    max_template_area = template_area * (1 + size_tolerance)
    
    for contour in contours:
        area = cv2.contourArea(contour)
        
        # Filter by absolute size limits
        if area < min_area or area > max_area:
            continue
            
        # Filter by relative size to template
        if area < min_template_area or area > max_template_area:
            continue
        
        # Get bounding rectangle
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = w / h if h > 0 else 0
        
        # Check aspect ratio similarity (allow some variation)
        aspect_diff = abs(aspect_ratio - template_aspect_ratio) / template_aspect_ratio
        if aspect_diff > 0.5:  # Allow 50% aspect ratio variation
            continue
        
        # Calculate similarity score based on area and aspect ratio
        area_similarity = 1.0 - abs(area - template_area) / template_area
        aspect_similarity = 1.0 - aspect_diff
        similarity = (area_similarity + aspect_similarity) / 2
        
        objects.append({
            'bbox': (x, y, w, h),
            'area': area,
            'center': (x + w//2, y + h//2),
            'similarity': similarity,
            'aspect_ratio': aspect_ratio
        })
    
    # Sort by similarity score (best first)
    objects.sort(key=lambda obj: obj['similarity'], reverse=True)
    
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
    
    while time() - start_time < appear_timeout:
        frame = frame_capture_func()
        status = check_if_unfinished_disappeared(frame, click_area, unfinished_template)
        
        elapsed = time() - start_time
        
        if status == 'working':
            if debug_mode:
                print(f"✅ Unfinished indicator appeared! Stone started working (elapsed: {elapsed:.1f}s)")
            break
        elif status == 'unknown':
            if debug_mode:
                print(f"⚠️  Cannot detect area clearly (elapsed: {elapsed:.1f}s)")
        else:
            if debug_mode:
                print(f"⏳ Waiting for stone to start working... (elapsed: {elapsed:.1f}s)")
            
        sleep(check_interval)
    else:
        if debug_mode:
            print("⚠️  Unfinished indicator never appeared - assuming stone started anyway")
    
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

def find_alternative_detection(objects, detection_history, distance_threshold=30, debug_mode=False):
    """Find an alternative detection that's not in our recent history"""
    if debug_mode:
        print(f"🔍 Searching for alternatives among {len(objects)} detections...")
        print(f"📝 Detection history has {len(detection_history)} stuck locations to avoid")
    
    for i, obj in enumerate(objects):
        x, y, w, h = obj['bbox']
        center_x, center_y = x + w//2, y + h//2
        
        # Check if this detection is too close to recent history
        too_close = False
        closest_distance = float('inf')
        
        for hist_x, hist_y, hist_time in detection_history:
            distance = ((center_x - hist_x) ** 2 + (center_y - hist_y) ** 2) ** 0.5
            closest_distance = min(closest_distance, distance)
            
            if is_same_location((center_x, center_y), (hist_x, hist_y), distance_threshold):
                too_close = True
                if debug_mode:
                    print(f"❌ Detection #{i+1} at ({center_x}, {center_y}) too close to stuck location ({hist_x}, {hist_y}) - distance: {distance:.1f}px")
                break
        
        if not too_close:
            if debug_mode:
                print(f"✅ Found alternative detection #{i+1} at ({center_x}, {center_y}) - similarity: {obj['similarity']:.3f}, min distance from stuck areas: {closest_distance:.1f}px")
            else:
                print(f"🎯 Using alternative stone (similarity: {obj['similarity']:.3f})")
            return obj
        
    if debug_mode:
        print("❌ No alternative detections found - all are too close to stuck locations")
    return None  # No alternative found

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

def turn_left_in_game(reason="no detections", debug_mode=False):
    """Right-click and turn left with optional vertical movement"""
    try:
        import ctypes
        import random
        import math
        
        if reason == "stuck":
            if debug_mode:
                print("🔄 Character appears stuck - turning to find new stones...")
            else:
                print("🔄 Rotating to unstick character...")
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
        
        # Right mouse button down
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
        
        if debug_mode:
            print(f"✅ Camera rotation completed - continuing detection...")
        else:
            print("✅ Rotation completed")
        return True
        
    except Exception as e:
        print(f"Failed camera rotation: {e}")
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
    # Detection parameters - Start with simple template matching for testing
    use_flexible_detection = False  # Try color-based detection first
    use_template_fallback = True   # Fall back to template matching if flexible fails
    color_tolerance = 70  # How different colors can be (0-100, higher = more tolerant)
    template_threshold = 0.3  # Template matching threshold (much lower for testing)
    size_tolerance = 0.5  # Size variation allowed (0.5 = 50% smaller/larger)
    min_area = 50  # Minimum object area to consider
    max_area = 50000  # Maximum object area to consider
    click_delay = 10  # Base seconds to wait between individual clicks (will be randomized)
    
    # Debug mode - set to True for verbose logging or pass --debug as argument
    import sys
    DEBUG_MODE = '--debug' in sys.argv or False  # Enable with: python template_detector.py --debug
    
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
    
    # Get all unique colors from the template
    all_colors = []
    for y in range(0, h_temp, 2):  # Sample every 2 pixels for performance
        for x in range(0, w_temp, 2):
            hsv_color = template_hsv[y, x]
            all_colors.append(hsv_color)
    
    # Use OpenCV K-means clustering to separate stone colors from field colors
    colors_array = np.array(all_colors, dtype=np.float32)
    
    # Cluster into 3-5 groups to separate stone from field
    n_clusters = min(5, max(2, len(all_colors) // 100))  # Adaptive number of clusters
    
    # OpenCV K-means
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(colors_array, n_clusters, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
    
    # Count pixels per cluster to identify field vs stone colors
    unique_labels, cluster_counts = np.unique(labels.flatten(), return_counts=True)
    
    # Sort clusters by frequency (most common first)
    sorted_indices = np.argsort(cluster_counts)[::-1]
    sorted_clusters = [(unique_labels[i], cluster_counts[i]) for i in sorted_indices]
    
    # Field color is usually the most common (background)
    field_color_hsv = centers[sorted_clusters[0][0]]
    
    # Stone colors are the other significant clusters
    stone_colors_hsv = []
    total_pixels = len(all_colors)
    
    for i, (cluster_idx, count) in enumerate(sorted_clusters[1:]):
        if count > total_pixels * 0.03:  # At least 3% of pixels
            stone_colors_hsv.append(centers[cluster_idx])
    
    # If we don't have enough stone colors, add more clusters
    if len(stone_colors_hsv) < 2:
        for i, (cluster_idx, count) in enumerate(sorted_clusters[1:]):
            if len(stone_colors_hsv) >= 4:  # Limit to avoid noise
                break
            stone_colors_hsv.append(centers[cluster_idx])
    
    # Calculate stone area (exclude field pixels)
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
    print(f"Total color samples: {len(all_colors)}")
    print(f"Number of color clusters found: {n_clusters}")
    print(f"Field color (HSV): {tuple(map(int, field_color_hsv))}")
    print(f"Stone colors (HSV): {[tuple(map(int, color)) for color in stone_colors_hsv]}")
    print(f"Estimated stone area: {stone_area:.0f} pixels (vs template: {w_temp * h_temp})")
    print(f"Color tolerance: {color_tolerance}%, Size tolerance: {size_tolerance*100}%")
    
    # Save debug images to see what's happening
    print("Saving debug images...")
    cv2.imwrite("debug_template.png", template)
    cv2.imwrite("debug_template_hsv.png", template_hsv)
    if stone_area > 0:
        cv2.imwrite("debug_stone_mask.png", stone_mask)
        print("Debug images saved: debug_template.png, debug_template_hsv.png, debug_stone_mask.png")
    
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
    stuck_time_threshold = 60  # Seconds - if stuck on same area for this long, force rotation
    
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
                        last_random_movement_time = current_time
                        last_detection_time = current_time  # Reset the timer
                        last_scan_time = current_time - randomized_delay + 3  # Resume scanning in 3 seconds
                        print("Navigation completed - resuming scan...")
                        continue
                
                # Normal turn left
                turn_success = turn_left_in_game("no detections", DEBUG_MODE)
                
                if turn_success:
                    # Reset timers after turning
                    last_detection_time = current_time
                    last_scan_time = current_time - randomized_delay + 2  # Resume scanning in 2 seconds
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
                
                # Try flexible detection if enabled
                if use_flexible_detection:
                    # Create flexible mask based on stone colors (excluding field)
                    mask = create_flexible_mask(frame, stone_colors_hsv, color_tolerance)
                    
                    # Save debug mask to see what colors are being detected
                    cv2.imwrite(f"debug_mask_scan_{scan_count}.png", mask)
                    
                    # Find objects similar to stone
                    objects = find_similar_objects(mask, stone_area, stone_aspect_ratio, 
                                                 size_tolerance, min_area, max_area)
                    
                    print(f"Debug: Mask has {np.sum(mask > 0)} white pixels out of {mask.size} total")
                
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
                    cv2.imwrite(f"debug_template_match_scan_{scan_count}.png", debug_frame)
                    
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
                
                # Click on the best stone only
                if len(objects) > 0:
                    # Get the best stone (highest similarity)
                    best_obj = objects[0]
                    x, y, w, h = best_obj['bbox']
                    center_x, center_y = x + w//2, y + h//2
                    
                    if DEBUG_MODE:
                        print(f"🎯 Best detection at ({center_x}, {center_y}) - similarity: {best_obj['similarity']:.3f}")
                    
                    # Check if we're stuck on the same location OR if we have recent stuck attempts
                    is_stuck, stuck_time = check_if_stuck(detection_history, center_x, center_y, current_time, 
                                                        stuck_distance_threshold, stuck_time_threshold)
                    
                    # Also check if this is too close to any recent stuck location (more aggressive avoidance)
                    too_close_to_stuck = False
                    if len(detection_history) > 0:
                        for hist_x, hist_y, hist_time in detection_history:
                            if is_same_location((center_x, center_y), (hist_x, hist_y), stuck_distance_threshold):
                                time_since_stuck = current_time - hist_time
                                if time_since_stuck < 120:  # Avoid for 2 minutes
                                    too_close_to_stuck = True
                                    if DEBUG_MODE:
                                        print(f"⚠️  Best stone too close to recent stuck location ({hist_x}, {hist_y}) - stuck {time_since_stuck:.1f}s ago")
                                    break
                    
                    if is_stuck or too_close_to_stuck:
                        if is_stuck:
                            print(f"🚫 Avoiding stuck area - looking for alternative...")
                        else:
                            print(f"🚫 Avoiding recent problem area - looking for alternative...")
                        
                        consecutive_stuck_attempts += 1
                        
                        # Try to find alternative detection FIRST
                        alternative_obj = find_alternative_detection(objects, detection_history, stuck_distance_threshold, DEBUG_MODE)
                        
                        if alternative_obj:
                            # Use alternative detection
                            best_obj = alternative_obj
                            x, y, w, h = best_obj['bbox']
                            center_x, center_y = x + w//2, y + h//2
                            # Reset stuck counter since we found alternative
                            consecutive_stuck_attempts = max(0, consecutive_stuck_attempts - 1)
                        else:
                            # No alternative found - check for escalated actions
                            if DEBUG_MODE:
                                print("❌ No alternative stones found - escalating fallback actions...")
                            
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
                            
                            # Force camera rotation
                            print("🔄 Rotating camera to find different stones...")
                            turn_success = turn_left_in_game("stuck", DEBUG_MODE)
                            
                            if turn_success:
                                # Don't clear detection history - keep problematic locations in memory
                                last_scan_time = current_time - randomized_delay + 3  # Resume in 3 seconds
                                print("Rotation completed - resuming scan...")
                                continue
                            else:
                                # If rotation fails, continue with delay
                                if DEBUG_MODE:
                                    print("Rotation failed - using normal delay")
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
                        print(f"Clicking stone - Similarity: {best_obj['similarity']:.3f}, Area: {best_obj['area']:.0f}")
                        print(f"Available stones: {len(objects)} (position: {center_x}, {center_y})")
                    else:
                        print(f"🎯 Clicking stone (similarity: {best_obj['similarity']:.2f})")
                    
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
                        elif completion_result == 'stuck':
                            print("🚫 Character stuck - triggering fallback!")
                            # Increment stuck counter and add current position to history
                            consecutive_stuck_attempts += 1
                            add_to_detection_history(detection_history, center_x, center_y, current_time, max_history_size)
                            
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
                            
                            # Always do rotation when stuck during completion monitoring
                            print("🔄 Rotating to find different stones...")
                            turn_success = turn_left_in_game("stuck", DEBUG_MODE)
                            
                            if turn_success:
                                # DON'T clear detection history - keep the stuck location in memory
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
