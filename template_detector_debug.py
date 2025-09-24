import cv2
import numpy as np
from mss import mss
from time import time, sleep
import pyautogui
import threading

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

def click_detections(detections):
    """Click on all detections and wait 10 seconds"""
    for i, (x, y, w, h, score) in enumerate(detections):
        center_x = x + w // 2
        center_y = y + h // 2
        
        print(f"Clicking detection {i+1}/{len(detections)} at ({center_x}, {center_y}) - Score: {score:.2f}")
        pyautogui.click(center_x, center_y)
        
        # Small delay between clicks on the same frame
        if i < len(detections) - 1:
            sleep(0.1)
    
    print("Waiting 10 seconds before next detection cycle...")
    sleep(10)

def main():
    # Configuration
    template_path = "template.png"
    threshold = 0.3  # Much lower threshold for debugging
    iou_threshold = 0.4  # Non-max suppression threshold
    click_delay = 10  # Seconds to wait between detection cycles
    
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
    
    # Get template dimensions
    h, w = template.shape[:2]
    print(f"Template loaded: {w}x{h} pixels")
    
    # Setup screen capture
    sct = mss()
    monitor = sct.monitors[1]  # Primary monitor
    print(f"Monitor resolution: {monitor['width']}x{monitor['height']}")
    
    print("Starting detection... Press Ctrl+C to quit")
    print("Move mouse to top-left corner to stop (pyautogui failsafe)")
    print("Note: This will click on all detections and wait 10 seconds between cycles")
    
    last_click_time = 0
    detection_thread = None
    frame_count = 0
    
    try:
        while True:
            current_time = time()
            frame_count += 1
            
            # Capture screen
            frame = np.array(sct.grab(monitor))[:, :, :3]  # Convert BGRA to BGR
            
            # Template matching
            result = cv2.matchTemplate(frame, template, cv2.TM_CCOEFF_NORMED)
            
            # Debug: Show max score every 25 frames
            if frame_count % 25 == 0:
                max_score = np.max(result)
                min_score = np.min(result)
                print(f"Frame {frame_count}: Max score: {max_score:.3f}, Min score: {min_score:.3f}, Threshold: {threshold}")
            
            # Find matches above threshold
            y_coords, x_coords = np.where(result >= threshold)
            
            # Create bounding boxes and scores
            boxes, scores = [], []
            for y, x in zip(y_coords, x_coords):
                boxes.append([x, y, x + w, y + h])
                scores.append(float(result[y, x]))
            
            # Apply non-maximum suppression
            keep_indices = non_max_suppression(boxes, scores, iou_threshold)
            
            # Debug output every 25 frames
            if frame_count % 25 == 0:
                print(f"Frame {frame_count}: Found {len(keep_indices)} detections (threshold: {threshold})")
                if len(keep_indices) > 0:
                    print(f"  Best score: {max(scores):.3f}")
                    print(f"  Time since last click: {current_time - last_click_time:.1f}s")
                    print(f"  Thread alive: {detection_thread.is_alive() if detection_thread else 'None'}")
            
            # Click on all detections if enough time has passed and no click is in progress
            if (len(keep_indices) > 0 and 
                current_time - last_click_time >= click_delay and 
                (detection_thread is None or not detection_thread.is_alive())):
                
                print(f"CLICKING! Found {len(keep_indices)} detections")
                # Prepare detection data for clicking
                detections = []
                for i in keep_indices:
                    x1, y1, x2, y2 = boxes[i]
                    detections.append((x1, y1, x2-x1, y2-y1, scores[i]))
                
                # Start clicking in a separate thread to avoid blocking the detection
                detection_thread = threading.Thread(
                    target=click_detections, 
                    args=(detections,)
                )
                detection_thread.daemon = True
                detection_thread.start()
                last_click_time = current_time
            
            # Small delay to prevent excessive CPU usage
            sleep(0.1)
            
    except KeyboardInterrupt:
        print("\nDetection stopped by user")
    except Exception as e:
        print(f"Error: {e}")
    
    print("Script ended")

if __name__ == "__main__":
    main() 