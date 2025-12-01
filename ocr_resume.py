"""
PDF Text Detection with CRAFT + PaddleOCR
===========================================
Upload PDF files and detect text using CRAFT text detection and PaddleOCR recognition
"""

import cv2
import torch
import numpy as np
import os
from datetime import datetime
import warnings
import sys
from collections import OrderedDict

warnings.filterwarnings('ignore')

# Import PDF processing libraries
try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
    print("✓ pdf2image imported successfully")
except ImportError as e:
    PDF2IMAGE_AVAILABLE = False
    print(f"⚠ pdf2image import warning: {e}")

# Import PyPDF2 for fallback text extraction
try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
    print("✓ PyPDF2 imported successfully")
except ImportError as e:
    PYPDF2_AVAILABLE = False
    print(f"⚠ PyPDF2 import warning: {e}")

# Import CRAFT model definition
try:
    craft_path = os.path.join(os.path.dirname(__file__), 'CRAFT_pytorch')
    if craft_path not in sys.path:
        sys.path.insert(0, craft_path)
    
    from craft import CRAFT
    CRAFT_MODULE_AVAILABLE = True
    print("✓ CRAFT module imported successfully")
except ImportError as e:
    CRAFT_MODULE_AVAILABLE = False
    print(f"✗ CRAFT module import failed: {e}")

# Import PaddleOCR
try:
    from paddleocr import PaddleOCR
    PADDLEOCR_AVAILABLE = True
    print("✓ PaddleOCR imported successfully")
except ImportError as e:
    PADDLEOCR_AVAILABLE = False
    print(f"✗ PaddleOCR import failed: {e}")
    exit(1)


# ============================================================================
# CRAFT Text Detection
# ============================================================================

