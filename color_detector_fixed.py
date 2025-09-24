import cv2
import numpy as np
from mss import mss
from time import time, sleep
import pyautogui
import threading

def analyze_template_colors(template):
    """Analyze the template to get color characteristics"""
    # Convert to different color spaces
    hsv = cv2.cvtColor(template, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(template, cv2.COLOR_BGR2LAB)
    
    # Get color ranges
    bgr_min = template.min(axis=(0,1))
    bgr_max = template.max(axis=(0,1))
    hsv_min = hsv.min(axis=(0,1))
    hsv_max = hsv.max(axis=(0,1))
    lab_min = lab.min(axis=(0,1))
    lab_max = lab.max(axis=(0,1))
    
    # Calculate mean and std for more flexible matching
    bgr_mean = template.mean(axis=(0,1))
    bgr_std = template.std(axis=(0,1))
    hsv_mean = hsv.mean(axis=(0,1))
    hsv_std = hsv.std(axis=(0,1))
    
    return {
        'bgr_range': (bgr_min, bgr_max),
        'hsv_range': (hsv_min, hsv_max),
        'lab_range': (lab_min, lab_max),
        'bgr_stats': (bgr_mean, bgr_std),
        'hsv_stats': (hsv_mean, hsv_std)
    }

def create_color_mask(frame, color_info, tolerance=30):
    """Create a mask based on color characteristics"""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    # Get HSV ranges with tolerance
    hsv_mean, hsv_std = color_info['hsv_stats']
    
    # Create flexible ranges based on mean and std
    lower_hsv = np.maximum(0, hsv_mean - hsv_std * tolerance / 100)
    upper_hsv = np.minimum(255, hsv_mean + hsv_std * tolerance / 100)
    
    # Create mask
    mask = cv2.inRange(hsv, lower_hsv.astype(np.uint8), upper_hsv.astype(np.uint8))
    
    return mask

def find_color_objects(mask, min_area=100, max_area=50000):
    """Find objects in the color mask"""
    # Find contours
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    objects = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if min_area < area < max_area:
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(contour)
            objects.append({
                'bbox': (x, y, w, h),
                'area': area,
                'center': (x + w//2, y + h//2)
            })
    
    return objects

def test_click(x, y):
    """Test click with detailed logging"""
    print(f"Testing click at ({x}, {y})")
    print(f"Current mouse position: {pyautogui.position()}")
    
    # Move mouse first
    pyautogui.moveTo(x, y, duration=0.1)
    print(f"Mouse moved to: {pyautogui.position()}")
    
    # Click
    pyautogui.click()
    print("Click command sent!")
    
    # Verify position after click
    sleep(0.1)
    print(f"Mouse position after click: {pyautogui.position()}")

def click_objects(objects):
    """Click on detected objects and wait 10 seconds"""
    print(f"Starting to click {len(objects)} objects...")
    
    for i, obj in enumerate(objects):
        center_x, center_y = obj['center']
        area = obj['area']
        
        print(f"\n--- Clicking object {i+1}/{len(objects)} ---")
        print(f"Position: ({center_x}, {center_y})")
        print(f"Area: {area}")
        
        try:
            test_click(center_x, center_y)
        except Exception as e:
            print(f"Error clicking: {e}")
        
        # Small delay between clicks
        if i < len(objects) - 1:
            sleep(0.5)
    
    print("\nWaiting 10 seconds before next detection cycle...")
    sleep(10)

def main():
    # Configuration
    template_path = "template.png"
    tolerance = 30  # Color tolerance percentage
    min_area = 100  # Minimum object area
    max_area = 50000  # Maximum object area
    click_delay = 10  # Seconds between detection cycles
    
    # Configure pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.1  # Small pause between pyautogui commands
    
    print("PyAutoGUI configuration:")
    print(f"FAILSAFE: {pyautogui.FAILSAFE}")
    print(f"PAUSE: {pyautogui.PAUSE}")
    
    # Load and analyze template
    try:
        template = cv2.imread(template_path, cv2.IMREAD_COLOR)
        if template is None:
            print(f"Error: Could not load template image {template_path}")
            return
    except Exception as e:
        print(f"Error loading template: {e}")
        return
    
    print(f"Template loaded: {template.shape[1]}x{template.shape[0]} pixels")
    
    # Analyze template colors
    color_info = analyze_template_colors(template)
    print("Template color analysis complete")
    print(f"HSV mean: {color_info['hsv_stats'][0]}")
    print(f"HSV std: {color_info['hsv_stats'][1]}")
    
    # Setup screen capture
    sct = mss()
    monitor = sct.monitors[1]
    print(f"Monitor resolution: {monitor['width']}x{monitor['height']}")
    
    print("Starting color-based detection... Press Ctrl+C to quit")
    print("Move mouse to top-left corner to stop (pyautogui failsafe)")
    
    last_click_time = 0
    detection_thread = None
    frame_count = 0
    
    try:
        while True:
            current_time = time()
            frame_count += 1
            
            # Capture screen
            frame = np.array(sct.grab(monitor))[:, :, :3]
            
            # Create color mask
            mask = create_color_mask(frame, color_info, tolerance)
            
            # Find objects
            objects = find_color_objects(mask, min_area, max_area)
            
            # Debug output every 50 frames
            if frame_count % 50 == 0:
                print(f"Frame {frame_count}: Found {len(objects)} objects (tolerance: {tolerance}%)")
                if len(objects) > 0:
                    areas = [obj['area'] for obj in objects]
                    print(f"  Object areas: {areas}")
                    print(f"  Time since last click: {current_time - last_click_time:.1f}s")
            
            # Click on objects if enough time has passed
            if (len(objects) > 0 and 
                current_time - last_click_time >= click_delay and 
                (detection_thread is None or not detection_thread.is_alive())):
                
                print(f"CLICKING! Found {len(objects)} objects")
                
                # Start clicking in a separate thread
                detection_thread = threading.Thread(
                    target=click_objects, 
                    args=(objects,)
                )
                detection_thread.daemon = True
                detection_thread.start()
                last_click_time = current_time
            
            # Small delay
            sleep(0.1)
            
    except KeyboardInterrupt:
        print("\nDetection stopped by user")
    except Exception as e:
        print(f"Error: {e}")
    
    print("Script ended")

if __name__ == "__main__":
    main() 