# 🎯 **SUPER EASY Stone Annotation Guide**

## 🥇 **Method 1: Roboflow (EASIEST - No Installation)**

### Step-by-Step:
1. **Go to [roboflow.com](https://roboflow.com)** → Sign up (free)
2. **Create New Project** → Choose "Object Detection"
3. **Upload Screenshots** → Drag & drop your stone screenshots
4. **Draw Boxes** → Click and drag around each stone
5. **Label** → Type "stone" for each box
6. **Export** → Choose "YOLOv8" format → Download

**✅ That's it! You get perfectly formatted training data.**

---

## 🥈 **Method 2: LabelImg (Desktop App)**

### Installation:
```bash
pip install labelImg
```

### Usage:
1. **Put screenshots** in a folder (e.g., `my_screenshots/`)
2. **Run LabelImg**:
   ```bash
   labelImg
   ```
3. **Setup**:
   - Click "Open Dir" → Select your screenshots folder
   - Click "Change Save Dir" → Select output folder
   - Change format to "YOLO" (bottom left dropdown)

4. **Annotate**:
   - Press `W` or click "Create RectBox"
   - Draw box around stone
   - Type "stone" as label
   - Press `D` for next image
   - Repeat for all stones in all images

---

## 🎨 **What You're Actually Doing**

When you draw a box around a stone, you're creating a file that looks like:
```
0 0.5 0.3 0.1 0.15
```

This means:
- `0` = stone (class 0)
- `0.5` = center X (middle of image)
- `0.3` = center Y (30% down from top)
- `0.1` = width (10% of image width)
- `0.15` = height (15% of image height)

**You don't need to understand this - the tools do it automatically!**

---

## 📋 **Annotation Rules**

### ✅ **DO Annotate:**
- All visible stones (any color)
- Stones with faces/features
- Small stones
- Partially visible stones
- Stones in shadows

### ❌ **DON'T Annotate:**
- Terrain rocks (part of landscape)
- Extremely blurry stones
- 99% hidden stones

### 🎯 **Box Drawing Tips:**
- **Tight boxes** - minimal background
- **Include full stone** - don't cut off edges
- **Separate boxes** for overlapping stones
- **Don't stress perfection** - close is fine!

---

## 📊 **How Many Screenshots Do You Need?**

### **Minimum (Quick Test):**
- 100 screenshots with 300+ stone boxes
- Takes ~2-3 hours to annotate

### **Good Results:**
- 500 screenshots with 1500+ stone boxes  
- Takes ~8-10 hours to annotate

### **Excellent Results:**
- 1000+ screenshots with 3000+ stone boxes
- Takes ~15-20 hours to annotate

**💡 Tip: Start small (100 images), train a model, see results, then decide if you need more data.**

---

## 🚀 **Quick Start Workflow**

1. **Take 50-100 screenshots** of your game with stones
2. **Choose annotation method** (Roboflow recommended)
3. **Spend 1-2 hours** drawing boxes around stones
4. **Export/organize** the data
5. **Train your first model** (we'll help with this next)
6. **Test it** and see how it performs
7. **Add more data** if needed

---

## 🆘 **Need Help?**

**Common Issues:**
- **"Too many stones!"** → Start with images that have 3-5 stones each
- **"Boxes are hard to draw"** → Use Roboflow's web interface (easier than desktop)
- **"Not sure if it's a stone"** → When in doubt, include it
- **"This takes forever"** → Start with 50 images, not 500

**Time-Saving Tips:**
- Use keyboard shortcuts (W for box, D for next image)
- Annotate similar images in batches
- Take breaks every 30 minutes
- Use Roboflow's smart labeling features

---

## 🎉 **After Annotation**

Once you have annotated data, you'll have:
- **Images** folder with your screenshots
- **Labels** folder with .txt files (one per image)
- **Config file** telling the model what "stone" means

**Next step:** Train your YOLO model (we'll create that script next)!
