"""
Mobile Drowsiness Detection System
Optimized for Android devices (Galaxy M07 and similar)
Uses lightweight models and mobile-optimized processing
"""

import cv2
import numpy as np
from scipy.spatial import distance
import time
from collections import deque
import mediapipe as mp
import warnings
warnings.filterwarnings('ignore')

class MobileDrowsinessDetector:
    """
    Lightweight drowsiness detector optimized for mobile devices
    Uses MediaPipe instead of Dlib for better mobile performance
    """
    
    def __init__(self, camera_id=0):
        # Detection parameters
        self.EAR_THRESHOLD = 0.21
        self.EAR_CONSEC_FRAMES = 15  # Lower for faster mobile response
        self.PERCLOS_WINDOW = 30  # 1 second at 30fps
        
        # Counters
        self.frame_counter = 0
        self.total_blinks = 0
        self.alarm_active = False
        
        # History buffers
        self.ear_history = deque(maxlen=5)  # Smaller for mobile
        self.perclos_buffer = deque(maxlen=self.PERCLOS_WINDOW)
        
        # MediaPipe Face Mesh (much lighter than Dlib)
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Eye landmark indices for MediaPipe (468 landmarks)
        # Left eye: 33, 160, 158, 133, 153, 144
        # Right eye: 362, 385, 387, 263, 373, 380
        self.LEFT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
        self.RIGHT_EYE_INDICES = [362, 385, 387, 263, 373, 380]
        
        # Mobile camera settings
        self.camera_id = camera_id
        self.frame_width = 640  # Lower resolution for mobile
        self.frame_height = 480
        
        # Performance tracking
        self.fps = 0
        self.process_time = 0
        
        print("Mobile Drowsiness Detector initialized")
        print("Using MediaPipe Face Mesh for efficient processing")
    
    def calculate_ear(self, eye_landmarks):
        """
        Calculate Eye Aspect Ratio from landmarks
        More efficient version for mobile
        """
        # Vertical distances
        A = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
        B = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
        
        # Horizontal distance
        C = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
        
        # Avoid division by zero
        if C < 0.01:
            return 0.3
        
        ear = (A + B) / (2.0 * C)
        return ear
    
    def get_eye_landmarks(self, landmarks, indices, img_w, img_h):
        """Extract eye landmark coordinates"""
        coords = []
        for idx in indices:
            landmark = landmarks[idx]
            x = int(landmark.x * img_w)
            y = int(landmark.y * img_h)
            coords.append([x, y])
        return np.array(coords)
    
    def calculate_perclos(self):
        """
        Calculate PERCLOS (Percentage of Eye Closure)
        Standard drowsiness metric used in automotive industry
        """
        if len(self.perclos_buffer) < self.PERCLOS_WINDOW:
            return 0.0
        
        closed_frames = sum(1 for ear in self.perclos_buffer if ear < self.EAR_THRESHOLD)
        perclos = (closed_frames / len(self.perclos_buffer)) * 100
        return perclos
    
    def detect_blink(self, current_ear):
        """Detect eye blinks"""
        if len(self.ear_history) < 2:
            return False
        
        # Blink: transition from open to closed to open
        prev_ear = self.ear_history[-1]
        was_open = prev_ear > self.EAR_THRESHOLD
        is_closed = current_ear < self.EAR_THRESHOLD
        
        if was_open and is_closed:
            return True
        return False
    
    def draw_eye_landmarks(self, frame, landmarks, img_w, img_h):
        """Draw eye landmarks on frame"""
        # Left eye
        left_eye = self.get_eye_landmarks(landmarks, self.LEFT_EYE_INDICES, img_w, img_h)
        # Right eye
        right_eye = self.get_eye_landmarks(landmarks, self.RIGHT_EYE_INDICES, img_w, img_h)
        
        # Draw polygons
        cv2.polylines(frame, [left_eye], True, (0, 255, 0), 1)
        cv2.polylines(frame, [right_eye], True, (0, 255, 0), 1)
        
        return left_eye, right_eye
    
    def process_frame(self, frame):
        """Process single frame - optimized for mobile"""
        start_time = time.time()
        
        # Convert to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img_h, img_w = frame.shape[:2]
        
        # Process with MediaPipe
        results = self.face_mesh.process(rgb_frame)
        
        status = "NO FACE"
        ear_value = 0.0
        perclos = 0.0
        
        if results.multi_face_landmarks:
            face_landmarks = results.multi_face_landmarks[0]
            
            # Get eye landmarks
            left_eye = self.get_eye_landmarks(
                face_landmarks.landmark, 
                self.LEFT_EYE_INDICES, 
                img_w, img_h
            )
            right_eye = self.get_eye_landmarks(
                face_landmarks.landmark, 
                self.RIGHT_EYE_INDICES, 
                img_w, img_h
            )
            
            # Calculate EAR
            left_ear = self.calculate_ear(left_eye)
            right_ear = self.calculate_ear(right_eye)
            ear_value = (left_ear + right_ear) / 2.0
            
            # Blink detection
            if self.detect_blink(ear_value):
                self.total_blinks += 1
            
            # Update histories
            self.ear_history.append(ear_value)
            self.perclos_buffer.append(ear_value)
            
            # Smooth EAR
            smooth_ear = np.mean(self.ear_history)
            
            # Calculate PERCLOS
            perclos = self.calculate_perclos()
            
            # Draw eyes
            cv2.polylines(frame, [left_eye], True, (0, 255, 0), 2)
            cv2.polylines(frame, [right_eye], True, (0, 255, 0), 2)
            
            # Drowsiness detection
            if smooth_ear < self.EAR_THRESHOLD:
                self.frame_counter += 1
                
                if self.frame_counter >= self.EAR_CONSEC_FRAMES:
                    self.alarm_active = True
                    status = "DROWSY"
                else:
                    status = "CLOSING"
            else:
                self.frame_counter = 0
                self.alarm_active = False
                status = "ALERT"
            
            # Visual feedback
            if self.alarm_active:
                # Red overlay for drowsiness
                overlay = frame.copy()
                cv2.rectangle(overlay, (0, 0), (img_w, 100), (0, 0, 255), -1)
                cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
                
                cv2.putText(frame, "!!! DROWSINESS ALERT !!!", 
                           (20, 50), cv2.FONT_HERSHEY_BOLD, 1.0, (255, 255, 255), 3)
        
        # Display metrics
        self.process_time = (time.time() - start_time) * 1000  # ms
        
        return frame, status, ear_value, perclos
    
    def draw_hud(self, frame, status, ear, perclos):
        """Draw heads-up display with metrics"""
        h, w = frame.shape[:2]
        
        # Status color
        if status == "DROWSY":
            color = (0, 0, 255)  # Red
        elif status == "CLOSING":
            color = (0, 165, 255)  # Orange
        elif status == "ALERT":
            color = (0, 255, 0)  # Green
        else:
            color = (128, 128, 128)  # Gray
        
        # Info panel background
        panel_height = 140
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, h - panel_height), (w, h), (40, 40, 40), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # Draw metrics
        y_start = h - 120
        line_height = 25
        
        metrics = [
            f"Status: {status}",
            f"EAR: {ear:.3f}",
            f"PERCLOS: {perclos:.1f}%",
            f"Blinks: {self.total_blinks}",
            f"FPS: {self.fps}",
            f"Process: {self.process_time:.1f}ms"
        ]
        
        for i, text in enumerate(metrics):
            cv2.putText(frame, text, (10, y_start + i * line_height),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Status indicator (top right)
        cv2.circle(frame, (w - 30, 30), 15, color, -1)
        cv2.circle(frame, (w - 30, 30), 15, (255, 255, 255), 2)
        
        return frame
    
    def run(self):
        """Main loop for mobile detection"""
        print(f"\nStarting mobile camera (ID: {self.camera_id})...")
        
        # Try different camera IDs for mobile
        cap = None
        for cam_id in [self.camera_id, 0, 1, 2]:
            cap = cv2.VideoCapture(cam_id)
            if cap.isOpened():
                print(f"✓ Camera {cam_id} opened successfully")
                break
            cap.release()
        
        if not cap or not cap.isOpened():
            print("✗ Error: Could not open camera")
            return
        
        # Set camera properties
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_height)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Auto-exposure for better mobile camera performance
        cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.75)
        
        print("\nMobile Drowsiness Detection Running")
        print("Press 'q' to quit, 's' to screenshot, 'r' to reset stats")
        
        fps_start = time.time()
        fps_counter = 0
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("Failed to capture frame")
                    break
                
                # Process frame
                frame, status, ear, perclos = self.process_frame(frame)
                
                # Draw HUD
                frame = self.draw_hud(frame, status, ear, perclos)
                
                # Calculate FPS
                fps_counter += 1
                elapsed = time.time() - fps_start
                if elapsed >= 1.0:
                    self.fps = int(fps_counter / elapsed)
                    fps_counter = 0
                    fps_start = time.time()
                
                # Display
                cv2.imshow("Mobile Drowsiness Detection", frame)
                
                # Handle key presses
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    # Save screenshot
                    filename = f"screenshot_{int(time.time())}.jpg"
                    cv2.imwrite(filename, frame)
                    print(f"Screenshot saved: {filename}")
                elif key == ord('r'):
                    # Reset statistics
                    self.total_blinks = 0
                    self.frame_counter = 0
                    print("Statistics reset")
        
        except KeyboardInterrupt:
            print("\nStopped by user")
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.face_mesh.close()
            print("\nSession ended")
            print(f"Total blinks detected: {self.total_blinks}")


def main():
    """Main entry point"""
    print("=" * 60)
    print("Mobile Drowsiness Detection System")
    print("Optimized for Android devices (Galaxy M07, etc.)")
    print("=" * 60)
    
    try:
        detector = MobileDrowsinessDetector(camera_id=0)
        detector.run()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
