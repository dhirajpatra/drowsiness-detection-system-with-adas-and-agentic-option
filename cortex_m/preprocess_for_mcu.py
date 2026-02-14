"""
Python Preprocessing Script for Cortex-M Deployment
Converts camera input to format suitable for MCU processing
Creates optimized eye detection templates
"""

import cv2
import numpy as np
import pickle
import struct

class CortexMPreprocessor:
    """
    Preprocessor to prepare data for Cortex-M MCU deployment
    - Captures training images
    - Creates eye detection templates
    - Generates lookup tables
    - Exports C header files
    """
    
    def __init__(self, img_width=160, img_height=120):
        self.img_width = img_width
        self.img_height = img_height
        self.eye_templates = []
    
    def capture_training_images(self, num_samples=50):
        """Capture training images with different eye states"""
        print("Starting training image capture...")
        print("Position your face in the camera")
        print("Press SPACE to capture, Q to finish")
        
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        images = []
        labels = []  # 0 = eyes closed, 1 = eyes open
        
        while len(images) < num_samples:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Show instructions
            cv2.putText(frame, f"Samples: {len(images)}/{num_samples}", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(frame, "SPACE: Capture | Q: Finish", 
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            cv2.imshow("Training Capture", frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):
                # Resize to MCU resolution
                small_frame = cv2.resize(frame, (self.img_width, self.img_height))
                gray = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY)
                
                # Ask user for label
                print(f"\nSample {len(images) + 1}:")
                label_input = input("Eyes open (1) or closed (0)? ")
                label = int(label_input) if label_input in ['0', '1'] else 1
                
                images.append(gray)
                labels.append(label)
                print(f"Captured! Total: {len(images)}")
            
            elif key == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        return np.array(images), np.array(labels)
    
    def create_eye_templates(self, images, labels):
        """Create averaged eye templates for open and closed states"""
        open_eyes = images[labels == 1]
        closed_eyes = images[labels == 0]
        
        if len(open_eyes) > 0:
            open_template = np.mean(open_eyes, axis=0).astype(np.uint8)
        else:
            open_template = np.zeros((self.img_height, self.img_width), dtype=np.uint8)
        
        if len(closed_eyes) > 0:
            closed_template = np.mean(closed_eyes, axis=0).astype(np.uint8)
        else:
            closed_template = np.zeros((self.img_height, self.img_width), dtype=np.uint8)
        
        return open_template, closed_template
    
    def generate_c_header(self, open_template, closed_template, output_file="eye_templates.h"):
        """Generate C header file with templates"""
        with open(output_file, 'w') as f:
            f.write("/* Auto-generated eye templates for Cortex-M MCU */\n")
            f.write("/* Generated from training data */\n\n")
            f.write("#ifndef EYE_TEMPLATES_H\n")
            f.write("#define EYE_TEMPLATES_H\n\n")
            f.write("#include <stdint.h>\n\n")
            
            # Template dimensions
            f.write(f"#define TEMPLATE_WIDTH {self.img_width}\n")
            f.write(f"#define TEMPLATE_HEIGHT {self.img_height}\n\n")
            
            # Open eyes template
            f.write("const uint8_t open_eyes_template[TEMPLATE_HEIGHT][TEMPLATE_WIDTH] = {\n")
            for row in open_template:
                values = ", ".join([f"{val:3d}" for val in row])
                f.write(f"    {{{values}}},\n")
            f.write("};\n\n")
            
            # Closed eyes template
            f.write("const uint8_t closed_eyes_template[TEMPLATE_HEIGHT][TEMPLATE_WIDTH] = {\n")
            for row in closed_template:
                values = ", ".join([f"{val:3d}" for val in row])
                f.write(f"    {{{values}}},\n")
            f.write("};\n\n")
            
            f.write("#endif /* EYE_TEMPLATES_H */\n")
        
        print(f"C header file generated: {output_file}")
    
    def generate_threshold_lut(self, output_file="threshold_lut.h"):
        """Generate lookup table for threshold calculations"""
        with open(output_file, 'w') as f:
            f.write("/* Auto-generated lookup tables */\n\n")
            f.write("#ifndef THRESHOLD_LUT_H\n")
            f.write("#define THRESHOLD_LUT_H\n\n")
            f.write("#include <stdint.h>\n\n")
            
            # Square root LUT (for distance calculations)
            f.write("/* Square root lookup table (0-255) */\n")
            f.write("const uint8_t sqrt_lut[256] = {\n    ")
            sqrt_vals = [int(np.sqrt(i)) for i in range(256)]
            for i, val in enumerate(sqrt_vals):
                f.write(f"{val:3d}")
                if i < 255:
                    f.write(", ")
                if (i + 1) % 16 == 0 and i < 255:
                    f.write("\n    ")
            f.write("\n};\n\n")
            
            # Exponential LUT for smoothing
            f.write("/* Exponential smoothing weights */\n")
            f.write("const uint8_t exp_smooth_lut[10] = {\n    ")
            exp_vals = [int(100 * np.exp(-i/3)) for i in range(10)]
            f.write(", ".join([f"{val:3d}" for val in exp_vals]))
            f.write("\n};\n\n")
            
            f.write("#endif /* THRESHOLD_LUT_H */\n")
        
        print(f"Lookup tables generated: {output_file}")
    
    def test_preprocessing(self):
        """Test preprocessing pipeline with live camera"""
        print("\nTesting preprocessing...")
        cap = cv2.VideoCapture(0)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Resize to MCU resolution
            small = cv2.resize(frame, (self.img_width, self.img_height))
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            
            # Show original and processed
            display = cv2.resize(small, (320, 240))
            cv2.putText(display, f"{self.img_width}x{self.img_height}", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.imshow("MCU Preview", display)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()


def main():
    """Main preprocessing workflow"""
    print("=" * 60)
    print("Cortex-M Drowsiness Detection - Preprocessing Tool")
    print("=" * 60)
    
    preprocessor = CortexMPreprocessor(img_width=160, img_height=120)
    
    print("\nOptions:")
    print("1. Capture training images")
    print("2. Test preprocessing")
    print("3. Generate C headers")
    print("4. Exit")
    
    while True:
        choice = input("\nSelect option (1-4): ")
        
        if choice == '1':
            num_samples = int(input("Number of samples to capture (default 50): ") or "50")
            images, labels = preprocessor.capture_training_images(num_samples)
            
            # Create templates
            open_template, closed_template = preprocessor.create_eye_templates(images, labels)
            
            # Save templates
            np.save("open_eyes_template.npy", open_template)
            np.save("closed_eyes_template.npy", closed_template)
            print("Templates saved!")
            
            # Preview templates
            cv2.imshow("Open Eyes Template", cv2.resize(open_template, (320, 240)))
            cv2.imshow("Closed Eyes Template", cv2.resize(closed_template, (320, 240)))
            cv2.waitKey(2000)
            cv2.destroyAllWindows()
        
        elif choice == '2':
            preprocessor.test_preprocessing()
        
        elif choice == '3':
            try:
                # Load templates
                open_template = np.load("open_eyes_template.npy")
                closed_template = np.load("closed_eyes_template.npy")
                
                # Generate headers
                preprocessor.generate_c_header(open_template, closed_template)
                preprocessor.generate_threshold_lut()
                print("\nC header files generated successfully!")
            except FileNotFoundError:
                print("\nError: Templates not found. Capture training images first (option 1)")
        
        elif choice == '4':
            print("Exiting...")
            break
        
        else:
            print("Invalid option")


if __name__ == "__main__":
    main()
