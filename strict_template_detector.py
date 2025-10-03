#!/usr/bin/env python3
"""
Strict Template Detection: High-precision template matching with multiple validation layers
"""

import cv2
import numpy as np
import os
import glob

class StrictTemplateDetector:
    def __init__(self, stone_dataset_dir="stone_dataset", debug_mode=False):
        self.debug_mode = debug_mode
        self.stone_templates = []
        self.load_stone_templates(stone_dataset_dir)
        
    def load_stone_templates(self, stone_dataset_dir):
        """Load stone templates with multiple scales and rotations"""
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
            
        print(f"🔍 Loading {len(stone_images)} stone templates for strict detection...")
        
        for img_path in stone_images:
            try:
                # Load image
                stone_img = cv2.imread(img_path)
                if stone_img is None:
                    continue
                    
                # Convert to grayscale
                stone_gray = cv2.cvtColor(stone_img, cv2.COLOR_BGR2GRAY)
                
                # Create multiple scales (for 3D perspective)
                scales = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
                
                # Create slight rotations (for camera angle variations)
                rotations = [-5, 0, 5]  # Small rotations for camera angle tolerance
                
                template_count = 0
                for scale in scales:
                    for rotation in rotations:
                        # Scale template
                        if scale != 1.0:
                            new_w = max(15, int(stone_gray.shape[1] * scale))
                            new_h = max(15, int(stone_gray.shape[0] * scale))
                            scaled_template = cv2.resize(stone_gray, (new_w, new_h))
                        else:
                            scaled_template = stone_gray.copy()
                        
                        # Rotate template
                        if rotation != 0:
                            h, w = scaled_template.shape
                            center = (w // 2, h // 2)
                            rotation_matrix = cv2.getRotationMatrix2D(center, rotation, 1.0)
                            rotated_template = cv2.warpAffine(scaled_template, rotation_matrix, (w, h))
                        else:
                            rotated_template = scaled_template
                        
                        # Skip if template is too small
                        if rotated_template.shape[0] < 15 or rotated_template.shape[1] < 15:
                            continue
                        
                        self.stone_templates.append({
                            'template': rotated_template,
                            'scale': scale,
                            'rotation': rotation,
                            'original_size': stone_gray.shape,
                            'filename': os.path.basename(img_path)
                        })
                        template_count += 1
                
                if self.debug_mode:
                    print(f"  ✅ {os.path.basename(img_path)}: {template_count} variations loaded")
                    
            except Exception as e:
                if self.debug_mode:
                    print(f"  ❌ Error processing {img_path}: {e}")
                continue
        
        print(f"✅ Loaded {len(self.stone_templates)} template variations for strict detection")
    
    def detect_stones(self, frame, strict_threshold=0.3, very_strict_threshold=0.5, max_detections=5):
        """
        Detect stones using very strict template matching
        
        Args:
            frame: Input frame
            strict_threshold: Minimum template matching score (high for accuracy)
            very_strict_threshold: Threshold for "very confident" detections
            max_detections: Maximum number of detections to return
        """
        if len(self.stone_templates) == 0:
            return []
        
        # Convert to grayscale
        frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        if self.debug_mode:
            print(f"🎯 Strict detection with threshold {strict_threshold} (very strict: {very_strict_threshold})")
        
        # Find all matches
        all_matches = []
        
        for template_data in self.stone_templates:
            template = template_data['template']
            
            if (template.shape[0] > frame_gray.shape[0] or 
                template.shape[1] > frame_gray.shape[1]):
                continue  # Template too big for frame
            
            # Template matching
            result = cv2.matchTemplate(frame_gray, template, cv2.TM_CCOEFF_NORMED)
            
            # Find all matches above strict threshold
            locations = np.where(result >= strict_threshold)
            
            for pt in zip(*locations[::-1]):  # Switch x,y coordinates
                match_x = pt[0] + template.shape[1] // 2  # Center of template
                match_y = pt[1] + template.shape[0] // 2
                confidence = result[pt[1], pt[0]]
                
                # Additional validation for very high confidence matches
                is_very_confident = confidence >= very_strict_threshold
                
                all_matches.append({
                    'center': (match_x, match_y),
                    'bbox': (pt[0], pt[1], template.shape[1], template.shape[0]),
                    'confidence': confidence,
                    'template': template_data['filename'],
                    'scale': template_data['scale'],
                    'rotation': template_data['rotation'],
                    'very_confident': is_very_confident,
                    'method': 'Strict'
                })
        
        if self.debug_mode:
            print(f"  Found {len(all_matches)} matches above threshold {strict_threshold}")
        
        # Sort by confidence (best first)
        all_matches.sort(key=lambda x: x['confidence'], reverse=True)
        
        # Apply aggressive non-maximum suppression
        final_detections = self.aggressive_nms(all_matches, overlap_threshold=0.2)
        
        # Prefer very confident detections
        very_confident = [d for d in final_detections if d['very_confident']]
        if len(very_confident) > 0:
            final_detections = very_confident + [d for d in final_detections if not d['very_confident']]
        
        # Limit to max detections
        final_detections = final_detections[:max_detections]
        
        if self.debug_mode:
            print(f"  Final detections after aggressive NMS: {len(final_detections)}")
            very_conf_count = len([d for d in final_detections if d['very_confident']])
            print(f"  Very confident detections: {very_conf_count}")
        
        return final_detections
    
    def aggressive_nms(self, detections, overlap_threshold=0.2):
        """Very aggressive non-maximum suppression"""
        if len(detections) == 0:
            return []
        
        keep = []
        for detection in detections:
            should_keep = True
            
            for kept in keep:
                overlap = self.calculate_overlap(detection['bbox'], kept['bbox'])
                
                # Much stricter overlap threshold
                if overlap > overlap_threshold:
                    # Keep the one with higher confidence
                    if detection['confidence'] <= kept['confidence']:
                        should_keep = False
                        break
                    else:
                        # Remove the lower confidence one
                        keep.remove(kept)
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
        """Draw detections with confidence indicators"""
        result = frame.copy()
        
        for i, detection in enumerate(detections):
            center = detection['center']
            bbox = detection['bbox']
            confidence = detection['confidence']
            very_confident = detection['very_confident']
            
            # Color coding: Green for very confident, Yellow for confident
            color = (0, 255, 0) if very_confident else (0, 255, 255)
            
            # Draw bounding box
            x, y, w, h = bbox
            cv2.rectangle(result, (x, y), (x + w, y + h), color, 2)
            
            # Draw center
            cv2.circle(result, center, 5, (0, 0, 255), -1)
            
            # Draw confidence and info
            confidence_text = f"Stone {i+1}: {confidence:.3f}"
            if very_confident:
                confidence_text += " ⭐"
            
            cv2.putText(result, confidence_text, (x, y - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Draw scale and rotation info
            info_text = f"s:{detection['scale']:.1f}x r:{detection['rotation']}°"
            cv2.putText(result, info_text, (x, y + h + 15), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
        
        return result

def test_strict_detector():
    """Test the strict detector"""
    from mss import mss
    
    detector = StrictTemplateDetector(debug_mode=True)
    
    if len(detector.stone_templates) == 0:
        print("❌ No templates loaded")
        return
    
    sct = mss()
    monitor = sct.monitors[1]
    
    print("🎮 Testing strict detection...")
    
    # Single test
    frame_bgra = np.array(sct.grab(monitor))
    frame = frame_bgra[:, :, :3]
    
    detections = detector.detect_stones(frame, strict_threshold=0.6, very_strict_threshold=0.75)
    
    if len(detections) > 0:
        result_frame = detector.draw_detections(frame, detections)
        
        debug_folder = "debug"
        if not os.path.exists(debug_folder):
            os.makedirs(debug_folder)
        cv2.imwrite(os.path.join(debug_folder, 'debug_strict_detection.png'), result_frame)
        
        print(f"🎯 Found {len(detections)} stones with strict detection:")
        for i, det in enumerate(detections):
            conf_marker = "⭐" if det['very_confident'] else ""
            print(f"  Stone {i+1}: confidence={det['confidence']:.3f}{conf_marker}, center={det['center']}, template={det['template']}")
    else:
        print("❌ No stones detected with strict thresholds")

if __name__ == "__main__":
    test_strict_detector()