class CRAFTDetector:
    """CRAFT text detection for PDF text recognition"""
    
    def __init__(self, use_cuda=True):
        self.device = torch.device('cuda' if use_cuda and torch.cuda.is_available() else 'cpu')
        if torch.cuda.is_available() and use_cuda:
            print("Running CRAFT on: GPU")
        else:
            print("Running CRAFT on: CPU")
        
        self.net = self._load_craft_model()
        if self.net is not None:
            self.net.to(self.device)
            self.net.eval()
            print("✓ Loaded CRAFT model")
        else:
            print("⚠ CRAFT model not available")
    
    def _load_craft_model(self):
        """Load pre-trained CRAFT model"""
        if not CRAFT_MODULE_AVAILABLE:
            return None
        
        try:
            model = CRAFT()
            possible_paths = [
                'craft_mlt_25k.pth',
                os.path.join(os.path.dirname(__file__), 'craft_mlt_25k.pth'),
                r'D:\trafficdl\OCR\craft_mlt_25k.pth'
            ]
            
            model_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    model_path = path
                    break
            
            if model_path is None:
                print("Model file not found")
                return None
            
            state_dict = torch.load(model_path, map_location='cpu')
            state_dict = self._copy_state_dict(state_dict)
            model.load_state_dict(state_dict)
            
            print(f"✓ CRAFT model loaded from {model_path}")
            return model
            
        except Exception as e:
            print(f"Failed to load CRAFT model: {e}")
            return None
    
    def _copy_state_dict(self, state_dict):
        """Copy state dict without 'module.' prefix"""
        new_state_dict = OrderedDict()
        for k, v in state_dict.items():
            if k.startswith('module.'):
                new_state_dict[k[7:]] = v
            else:
                new_state_dict[k] = v
        return new_state_dict
    
    def detect_text_regions(self, image, text_threshold=0.3, link_threshold=0.2, low_text=0.2):
        """Detect text regions using CRAFT"""
        if self.net is None:
            return []
        
        try:
            # Preprocess image
            img_resized, target_ratio, size_hw = self._resize_aspect_ratio(
                image, square_size=1280, interpolation=cv2.INTER_LINEAR, mag_ratio=1.5)
            
            ratio_h = ratio_w = 1 / target_ratio
            x = self._normalizeMeanVariance(img_resized)
            x = torch.from_numpy(x).permute(2, 0, 1).unsqueeze(0).float().to(self.device)
            
            # Forward pass
            with torch.no_grad():
                y, feature = self.net(x)
            
            # Make score output map
            score_text = y[0, :, :, 0].cpu().data.numpy()
            score_link = y[0, :, :, 1].cpu().data.numpy()
            
            # Threshold
            score_text = score_text.reshape((*score_text.shape, 1))
            score_link = score_link.reshape((*score_link.shape, 1))
            
            img_coord = np.transpose(score_text, (2, 0, 1))
            img_coord = cv2.resize(img_coord[0], (size_hw[1], size_hw[0]))
            
            # Get text map
            text_map = img_coord > text_threshold
            
            # Get boxes
            boxes = self._getDetBoxes(score_text, score_link, text_threshold, link_threshold, low_text, image.shape)
            
            return boxes
            
        except Exception as e:
            print(f"Text detection error: {e}")
            return []
    
    def _getDetBoxes(self, textmap, linkmap, text_threshold, link_threshold, low_text, img_shape):
        """Get text bounding boxes"""
        ret, text_score = cv2.threshold(textmap, low_text, 1, 0)
        nLabels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            text_score.astype(np.uint8), connectivity=4)
        
        det = []
        for k in range(1, nLabels):
            size = stats[k, cv2.CC_STAT_AREA]
            if size < 10:
                continue
            
            if np.max(textmap[labels == k]) < text_threshold:
                continue
            
            # Get text box
            x, y, w, h = stats[k, cv2.CC_STAT_LEFT], stats[k, cv2.CC_STAT_TOP], \
                         stats[k, cv2.CC_STAT_WIDTH], stats[k, cv2.CC_STAT_HEIGHT]
            
            box = np.array([[x, y], [x+w, y], [x+w, y+h], [x, y+h]], dtype=np.float32)
            det.append(box)
        
        return det
    
    def _resize_aspect_ratio(self, img, square_size=1280, interpolation=cv2.INTER_LINEAR, mag_ratio=1):
        """Resize image maintaining aspect ratio"""
        height, width, _ = img.shape
        target_size = square_size
        ratio = target_size / max(height, width)
        
        target_h = int(height * ratio)
        target_w = int(width * ratio)
        
        proc = cv2.resize(img, (target_w, target_h), interpolation=interpolation)
        
        target_size = int(np.ceil(target_size / 32)) * 32
        resized = np.zeros((target_size, target_size, 3), dtype=np.float32)
        resized[0:target_h, 0:target_w, :] = proc
        
        return resized, ratio, (target_h, target_w)
    
    def _normalizeMeanVariance(self, in_img, mean=(0.485, 0.456, 0.406), variance=(0.229, 0.224, 0.225)):
        """Normalize image"""
        img = in_img.copy().astype(np.float32)
        img -= np.array([mean[0] * 255, mean[1] * 255, mean[2] * 255], dtype=np.float32)
        img /= np.array([variance[0] * 255, variance[1] * 255, variance[2] * 255], dtype=np.float32)
        return img


# ============================================================================
# PDF Text Detection Pipeline
# ============================================================================

