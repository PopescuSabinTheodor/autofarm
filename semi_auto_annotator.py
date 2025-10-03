#!/usr/bin/env python3
"""
Semi-automated stone annotation using existing detection methods
This pre-labels images, then you just need to correct/add missing stones
"""

import cv2
import numpy as np
import os
import glob
from pathlib import Path

# Import your existing detectors
try:
    from hybrid_stone_detector import HybridStoneDetector
    HYBRID_AVAILABLE = True
except ImportError:
    HYBRID_AVAILABLE = False

try:
    from template_detector import create_trained_stone_mask
    TEMPLATE_AVAILABLE = True
except ImportError:
    TEMPLATE_AVAILABLE = False

class SemiAutoAnnotator:
    def __init__(self, stone_dataset_dir="stone_dataset"):
        self.stone_dataset_dir = stone_dataset_dir
        
        # Initialize available detectors
        if HYBRID_AVAILABLE:
            self.hybrid_detector = HybridStoneDetector(stone_dataset_dir, debug_mode=True)
        else:
            self.hybrid_detector = None
            
        print("🤖 Semi-Auto Annotator initialized")
        if self.hybrid_detector:
            print("✅ Hybrid detector available")
        else:
            print("⚠️ Hybrid detector not available - using basic color detection")
    
    def detect_stones_basic(self, image):
        """Basic color-based stone detection for pre-annotation"""
        detections = []
        
        # Convert to HSV for color detection
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        h, w = image.shape[:2]
        
        # Define multiple color ranges for different stone types
        color_ranges = [
            # Pink stones (most common)
            ([140, 50, 50], [170, 255, 255]),
            ([170, 50, 50], [180, 255, 255]),
            # Blue stones
            ([100, 50, 50], [130, 255, 255]),
            # Green stones  
            ([40, 50, 50], [80, 255, 255]),
            # Purple stones
            ([120, 50, 50], [140, 255, 255]),
        ]
        
        combined_mask = np.zeros((h, w), dtype=np.uint8)
        
        for lower, upper in color_ranges:
            lower = np.array(lower)
            upper = np.array(upper)
            mask = cv2.inRange(hsv, lower, upper)
            combined_mask = cv2.bitwise_or(combined_mask, mask)
        
        # Clean up mask
        kernel = np.ones((3,3), np.uint8)
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_OPEN, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(combined_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if 200 < area < 20000:  # Filter by size
                x, y, w_box, h_box = cv2.boundingRect(contour)
                
                # Convert to YOLO format (normalized)
                center_x = (x + w_box/2) / w
                center_y = (y + h_box/2) / h
                width = w_box / w
                height = h_box / h
                
                detections.append({
                    'class': 0,  # stone class
                    'center_x': center_x,
                    'center_y': center_y,
                    'width': width,
                    'height': height,
                    'confidence': 0.5  # Basic detection confidence
                })
        
        return detections
    
    def pre_annotate_image(self, image_path):
        """Pre-annotate a single image"""
        image = cv2.imread(image_path)
        if image is None:
            return []
        
        # Try hybrid detector first, fall back to basic
        if self.hybrid_detector:
            try:
                detections = self.hybrid_detector.detect_stones(image)
                # Convert hybrid detector format to YOLO format
                yolo_detections = []
                h, w = image.shape[:2]
                
                for det in detections:
                    if 'bbox' in det:
                        x, y, w_box, h_box = det['bbox']
                        center_x = (x + w_box/2) / w
                        center_y = (y + h_box/2) / h
                        width = w_box / w
                        height = h_box / h
                        
                        yolo_detections.append({
                            'class': 0,
                            'center_x': center_x,
                            'center_y': center_y,
                            'width': width,
                            'height': height,
                            'confidence': det.get('confidence', 0.5)
                        })
                
                return yolo_detections
            except Exception as e:
                print(f"⚠️ Hybrid detector failed: {e}")
        
        # Fall back to basic detection
        return self.detect_stones_basic(image)
    
    def create_yolo_annotation(self, detections):
        """Convert detections to YOLO annotation string"""
        lines = []
        for det in detections:
            line = f"0 {det['center_x']:.6f} {det['center_y']:.6f} {det['width']:.6f} {det['height']:.6f}"
            lines.append(line)
        return '\n'.join(lines)
    
    def process_screenshots_folder(self, input_folder, output_folder):
        """Process all screenshots in a folder"""
        
        # Create output folders
        os.makedirs(output_folder, exist_ok=True)
        images_folder = os.path.join(output_folder, "images")
        labels_folder = os.path.join(output_folder, "labels")
        os.makedirs(images_folder, exist_ok=True)
        os.makedirs(labels_folder, exist_ok=True)
        
        # Find all image files
        image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp']
        image_files = []
        
        for ext in image_extensions:
            image_files.extend(glob.glob(os.path.join(input_folder, ext)))
        
        if not image_files:
            print(f"❌ No images found in {input_folder}")
            return
        
        print(f"🔍 Found {len(image_files)} images to process")
        
        processed = 0
        total_detections = 0
        
        for image_path in image_files:
            try:
                # Pre-annotate image
                detections = self.pre_annotate_image(image_path)
                
                if detections:
                    # Save image
                    filename = os.path.basename(image_path)
                    name_without_ext = os.path.splitext(filename)[0]
                    
                    # Copy image to output
                    output_image_path = os.path.join(images_folder, filename)
                    image = cv2.imread(image_path)
                    cv2.imwrite(output_image_path, image)
                    
                    # Create annotation file
                    annotation_content = self.create_yolo_annotation(detections)
                    annotation_path = os.path.join(labels_folder, name_without_ext + '.txt')
                    
                    with open(annotation_path, 'w') as f:
                        f.write(annotation_content)
                    
                    processed += 1
                    total_detections += len(detections)
                    
                    print(f"✅ {filename}: {len(detections)} stones detected")
                else:
                    print(f"⚠️ {os.path.basename(image_path)}: No stones detected")
                    
            except Exception as e:
                print(f"❌ Error processing {image_path}: {e}")
        
        print(f"\n🎉 Processing complete!")
        print(f"📊 Processed: {processed} images")
        print(f"🎯 Total detections: {total_detections}")
        print(f"📁 Output saved to: {output_folder}")
        print(f"\n💡 Next steps:")
        print(f"1. Review annotations in {labels_folder}")
        print(f"2. Use LabelImg or Roboflow to correct/add missing stones")
        print(f"3. The hard work is already done - just need fine-tuning!")

def main():
    print("🤖 Semi-Automated Stone Annotation")
    print("=" * 50)
    print("This tool will pre-annotate your screenshots using existing detection methods.")
    print("You'll then just need to correct and add any missing stones.")
    print()
    
    input_folder = input("Screenshots folder (default: screenshots_raw): ").strip()
    if not input_folder:
        input_folder = "screenshots_raw"
    
    if not os.path.exists(input_folder):
        print(f"❌ Folder '{input_folder}' not found!")
        print("Please put your screenshots in the folder first.")
        return
    
    output_folder = input("Output folder (default: pre_annotated): ").strip()
    if not output_folder:
        output_folder = "pre_annotated"
    
    # Initialize annotator
    annotator = SemiAutoAnnotator()
    
    # Process screenshots
    annotator.process_screenshots_folder(input_folder, output_folder)

if __name__ == "__main__":
    main()
