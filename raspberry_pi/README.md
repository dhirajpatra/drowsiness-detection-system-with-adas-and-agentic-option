# Drowsiness Detection System

A real-time drowsiness detection system using OpenCV and Dlib, optimized for Raspberry Pi Zero 2W. This system monitors eye states and triggers an alarm when drowsiness is detected.

## Features

- **Real-time Eye Tracking**: Uses facial landmarks to monitor eye state
- **Eye Aspect Ratio (EAR)**: Calculates drowsiness based on scientifically validated EAR metric
- **Audio Alarm**: Plays alert sound when drowsiness detected
- **Visual Feedback**: Shows eye regions, EAR values, and status on screen
- **Optimized Performance**: Configured for Raspberry Pi Zero 2W with efficient processing
- **Smooth Detection**: Uses moving average to reduce false positives

## How It Works

### Eye Aspect Ratio (EAR)

The system uses the Eye Aspect Ratio formula:

```
EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
```

Where p1-p6 are facial landmarks around each eye. When eyes are open, EAR is approximately 0.3. When closed, it drops below 0.2.

### Detection Algorithm

1. Capture video frame from camera
2. Detect face using Dlib's HOG-based detector
3. Extract 68 facial landmarks
4. Calculate EAR for left and right eyes
5. Average and smooth EAR values
6. If EAR < threshold for consecutive frames → trigger alarm

## Installation

### Raspberry Pi Zero 2W Setup

```bash
# Update system
sudo apt-get update
sudo apt-get upgrade -y

# Install system dependencies
sudo apt-get install -y \
    python3-pip \
    python3-opencv \
    cmake \
    build-essential \
    libopenblas-dev \
    liblapack-dev \
    libatlas-base-dev \
    libjpeg-dev \
    libpng-dev \
    libavcodec-dev \
    libavformat-dev \
    libswscale-dev \
    libv4l-dev \
    libxvidcore-dev \
    libx264-dev \
    libgtk-3-dev \
    libsdl2-dev \
    libsdl2-mixer-dev

# Install Python packages
pip3 install -r requirements.txt

# Download facial landmark predictor model
wget http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2
bunzip2 shape_predictor_68_face_landmarks.dat.bz2
```

### Desktop/Laptop Setup

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install requirements
pip install -r requirements.txt

# Download facial landmark predictor model
wget http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2
bunzip2 shape_predictor_68_face_landmarks.dat.bz2
# On Windows, extract using 7-Zip or similar
```

## Usage

### Basic Usage

```bash
python3 drowsiness_detector.py
```

### Camera Selection

If you have multiple cameras, modify the camera index:

```python
detector.run(camera_index=1)  # Use camera 1 instead of 0
```

### Adjusting Sensitivity

Modify these parameters in the code:

```python
self.EAR_THRESHOLD = 0.25  # Lower = more sensitive (detects earlier)
self.EAR_CONSEC_FRAMES = 20  # Higher = requires longer closure
```

## Controls

- **Press 'q'**: Quit the application
- The alarm stops automatically when eyes reopen

## Performance Optimization for Raspberry Pi

The code includes several optimizations:

1. **Resolution**: 640x480 (balance between accuracy and speed)
2. **Frame Rate**: 30 FPS cap
3. **Face Detection**: Set to upsampling=0 for faster processing
4. **EAR Smoothing**: Moving average reduces computation

### Expected Performance

- **Raspberry Pi Zero 2W**: 5-10 FPS
- **Raspberry Pi 4**: 15-25 FPS
- **Desktop/Laptop**: 30+ FPS

## Technical Details

### Eye Aspect Ratio Thresholds

- **Eyes Open**: EAR ≈ 0.25-0.35
- **Drowsy Threshold**: EAR < 0.25
- **Eyes Closed**: EAR ≈ 0.10-0.20

### Facial Landmarks Used

- **Left Eye**: Points 36-41
- **Right Eye**: Points 42-47

```
      37    38
    36        39
      41    40

      43    44
    42        45
      47    46
```

## Use Cases

1. **Driver Drowsiness Detection**: Vehicle safety systems
2. **Industrial Safety**: Monitor operators of heavy machinery
3. **Study/Work Monitoring**: Alert when fatigue detected
4. **Sleep Research**: Track eye closure patterns

## Future Enhancements

### CNN-Based Classification

For higher accuracy, you can integrate a CNN model:

```python
# Train a CNN to classify eye states
# Input: Cropped eye images
# Output: Open/Closed classification
# This can achieve 95%+ accuracy
```

### Multi-Modal Detection

Combine with other drowsiness indicators:
- Head pose estimation
- Yawning detection
- Blink frequency analysis
- Steering pattern analysis (for vehicles)

## Troubleshooting

### "shape_predictor_68_face_landmarks.dat not found"

Download the model file:
```bash
wget http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2
bunzip2 shape_predictor_68_face_landmarks.dat.bz2
```

### Low FPS on Raspberry Pi

1. Reduce resolution:
   ```python
   cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
   cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
   ```

2. Disable video display (headless mode):
   ```python
   # Comment out cv2.imshow() line
   # Run via SSH or terminal only
   ```

### Camera Not Detected

```bash
# List available cameras
ls /dev/video*

# Test camera
raspistill -o test.jpg  # Raspberry Pi
# or
v4l2-ctl --list-devices  # Linux
```

### No Alarm Sound

Ensure audio output is configured:
```bash
# Raspberry Pi
sudo raspi-config
# Navigate to: Advanced Options > Audio > Select output
```

## Hardware Requirements

### Minimum
- Raspberry Pi Zero 2W (or any Pi with camera)
- USB Camera or Pi Camera Module
- 512MB RAM
- MicroSD card (8GB+)

### Recommended
- Raspberry Pi 4 (2GB+ RAM)
- Pi Camera Module V2 or better
- Active cooling for sustained operation

## License

Open source - feel free to modify and use for your projects.

## Credits

- **Dlib**: Face detection and landmark prediction
- **OpenCV**: Computer vision and video processing
- **EAR Algorithm**: Based on research by Soukupová and Čech (2016)

## Safety Note

⚠️ **This system is for educational and research purposes. For actual driver safety applications, use professionally certified systems and always follow local regulations.**
