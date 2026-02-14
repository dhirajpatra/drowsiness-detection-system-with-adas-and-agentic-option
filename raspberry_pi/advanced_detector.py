"""
Advanced Drowsiness Detection System with Logging and Statistics
"""

import cv2
import dlib
import numpy as np
from scipy.spatial import distance
import time
import pygame
from collections import deque
import json
from datetime import datetime
import csv

class AdvancedDrowsinessDetector:
    def __init__(self, log_file="drowsiness_log.csv"):
        # Configuration
        self.EAR_THRESHOLD = 0.25
        self.EAR_CONSEC_FRAMES = 20
        self.YAWN_THRESHOLD = 0.6  # Mouth Aspect Ratio for yawn detection
        
        # Counters
        self.frame_counter = 0
        self.total_blinks = 0
        self.total_drowsy_events = 0
        self.alarm_on = False
        
        # History tracking
        self.ear_history = deque(maxlen=10)
        self.mar_history = deque(maxlen=10)
        self.blink_history = deque(maxlen=300)  # Last 10 seconds at 30fps
        
        # Session tracking
        self.session_start = datetime.now()
        self.log_file = log_file
        self.init_log_file()
        
        # Models
        print("Loading models...")
        self.detector = dlib.get_frontal_face_detector()
        self.predictor = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")
        
        # Facial landmarks
        self.LEFT_EYE = list(range(36, 42))
        self.RIGHT_EYE = list(range(42, 48))
        self.MOUTH = list(range(48, 68))
        
        # Audio
        pygame.mixer.init()
        self.create_alarm_sound()
        
        # Statistics
        self.stats = {
            'total_frames': 0,
            'faces_detected': 0,
            'blinks': 0,
            'yawns': 0,
            'drowsy_events': 0,
            'avg_ear': 0,
            'min_ear': 1.0,
            'max_ear': 0
        }
    
    def init_log_file(self):
        """Initialize CSV log file"""
        with open(self.log_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Timestamp', 'Event', 'EAR', 'MAR', 'Status'])
    
    def log_event(self, event, ear, mar, status):
        """Log event to CSV file"""
        with open(self.log_file, 'a', newline='') as f:
            writer = csv.writer(f)
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
            writer.writerow([timestamp, event, f"{ear:.3f}", f"{mar:.3f}", status])
    
    def create_alarm_sound(self):
        """Generate alarm sound with multiple tones"""
        sample_rate = 22050
        duration = 0.3
        
        # Create a more urgent alarm with multiple frequencies
        t = np.linspace(0, duration, int(sample_rate * duration))
        wave1 = np.sin(2 * np.pi * 440 * t)  # A4
        wave2 = np.sin(2 * np.pi * 880 * t)  # A5
        
        wave = (wave1 + wave2) / 2
        wave = (wave * 32767 * 0.7).astype(np.int16)
        
        stereo_wave = np.column_stack((wave, wave))
        self.alarm_sound = pygame.sndarray.make_sound(stereo_wave)
    
    def eye_aspect_ratio(self, eye):
        """Calculate Eye Aspect Ratio"""
        A = distance.euclidean(eye[1], eye[5])
        B = distance.euclidean(eye[2], eye[4])
        C = distance.euclidean(eye[0], eye[3])
        return (A + B) / (2.0 * C)
    
    def mouth_aspect_ratio(self, mouth):
        """Calculate Mouth Aspect Ratio for yawn detection"""
        # Vertical distances
        A = distance.euclidean(mouth[13], mouth[19])  # 61, 67
        B = distance.euclidean(mouth[14], mouth[18])  # 62, 66
        C = distance.euclidean(mouth[15], mouth[17])  # 63, 65
        
        # Horizontal distance
        D = distance.euclidean(mouth[0], mouth[6])  # 48, 54
        
        return (A + B + C) / (3.0 * D)
    
    def detect_blink(self, ear):
        """Detect eye blink"""
        was_open = len(self.ear_history) > 0 and self.ear_history[-1] > self.EAR_THRESHOLD
        is_closed = ear < self.EAR_THRESHOLD
        
        if was_open and is_closed:
            return True
        return False
    
    def get_landmarks(self, gray, rect):
        """Extract facial landmarks"""
        shape = self.predictor(gray, rect)
        coords = np.zeros((68, 2), dtype=int)
        for i in range(68):
            coords[i] = (shape.part(i).x, shape.part(i).y)
        return coords
    
    def draw_stats_panel(self, frame):
        """Draw statistics panel on frame"""
        panel_height = 150
        panel = np.zeros((panel_height, frame.shape[1], 3), dtype=np.uint8)
        panel[:] = (40, 40, 40)
        
        # Session duration
        duration = (datetime.now() - self.session_start).total_seconds()
        mins = int(duration // 60)
        secs = int(duration % 60)
        
        stats_text = [
            f"Session: {mins}m {secs}s",
            f"Blinks: {self.stats['blinks']}",
            f"Yawns: {self.stats['yawns']}",
            f"Drowsy Events: {self.stats['drowsy_events']}",
            f"Avg EAR: {self.stats['avg_ear']:.3f}",
            f"Blink Rate: {self.calculate_blink_rate():.1f}/min"
        ]
        
        y_offset = 25
        for i, text in enumerate(stats_text):
            cv2.putText(panel, text, (10, y_offset + i * 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Combine with frame
        combined = np.vstack([frame, panel])
        return combined
    
    def calculate_blink_rate(self):
        """Calculate blinks per minute"""
        if len(self.blink_history) < 2:
            return 0.0
        
        recent_blinks = sum(self.blink_history)
        time_window = len(self.blink_history) / 30.0  # Assuming 30 fps
        
        if time_window > 0:
            return (recent_blinks / time_window) * 60
        return 0.0
    
    def process_frame(self, frame):
        """Process frame with advanced features"""
        self.stats['total_frames'] += 1
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        faces = self.detector(gray, 0)
        
        current_blink = False
        current_yawn = False
        
        for face in faces:
            self.stats['faces_detected'] += 1
            landmarks = self.get_landmarks(gray, face)
            
            # Eye analysis
            left_eye = landmarks[self.LEFT_EYE]
            right_eye = landmarks[self.RIGHT_EYE]
            left_ear = self.eye_aspect_ratio(left_eye)
            right_ear = self.eye_aspect_ratio(right_eye)
            ear = (left_ear + right_ear) / 2.0
            
            # Blink detection
            if self.detect_blink(ear):
                current_blink = True
                self.stats['blinks'] += 1
                self.log_event('BLINK', ear, 0, 'ALERT')
            
            self.ear_history.append(ear)
            smooth_ear = np.mean(self.ear_history)
            
            # Update EAR statistics
            self.stats['avg_ear'] = smooth_ear
            self.stats['min_ear'] = min(self.stats['min_ear'], smooth_ear)
            self.stats['max_ear'] = max(self.stats['max_ear'], smooth_ear)
            
            # Mouth analysis for yawn detection
            mouth = landmarks[self.MOUTH]
            mar = self.mouth_aspect_ratio(mouth)
            self.mar_history.append(mar)
            smooth_mar = np.mean(self.mar_history)
            
            if smooth_mar > self.YAWN_THRESHOLD:
                current_yawn = True
                self.stats['yawns'] += 1
                cv2.putText(frame, "YAWN DETECTED!", (10, 120),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
                self.log_event('YAWN', smooth_ear, smooth_mar, 'ALERT')
            
            # Draw facial features
            hull_left = cv2.convexHull(left_eye)
            hull_right = cv2.convexHull(right_eye)
            hull_mouth = cv2.convexHull(mouth)
            
            cv2.drawContours(frame, [hull_left], -1, (0, 255, 0), 1)
            cv2.drawContours(frame, [hull_right], -1, (0, 255, 0), 1)
            cv2.drawContours(frame, [hull_mouth], -1, (255, 0, 0), 1)
            
            # Drowsiness detection
            if smooth_ear < self.EAR_THRESHOLD:
                self.frame_counter += 1
                
                if self.frame_counter >= self.EAR_CONSEC_FRAMES:
                    if not self.alarm_on:
                        self.alarm_on = True
                        self.stats['drowsy_events'] += 1
                        self.alarm_sound.play(-1)
                        self.log_event('DROWSY_START', smooth_ear, smooth_mar, 'DROWSY')
                    
                    cv2.putText(frame, "!!! DROWSINESS ALERT !!!", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                if self.frame_counter > 0:
                    self.frame_counter = 0
                if self.alarm_on:
                    self.alarm_on = False
                    self.alarm_sound.stop()
                    self.log_event('DROWSY_END', smooth_ear, smooth_mar, 'ALERT')
            
            # Display metrics
            cv2.putText(frame, f"EAR: {smooth_ear:.3f}", (300, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, f"MAR: {smooth_mar:.3f}", (300, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            status = "DROWSY" if self.frame_counter >= self.EAR_CONSEC_FRAMES else "ALERT"
            color = (0, 0, 255) if status == "DROWSY" else (0, 255, 0)
            cv2.putText(frame, f"Status: {status}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        # Update blink history
        self.blink_history.append(1 if current_blink else 0)
        
        return frame
    
    def save_session_stats(self):
        """Save session statistics to JSON"""
        stats_file = f"session_{self.session_start.strftime('%Y%m%d_%H%M%S')}.json"
        
        session_data = {
            'start_time': self.session_start.isoformat(),
            'end_time': datetime.now().isoformat(),
            'duration_seconds': (datetime.now() - self.session_start).total_seconds(),
            'statistics': self.stats
        }
        
        with open(stats_file, 'w') as f:
            json.dump(session_data, f, indent=2)
        
        print(f"\nSession statistics saved to {stats_file}")
    
    def run(self, camera_index=0):
        """Main loop"""
        print("Starting advanced drowsiness detection...")
        cap = cv2.VideoCapture(camera_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        fps_start = time.time()
        fps_counter = 0
        fps = 0
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame = self.process_frame(frame)
                
                # Calculate FPS
                fps_counter += 1
                if time.time() - fps_start >= 1.0:
                    fps = fps_counter
                    fps_counter = 0
                    fps_start = time.time()
                
                cv2.putText(frame, f"FPS: {fps}", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
                # Add stats panel
                frame_with_stats = self.draw_stats_panel(frame)
                
                cv2.imshow("Advanced Drowsiness Detection", frame_with_stats)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
            if self.alarm_on:
                self.alarm_sound.stop()
            pygame.mixer.quit()
            
            self.save_session_stats()
            print("\nFinal Statistics:")
            for key, value in self.stats.items():
                print(f"  {key}: {value}")

def main():
    try:
        detector = AdvancedDrowsinessDetector()
        detector.run()
    except FileNotFoundError:
        print("\nERROR: shape_predictor_68_face_landmarks.dat not found!")
        print("Download from: http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
