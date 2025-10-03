#!/usr/bin/env python3
"""
Optimization and deployment helper for current stone detection system
"""

import os
import json
from datetime import datetime

def create_optimized_config():
    """Create optimized configuration for different scenarios"""
    
    configs = {
        "fast_detection": {
            "name": "Fast Detection (Speed Priority)",
            "use_strict_detection": True,
            "use_flexible_detection": False,
            "use_hybrid_detection": False,
            "use_orb_detection": False,
            "template_threshold": 0.4,
            "scan_interval": 0.5,
            "description": "Fastest detection, good for stable lighting"
        },
        
        "accurate_detection": {
            "name": "Accurate Detection (Quality Priority)", 
            "use_strict_detection": True,
            "use_flexible_detection": True,
            "use_hybrid_detection": True,
            "use_orb_detection": False,
            "template_threshold": 0.3,
            "scan_interval": 1.0,
            "description": "Most accurate, handles lighting changes"
        },
        
        "robust_detection": {
            "name": "Robust Detection (All Methods)",
            "use_strict_detection": True,
            "use_flexible_detection": True,
            "use_hybrid_detection": True,
            "use_orb_detection": True,
            "template_threshold": 0.25,
            "orb_confidence_threshold": 0.1,
            "scan_interval": 1.5,
            "description": "Maximum robustness, slower but handles all conditions"
        },
        
        "pink_stones_only": {
            "name": "Pink Stones Only (Specialized)",
            "use_direct_pink_detection": True,
            "use_flexible_detection": True,
            "use_template_fallback": True,
            "use_strict_detection": False,
            "scan_interval": 0.8,
            "description": "Optimized for pink crystalline stones"
        }
    }
    
    return configs

def create_deployment_script():
    """Create easy deployment script"""
    
    script_content = '''@echo off
echo ========================================
echo    MetinAutoFarm Stone Detection
echo ========================================
echo.

REM Check if running as administrator
net session >nul 2>&1
if %errorLevel% == 0 (
    echo ✅ Running as Administrator - Full functionality enabled!
) else (
    echo ⚠️  WARNING: Not running as Administrator!
    echo    Some advanced features may not work properly.
    echo    Right-click this file and "Run as administrator" for best results.
    echo.
)

echo Starting stone detection system...
echo Press Ctrl+C to stop the bot
echo.

cd /d "%~dp0"
python template_detector.py

pause
'''
    
    with open("start_stone_detection.bat", "w") as f:
        f.write(script_content)
    
    print("✅ Created deployment script: start_stone_detection.bat")

def create_performance_monitor():
    """Create performance monitoring script"""
    
    monitor_content = '''#!/usr/bin/env python3
"""
Performance monitor for stone detection system
"""

import time
import psutil
import os
from datetime import datetime

class PerformanceMonitor:
    def __init__(self):
        self.start_time = time.time()
        self.detection_count = 0
        self.click_count = 0
        
    def log_detection(self):
        self.detection_count += 1
        
    def log_click(self):
        self.click_count += 1
        
    def get_stats(self):
        runtime = time.time() - self.start_time
        cpu_percent = psutil.cpu_percent()
        memory_info = psutil.virtual_memory()
        
        stats = {
            "runtime_minutes": runtime / 60,
            "detections_per_minute": self.detection_count / (runtime / 60) if runtime > 0 else 0,
            "clicks_per_minute": self.click_count / (runtime / 60) if runtime > 0 else 0,
            "cpu_usage": cpu_percent,
            "memory_usage": memory_info.percent,
            "total_detections": self.detection_count,
            "total_clicks": self.click_count
        }
        
        return stats
    
    def print_stats(self):
        stats = self.get_stats()
        print(f"\\n📊 Performance Stats:")
        print(f"   Runtime: {stats['runtime_minutes']:.1f} minutes")
        print(f"   Detections: {stats['total_detections']} ({stats['detections_per_minute']:.1f}/min)")
        print(f"   Clicks: {stats['total_clicks']} ({stats['clicks_per_minute']:.1f}/min)")
        print(f"   CPU Usage: {stats['cpu_usage']:.1f}%")
        print(f"   Memory Usage: {stats['memory_usage']:.1f}%")

# Global monitor instance
monitor = PerformanceMonitor()

if __name__ == "__main__":
    print("🔍 Performance Monitor - Run this alongside your detection system")
    
    try:
        while True:
            time.sleep(30)  # Update every 30 seconds
            monitor.print_stats()
    except KeyboardInterrupt:
        print("\\n👋 Monitoring stopped")
        monitor.print_stats()
'''
    
    with open("performance_monitor.py", "w") as f:
        f.write(monitor_content)
    
    print("✅ Created performance monitor: performance_monitor.py")

