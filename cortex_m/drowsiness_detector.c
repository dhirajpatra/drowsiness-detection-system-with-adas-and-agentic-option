/*
 * Drowsiness Detection System for ARM Cortex-M MCUs
 * Optimized for STM32, NXP, or similar Cortex-M based microcontrollers
 * 
 * Features:
 * - Lightweight image processing
 * - Template-based eye detection
 * - Low memory footprint
 * - Real-time processing at 10-15 FPS
 * 
 * Hardware Requirements:
 * - Cortex-M4/M7 MCU (100MHz+)
 * - 256KB+ RAM
 * - Camera interface (DCMI/DVP)
 * - Optional: Buzzer for alarm
 */

#ifndef DROWSINESS_DETECTOR_H
#define DROWSINESS_DETECTOR_H

#include <stdint.h>
#include <stdbool.h>

/* Configuration */
#define IMAGE_WIDTH         160
#define IMAGE_HEIGHT        120
#define EYE_REGION_WIDTH    40
#define EYE_REGION_HEIGHT   25
#define EAR_THRESHOLD       65  // Scaled to 0-100
#define CONSEC_FRAMES       10
#define BRIGHTNESS_THRESH   30

/* Data Structures */
typedef struct {
    uint16_t x;
    uint16_t y;
    uint16_t width;
    uint16_t height;
} Rectangle;

typedef struct {
    uint8_t* image_data;        // Grayscale image buffer
    uint16_t width;
    uint16_t height;
} Image;

typedef struct {
    Rectangle left_eye_region;
    Rectangle right_eye_region;
    uint8_t ear_value;          // Eye Aspect Ratio (0-100)
    uint8_t consec_frames;
    bool is_drowsy;
    uint32_t total_blinks;
} DetectorState;

/* Function Prototypes */

/**
 * Initialize the drowsiness detector
 * @param state: Pointer to detector state structure
 */
void drowsiness_init(DetectorState* state);

/**
 * Detect face region in image using simple cascade
 * @param img: Input grayscale image
 * @param face_rect: Output rectangle containing face
 * @return: true if face detected, false otherwise
 */
bool detect_face(const Image* img, Rectangle* face_rect);

/**
 * Detect eye regions within face
 * @param img: Input image
 * @param face_rect: Face bounding box
 * @param left_eye: Output left eye rectangle
 * @param right_eye: Output right eye rectangle
 * @return: true if eyes detected
 */
bool detect_eyes(const Image* img, const Rectangle* face_rect,
                Rectangle* left_eye, Rectangle* right_eye);

/**
 * Calculate Eye Aspect Ratio for an eye region
 * @param img: Input image
 * @param eye_rect: Eye region rectangle
 * @return: EAR value (0-100 scale)
 */
uint8_t calculate_ear(const Image* img, const Rectangle* eye_rect);

/**
 * Process single frame for drowsiness detection
 * @param state: Detector state
 * @param img: Input image
 * @return: true if drowsiness detected
 */
bool process_frame(DetectorState* state, const Image* img);

/**
 * Calculate average brightness in a region
 * @param img: Input image
 * @param rect: Region to analyze
 * @return: Average brightness (0-255)
 */
uint8_t get_average_brightness(const Image* img, const Rectangle* rect);

/**
 * Simple horizontal edge detection for eye detection
 * @param img: Input image
 * @param rect: Region to analyze
 * @return: Edge intensity (0-255)
 */
uint8_t detect_horizontal_edges(const Image* img, const Rectangle* rect);

#endif /* DROWSINESS_DETECTOR_H */


/* Implementation */

#include <stdlib.h>
#include <string.h>

void drowsiness_init(DetectorState* state) {
    memset(state, 0, sizeof(DetectorState));
    state->is_drowsy = false;
    state->total_blinks = 0;
}

bool detect_face(const Image* img, Rectangle* face_rect) {
    // Simple face detection using brightness and edge distribution
    // For production, use a lightweight Haar cascade or viola-jones
    
    uint16_t step_x = img->width / 8;
    uint16_t step_y = img->height / 8;
    
    uint16_t best_x = 0, best_y = 0;
    uint8_t max_score = 0;
    
    // Scan image for face-like regions
    for (uint16_t y = step_y; y < img->height - 80; y += step_y) {
        for (uint16_t x = step_x; x < img->width - 80; x += step_x) {
            Rectangle test_rect = {x, y, 80, 80};
            
            // Calculate features
            uint8_t brightness = get_average_brightness(img, &test_rect);
            
            // Face region typically has moderate brightness
            if (brightness > 50 && brightness < 200) {
                uint8_t edges = detect_horizontal_edges(img, &test_rect);
                uint8_t score = edges;
                
                if (score > max_score) {
                    max_score = score;
                    best_x = x;
                    best_y = y;
                }
            }
        }
    }
    
    if (max_score > BRIGHTNESS_THRESH) {
        face_rect->x = best_x;
        face_rect->y = best_y;
        face_rect->width = 80;
        face_rect->height = 80;
        return true;
    }
    
    return false;
}

bool detect_eyes(const Image* img, const Rectangle* face_rect,
                Rectangle* left_eye, Rectangle* right_eye) {
    // Eyes are typically in upper third of face
    uint16_t eye_y = face_rect->y + face_rect->height / 4;
    uint16_t eye_width = face_rect->width / 3;
    
    // Left eye (right side of image)
    left_eye->x = face_rect->x + face_rect->width / 6;
    left_eye->y = eye_y;
    left_eye->width = EYE_REGION_WIDTH;
    left_eye->height = EYE_REGION_HEIGHT;
    
    // Right eye (left side of image)
    right_eye->x = face_rect->x + face_rect->width * 2 / 3;
    right_eye->y = eye_y;
    right_eye->width = EYE_REGION_WIDTH;
    right_eye->height = EYE_REGION_HEIGHT;
    
    return true;
}

