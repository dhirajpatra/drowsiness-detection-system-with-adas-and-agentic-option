#!/usr/bin/env python3
"""
Installation Test Script
Verifies all dependencies are properly installed
"""

import sys

def test_imports():
    """Test if all required modules can be imported"""
    print("Testing module imports...")
    modules = {
        'cv2': 'OpenCV',
        'dlib': 'Dlib',
        'numpy': 'NumPy',
        'scipy': 'SciPy',
        'pygame': 'Pygame'
    }
    
    failed = []
    for module, name in modules.items():
        try:
            __import__(module)
            print(f"✓ {name} installed successfully")
        except ImportError as e:
            print(f"✗ {name} NOT installed: {e}")
            failed.append(name)
    
    return len(failed) == 0

def test_model_file():
    """Test if the facial landmark model exists"""
    print("\nChecking for facial landmark model...")
    import os
    
    model_file = "shape_predictor_68_face_landmarks.dat"
    if os.path.exists(model_file):
        size_mb = os.path.getsize(model_file) / (1024 * 1024)
        print(f"✓ Model file found ({size_mb:.1f} MB)")
        return True
    else:
        print(f"✗ Model file NOT found: {model_file}")
        print("  Download from: http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2")
        return False

def test_camera():
    """Test if camera is accessible"""
    print("\nTesting camera access...")
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret:
                print(f"✓ Camera accessible (Frame size: {frame.shape})")
                return True
            else:
                print("✗ Camera found but cannot capture frames")
                return False
        else:
            print("✗ Cannot open camera")
            print("  Check camera connection or try different camera_index")
            return False
    except Exception as e:
        print(f"✗ Camera test failed: {e}")
        return False

def test_audio():
    """Test if audio output is working"""
    print("\nTesting audio output...")
    try:
        import pygame
        import numpy as np
        
        pygame.mixer.init()
        
        # Create test tone
        sample_rate = 22050
        duration = 0.1
        frequency = 440
        
        t = np.linspace(0, duration, int(sample_rate * duration))
        wave = np.sin(2 * np.pi * frequency * t)
        wave = (wave * 32767 * 0.3).astype(np.int16)
        stereo_wave = np.column_stack((wave, wave))
        
        sound = pygame.sndarray.make_sound(stereo_wave)
        sound.play()
        
        import time
        time.sleep(0.2)
        
        pygame.mixer.quit()
        
        print("✓ Audio system working (you should have heard a brief tone)")
        return True
    except Exception as e:
        print(f"✗ Audio test failed: {e}")
        return False

def main():
    print("=" * 60)
    print("Drowsiness Detection System - Installation Test")
    print("=" * 60)
    print()
    
    results = []
    
    # Run all tests
    results.append(("Module Imports", test_imports()))
    results.append(("Model File", test_model_file()))
    results.append(("Camera Access", test_camera()))
    results.append(("Audio Output", test_audio()))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    all_passed = True
    for test_name, passed in results:
        status = "PASS" if passed else "FAIL"
        symbol = "✓" if passed else "✗"
        print(f"{symbol} {test_name}: {status}")
        if not passed:
            all_passed = False
    
    print()
    if all_passed:
        print("🎉 All tests passed! System is ready to use.")
        print("   Run: python3 drowsiness_detector.py")
    else:
        print("⚠️  Some tests failed. Please fix the issues above.")
        print("   See README.md for installation instructions.")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
