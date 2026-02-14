"""
Real-Time Drowsiness Detection System
Uses OpenCV and Dlib for facial landmark detection
Optimized for Raspberry Pi Zero 2W
"""

import cv2
import dlib
import numpy as np
from scipy.spatial import distance
import time
import pygame
from collections import deque

# Initialize pygame for alarm sound
pygame.mixer.init()

class DrowsinessDetector:
    def __init__(self):
        # Eye Aspect Ratio (EAR) threshold
        self.EAR_THRESHOLD = 0.25
        self.EAR_CONSEC_FRAMES = 20  # Number of consecutive frames for drowsiness
        
        # Initialize counters
        self.frame_counter = 0
        self.alarm_on = False
        
        # Store recent EAR values for smoothing
        self.ear_history = deque(maxlen=10)
        
        # Initialize face detector and landmark predictor
        print("Loading models...")
        self.detector = dlib.get_frontal_face_detector()
        self.predictor = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")
        
        # Facial landmark indices for eyes
        self.LEFT_EYE = list(range(36, 42))
        self.RIGHT_EYE = list(range(42, 48))
        
        # Create alarm sound (beep)
        self.create_alarm_sound()
        
    def create_alarm_sound(self):
        """Generate a simple beep sound"""
        sample_rate = 22050
        duration = 0.5
        frequency = 440  # A4 note
        
        t = np.linspace(0, duration, int(sample_rate * duration))
        wave = np.sin(2 * np.pi * frequency * t)
        wave = (wave * 32767).astype(np.int16)
        
        # Convert to stereo
        stereo_wave = np.column_stack((wave, wave))
        sound = pygame.sndarray.make_sound(stereo_wave)
        self.alarm_sound = sound
    
    def eye_aspect_ratio(self, eye):
        """
        Calculate Eye Aspect Ratio (EAR)
        EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
        """
        # Vertical distances
        A = distance.euclidean(eye[1], eye[5])
        B = distance.euclidean(eye[2], eye[4])
        
        # Horizontal distance
        C = distance.euclidean(eye[0], eye[3])
        
        # EAR calculation
        ear = (A + B) / (2.0 * C)
        return ear
    
    def get_landmarks(self, gray, rect):
        """Extract facial landmarks"""
        shape = self.predictor(gray, rect)
        coords = np.zeros((68, 2), dtype=int)
        for i in range(68):
            coords[i] = (shape.part(i).x, shape.part(i).y)
        return coords
    
    def draw_eye_region(self, frame, eye_points):
        """Draw convex hull around eye"""
        hull = cv2.convexHull(eye_points)
        cv2.drawContours(frame, [hull], -1, (0, 255, 0), 1)
    
    def process_frame(self, frame):
        """Process a single frame for drowsiness detection"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = self.detector(gray, 0)
        
        for face in faces:
            # Get facial landmarks
            landmarks = self.get_landmarks(gray, face)
            
            # Extract eye coordinates
            left_eye = landmarks[self.LEFT_EYE]
            right_eye = landmarks[self.RIGHT_EYE]
            
            # Calculate EAR for both eyes
            left_ear = self.eye_aspect_ratio(left_eye)
            right_ear = self.eye_aspect_ratio(right_eye)
            
            # Average EAR
            ear = (left_ear + right_ear) / 2.0
            self.ear_history.append(ear)
            
            # Smooth EAR using moving average
            smooth_ear = np.mean(self.ear_history)
            
            # Draw eye regions
            self.draw_eye_region(frame, left_eye)
            self.draw_eye_region(frame, right_eye)
            
            # Check for drowsiness
            if smooth_ear < self.EAR_THRESHOLD:
                self.frame_counter += 1
                
                if self.frame_counter >= self.EAR_CONSEC_FRAMES:
                    if not self.alarm_on:
                        self.alarm_on = True
                        self.alarm_sound.play(-1)  # Loop alarm
                    
                    # Draw warning
                    cv2.putText(frame, "DROWSINESS ALERT!", (10, 30),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                self.frame_counter = 0
                if self.alarm_on:
                    self.alarm_on = False
                    self.alarm_sound.stop()
            
            # Display EAR value
            cv2.putText(frame, f"EAR: {smooth_ear:.2f}", (300, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Display status
            status = "DROWSY" if self.frame_counter >= self.EAR_CONSEC_FRAMES else "ALERT"
            color = (0, 0, 255) if status == "DROWSY" else (0, 255, 0)
            cv2.putText(frame, f"Status: {status}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        return frame
    
    def run(self, camera_index=0):
        """Main loop for video capture and processing"""
        print("Starting camera...")
        cap = cv2.VideoCapture(camera_index)
        
        # Set camera properties for Raspberry Pi optimization
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        print("Drowsiness detection started. Press 'q' to quit.")
        
        fps_start_time = time.time()
        fps_counter = 0
        fps = 0
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("Failed to capture frame")
                    break
                
                # Process frame
                frame = self.process_frame(frame)
                
                # Calculate FPS
                fps_counter += 1
                if time.time() - fps_start_time >= 1.0:
                    fps = fps_counter
                    fps_counter = 0
                    fps_start_time = time.time()
                
                # Display FPS
                cv2.putText(frame, f"FPS: {fps}", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
                # Show frame
                cv2.imshow("Drowsiness Detection", frame)
                
                # Check for quit
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
            if self.alarm_on:
                self.alarm_sound.stop()
            pygame.mixer.quit()
            print("System stopped.")

def main():
    try:
        detector = DrowsinessDetector()
        detector.run()
    except FileNotFoundError:
        print("\nERROR: shape_predictor_68_face_landmarks.dat not found!")
        print("Please download it from:")
        print("http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2")
        print("\nExtract and place it in the same directory as this script.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
