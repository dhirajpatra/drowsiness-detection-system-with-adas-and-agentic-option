"""
Android Drowsiness Detection App
Built with Kivy for Android deployment
Optimized for Galaxy M07 and similar devices
"""

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.clock import Clock
from kivy.graphics.texture import Texture
from kivy.core.audio import SoundLoader
from kivy.core.window import Window

import cv2
import numpy as np
import mediapipe as mp
from collections import deque
import time

class DrowsinessDetectionWidget(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        
        # Detection parameters
        self.EAR_THRESHOLD = 0.21
        self.EAR_CONSEC_FRAMES = 15
        
        # State
        self.frame_counter = 0
        self.total_blinks = 0
        self.alarm_active = False
        self.ear_history = deque(maxlen=5)
        
        # MediaPipe setup
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Eye indices
        self.LEFT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
        self.RIGHT_EYE_INDICES = [362, 385, 387, 263, 373, 380]
        
        # UI Setup
        self.setup_ui()
        
        # Camera
        self.capture = None
        self.start_camera()
        
        # Update loop
        Clock.schedule_interval(self.update, 1.0 / 30.0)  # 30 FPS
    
    def setup_ui(self):
        """Setup user interface"""
        # Video display
        self.image = Image()
        self.add_widget(self.image)
        
        # Status panel
        status_layout = BoxLayout(orientation='vertical', size_hint_y=0.3)
        
        self.status_label = Label(
            text='Status: Initializing...',
            font_size='20sp',
            bold=True
        )
        status_layout.add_widget(self.status_label)
        
        self.metrics_label = Label(
            text='EAR: -- | Blinks: 0',
            font_size='16sp'
        )
        status_layout.add_widget(self.metrics_label)
        
        # Control buttons
        button_layout = BoxLayout(orientation='horizontal', size_hint_y=0.15)
        
        self.toggle_btn = Button(text='Stop', on_press=self.toggle_detection)
        button_layout.add_widget(self.toggle_btn)
        
        reset_btn = Button(text='Reset', on_press=self.reset_stats)
        button_layout.add_widget(reset_btn)
        
        status_layout.add_widget(button_layout)
        self.add_widget(status_layout)
    
    def start_camera(self):
        """Initialize camera"""
        # For Android, camera index might be different
        for cam_id in [0, 1, 2]:
            self.capture = cv2.VideoCapture(cam_id)
            if self.capture.isOpened():
                # Set resolution
                self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                break
    
    def calculate_ear(self, eye_landmarks):
        """Calculate Eye Aspect Ratio"""
        A = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
        B = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
        C = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
        
        if C < 0.01:
            return 0.3
        
        return (A + B) / (2.0 * C)
    
    def get_eye_landmarks(self, landmarks, indices, img_w, img_h):
        """Extract eye coordinates"""
        coords = []
        for idx in indices:
            landmark = landmarks[idx]
            x = int(landmark.x * img_w)
            y = int(landmark.y * img_h)
            coords.append([x, y])
        return np.array(coords)
    
    def process_frame(self, frame):
        """Process video frame"""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img_h, img_w = frame.shape[:2]
        
        results = self.face_mesh.process(rgb_frame)
        
        status = "NO FACE"
        ear_value = 0.0
        
        if results.multi_face_landmarks:
            face_landmarks = results.multi_face_landmarks[0]
            
            # Get eyes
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
            if len(self.ear_history) > 0:
                if self.ear_history[-1] > self.EAR_THRESHOLD and ear_value < self.EAR_THRESHOLD:
                    self.total_blinks += 1
            
            self.ear_history.append(ear_value)
            smooth_ear = np.mean(self.ear_history)
            
            # Draw eyes
            cv2.polylines(frame, [left_eye], True, (0, 255, 0), 2)
            cv2.polylines(frame, [right_eye], True, (0, 255, 0), 2)
            
            # Drowsiness detection
            if smooth_ear < self.EAR_THRESHOLD:
                self.frame_counter += 1
                if self.frame_counter >= self.EAR_CONSEC_FRAMES:
                    self.alarm_active = True
                    status = "DROWSY"
                    # Draw warning
                    cv2.putText(frame, "DROWSINESS!", (50, 50),
                               cv2.FONT_HERSHEY_BOLD, 1.5, (0, 0, 255), 3)
                else:
                    status = "CLOSING"
            else:
                self.frame_counter = 0
                self.alarm_active = False
                status = "ALERT"
        
        return frame, status, ear_value
    
    def update(self, dt):
        """Update callback"""
        if self.capture is None or not self.capture.isOpened():
            return
        
        ret, frame = self.capture.read()
        if not ret:
            return
        
        # Process
        frame, status, ear = self.process_frame(frame)
        
        # Update UI
        self.status_label.text = f'Status: {status}'
        if self.alarm_active:
            self.status_label.color = (1, 0, 0, 1)  # Red
        else:
            self.status_label.color = (0, 1, 0, 1)  # Green
        
        self.metrics_label.text = f'EAR: {ear:.3f} | Blinks: {self.total_blinks}'
        
        # Convert to texture
        buf = cv2.flip(frame, 0).tobytes()
        texture = Texture.create(size=(frame.shape[1], frame.shape[0]), colorfmt='bgr')
        texture.blit_buffer(buf, colorfmt='bgr', bufferfmt='ubyte')
        self.image.texture = texture
    
    def toggle_detection(self, instance):
        """Toggle detection on/off"""
        if self.capture and self.capture.isOpened():
            self.capture.release()
            self.toggle_btn.text = 'Start'
        else:
            self.start_camera()
            self.toggle_btn.text = 'Stop'
    
    def reset_stats(self, instance):
        """Reset statistics"""
        self.total_blinks = 0
        self.frame_counter = 0
    
    def on_stop(self):
        """Cleanup"""
        if self.capture:
            self.capture.release()
        self.face_mesh.close()


class DrowsinessDetectionApp(App):
    def build(self):
        self.title = 'Drowsiness Detection'
        return DrowsinessDetectionWidget()


if __name__ == '__main__':
    DrowsinessDetectionApp().run()
