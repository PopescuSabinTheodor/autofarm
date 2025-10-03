#!/usr/bin/env python3
"""
Install keyboard module for emergency stop functionality
"""

import subprocess
import sys

def install_keyboard():
    """Install keyboard module"""
    
    print("📦 Installing keyboard module for emergency stop...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "keyboard"])
        print("✅ Keyboard module installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install keyboard module: {e}")
        print("⚠️ Emergency stop will use fallback method")
        return False

if __name__ == "__main__":
    install_keyboard()
