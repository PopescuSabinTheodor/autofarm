#!/usr/bin/env python3
"""
ORB Feature-based Stone Detection
Much more robust than color-based methods for 3D games
"""

import cv2
import numpy as np
import os
import glob
from mss import mss

class ORBStoneDetector:
    def __init__(self, stone_dataset_dir="stone_dataset", debug_mode=False):
        self.debug_mode = debug_mode
        self.orb = cv2.ORB_create(nfeatures=1000)  # Create ORB detector
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)  # Brute force matcher
        
        # Load and process stone templates
        self.stone_templates = []
        self.load_stone_templates(stone_dataset_dir)
        
    def load_stone_templates(self, stone_dataset_dir):
        """Load stone templates and extract ORB features"""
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
            
        print(f"🔍 Loading {len(stone_images)} stone templates for ORB feature extraction...")
        
        for img_path in stone_images:
            try:
                # Load image
                stone_img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
                if stone_img is None:
                    continue
                    
                # Extract ORB features
                keypoints, descriptors = self.orb.detectAndCompute(stone_img, None)
                
                if descriptors is not None and len(keypoints) > 10:  # Need minimum features
                    template_data = {
                        'image': stone_img,
                        'keypoints': keypoints,
                        'descriptors': descriptors,
                        'filename': os.path.basename(img_path)
                    }
                    self.stone_templates.append(template_data)
                    
                    if self.debug_mode:
                        print(f"  ✅ {os.path.basename(img_path)}: {len(keypoints)} keypoints")
                        
                        # Save debug image showing keypoints
                        import os
                        debug_folder = "debug"
                        if not os.path.exists(debug_folder):
                            os.makedirs(debug_folder)
                        debug_img = cv2.drawKeypoints(stone_img, keypoints, None, color=(0,255,0))
                        debug_path = os.path.join(debug_folder, f"debug_orb_template_{len(self.stone_templates)}.png")
                        cv2.imwrite(debug_path, debug_img)
                else:
                    if self.debug_mode:
                        print(f"  ⚠️ {os.path.basename(img_path)}: insufficient features ({len(keypoints) if keypoints else 0})")
                        
            except Exception as e:
                if self.debug_mode:
                    print(f"  ❌ Error processing {img_path}: {e}")
                continue
                
        print(f"✅ Loaded {len(self.stone_templates)} stone templates with ORB features")
        
    def detect_stones(self, frame, min_matches=15, match_ratio=0.7):
        """Detect stones in frame using ORB feature matching"""
        if len(self.stone_templates) == 0:
            return []
            
        # Convert frame to grayscale for ORB
        frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Extract ORB features from frame
        frame_kp, frame_desc = self.orb.detectAndCompute(frame_gray, None)
        
        if frame_desc is None:
            if self.debug_mode:
                print("  ⚠️ No features found in frame")
            return []
            
        detections = []
        
        # Match against each stone template
        for template_idx, template in enumerate(self.stone_templates):
            try:
                # Match features
                matches = self.matcher.match(template['descriptors'], frame_desc)
                
                # Filter matches by distance (Lowe's ratio test adapted for BFMatcher)
                good_matches = []
                matches = sorted(matches, key=lambda x: x.distance)
                
                # Take only the best matches (top X% based on distance)
                if len(matches) > 0:
                    distance_threshold = matches[0].distance * 2.0  # Allow up to 2x the best distance
                    good_matches = [m for m in matches if m.distance <= distance_threshold]
                
                if len(good_matches) >= min_matches:
                    # Extract matched keypoints
                    template_pts = np.float32([template['keypoints'][m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
                    frame_pts = np.float32([frame_kp[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)
                    
                    # Find homography using RANSAC
                    homography, mask = cv2.findHomography(template_pts, frame_pts, cv2.RANSAC, 5.0)
                    
                    if homography is not None:
                        # Get template dimensions
                        h, w = template['image'].shape
                        template_corners = np.float32([[0,0], [w,0], [w,h], [0,h]]).reshape(-1, 1, 2)
                        
                        # Transform template corners to frame coordinates
                        frame_corners = cv2.perspectiveTransform(template_corners, homography)
                        
                        # Calculate detection center and size
                        center_x = int(np.mean(frame_corners[:, 0, 0]))
                        center_y = int(np.mean(frame_corners[:, 0, 1]))
                        
                        # Calculate bounding box
                        x_coords = frame_corners[:, 0, 0]
                        y_coords = frame_corners[:, 0, 1]
                        bbox_x = int(np.min(x_coords))
                        bbox_y = int(np.min(y_coords))
                        bbox_w = int(np.max(x_coords) - np.min(x_coords))
                        bbox_h = int(np.max(y_coords) - np.min(y_coords))
                        
                        # Calculate confidence based on number of inlier matches and match quality
                        inliers = np.sum(mask)
                        
                        # Base confidence on inliers (more robust)
                        inlier_confidence = min(1.0, inliers / 30.0)  # Lower denominator for higher scores
                        
                        # Bonus for having many good matches
                        match_bonus = min(0.3, len(good_matches) / 100.0)
                        
                        # Final confidence combines both factors
                        confidence = min(1.0, inlier_confidence + match_bonus)
                        
                        detection = {
                            'center': (center_x, center_y),
                            'bbox': (bbox_x, bbox_y, bbox_w, bbox_h),
                            'confidence': confidence,
                            'matches': len(good_matches),
                            'inliers': inliers,
                            'template': template['filename'],
                            'corners': frame_corners,
                            'method': 'ORB'
                        }
                        
                        detections.append(detection)
                        
                        if self.debug_mode:
                            print(f"  🎯 Match with {template['filename']}: {len(good_matches)} matches, {inliers} inliers, confidence={confidence:.3f}")
                            
            except Exception as e:
                if self.debug_mode:
                    print(f"  ❌ Error matching template {template_idx}: {e}")
                continue
        
        # Remove overlapping detections (Non-Maximum Suppression)
        detections = self.non_max_suppression(detections)
        
        if self.debug_mode and len(detections) > 0:
            print(f"🎯 Found {len(detections)} stone detections after NMS")
            
        return detections
    
    def non_max_suppression(self, detections, overlap_threshold=0.3):
        """Remove overlapping detections"""
        if len(detections) == 0:
            return []
            
        # Sort by confidence (highest first)
        detections = sorted(detections, key=lambda x: x['confidence'], reverse=True)
        
        keep = []
        
        for i, detection in enumerate(detections):
            should_keep = True
            
            for kept_detection in keep:
                # Calculate overlap
                overlap = self.calculate_overlap(detection['bbox'], kept_detection['bbox'])
                if overlap > overlap_threshold:
                    should_keep = False
                    break
                    
            if should_keep:
                keep.append(detection)
                
        return keep
    
    def calculate_overlap(self, bbox1, bbox2):
        """Calculate overlap ratio between two bounding boxes"""
        x1, y1, w1, h1 = bbox1
        x2, y2, w2, h2 = bbox2
        
        # Calculate intersection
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
        """Draw detection results on frame for debugging"""
        result_frame = frame.copy()
        
        for i, detection in enumerate(detections):
            center = detection['center']
            bbox = detection['bbox']
            confidence = detection['confidence']
            corners = detection['corners']
            
            # Draw bounding box
            x, y, w, h = bbox
            cv2.rectangle(result_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Draw center point
            cv2.circle(result_frame, center, 5, (0, 0, 255), -1)
            
            # Draw transformed template outline
            corners_int = np.int32(corners).reshape(-1, 2)
            cv2.polylines(result_frame, [corners_int], True, (255, 0, 0), 2)
            
            # Draw confidence text
            text = f"Stone {i+1}: {confidence:.2f}"
            cv2.putText(result_frame, text, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
        return result_frame

def test_orb_detector():
    """Test the ORB stone detector"""
    detector = ORBStoneDetector(debug_mode=True)
    
    if len(detector.stone_templates) == 0:
        print("❌ No stone templates loaded. Make sure stone_dataset directory has images.")
        return
        
    # Test with screen capture
    sct = mss()
    monitor = sct.monitors[1]  # Primary monitor
    
    print("\n🎮 Testing ORB detection on live screen...")
    print("Press 'q' in the detection window to quit")
    
    while True:
        # Capture screen
        frame_bgra = np.array(sct.grab(monitor))
        frame = frame_bgra[:, :, :3]  # BGR
        
        # Detect stones
        detections = detector.detect_stones(frame)
        
        # Draw results
        result_frame = detector.draw_detections(frame, detections)
        
        # Resize for display (if screen is large)
        h, w = result_frame.shape[:2]
        if w > 1920:
            scale = 1920 / w
            new_w, new_h = int(w * scale), int(h * scale)
            result_frame = cv2.resize(result_frame, (new_w, new_h))
        
        # Show result
        cv2.imshow('ORB Stone Detection', result_frame)
        
        # Save debug image
        debug_folder = "debug"
        if not os.path.exists(debug_folder):
            os.makedirs(debug_folder)
        cv2.imwrite(os.path.join(debug_folder, 'debug_orb_detection.png'), result_frame)
        
        print(f"🎯 Found {len(detections)} stones")
        for i, det in enumerate(detections):
            print(f"  Stone {i+1}: center=({det['center'][0]}, {det['center'][1]}), confidence={det['confidence']:.3f}, matches={det['matches']}")
        
        # Check for quit
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
            
    cv2.destroyAllWindows()

if __name__ == "__main__":
    test_orb_detector()
