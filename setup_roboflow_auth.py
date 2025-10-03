#!/usr/bin/env python3
"""
Setup Roboflow authentication
"""

import os

def setup_auth():
    """Setup Roboflow API authentication"""
    
    print("🔑 Roboflow Authentication Setup")
    print("=" * 40)
    
    print("You're getting a 403 error, which means you need to authenticate.")
    print("Go back to your Roboflow Deploy tab and look for your API key.")
    print()
    print("It should be in the code snippet, something like:")
    print('rf = Roboflow(api_key="abc123def456...")')
    print()
    
    api_key = input("Enter your API key: ").strip()
    
    if api_key:
        # Set environment variable
        os.environ['ROBOFLOW_API_KEY'] = api_key
        
        # Also save to a file for persistence
        with open('.env', 'w') as f:
            f.write(f'ROBOFLOW_API_KEY={api_key}\n')
        
        print("✅ API key saved!")
        print("Now let's test your model again...")
        
        return api_key
    else:
        print("❌ No API key provided")
        return None

if __name__ == "__main__":
    setup_auth()
