# Mobile Drowsiness Detection System

Optimized drowsiness detection for **Android devices** (Galaxy M07, Galaxy A-series, etc.) and other mobile platforms.

## Features

✅ **MediaPipe Face Mesh** - Lightweight, mobile-optimized face detection  
✅ **Real-time Processing** - 15-30 FPS on modern smartphones  
✅ **PERCLOS Calculation** - Industry-standard drowsiness metric  
✅ **Blink Detection** - Automatic blink counting and rate calculation  
✅ **Low Battery Consumption** - Optimized for mobile power efficiency  
✅ **Touch Interface** - Native mobile controls and gestures  

## Why Mobile?

Mobile phones offer several advantages over embedded systems:
- **Powerful Processors** - Modern phones have multi-core ARM processors (Cortex-A series)
- **Better Cameras** - High-quality cameras with auto-focus and good low-light performance
- **Built-in Display** - No need for external monitors
- **Portability** - Easy to mount in vehicles or use anywhere
- **Connectivity** - Can send alerts via SMS, network, or cloud

## Installation

### Option 1: Python Development (Testing)

```bash
# Install Python dependencies
pip install -r requirements.txt

# Run on mobile via Termux or Python app
python mobile_detector.py
```

### Option 2: Build Android APK (Production)

#### Prerequisites
- Linux or macOS (recommended)
- Python 3.8+
- Java JDK 11
- Android SDK/NDK

#### Build Steps

```bash
# Install buildozer
pip install buildozer

# Initialize buildozer (creates buildozer.spec)
buildozer init

# Build APK (first build takes 20-40 minutes)
buildozer -v android debug

# The APK will be in: bin/drowsinessdetection-0.1-arm64-v8a-debug.apk
```

#### Install on Phone

```bash
# Connect phone via USB with debugging enabled
adb install bin/drowsinessdetection-0.1-arm64-v8a-debug.apk

# Or transfer APK to phone and install manually
```

### Option 3: Using Termux (Quick Mobile Testing)

```bash
# Install Termux from F-Droid
# Open Termux and run:

pkg update && pkg upgrade
pkg install python opencv-python
pip install mediapipe numpy scipy

# Clone or copy the script
python mobile_detector.py
```

## Usage

### Mobile Detector (Python)

```bash
python mobile_detector.py
```

**Controls:**
- **Q** - Quit application
- **S** - Save screenshot
- **R** - Reset statistics

### Android App (Kivy)

```bash
python android_app.py
```

**Features:**
- Touch controls
- Real-time status display
- Visual and audio alerts
- Statistics tracking

## Performance Optimization

### Camera Settings

```python
# Adjust resolution for your device
detector = MobileDrowsinessDetector(camera_id=0)
detector.frame_width = 640   # Lower for older phones
detector.frame_height = 480
```

### MediaPipe Settings

```python
# Reduce confidence for faster processing
self.face_mesh = self.mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=False,  # Disable for speed
    min_detection_confidence=0.3,  # Lower = faster
    min_tracking_confidence=0.3
)
```

### Battery Optimization

```python
# Reduce frame rate to save battery
time.sleep(0.05)  # Add delay between frames (20 FPS)
```

## Galaxy M07 Specific Settings

The Galaxy M07 has:
- **Processor**: MediaTek Helio G80 (2x Cortex-A75 @ 2.0GHz + 6x Cortex-A55)
- **RAM**: 4GB/6GB
- **Camera**: 13MP rear, 8MP front

**Recommended settings:**
```python
frame_width = 640
frame_height = 480
min_detection_confidence = 0.4
target_fps = 20-25
```

## Technical Details

### MediaPipe vs Dlib

| Feature | MediaPipe | Dlib |
|---------|-----------|------|
| Speed (mobile) | 15-30 FPS | 3-8 FPS |
| Accuracy | High | Very High |
| Landmarks | 468 points | 68 points |
| Mobile Support | Excellent | Poor |
| Model Size | ~8 MB | ~99 MB |

### PERCLOS (Percentage of Eyelid Closure)

Standard metric used in automotive industry:
- **PERCLOS < 15%** - Alert
- **PERCLOS 15-30%** - Mild fatigue
- **PERCLOS > 30%** - Drowsy (dangerous)

Calculated over rolling 1-minute window.

### Eye Aspect Ratio (EAR)

```
EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
```

- **Eyes Open**: EAR ≈ 0.25-0.35
- **Eyes Closed**: EAR < 0.21
- **Blink**: Rapid EAR drop and recovery

## Mounting in Vehicle

### Phone Holder Options
1. **Dashboard mount** - Windshield or dash suction mount
2. **Air vent mount** - Clips to AC vents
3. **CD slot mount** - Uses CD player slot

### Positioning
- Mount at eye level, slightly below
- Angle camera toward driver's face
- Ensure good lighting (avoid direct sunlight)
- Keep charger connected

### Safety Note
⚠️ **Never adjust the phone while driving!** Set up before starting vehicle.

## Building for Different Devices

### ARMv7 (Older phones)

```bash
# In buildozer.spec
android.arch = armeabi-v7a
```

### ARM64 (Modern phones - Galaxy M07)

```bash
# In buildozer.spec
android.arch = arm64-v8a
```

### x86 (Emulators)

```bash
# In buildozer.spec
android.arch = x86_64
```

## Troubleshooting

### Camera Not Working

```python
# Try different camera IDs
detector = MobileDrowsinessDetector(camera_id=1)  # Try 0, 1, 2
```

### Low FPS

1. Reduce resolution: `frame_width = 320`
2. Disable landmark refinement
3. Lower confidence thresholds
4. Close other apps

### App Crashes on Android

```bash
# Check logcat for errors
adb logcat | grep python

# Common fix: Clear app data
adb shell pm clear com.drowsinessdetection
```

### MediaPipe Not Found

```bash
# Reinstall with specific version
pip uninstall mediapipe
pip install mediapipe==0.10.8
```

## Advanced Features

### Adding SMS Alerts

```python
from plyer import sms

def send_alert():
    sms.send(recipient='1234567890', 
             message='Drowsiness detected!')
```

### Cloud Logging

```python
import requests

def log_to_cloud(event_data):
    requests.post('https://your-api.com/log', 
                  json=event_data)
```

### Voice Alerts

```python
from plyer import tts

def speak_alert():
    tts.speak('Please take a break!')
```

## Comparison: Mobile vs Raspberry Pi

| Aspect | Mobile (Galaxy M07) | Raspberry Pi Zero 2W |
|--------|---------------------|----------------------|
| Processor | 2.0 GHz Octa-core | 1.0 GHz Quad-core |
| RAM | 4-6 GB | 512 MB |
| FPS | 20-30 | 5-10 |
| Display | Built-in touch | External required |
| Battery | Built-in | External required |
| Cost | ~$150-200 (if buying) | ~$15 + accessories |
| Portability | Excellent | Good |

## License

Open source - free to use and modify.

## Credits

- **MediaPipe** - Google's ML solutions for mobile
- **OpenCV** - Computer vision library
- **Kivy** - Python mobile framework

## Safety Disclaimer

⚠️ This app is for **educational and research purposes only**. For actual driver safety systems, use professionally certified hardware and software that meets automotive safety standards (ISO 26262, NCAP, etc.).

Always follow local laws regarding phone usage while driving.
