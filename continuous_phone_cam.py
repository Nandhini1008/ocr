"""
Continuous Phone Camera Frame Capture System
============================================
Automatically captures frames from phone camera at intervals
For integration with OCR + LLM + Speech pipeline
"""

import cv2
import time
import os
from datetime import datetime
import threading
import queue


class ContinuousPhoneCameraCapture:
    """
    Continuous frame capture from phone camera
    Saves frames to a designated folder for processing by external pipeline
    """
    
    def __init__(self, phone_ip, output_folder='camera_frames', 
                 capture_interval=2.0, max_frames=None):
        """
        Initialize continuous camera capture
        
        Args:
            phone_ip: Phone IP address (e.g., "192.168.31.32:8080")
            output_folder: Folder to save captured frames
            capture_interval: Seconds between frame captures (2.0 = every 2 seconds)
            max_frames: Maximum frames to keep (None = unlimited, 10 = keep last 10)
        """
        self.phone_ip = phone_ip
        self.output_folder = output_folder
        self.capture_interval = capture_interval
        self.max_frames = max_frames
        
        # Video stream URLs
        self.video_url = f"http://{phone_ip}/video"
        
        # State
        self.running = False
        self.frame_count = 0
        self.captured_count = 0
        self.cap = None
        
        # Frame queue for processing
        self.frame_queue = queue.Queue(maxsize=5)
        
        # Create output folder
        os.makedirs(self.output_folder, exist_ok=True)
        
        print(f"✓ Camera capture initialized")
        print(f"  Output folder: {self.output_folder}")
        print(f"  Capture interval: {capture_interval}s")
        print(f"  Max frames to keep: {max_frames if max_frames else 'Unlimited'}")
    
    def connect(self):
        """Connect to phone camera"""
        try:
            print(f"\nConnecting to: {self.video_url}")
            self.cap = cv2.VideoCapture(self.video_url)
            
            if not self.cap.isOpened():
                print("✗ Failed to open video stream")
                return False
            
            # Test frame read
            ret, frame = self.cap.read()
            if not ret or frame is None:
                print("✗ Failed to read test frame")
                self.cap.release()
                return False
            
            height, width = frame.shape[:2]
            print(f"✓ Connected! Resolution: {width}x{height}")
            
            # Set minimal buffer for lower latency
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            return True
            
        except Exception as e:
            print(f"✗ Connection error: {e}")
            return False
    
    def _cleanup_old_frames(self):
        """Keep only the most recent N frames"""
        if self.max_frames is None:
            return
        
        try:
            # Get all frame files
            files = [f for f in os.listdir(self.output_folder) 
                    if f.startswith('frame_') and f.endswith('.jpg')]
            
            if len(files) <= self.max_frames:
                return
            
            # Sort by modification time (oldest first)
            files.sort(key=lambda x: os.path.getmtime(
                os.path.join(self.output_folder, x)))
            
            # Delete oldest files
            to_delete = len(files) - self.max_frames
            for i in range(to_delete):
                file_path = os.path.join(self.output_folder, files[i])
                os.remove(file_path)
                
        except Exception as e:
            print(f"Cleanup error: {e}")
    
    def _save_frame(self, frame, frame_id):
        """Save frame to disk"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"frame_{frame_id:06d}_{timestamp}.jpg"
            filepath = os.path.join(self.output_folder, filename)
            
            cv2.imwrite(filepath, frame)
            
            # Cleanup old frames if needed
            self._cleanup_old_frames()
            
            return filepath
            
        except Exception as e:
            print(f"Save error: {e}")
            return None
    
    def get_latest_frame_path(self):
        """Get path to the most recently captured frame"""
        try:
            files = [f for f in os.listdir(self.output_folder) 
                    if f.startswith('frame_') and f.endswith('.jpg')]
            
            if not files:
                return None
            
            # Get most recent file
            files.sort(key=lambda x: os.path.getmtime(
                os.path.join(self.output_folder, x)), reverse=True)
            
            return os.path.join(self.output_folder, files[0])
            
        except Exception as e:
            print(f"Error getting latest frame: {e}")
            return None
    
    def start_continuous_capture(self, show_preview=False):
        """
        Start continuous frame capture
        
        Args:
            show_preview: Show live preview window (for debugging)
        """
        if not self.cap or not self.cap.isOpened():
            print("✗ Camera not connected. Call connect() first.")
            return
        
        self.running = True
        last_capture_time = 0
        
        print(f"\n{'='*60}")
        print("CONTINUOUS CAPTURE STARTED")
        print(f"{'='*60}")
        print(f"Capturing every {self.capture_interval} seconds")
        print(f"Frames saved to: {self.output_folder}")
        print("Press Ctrl+C to stop")
        print(f"{'='*60}\n")
        
        try:
            while self.running:
                # Read frame
                ret, frame = self.cap.read()
                
                if not ret or frame is None:
                    print(f"\r✗ Frame read failed at frame {self.frame_count}", 
                          end='', flush=True)
                    time.sleep(0.1)
                    continue
                
                self.frame_count += 1
                current_time = time.time()
                
                # Check if it's time to capture
                if current_time - last_capture_time >= self.capture_interval:
                    # Save frame
                    filepath = self._save_frame(frame, self.captured_count)
                    
                    if filepath:
                        self.captured_count += 1
                        last_capture_time = current_time
                        
                        print(f"\r✓ Captured frame {self.captured_count} | "
                              f"Total frames: {self.frame_count} | "
                              f"File: {os.path.basename(filepath)}", 
                              end='', flush=True)
                        
                        # Add to queue for external processing
                        if not self.frame_queue.full():
                            self.frame_queue.put(filepath)
                
                # Show preview if enabled
                if show_preview:
                    # Add overlay
                    display = frame.copy()
                    h, w = display.shape[:2]
                    
                    # Info overlay
                    cv2.rectangle(display, (0, 0), (w, 80), (0, 0, 0), -1)
                    cv2.putText(display, f"Captured: {self.captured_count}", 
                              (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, 
                              (0, 255, 0), 2)
                    cv2.putText(display, f"Total Frames: {self.frame_count}", 
                              (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 
                              (255, 255, 255), 1)
                    
                    # Next capture countdown
                    time_until_next = self.capture_interval - (current_time - last_capture_time)
                    cv2.putText(display, f"Next: {time_until_next:.1f}s", 
                              (w - 150, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 
                              (0, 255, 255), 2)
                    
                    cv2.imshow('Phone Camera - Continuous Capture', display)
                    
                    # Check for quit key
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        print("\n\n✓ Quit key pressed")
                        break
                
                # Small delay to prevent CPU overload
                time.sleep(0.01)
        
        except KeyboardInterrupt:
            print("\n\n✓ Stopped by user (Ctrl+C)")
        
        except Exception as e:
            print(f"\n\n✗ Error: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            self.stop()
    
    def stop(self):
        """Stop continuous capture"""
        self.running = False
        
        if self.cap:
            self.cap.release()
        
        cv2.destroyAllWindows()
        
        print(f"\n{'='*60}")
        print("CAPTURE STOPPED")
        print(f"{'='*60}")
        print(f"Total frames received: {self.frame_count}")
        print(f"Total frames captured: {self.captured_count}")
        print(f"Frames location: {self.output_folder}")
        print(f"{'='*60}")
    
    def get_next_frame_path(self, timeout=None):
        """
        Get next captured frame path from queue (for external processing)
        
        Args:
            timeout: Seconds to wait for frame (None = wait forever)
        
        Returns:
            Frame filepath or None if timeout
        """
        try:
            return self.frame_queue.get(timeout=timeout)
        except queue.Empty:
            return None


# ============================================================================
# Integration Helper Functions
# ============================================================================

def integrate_with_ocr_pipeline(camera_capture, ocr_pipeline):
    """
    Integration example: Process captured frames with OCR pipeline
    
    Args:
        camera_capture: ContinuousPhoneCameraCapture instance
        ocr_pipeline: Your RealTimeOCRPipeline instance
    """
    print("\n✓ Starting integrated capture + OCR processing")
    print("Camera will capture frames, OCR will process them automatically\n")
    
    # Start camera in background thread
    capture_thread = threading.Thread(
        target=camera_capture.start_continuous_capture,
        kwargs={'show_preview': True},
        daemon=True
    )
    capture_thread.start()
    
    # Process frames as they come in
    try:
        while camera_capture.running:
            # Get next frame from queue
            frame_path = camera_capture.get_next_frame_path(timeout=1.0)
            
            if frame_path:
                print(f"\n\n{'='*60}")
                print(f"Processing: {os.path.basename(frame_path)}")
                print(f"{'='*60}")
                
                # Process with OCR pipeline
                texts = ocr_pipeline.process_image(frame_path, display=False)
                
                if texts:
                    print(f"✓ Found {len(texts)} text(s):")
                    for t in texts:
                        order = t.get('reading_order', 0)
                        print(f"  [{order}] {t['text']}")
                else:
                    print("✗ No text detected")
                
                # Here you would call your LLM + Speech pipeline
                # For example:
                # process_with_llm_and_speak(texts)
    
    except KeyboardInterrupt:
        print("\n\n✓ Stopping integrated processing")
    
    finally:
        camera_capture.stop()


# ============================================================================
# Main Execution
# ============================================================================

if __name__ == "__main__":
    print("="*60)
    print("CONTINUOUS PHONE CAMERA CAPTURE")
    print("="*60)
    
    # Get phone IP
    print("\nEnter your phone's IP address from IP Webcam app")
    print("Example: 192.168.31.32:8080")
    phone_ip = input("Phone IP: ").strip()
    
    if not phone_ip:
        print("✗ No IP provided")
        exit(1)
    
    # Remove http:// if present
    phone_ip = phone_ip.replace('http://', '').replace('https://', '')
    
    # Configuration
    OUTPUT_FOLDER = 'camera_frames'
    CAPTURE_INTERVAL = 2.0  # Capture every 2 seconds
    MAX_FRAMES_TO_KEEP = 10  # Keep only last 10 frames
    SHOW_PREVIEW = True
    
    print(f"\nSettings:")
    print(f"  Capture interval: {CAPTURE_INTERVAL}s")
    print(f"  Max frames to keep: {MAX_FRAMES_TO_KEEP}")
    print(f"  Output folder: {OUTPUT_FOLDER}")
    
    # Create camera capture instance
    camera = ContinuousPhoneCameraCapture(
        phone_ip=phone_ip,
        output_folder=OUTPUT_FOLDER,
        capture_interval=CAPTURE_INTERVAL,
        max_frames=MAX_FRAMES_TO_KEEP
    )
    
    # Connect to camera
    if not camera.connect():
        print("\n✗ Failed to connect to phone camera")
        print("\nTroubleshooting:")
        print("  1. Ensure IP Webcam app is running")
        print("  2. Phone and PC on same WiFi")
        print("  3. Check IP address is correct")
        exit(1)
    
    # Start continuous capture
    print("\nStarting continuous capture...")
    print("Preview window will open if enabled")
    print("Press Ctrl+C to stop\n")
    
    camera.start_continuous_capture(show_preview=SHOW_PREVIEW)
    
    print("\n✓ Done!")
    
    # Show how to get latest frame
    latest = camera.get_latest_frame_path()
    if latest:
        print(f"\nLatest captured frame: {latest}")
        print("This path can be used by your OCR pipeline")