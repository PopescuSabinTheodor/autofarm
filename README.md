# Computer Vision Learning Project

This project demonstrates basic computer vision techniques using OpenCV and screen capture.

## Setup

1. Activate the virtual environment:
   ```
   .\venv\Scripts\Activate.ps1
   ```

2. Install dependencies (if not already installed):
   ```
   pip install -r requirements.txt
   ```

## Usage

1. Create a template image:
   - Take a screenshot of the object you want to detect
   - Crop it to show just the object (small, clear image works best)
   - Save it as `template.png` in this directory

2. Run the detector:
   ```
   python template_detector.py
   ```

3. The script will:
   - Capture your screen in real-time
   - Look for matches of your template
   - Draw green rectangles around detected objects
   - Show FPS and detection count
   - Press ESC to quit

## Learning Notes

- **Template Matching**: Uses OpenCV's `matchTemplate` function
- **Non-Maximum Suppression**: Removes overlapping detections
- **Screen Capture**: Uses `mss` library for fast screen capture
- **Real-time Processing**: Shows live detection results

## Important

This is for educational purposes only. No automation or clicking is performed.
