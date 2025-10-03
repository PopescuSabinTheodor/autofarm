#!/usr/bin/env python3
"""
Hybrid Stone Detection: Combines color detection + template matching for better accuracy
"""

import cv2
import numpy as np
import os
import glob

class HybridStoneDetector:
    def __init__(self, stone_dataset_dir="stone_dataset", debug_mode=False):
        self.debug_mode = debug_mode
        self.stone_templates = []
        self.stone_color_ranges = []
        self.load_stone_data(stone_dataset_dir)
        
    def load_stone_data(self, stone_dataset_dir):
        """Load stone templates and analyze their colors"""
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
            
        print(f"🔍 Loading {len(stone_images)} stone templates for hybrid detection...")
        
        all_stone_colors = []
        
        for img_path in stone_images:
            try:
                # Load image
                stone_img = cv2.imread(img_path)
                if stone_img is None:
                    continue
                    
                # Store template for matching
                stone_gray = cv2.cvtColor(stone_img, cv2.COLOR_BGR2GRAY)
                self.stone_templates.append({
                    'image': stone_gray,
                    'color_image': stone_img,
                    'filename': os.path.basename(img_path)
                })
                
                # Analyze colors
                stone_hsv = cv2.cvtColor(stone_img, cv2.COLOR_BGR2HSV)
                h, w = stone_hsv.shape[:2]
                
                # Sample colors from this stone
                stone_colors = []
                for y in range(h):
                    for x in range(w):
                        hsv_color = stone_hsv[y, x]
                        if 30 < hsv_color[2] < 220 and hsv_color[1] > 20:  # Filter shadows/highlights
                            stone_colors.append(hsv_color)
                            all_stone_colors.append(hsv_color)
                
                if self.debug_mode:
                    print(f"  ✅ {os.path.basename(img_path)}: {len(stone_colors)} colors")
                    
            except Exception as e:
                if self.debug_mode:
                    print(f"  ❌ Error processing {img_path}: {e}")
                continue
        
        # Calculate optimal HSV range from all stones
        if len(all_stone_colors) > 0:
            colors_array = np.array(all_stone_colors)
            
            # Use percentiles for robust range estimation
            h_p05, h_p95 = np.percentile(colors_array[:, 0], [5, 95])
            s_p05, s_p95 = np.percentile(colors_array[:, 1], [5, 95])
            v_p05, v_p95 = np.percentile(colors_array[:, 2], [5, 95])
            
            # Add padding
            h_padding = max(5, (h_p95 - h_p05) * 0.15)
            s_padding = max(15, (s_p95 - s_p05) * 0.15)  
            v_padding = max(20, (v_p95 - v_p05) * 0.15)
            
            self.lower_stone = np.array([
                max(0, int(h_p05 - h_padding)),
                max(0, int(s_p05 - s_padding)),
                max(0, int(v_p05 - v_padding))
            ])
            
            self.upper_stone = np.array([
                min(179, int(h_p95 + h_padding)),
                min(255, int(s_p95 + s_padding)),
                min(255, int(v_p95 + v_padding))
            ])
            
            if self.debug_mode:
                print(f"📊 Optimal stone HSV range:")
                print(f"  Lower: {self.lower_stone}")
                print(f"  Upper: {self.upper_stone}")
        else:
            # Fallback HSV ranges if no valid colors found
            self.lower_stone = np.array([140, 40, 50])
            self.upper_stone = np.array([170, 255, 200])
            if self.debug_mode:
                print("⚠️ Using fallback HSV ranges (no valid colors found)")
        
        print(f"✅ Loaded {len(self.stone_templates)} stone templates for hybrid detection")
    
    def detect_stones(self, frame, min_template_score=0.3, min_area=200, max_area=20000):
        """Detect stones using hybrid color + template matching approach"""
        if len(self.stone_templates) == 0:
            return []
        
        # Validate input frame
        if frame is None or not isinstance(frame, np.ndarray):
            if self.debug_mode:
                print(f"  ❌ Invalid frame: type={type(frame)}")
            return []
        
        if len(frame.shape) != 3 or frame.shape[2] != 3:
            if self.debug_mode:
                print(f"  ❌ Invalid frame shape: {frame.shape}")
            return []
        
        # Step 1: Color-based region detection
        color_regions = self.find_color_regions(frame, min_area, max_area)
        
        if len(color_regions) == 0:
            if self.debug_mode:
                print("  No color regions found")
            return []
        
        if self.debug_mode:
            print(f"  Found {len(color_regions)} color regions")
        
        # Step 2: Template matching within color regions
        detections = []
        
        for region in color_regions:
            best_match = self.match_templates_in_region(frame, region, min_template_score)
            if best_match:
                detections.append(best_match)
        
        # Step 3: Non-maximum suppression
        detections = self.non_max_suppression(detections)
        
        if self.debug_mode:
            print(f"  Final detections after NMS: {len(detections)}")
        
        return detections
    
    def find_color_regions(self, frame, min_area, max_area):
        """Find regions that match stone colors"""
        try:
            frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        except Exception as e:
            if self.debug_mode:
                print(f"  ❌ Error converting frame to HSV: {e}")
                print(f"  Frame type: {type(frame)}, shape: {frame.shape if hasattr(frame, 'shape') else 'No shape'}")
            return []
        
        # Check if HSV ranges are initialized
        if not hasattr(self, 'lower_stone') or not hasattr(self, 'upper_stone'):
            if self.debug_mode:
                print("  ❌ HSV ranges not initialized")
            return []
        
        # Create color mask
        try:
            mask = cv2.inRange(frame_hsv, self.lower_stone, self.upper_stone)
        except Exception as e:
            if self.debug_mode:
                print(f"  ❌ Error creating color mask: {e}")
                print(f"  Lower: {self.lower_stone}, Upper: {self.upper_stone}")
            return []
        
        # Clean up mask
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        regions = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if min_area <= area <= max_area:
                x, y, w, h = cv2.boundingRect(contour)
                
                # Expand bounding box slightly for better template matching
                expand = 10
                x = max(0, x - expand)
                y = max(0, y - expand)
                w = min(frame.shape[1] - x, w + 2 * expand)
                h = min(frame.shape[0] - y, h + 2 * expand)
                
                regions.append({
                    'bbox': (x, y, w, h),
                    'area': area,
                    'contour': contour
                })
        
        return regions
    
    def match_templates_in_region(self, frame, region, min_score):
        """Match templates within a specific region"""
        x, y, w, h = region['bbox']
        
        # Extract region
        region_img = frame[y:y+h, x:x+w]
        
        # Validate region
        if region_img.size == 0 or len(region_img.shape) != 3:
            return None
            
        try:
            region_gray = cv2.cvtColor(region_img, cv2.COLOR_BGR2GRAY)
        except Exception as e:
            if self.debug_mode:
                print(f"  ❌ Error converting region to grayscale: {e}")
            return None
        
        best_match = None
        best_score = 0
        
        # Try each template at multiple scales
        scales = [0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3]  # Scale variations for 3D perspective
        
        for template_data in self.stone_templates:
            template = template_data['image']
            
            for scale in scales:
                # Resize template
                new_w = int(template.shape[1] * scale)
                new_h = int(template.shape[0] * scale)
                
                if new_w > w or new_h > h or new_w < 20 or new_h < 20:
                    continue  # Skip if template doesn't fit or is too small
                
                scaled_template = cv2.resize(template, (new_w, new_h))
                
                # Template matching
                result = cv2.matchTemplate(region_gray, scaled_template, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, max_loc = cv2.minMaxLoc(result)
                
                if max_val > best_score:
                    best_score = max_val
                    
                    # Calculate absolute coordinates
                    match_x = x + max_loc[0] + new_w // 2
                    match_y = y + max_loc[1] + new_h // 2
                    
                    best_match = {
                        'center': (match_x, match_y),
                        'bbox': (x + max_loc[0], y + max_loc[1], new_w, new_h),
                        'confidence': max_val,
                        'template': template_data['filename'],
                        'scale': scale,
                        'region_area': region['area'],
                        'method': 'Hybrid'
                    }
        
        # Return match if it meets minimum score
        if best_match and best_match['confidence'] >= min_score:
            return best_match
        
        return None
    
    def non_max_suppression(self, detections, overlap_threshold=0.3):
        """Remove overlapping detections"""
        if len(detections) == 0:
            return []
        
        # Sort by confidence
        detections = sorted(detections, key=lambda x: x['confidence'], reverse=True)
        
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
        """Draw detections for debugging"""
        result = frame.copy()
        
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

def test_hybrid_detector():
    """Test the hybrid detector"""
    from mss import mss
    
    detector = HybridStoneDetector(debug_mode=True)
    
    if len(detector.stone_templates) == 0:
        print("❌ No templates loaded")
        return
    
    sct = mss()
    monitor = sct.monitors[1]
    
    print("🎮 Testing hybrid detection...")
    
    # Single test
    frame_bgra = np.array(sct.grab(monitor))
    frame = frame_bgra[:, :, :3]
    
    detections = detector.detect_stones(frame)
    
    if len(detections) > 0:
        result_frame = detector.draw_detections(frame, detections)
        debug_folder = "debug"
        if not os.path.exists(debug_folder):
            os.makedirs(debug_folder)
        cv2.imwrite(os.path.join(debug_folder, 'debug_hybrid_detection.png'), result_frame)
        
        print(f"🎯 Found {len(detections)} stones:")
        for i, det in enumerate(detections):
            print(f"  Stone {i+1}: confidence={det['confidence']:.3f}, center={det['center']}, template={det['template']}")
    else:
        print("❌ No stones detected")

if __name__ == "__main__":
    test_hybrid_detector()
