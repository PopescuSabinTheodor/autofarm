#!/usr/bin/env python3
"""
Start local Roboflow inference server
"""

import subprocess
import time
import sys
import os

def start_inference_server():
    """Start the local inference server"""
    
    print("🚀 Starting Local Roboflow Inference Server")
    print("=" * 50)
    
    print("This will start a local server on http://localhost:9001")
    print("Keep this running while using your stone detection bot!")
    print()
    
    try:
        print("🔄 Starting inference server...")
        print("(This may take a moment to download Docker images)")
        print()
        
        # Start the inference server
        result = subprocess.run([
            "inference", "server", "start"
        ], capture_output=False, text=True)
        
        if result.returncode == 0:
            print("✅ Inference server started successfully!")
        else:
            print("❌ Failed to start inference server")
            
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        print()
        print("💡 Alternative: Try running manually:")
        print("   inference server start")

if __name__ == "__main__":
    start_inference_server()
