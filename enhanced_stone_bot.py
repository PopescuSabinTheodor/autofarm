#!/usr/bin/env python3
"""
Enhanced stone bot using your existing system with major improvements
This will be much more accurate than your current setup while we fix Roboflow
"""

import cv2
import numpy as np
from mss import mss
import pyautogui
import time
import os

# Import your existing detectors
try:
    from hybrid_stone_detector import HybridStoneDetector
    HYBRID_AVAILABLE = True
except ImportError:
    HYBRID_AVAILABLE = False

try:
    from strict_template_detector import StrictTemplateDetector
    STRICT_AVAILABLE = True
except ImportError:
    STRICT_AVAILABLE = False

class EnhancedStoneBot:
    def __init__(self):
        """Initialize enhanced stone bot with multiple detection methods"""
        
        print("🤖 Enhanced Stone Bot - Improved Accuracy")
        print("=" * 50)
        
        # Initialize available detectors
        self.detectors = []
        
        if HYBRID_AVAILABLE:
            try:
                self.hybrid_detector = HybridStoneDetector("stone_dataset", debug_mode=False)
                self.detectors.append(("Hybrid", self.hybrid_detector))
                print("✅ Hybrid detector loaded")
            except:
                print("⚠️ Hybrid detector failed to load")
        
        if STRICT_AVAILABLE:
            try:
                self.strict_detector = StrictTemplateDetector(debug_mode=False)
                self.detectors.append(("Strict", self.strict_detector))
                print("✅ Strict detector loaded")
            except:
                print("⚠️ Strict detector failed to load")
        
        # Fallback to basic color detection
        if not self.detectors:
            self.detectors.append(("Basic", self))
            print("✅ Using enhanced basic detection")
        
        # Bot settings
        self.detection_interval = 1.0
        self.click_delay = 0.15
        self.confidence_threshold = 0.3
        
        print(f"🎯 Loaded {len(self.detectors)} detection methods")
    
    def enhanced_color_detection(self, frame):
        """Enhanced color-based stone detection"""
        
        detections = []
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        h, w = frame.shape[:2]
        
        # Multiple stone color ranges (improved from your current system)
        stone_ranges = [
            # Pink stones (multiple shades)
            ([140, 30, 30], [180, 255, 255]),  # Pink-red
            ([0, 30, 30], [20, 255, 255]),     # Red-pink
            ([160, 50, 50], [180, 255, 255]),  # Deep pink
            
            # Blue stones
            ([100, 50, 50], [130, 255, 255]),
            
            # Green stones  
            ([40, 50, 50], [80, 255, 255]),
            
            # Purple stones
            ([120, 50, 50], [140, 255, 255]),
            
            # Yellow/Gold stones
            ([20, 50, 50], [40, 255, 255]),
        ]
        
        combined_mask = np.zeros((h, w), dtype=np.uint8)
        
        for lower, upper in stone_ranges:
            lower = np.array(lower)
            upper = np.array(upper)
            mask = cv2.inRange(hsv, lower, upper)
            combined_mask = cv2.bitwise_or(combined_mask, mask)
        
        # Enhanced morphological operations
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_OPEN, kernel)
        
        # Find contours with better filtering
        contours, _ = cv2.findContours(combined_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Better size filtering
            if 300 < area < 15000:  # Adjusted size range
                # Shape analysis to filter out non-stone objects
                perimeter = cv2.arcLength(contour, True)
                if perimeter > 0:
                    circularity = 4 * np.pi * area / (perimeter * perimeter)
                    
                    # Stones are roughly circular/compact
                    if 0.2 < circularity < 1.2:
                        x, y, w_box, h_box = cv2.boundingRect(contour)
                        
                        # Aspect ratio check (stones aren't too elongated)
                        aspect_ratio = w_box / h_box if h_box > 0 else 0
                        if 0.5 < aspect_ratio < 2.0:
                            center_x = x + w_box // 2
                            center_y = y + h_box // 2
                            
                            detections.append({
                                'center': (center_x, center_y),
                                'bbox': (x, y, w_box, h_box),
                                'confidence': min(0.8, circularity),  # Use circularity as confidence
                                'method': 'Enhanced Color'
                            })
        
        return detections
    
    def detect_stones(self, frame):
        """Run all available detection methods and combine results"""
        
        all_detections = []
        
        # Try each detector
        for detector_name, detector in self.detectors:
            try:
                if detector_name == "Basic":
                    detections = self.enhanced_color_detection(frame)
                else:
                    detections = detector.detect_stones(frame)
                
                # Add method name to each detection
                for det in detections:
                    det['method'] = detector_name
                
                all_detections.extend(detections)
                
            except Exception as e:
                print(f"⚠️ {detector_name} detector failed: {e}")
        
        # Remove duplicates using Non-Maximum Suppression
        if all_detections:
            all_detections = self.non_max_suppression(all_detections)
        
        return all_detections
    
    def non_max_suppression(self, detections, overlap_threshold=0.3):
        """Remove overlapping detections"""
        
        if len(detections) <= 1:
            return detections
        
        # Sort by confidence
        detections.sort(key=lambda x: x.get('confidence', 0.5), reverse=True)
        
        final_detections = []
        
        for detection in detections:
            center = detection['center']
            
            # Check if too close to existing detections
            too_close = False
            for existing in final_detections:
                existing_center = existing['center']
                distance = np.sqrt((center[0] - existing_center[0])**2 + 
                                 (center[1] - existing_center[1])**2)
                
                if distance < 80:  # Minimum distance between stones
                    too_close = True
                    break
            
            if not too_close:
                final_detections.append(detection)
        
        return final_detections
    
    def run_bot(self, max_runtime=None):
        """Run the enhanced stone bot"""
        
        print("🚀 Starting Enhanced Stone Bot")
        print("Press Ctrl+C to stop")
        print()
        
        start_time = time.time()
        total_detections = 0
        total_clicks = 0
        last_detection_time = 0
        
        try:
            while True:
                current_time = time.time()
                
                # Check max runtime
                if max_runtime and (current_time - start_time) > max_runtime:
                    print(f"⏰ Max runtime reached")
                    break
                
                # Check if it's time for detection
                if current_time - last_detection_time >= self.detection_interval:
                    
                    # Capture screen
                    sct = mss()
                    screenshot = sct.grab(sct.monitors[1])
                    frame = np.array(screenshot)[:, :, :3]
                    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                    
                    # Detect stones
                    detections = self.detect_stones(frame)
                    last_detection_time = current_time
                    
                    if detections:
                        print(f"🎯 Found {len(detections)} stones")
                        total_detections += len(detections)
                        
                        # Click each stone
                        for i, detection in enumerate(detections):
                            center = detection['center']
                            confidence = detection.get('confidence', 0.5)
                            method = detection.get('method', 'Unknown')
                            
                            print(f"   Stone {i+1}: {method} method, confidence={confidence:.3f}, clicking {center}")
                            
                            # Click the stone
                            pyautogui.click(center[0], center[1])
                            total_clicks += 1
                            
                            time.sleep(self.click_delay)
                    
                    else:
                        print("🔍 No stones detected")
                
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            print("\n⏹️ Bot stopped by user")
        
        # Statistics
        runtime = time.time() - start_time
        print(f"\n📊 Session Statistics:")
        print(f"   Runtime: {runtime:.1f} seconds")
        print(f"   Total detections: {total_detections}")
        print(f"   Total clicks: {total_clicks}")
        print(f"   Detections per minute: {(total_detections / runtime * 60):.1f}")

def main():
    """Main function"""
    
    print("🎯 Enhanced Stone Detection Bot")
    print("This uses your existing system with major improvements!")
    print()
    
    try:
        bot = EnhancedStoneBot()
        
        # Configuration
        print("\n⚙️ Configuration:")
        runtime = input("Max runtime in seconds (Enter for infinite): ").strip()
        max_runtime = int(runtime) if runtime else None
        
        interval = input("Detection interval in seconds (default 1.0): ").strip()
        if interval:
            bot.detection_interval = float(interval)
        
        print(f"\n🎮 Starting enhanced bot:")
        print(f"   Detection methods: {len(bot.detectors)}")
        print(f"   Detection interval: {bot.detection_interval}s")
        print(f"   Max runtime: {max_runtime or 'Infinite'}")
        
        bot.run_bot(max_runtime)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