class PDFTextDetectionPipeline:
    """Process PDF files with CRAFT text detection and PaddleOCR recognition"""
    
    def __init__(self, use_gpu=True):
        self.use_gpu = use_gpu
        
        print("\n" + "="*60)
        print("Initializing PDF Text Detection Pipeline")
        print("="*60)
        
        print("1. Loading CRAFT text detector...")
        self.detector = CRAFTDetector(use_cuda=use_gpu)
        
        print("2. Loading PaddleOCR...")
        try:
            self.ocr = PaddleOCR(use_angle_cls=True, lang='en', rec_batch_num=1)
            print("✓ PaddleOCR initialized")
        except Exception as e:
            print(f"✗ PaddleOCR initialization failed: {e}")
            exit(1)
        
        print("✓ Pipeline ready!")
        print("="*60)
    
    def process_pdf(self, pdf_path):
        """
        Process PDF file and detect text using CRAFT + PaddleOCR
        
        Args:
            pdf_path: Path to the PDF file
        
        Returns:
            Dictionary with detection results
        """
        if not os.path.exists(pdf_path):
            print(f"✗ PDF file not found: {pdf_path}")
            return None
        
        if not pdf_path.lower().endswith('.pdf'):
            print(f"✗ File is not a PDF: {pdf_path}")
            return None
        
        # Check if any PDF processing method is available
        if not PDF2IMAGE_AVAILABLE and not PYPDF2_AVAILABLE:
            print("✗ No PDF processing available.")
            print("  Install one of: pip install pdf2image PyPDF2")
            return None
        
        print(f"\n{'='*60}")
        print(f"Processing: {os.path.basename(pdf_path)}")
        print(f"{'='*60}")
        
        try:
            # Convert PDF to images - try pdf2image first
            images = None
            if PDF2IMAGE_AVAILABLE:
                try:
                    print("→ Attempting conversion with pdf2image...")
                    images = convert_from_path(pdf_path)
                    print(f"✓ Successfully converted to {len(images)} image(s)")
                except Exception as e:
                    print(f"⚠ pdf2image failed: {e}")
                    if "poppler" in str(e).lower() or "pdfinfo" in str(e).lower():
                        print("  Install poppler: choco install poppler (Windows)")
            
            # Fallback to PyPDF2 if needed
            if images is None and PYPDF2_AVAILABLE:
                print("→ Attempting fallback with PyPDF2...")
                try:
                    with open(pdf_path, 'rb') as f:
                        pdf_reader = PyPDF2.PdfReader(f)
                        pdf_text = ""
                        for page in pdf_reader.pages:
                            pdf_text += page.extract_text() + "\n"
                    
                    if pdf_text.strip():
                        print(f"✓ Extracted text using PyPDF2")
                        # Create a simple image-like representation
                        results = {
                            'file_path': pdf_path,
                            'total_pages': len(pdf_reader.pages),
                            'pages': [{
                                'page_number': 1,
                                'detections': [{'text': pdf_text, 'confidence': 1.0, 'box': []}],
                                'total_detections': 1
                            }],
                            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            'method': 'PyPDF2'
                        }
                        return results
                except Exception as e:
                    print(f"✗ PyPDF2 extraction failed: {e}")
                    return None
            
            if images is None:
                return None
            
            print(f"✓ Converted PDF to {len(images)} page(s)")
            
            results = {
                'file_path': pdf_path,
                'total_pages': len(images),
                'pages': [],
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Process each page
            for page_num, image in enumerate(images, 1):
                print(f"\n--- Processing Page {page_num}/{len(images)} ---")
                
                # Convert PIL image to OpenCV format
                cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
                
                # Detect text regions with CRAFT
                boxes = self.detector.detect_text_regions(cv_image)
                print(f"  CRAFT detected {len(boxes)} text regions")
                
                page_result = {
                    'page_number': page_num,
                    'image': cv_image,
                    'detections': [],
                    'total_detections': len(boxes)
                }
                
                # Process each detected region with PaddleOCR
                for idx, box in enumerate(boxes):
                    try:
                        # Extract region
                        box_array = np.array(box).reshape(4, 2).astype(np.int32)
                        x_min = max(0, int(box_array[:, 0].min()))
                        y_min = max(0, int(box_array[:, 1].min()))
                        x_max = min(cv_image.shape[1], int(box_array[:, 0].max()))
                        y_max = min(cv_image.shape[0], int(box_array[:, 1].max()))
                        
                        if x_max > x_min and y_max > y_min:
                            region = cv_image[y_min:y_max, x_min:x_max]
                            
                            # Recognize text with PaddleOCR
                            result = self.ocr.ocr(region, cls=True)
                            
                            if result and result[0]:
                                for line in result[0]:
                                    if line and len(line) > 1:
                                        text = line[1][0] if isinstance(line[1], tuple) else line[1]
                                        confidence = line[1][1] if isinstance(line[1], tuple) else 0.0
                                        
                                        detection = {
                                            'index': idx + 1,
                                            'text': text.strip(),
                                            'confidence': confidence,
                                            'box': box.tolist(),
                                            'region_coords': {
                                                'x_min': int(x_min),
                                                'y_min': int(y_min),
                                                'x_max': int(x_max),
                                                'y_max': int(y_max)
                                            }
                                        }
                                        
                                        page_result['detections'].append(detection)
                                        print(f"    [{idx+1}] '{text}' (confidence: {confidence:.2f})")
                    
                    except Exception as e:
                        print(f"    Error processing region {idx+1}: {e}")
                        continue
                
                results['pages'].append(page_result)
            
            print(f"\n{'='*60}")
            print(f"✓ PDF Processing Complete!")
            print(f"  Total pages: {results['total_pages']}")
            print(f"  Total text regions detected: {sum(p['total_detections'] for p in results['pages'])}")
            print(f"  Total text recognized: {sum(len(p['detections']) for p in results['pages'])}")
            print(f"{'='*60}\n")
            
            return results
        
        except Exception as e:
            print(f"✗ Error processing PDF: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def save_results(self, results, output_file='ocr_output.txt'):
        """Save detection results to file"""
        if not results:
            print("No results to save")
            return
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"PDF Text Detection Results\n")
                f.write(f"{'='*60}\n")
                f.write(f"File: {results['file_path']}\n")
                f.write(f"Timestamp: {results['timestamp']}\n")
                f.write(f"Total Pages: {results['total_pages']}\n")
                f.write(f"{'='*60}\n\n")
                
                for page in results['pages']:
                    f.write(f"PAGE {page['page_number']}\n")
                    f.write(f"Detected Text Regions: {page['total_detections']}\n")
                    f.write("-"*60 + "\n")
                    
                    for detection in page['detections']:
                        f.write(f"[{detection['index']}] {detection['text']}\n")
                        f.write(f"    Confidence: {detection['confidence']:.2f}\n")
                        f.write(f"    Location: ({detection['region_coords']['x_min']}, "
                               f"{detection['region_coords']['y_min']}) to "
                               f"({detection['region_coords']['x_max']}, "
                               f"{detection['region_coords']['y_max']})\n\n")
                    
                    f.write("\n")
                
                print(f"✓ Results saved to {output_file}")
        
        except Exception as e:
            print(f"✗ Error saving results: {e}")


# ============================================================================
# Main Execution
# ============================================================================

def get_pdf_path():
    """Get PDF file path from user"""
    while True:
        try:
            path = input("\nEnter PDF file path: ").strip().strip('"\'')
            if os.path.exists(path) and path.lower().endswith('.pdf'):
                return path
            else:
                print(f"Invalid PDF file: {path}")
                retry = input("Try again? (y/n): ").strip().lower()
                if retry != 'y':
                    return None
        except KeyboardInterrupt:
            print("\nExiting...")
            return None


if __name__ == "__main__":
    print("="*60)
    print("PDF Text Detection with CRAFT + PaddleOCR")
    print("="*60)
    print("Upload PDF and detect text using:")
    print("  • CRAFT: Text region detection")
    print("  • PaddleOCR: Text recognition")
    print("="*60)
    
    USE_GPU = torch.cuda.is_available()
    print(f"\nGPU Available: {USE_GPU}\n")
    
    # Initialize pipeline
    try:
        pipeline = PDFTextDetectionPipeline(use_gpu=USE_GPU)
        
        # Get PDF file from user
        pdf_path = get_pdf_path()
        
        if pdf_path:
            # Process PDF
            results = pipeline.process_pdf(pdf_path)
            
            if results:
                # Save results
                pipeline.save_results(results)
                
                # Option to process another PDF
                while True:
                    choice = input("\nProcess another PDF? (y/n): ").strip().lower()
                    if choice == 'y':
                        pdf_path = get_pdf_path()
                        if pdf_path:
                            results = pipeline.process_pdf(pdf_path)
                            if results:
                                pipeline.save_results(results)
                        else:
                            print("No file selected.")
                            break
                    else:
                        print("Exiting...")
                        break
        else:
            print("No PDF selected. Exiting...")
    
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