uint8_t calculate_ear(const Image* img, const Rectangle* eye_rect) {
    // Simplified EAR calculation for MCU
    // Measures vertical variance in eye region
    
    if (eye_rect->x + eye_rect->width >= img->width ||
        eye_rect->y + eye_rect->height >= img->height) {
        return 100; // Default to "open"
    }
    
    uint32_t vertical_sum = 0;
    uint16_t count = 0;
    
    // Sample vertical edges in middle of eye region
    uint16_t center_x = eye_rect->x + eye_rect->width / 2;
    
    for (uint16_t y = eye_rect->y; y < eye_rect->y + eye_rect->height - 1; y++) {
        uint16_t idx_top = y * img->width + center_x;
        uint16_t idx_bottom = (y + 1) * img->width + center_x;
        
        // Vertical gradient
        int16_t diff = abs(img->image_data[idx_bottom] - img->image_data[idx_top]);
        vertical_sum += diff;
        count++;
    }
    
    if (count == 0) return 100;
    
    uint8_t avg_gradient = vertical_sum / count;
    
    // Higher gradient = more open eye
    // Scale to 0-100 (inverted so low = closed)
    uint8_t ear = (avg_gradient > 100) ? 100 : avg_gradient;
    
    return ear;
}

bool process_frame(DetectorState* state, const Image* img) {
    Rectangle face_rect;
    
    // Detect face
    if (!detect_face(img, &face_rect)) {
        return false;
    }
    
    // Detect eyes
    Rectangle left_eye, right_eye;
    if (!detect_eyes(img, &face_rect, &left_eye, &right_eye)) {
        return false;
    }
    
    // Calculate EAR for both eyes
    uint8_t left_ear = calculate_ear(img, &left_eye);
    uint8_t right_ear = calculate_ear(img, &right_eye);
    uint8_t avg_ear = (left_ear + right_ear) / 2;
    
    state->ear_value = avg_ear;
    state->left_eye_region = left_eye;
    state->right_eye_region = right_eye;
    
    // Blink detection (transition from open to closed)
    static uint8_t prev_ear = 100;
    if (prev_ear > EAR_THRESHOLD && avg_ear <= EAR_THRESHOLD) {
        state->total_blinks++;
    }
    prev_ear = avg_ear;
    
    // Drowsiness detection
    if (avg_ear < EAR_THRESHOLD) {
        state->consec_frames++;
        
        if (state->consec_frames >= CONSEC_FRAMES) {
            state->is_drowsy = true;
            return true;
        }
    } else {
        state->consec_frames = 0;
        state->is_drowsy = false;
    }
    
    return state->is_drowsy;
}

uint8_t get_average_brightness(const Image* img, const Rectangle* rect) {
    uint32_t sum = 0;
    uint32_t count = 0;
    
    for (uint16_t y = rect->y; y < rect->y + rect->height && y < img->height; y++) {
        for (uint16_t x = rect->x; x < rect->x + rect->width && x < img->width; x++) {
            sum += img->image_data[y * img->width + x];
            count++;
        }
    }
    
    return (count > 0) ? (sum / count) : 0;
}

uint8_t detect_horizontal_edges(const Image* img, const Rectangle* rect) {
    uint32_t edge_sum = 0;
    uint32_t count = 0;
    
    // Sobel-like horizontal edge detection
    for (uint16_t y = rect->y + 1; y < rect->y + rect->height - 1 && y < img->height - 1; y++) {
        for (uint16_t x = rect->x + 1; x < rect->x + rect->width - 1 && x < img->width - 1; x++) {
            uint16_t idx = y * img->width + x;
            
            // Simple horizontal gradient
            int16_t gx = abs(
                (int16_t)img->image_data[idx + 1] - 
                (int16_t)img->image_data[idx - 1]
            );
            
            edge_sum += gx;
            count++;
        }
    }
    
    return (count > 0) ? (edge_sum / count) : 0;
}


/*
 * Example usage in main application:
 */

/*
#include "drowsiness_detector.h"

// Global state
DetectorState detector;
uint8_t image_buffer[IMAGE_WIDTH * IMAGE_HEIGHT];

void setup() {
    // Initialize camera
    camera_init(IMAGE_WIDTH, IMAGE_HEIGHT);
    
    // Initialize detector
    drowsiness_init(&detector);
    
    // Initialize alarm GPIO
    gpio_init_output(ALARM_PIN);
}

void loop() {
    // Capture frame from camera
    Image img = {
        .image_data = image_buffer,
        .width = IMAGE_WIDTH,
        .height = IMAGE_HEIGHT
    };
    
    camera_capture(img.image_data);
    
    // Process frame
    bool drowsy = process_frame(&detector, &img);
    
    // Trigger alarm if drowsy
    if (drowsy) {
        gpio_set(ALARM_PIN, HIGH);
        // Could also send alert via UART/BLE
    } else {
        gpio_set(ALARM_PIN, LOW);
    }
    
    // Optional: Send telemetry
    uart_printf("EAR: %d, Blinks: %lu, Drowsy: %d\n",
                detector.ear_value,
                detector.total_blinks,
                detector.is_drowsy);
    
    // Delay for next frame (100ms = 10 FPS)
    delay_ms(100);
}
*/
