#!/usr/bin/env python3
"""
Quick helper to convert between annotation formats and organize dataset
"""

import os
import shutil
import glob
import random
from pathlib import Path

def convert_labelimg_to_yolo(annotations_dir, images_dir, output_dir):
    """Convert LabelImg annotations to YOLO format and organize dataset"""
    
    # Create output structure
    train_img_dir = os.path.join(output_dir, "images", "train")
    val_img_dir = os.path.join(output_dir, "images", "val")
    train_label_dir = os.path.join(output_dir, "labels", "train")
    val_label_dir = os.path.join(output_dir, "labels", "val")
    
    for dir_path in [train_img_dir, val_img_dir, train_label_dir, val_label_dir]:
        os.makedirs(dir_path, exist_ok=True)
    
    # Find all annotation files
    txt_files = glob.glob(os.path.join(annotations_dir, "*.txt"))
    
    if not txt_files:
        print("❌ No .txt annotation files found!")
        return
    
    print(f"📁 Found {len(txt_files)} annotation files")
    
    # Shuffle and split 80/20
    random.shuffle(txt_files)
    split_idx = int(len(txt_files) * 0.8)
    train_files = txt_files[:split_idx]
    val_files = txt_files[split_idx:]
    
    print(f"📊 Split: {len(train_files)} training, {len(val_files)} validation")
    
    def copy_files(file_list, img_dest, label_dest):
        copied = 0
        for txt_file in file_list:
            # Get corresponding image file
            base_name = os.path.splitext(os.path.basename(txt_file))[0]
            
            # Look for image with same name
            img_extensions = ['.png', '.jpg', '.jpeg', '.bmp']
            img_file = None
            
            for ext in img_extensions:
                potential_img = os.path.join(images_dir, base_name + ext)
                if os.path.exists(potential_img):
                    img_file = potential_img
                    break
            
            if img_file and os.path.exists(img_file):
                # Copy image and annotation
                shutil.copy2(img_file, img_dest)
                shutil.copy2(txt_file, label_dest)
                copied += 1
            else:
                print(f"⚠️ No image found for {base_name}")
        
        return copied
    
    # Copy training files
    train_copied = copy_files(train_files, train_img_dir, train_label_dir)
    val_copied = copy_files(val_files, val_img_dir, val_label_dir)
    
    print(f"✅ Copied {train_copied} training pairs, {val_copied} validation pairs")
    print(f"📂 Dataset ready in: {output_dir}")

def validate_yolo_dataset(dataset_dir):
    """Check if YOLO dataset is properly formatted"""
    
    required_dirs = [
        "images/train", "images/val", 
        "labels/train", "labels/val"
    ]
    
    print("🔍 Validating YOLO dataset structure...")
    
    for req_dir in required_dirs:
        full_path = os.path.join(dataset_dir, req_dir)
        if not os.path.exists(full_path):
            print(f"❌ Missing directory: {req_dir}")
            return False
        
        files = os.listdir(full_path)
        print(f"✅ {req_dir}: {len(files)} files")
    
    # Check for config file
    config_file = os.path.join(dataset_dir, "stones.yaml")
    if os.path.exists(config_file):
        print("✅ Config file: stones.yaml found")
    else:
        print("⚠️ Config file: stones.yaml missing")
    
    return True

def create_sample_annotations():
    """Create sample annotation files to show format"""
    
    sample_dir = "annotation_samples"
    os.makedirs(sample_dir, exist_ok=True)
    
    # Sample YOLO annotation (normalized coordinates)
    sample_yolo = """# YOLO Format Example
# Each line: class_id center_x center_y width height (all normalized 0-1)
# Example: stone at center of image, taking up 10% width and 15% height
0 0.5 0.5 0.1 0.15

# Multiple stones in one image:
0 0.3 0.2 0.08 0.12
0 0.7 0.6 0.09 0.14
0 0.1 0.8 0.06 0.10
"""
    
    with open(os.path.join(sample_dir, "sample_yolo_annotation.txt"), "w") as f:
        f.write(sample_yolo)
    
    print(f"📝 Created sample annotation: {sample_dir}/sample_yolo_annotation.txt")

def main():
    print("🏷️ Stone Annotation Helper")
    print("=" * 40)
    
    print("\n📋 Available Actions:")
    print("1. Convert LabelImg annotations to YOLO format")
    print("2. Validate YOLO dataset")
    print("3. Create sample annotation files")
    print("4. Show annotation format examples")
    
    choice = input("\nEnter choice (1-4): ").strip()
    
    if choice == "1":
        print("\n🔄 Converting LabelImg to YOLO format...")
        annotations_dir = input("Annotations directory (default: screenshots_annotated): ").strip()
        if not annotations_dir:
            annotations_dir = "screenshots_annotated"
        
        images_dir = input("Images directory (default: screenshots_raw): ").strip()
        if not images_dir:
            images_dir = "screenshots_raw"
        
        output_dir = input("Output directory (default: yolo_dataset): ").strip()
        if not output_dir:
            output_dir = "yolo_dataset"
        
        convert_labelimg_to_yolo(annotations_dir, images_dir, output_dir)
    
    elif choice == "2":
        print("\n🔍 Validating YOLO dataset...")
        dataset_dir = input("Dataset directory (default: yolo_dataset): ").strip()
        if not dataset_dir:
            dataset_dir = "yolo_dataset"
        
        validate_yolo_dataset(dataset_dir)
    
    elif choice == "3":
        print("\n📝 Creating sample annotation files...")
        create_sample_annotations()
    
    elif choice == "4":
        print("\n📖 YOLO Annotation Format:")
        print("Each .txt file contains one line per object:")
        print("class_id center_x center_y width height")
        print("\nAll coordinates are normalized (0.0 to 1.0):")
        print("- center_x: horizontal center (0=left, 1=right)")
        print("- center_y: vertical center (0=top, 1=bottom)")
        print("- width: box width as fraction of image width")
        print("- height: box height as fraction of image height")
        print("\nExample: '0 0.5 0.3 0.1 0.15'")
        print("= Stone (class 0) at center horizontally, 30% down vertically")
        print("= Box is 10% of image width, 15% of image height")
    
    else:
        print("❌ Invalid choice")

if __name__ == "__main__":
    main()
