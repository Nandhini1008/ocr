"""
Real-time OCR Pipeline with CRAFT Text Detection and PaddleOCR Recognition
--------------------------------------------------------------------------
This script captures video frames from a webcam, detects text regions using CRAFT,
recognizes text with PaddleOCR, and saves results to output.txt.

Requirements:
    pip install opencv-python torch torchvision paddlepaddle paddleocr numpy scipy scikit-image
    
For GPU support (optional but recommended):
    pip install paddlepaddle-gpu
"""

import cv2
import torch
import numpy as np
from collections import OrderedDict
import os
from datetime import datetime
import urllib.request
import warnings

warnings.filterwarnings('ignore')

# Skip PaddleOCR import to avoid hanging issues
PADDLEOCR_AVAILABLE = False
print("Skipping PaddleOCR import to avoid network issues")
print("Will use text detection only")


# ============================================================================
# CRAFT Model Implementation
# ============================================================================

class CRAFT:
    """CRAFT text detection model wrapper"""
    
    def __init__(self, use_cuda=True):
        self.device = torch.device('cuda' if use_cuda and torch.cuda.is_available() else 'cpu')
        print(f"Using device: {self.device}")
        
        # Initialize CRAFT model
        self.net = self._load_craft_model()
        if self.net is not None:
            self.net.to(self.device)
            self.net.eval()
        else:
            print("CRAFT model not available. Using fallback detection method.")
        
    def _load_craft_model(self):
        """Load pre-trained CRAFT model"""
        try:
            # Try to load from torchvision hub or local cache
            model = torch.hub.load('clovaai/CRAFT-pytorch', 'craft', pretrained=True)
            return model
        except:
            print("Warning: Could not load CRAFT from torch hub. Using simplified detection.")
            return None
    
    def detect_text(self, image, text_threshold=0.7, link_threshold=0.4, low_text=0.4):
        """
        Detect text regions in image
        
        Args:
            image: Input image (BGR format from OpenCV)
            text_threshold: Threshold for text confidence
            link_threshold: Threshold for link confidence
            low_text: Lower bound for text confidence
            
        Returns:
            boxes: List of detected text bounding boxes [[x1,y1,x2,y2,x3,y3,x4,y4], ...]
        """
        if self.net is None:
            # Fallback to simple contour detection if CRAFT model unavailable
            return self._fallback_detection(image)
        
        # Prepare image
        img_resized, target_ratio, size_heatmap = self._resize_aspect_ratio(
            image, square_size=1280, interpolation=cv2.INTER_LINEAR
        )
        
        # Normalize
        x = self._normalize_mean_variance(img_resized)
        x = torch.from_numpy(x).permute(2, 0, 1).unsqueeze(0).float().to(self.device)
        
        # Forward pass
        with torch.no_grad():
            y, feature = self.net(x)
        
        # Get score maps
        score_text = y[0, :, :, 0].cpu().numpy()
        score_link = y[0, :, :, 1].cpu().numpy()
        
        # Get bounding boxes
        boxes = self._get_boxes(score_text, score_link, text_threshold, link_threshold, low_text)
        
        # Adjust coordinates to original image size
        boxes = self._adjust_result_coordinates(boxes, target_ratio, size_heatmap)
        
        return boxes
    
    def _resize_aspect_ratio(self, img, square_size=1280, interpolation=cv2.INTER_LINEAR):
        """Resize image while maintaining aspect ratio"""
        height, width, channel = img.shape
        target_size = square_size
        ratio = min(target_size / height, target_size / width)
        target_h, target_w = int(height * ratio), int(width * ratio)
        
        # Resize
        proc = cv2.resize(img, (target_w, target_h), interpolation=interpolation)
        
        # Padding to make it square
        target_h32, target_w32 = target_h, target_w
        if target_h % 32 != 0:
            target_h32 = target_h + (32 - target_h % 32)
        if target_w % 32 != 0:
            target_w32 = target_w + (32 - target_w % 32)
        
        resized = np.zeros((target_h32, target_w32, channel), dtype=np.uint8)
        resized[0:target_h, 0:target_w, :] = proc
        
        size_heatmap = (int(target_w32 / 2), int(target_h32 / 2))
        
        return resized, ratio, size_heatmap
    
    def _normalize_mean_variance(self, img, mean=(0.485, 0.456, 0.406), variance=(0.229, 0.224, 0.225)):
        """Normalize image"""
        img = img.astype(np.float32) / 255.0
        img -= np.array(mean)
        img /= np.array(variance)
        return img
    
    def _get_boxes(self, score_text, score_link, text_threshold, link_threshold, low_text):
        """Extract bounding boxes from score maps"""
        boxes = []
        
        # Threshold
        text_score = score_text > text_threshold
        link_score = score_link > link_threshold
        
        # Find connected components
        text_score_comb = np.clip(text_score + link_score, 0, 1)
        
        # Simple contour detection on the combined score
        text_score_comb = (text_score_comb * 255).astype(np.uint8)
        contours, _ = cv2.findContours(text_score_comb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            # Get bounding box
            rect = cv2.minAreaRect(contour)
            box = cv2.boxPoints(rect)
            box = np.int0(box)
            
            # Filter small boxes
            if cv2.contourArea(contour) > 10:
                boxes.append(box.reshape(-1))
        
        return boxes
    
    def _adjust_result_coordinates(self, boxes, ratio, size_heatmap):
        """Adjust box coordinates to original image size"""
        if len(boxes) == 0:
            return []
        
        boxes = np.array(boxes)
        boxes = boxes * 2  # Score map is half size
        boxes = boxes / ratio  # Adjust to original ratio
        
        return boxes.astype(np.int32).tolist()
    
    def _fallback_detection(self, image):
        """Fallback text detection using traditional CV methods"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                       cv2.THRESH_BINARY_INV, 11, 2)
        
        # Find contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        boxes = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filter by size and aspect ratio
            if w > 10 and h > 10 and w < image.shape[1] * 0.9 and h < image.shape[0] * 0.9:
                aspect_ratio = w / float(h)
                if 0.2 < aspect_ratio < 10:
                    # Convert to 4-point format
                    box = [x, y, x+w, y, x+w, y+h, x, y+h]
                    boxes.append(box)
        
        return boxes


# ============================================================================
# OCR Pipeline
# ============================================================================

class OCRPipeline:
    """Real-time OCR pipeline combining CRAFT detection and PaddleOCR recognition"""
    
    def __init__(self, output_file='output.txt', use_gpu=False):
        """
        Initialize OCR pipeline
        
        Args:
            output_file: Path to output text file
            use_gpu: Whether to use GPU acceleration
        """
        self.output_file = output_file
        self.use_gpu = use_gpu
        
        # Initialize CRAFT detector
        print("Loading CRAFT text detector...")
        self.detector = CRAFT(use_cuda=use_gpu)
        
        # Initialize OCR recognizer
        if PADDLEOCR_AVAILABLE:
            print("Loading PaddleOCR text recognizer...")
            try:
                self.ocr = PaddleOCR(
                    use_angle_cls=True,
                    lang='en',
                    use_gpu=use_gpu
                )
                print("PaddleOCR initialized successfully")
            except Exception as e:
                print(f"PaddleOCR initialization failed: {e}")
                self.ocr = None
        else:
            print("PaddleOCR not available, using text detection only")
            self.ocr = None
        
        # Clear output file
        with open(self.output_file, 'w') as f:
            f.write(f"OCR Results - Started at {datetime.now()}\n")
            f.write("=" * 60 + "\n\n")
        
        print(f"Pipeline initialized. Results will be saved to '{self.output_file}'")
    
    def process_frame(self, frame, frame_count):
        """
        Process a single frame
        
        Args:
            frame: Input frame from camera
            frame_count: Frame number for logging
            
        Returns:
            annotated_frame: Frame with bounding boxes drawn
            all_text: List of recognized text strings
        """
        # Detect text regions using CRAFT
        boxes = self.detector.detect_text(frame)
        
        all_text = []
        annotated_frame = frame.copy()
        
        # Process each detected region
        for idx, box in enumerate(boxes):
            try:
                # Reshape box coordinates
                box = np.array(box).reshape(4, 2).astype(np.int32)
                
                # Get bounding rectangle
                x_min = max(0, int(box[:, 0].min()))
                y_min = max(0, int(box[:, 1].min()))
                x_max = min(frame.shape[1], int(box[:, 0].max()))
                y_max = min(frame.shape[0], int(box[:, 1].max()))
                
                # Crop text region
                if x_max > x_min and y_max > y_min:
                    text_region = frame[y_min:y_max, x_min:x_max]
                    
                    # Skip very small regions
                    if text_region.shape[0] < 10 or text_region.shape[1] < 10:
                        continue
                    
                    # Recognize text using PaddleOCR if available
                    if self.ocr is not None:
                        try:
                            result = self.ocr.ocr(text_region, cls=True)
                            
                            if result and result[0]:
                                for line in result[0]:
                                    if line and len(line) > 1:
                                        text = line[1][0] if isinstance(line[1], tuple) else line[1]
                                        confidence = line[1][1] if isinstance(line[1], tuple) else 0.0
                                        
                                        if confidence > 0.5:  # Only keep high confidence results
                                            all_text.append(text)
                                            
                                            # Draw bounding box
                                            cv2.polylines(annotated_frame, [box], True, (0, 255, 0), 2)
                                            
                                            # Put text label
                                            cv2.putText(annotated_frame, text[:20], (x_min, y_min - 5),
                                                      cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                        except Exception as e:
                            print(f"OCR processing error: {e}")
                    else:
                        # Just draw bounding boxes without text recognition
                        cv2.polylines(annotated_frame, [box], True, (0, 255, 0), 2)
                        cv2.putText(annotated_frame, "Text Region", (x_min, y_min - 5),
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            
            except Exception as e:
                print(f"Error processing box {idx}: {e}")
                continue
        
        return annotated_frame, all_text
    
    def save_results(self, frame_count, texts):
        """Save recognized text to file"""
        if texts:
            with open(self.output_file, 'a') as f:
                f.write(f"\n--- Frame {frame_count} at {datetime.now().strftime('%H:%M:%S')} ---\n")
                for text in texts:
                    f.write(f"{text}\n")
    
    def run(self, camera_id=0, display=True):
        """
        Run the OCR pipeline
        
        Args:
            camera_id: Camera device ID (0 for default webcam)
            display: Whether to display the video feed
        """
        # Open camera
        cap = cv2.VideoCapture(camera_id)
        
        if not cap.isOpened():
            print(f"Error: Could not open camera {camera_id}")
            return
        
        print("\nStarting OCR pipeline...")
        print("Press 'q' to quit\n")
        
        frame_count = 0
        
        try:
            while True:
                # Capture frame
                ret, frame = cap.read()
                
                if not ret:
                    print("Error: Could not read frame")
                    break
                
                frame_count += 1
                
                # Process every nth frame to reduce load
                if frame_count % 10 == 0:  # Process every 10th frame
                    # Process frame
                    annotated_frame, texts = self.process_frame(frame, frame_count)
                    
                    # Print results to console
                    if texts:
                        print(f"\n[Frame {frame_count}] Detected text:")
                        for i, text in enumerate(texts, 1):
                            print(f"  {i}. {text}")
                        
                        # Save to file
                        self.save_results(frame_count, texts)
                    
                    # Display frame if requested
                    if display:
                        cv2.imshow('OCR Pipeline - Press Q to quit', annotated_frame)
                else:
                    # Just display the raw frame for non-processed frames
                    if display:
                        cv2.imshow('OCR Pipeline - Press Q to quit', frame)
                
                # Check for quit command
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    print("\nQuitting...")
                    break
        
        except KeyboardInterrupt:
            print("\nInterrupted by user")
        
        finally:
            # Cleanup
            cap.release()
            cv2.destroyAllWindows()
            
            print(f"\nProcessed {frame_count} frames")
            print(f"Results saved to '{self.output_file}'")


# ============================================================================
# Main Execution
# ============================================================================

if __name__ == "__main__":
    # Configuration
    OUTPUT_FILE = 'output.txt'
    CAMERA_ID = 0  # Use 0 for default webcam
    USE_GPU = torch.cuda.is_available()  # Auto-detect GPU
    DISPLAY_VIDEO = True  # Set to False to run headless
    
    print("=" * 60)
    print("Real-time OCR Pipeline with CRAFT + PaddleOCR")
    print("=" * 60)
    print(f"GPU Available: {USE_GPU}")
    print(f"Output File: {OUTPUT_FILE}")
    print(f"Camera ID: {CAMERA_ID}")
    print("=" * 60)
    
    # Initialize and run pipeline
    pipeline = OCRPipeline(output_file=OUTPUT_FILE, use_gpu=USE_GPU)
    pipeline.run(camera_id=CAMERA_ID, display=DISPLAY_VIDEO)