def create_troubleshooting_guide():
    """Create troubleshooting guide"""
    
    guide_content = '''# 🔧 Stone Detection Troubleshooting Guide

## 🚨 Common Issues & Solutions

### Issue: "No stones detected"
**Solutions:**
1. Check if `template.png` exists and shows a clear stone
2. Adjust `template_threshold` (try 0.2-0.5)
3. Enable `use_direct_pink_detection = True`
4. Check game window is visible and not minimized

### Issue: "Detecting sky/clouds as stones"
**Solutions:**
1. Set `use_ground_detection = True`
2. Disable `use_hybrid_detection`
3. Increase `template_threshold` to 0.4+
4. Use `use_strict_detection = True`

### Issue: "Missing some stones"
**Solutions:**
1. Lower `template_threshold` to 0.25
2. Enable `use_flexible_detection = True`
3. Add more stone samples to `stone_dataset/`
4. Enable `use_orb_detection = True`

### Issue: "Bot clicks wrong locations"
**Solutions:**
1. Run as Administrator
2. Check screen scaling (should be 100%)
3. Verify game is in windowed mode
4. Update click coordinates in debug mode

### Issue: "Performance is slow"
**Solutions:**
1. Use `fast_detection` config
2. Increase `scan_interval` to 1.0+
3. Close other applications
4. Disable debug mode

### Issue: "Anti-cheat detection"
**Solutions:**
1. Run as Administrator
2. Use random click delays
3. Enable human-like mouse movements
4. Reduce detection frequency

## 📊 Performance Optimization

### For Speed:
```python
use_strict_detection = True
use_flexible_detection = False
template_threshold = 0.4
scan_interval = 0.5
```

### For Accuracy:
```python
use_strict_detection = True
use_flexible_detection = True
use_hybrid_detection = True
template_threshold = 0.3
```

### For Robustness:
```python
# Enable all detection methods
# Lower thresholds
# Longer scan intervals
```

## 🎯 Optimization Tips

1. **Template Quality:** Use clear, well-cropped stone images
2. **Lighting:** Test in different game lighting conditions
3. **Resolution:** Keep consistent game resolution
4. **Background:** Minimize other applications
5. **Updates:** Keep detection thresholds tuned

## 📞 Debug Mode

Enable debug mode to see what's happening:
```python
DEBUG_MODE = True
```

Check debug images in `debug/` folder to understand detection behavior.
'''
    
    with open("TROUBLESHOOTING.md", "w") as f:
        f.write(guide_content)
    
    print("✅ Created troubleshooting guide: TROUBLESHOOTING.md")

def main():
    print("🚀 Current System Optimization & Deployment")
    print("=" * 50)
    
    # Create configuration profiles
    configs = create_optimized_config()
    
    print("📋 Available Detection Profiles:")
    for key, config in configs.items():
        print(f"   {config['name']}: {config['description']}")
    
    print()
    
    # Create deployment files
    create_deployment_script()
    create_performance_monitor() 
    create_troubleshooting_guide()
    
    # Save configurations
    with open("detection_configs.json", "w") as f:
        json.dump(configs, f, indent=2)
    
    print("✅ Created configuration profiles: detection_configs.json")
    
    print()
    print("🎉 Deployment Setup Complete!")
    print()
    print("📋 Next Steps:")
    print("1. Double-click 'start_stone_detection.bat' to run the bot")
    print("2. Or run: python template_detector.py")
    print("3. Monitor performance with: python performance_monitor.py")
    print("4. Read TROUBLESHOOTING.md if you have issues")
    print()
    print("💡 Your system is already deployed and ready to use!")

if __name__ == "__main__":
    main()
