#!/usr/bin/env python3
"""
Ground-Level Stone Detection: Only looks in the bottom portion of screen where stones actually are
"""

import cv2
import numpy as np
import os
import glob

class GroundStoneDetector:
    def __init__(self, stone_dataset_dir="stone_dataset", debug_mode=False):
        self.debug_mode = debug_mode
        self.stone_templates = []
        self.load_stone_templates(stone_dataset_dir)
        
    def load_stone_templates(self, stone_dataset_dir):
        """Load stone templates for multi-scale template matching"""
        if not os.path.exists(stone_dataset_dir):
            print(f"❌ Stone dataset directory '{stone_dataset_dir}' not found")
            return
            
        # Find all stone images
        image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp']
        stone_images = []
        
        for ext in image_extensions:
            stone_images.extend(glob.glob(os.path.join(stone_dataset_dir, ext)))
            
        if len(stone_images) == 0:
            print(f"❌ No stone images found in '{stone_dataset_dir}'")
            return
            
        print(f"🔍 Loading {len(stone_images)} stone templates for ground detection...")
        
        for img_path in stone_images:
            try:
                # Load image
                stone_img = cv2.imread(img_path)
                if stone_img is None:
                    continue
                    
                # Convert to grayscale for template matching
                stone_gray = cv2.cvtColor(stone_img, cv2.COLOR_BGR2GRAY)
                
                # Store multiple scales of each template
                scales = [0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4]
                for scale in scales:
                    if scale == 1.0:
                        scaled_template = stone_gray
                    else:
                        new_w = max(20, int(stone_gray.shape[1] * scale))
                        new_h = max(20, int(stone_gray.shape[0] * scale))
                        scaled_template = cv2.resize(stone_gray, (new_w, new_h))
                    
                    self.stone_templates.append({
                        'template': scaled_template,
                        'scale': scale,
                        'original_size': stone_gray.shape,
                        'filename': os.path.basename(img_path)
                    })
                
                if self.debug_mode:
                    print(f"  ✅ {os.path.basename(img_path)}: {len(scales)} scales loaded")
                    
            except Exception as e:
                if self.debug_mode:
                    print(f"  ❌ Error processing {img_path}: {e}")
                continue
        
        print(f"✅ Loaded {len(self.stone_templates)} template variations for ground detection")
    
    def detect_stones(self, frame, ground_ratio=0.4, template_threshold=0.5, max_detections=10):
        """
        Detect stones only in the ground area (bottom portion of screen)
        
        Args:
            frame: Input frame
            ground_ratio: What fraction of screen bottom to search (0.4 = bottom 40%)
            template_threshold: Minimum template matching score
            max_detections: Maximum number of detections to return
        """
        if len(self.stone_templates) == 0:
            return []
        
        # Convert to grayscale
        frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        frame_h, frame_w = frame_gray.shape
        
        # Define ground area (bottom portion of screen only)
        ground_start_y = int(frame_h * (1 - ground_ratio))  # Start at 60% down the screen
        ground_area = frame_gray[ground_start_y:frame_h, :]  # Bottom 40% of screen
        
        if self.debug_mode:
            print(f"🌍 Ground detection area: {ground_area.shape[1]}x{ground_area.shape[0]} (bottom {ground_ratio*100:.0f}% of screen)")
        
        # Find all matches in ground area
        all_matches = []
        
        for template_data in self.stone_templates:
            template = template_data['template']
            
            if template.shape[0] > ground_area.shape[0] or template.shape[1] > ground_area.shape[1]:
                continue  # Template too big for ground area
            
            # Template matching in ground area only
            result = cv2.matchTemplate(ground_area, template, cv2.TM_CCOEFF_NORMED)
            
            # Find all matches above threshold
            locations = np.where(result >= template_threshold)
            
            for pt in zip(*locations[::-1]):  # Switch x,y coordinates
                match_x = pt[0] + template.shape[1] // 2  # Center of template
                match_y = ground_start_y + pt[1] + template.shape[0] // 2  # Adjust for ground offset
                confidence = result[pt[1], pt[0]]
                
                all_matches.append({
                    'center': (match_x, match_y),
                    'bbox': (pt[0], ground_start_y + pt[1], template.shape[1], template.shape[0]),
                    'confidence': confidence,
                    'template': template_data['filename'],
                    'scale': template_data['scale'],
                    'method': 'Ground'
                })
        
        if self.debug_mode:
            print(f"  Found {len(all_matches)} raw matches above threshold {template_threshold}")
        
        # Sort by confidence (best first)
        all_matches.sort(key=lambda x: x['confidence'], reverse=True)
        
        # Apply non-maximum suppression
        final_detections = self.non_max_suppression(all_matches[:max_detections*3], overlap_threshold=0.3)
        
        # Limit to max detections
        final_detections = final_detections[:max_detections]
        
        if self.debug_mode:
            print(f"  Final detections after NMS: {len(final_detections)}")
        
        return final_detections
    
    def non_max_suppression(self, detections, overlap_threshold=0.3):
        """Remove overlapping detections"""
        if len(detections) == 0:
            return []
        
        keep = []
        for detection in detections:
            should_keep = True
            
            for kept in keep:
                overlap = self.calculate_overlap(detection['bbox'], kept['bbox'])
                if overlap > overlap_threshold:
                    should_keep = False
                    break
            
            if should_keep:
                keep.append(detection)
        
        return keep
    
    def calculate_overlap(self, bbox1, bbox2):
        """Calculate overlap between two bounding boxes"""
        x1, y1, w1, h1 = bbox1
        x2, y2, w2, h2 = bbox2
        
        x_left = max(x1, x2)
        y_top = max(y1, y2)
        x_right = min(x1 + w1, x2 + w2)
        y_bottom = min(y1 + h1, y2 + h2)
        
        if x_right < x_left or y_bottom < y_top:
            return 0.0
        
        intersection = (x_right - x_left) * (y_bottom - y_top)
        area1 = w1 * h1
        area2 = w2 * h2
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def draw_detections(self, frame, detections):
        """Draw detections and ground area for debugging"""
        result = frame.copy()
        frame_h = frame.shape[0]
        
        # Draw ground area boundary
        ground_start_y = int(frame_h * 0.6)  # 40% ground area
        cv2.line(result, (0, ground_start_y), (frame.shape[1], ground_start_y), (255, 255, 0), 3)
        cv2.putText(result, "GROUND DETECTION AREA", (10, ground_start_y - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
        
        # Draw detections
        for i, detection in enumerate(detections):
            center = detection['center']
            bbox = detection['bbox']
            confidence = detection['confidence']
            
            # Draw bounding box
            x, y, w, h = bbox
            cv2.rectangle(result, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Draw center
            cv2.circle(result, center, 5, (0, 0, 255), -1)
            
            # Draw info
            text = f"Stone {i+1}: {confidence:.3f}"
            cv2.putText(result, text, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        return result

def test_ground_detector():
    """Test the ground detector"""
    from mss import mss
    
    detector = GroundStoneDetector(debug_mode=True)
    
    if len(detector.stone_templates) == 0:
        print("❌ No templates loaded")
        return
    
    sct = mss()
    monitor = sct.monitors[1]
    
    print("🎮 Testing ground detection...")
    
    # Single test
    frame_bgra = np.array(sct.grab(monitor))
    frame = frame_bgra[:, :, :3]
    
    detections = detector.detect_stones(frame, template_threshold=0.4)
    
    if len(detections) > 0:
        result_frame = detector.draw_detections(frame, detections)
        
        debug_folder = "debug"
        if not os.path.exists(debug_folder):
            os.makedirs(debug_folder)
        cv2.imwrite(os.path.join(debug_folder, 'debug_ground_detection.png'), result_frame)
        
        print(f"🎯 Found {len(detections)} stones in ground area:")
        for i, det in enumerate(detections):
            print(f"  Stone {i+1}: confidence={det['confidence']:.3f}, center={det['center']}, template={det['template']}")
    else:
        print("❌ No stones detected in ground area")

if __name__ == "__main__":
    test_ground_detector()
