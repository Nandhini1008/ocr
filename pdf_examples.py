"""
PDF Processing Examples
========================
Demonstrates how to use the PDF text detection features in ocr_order.py
"""

import os
import sys
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(__file__))

from ocr_order import RealTimeOCRPipeline, PDFTextExtractor


def example_1_simple_text_extraction():
    """Example 1: Extract text from a single PDF"""
    print("\n" + "="*60)
    print("Example 1: Simple PDF Text Extraction")
    print("="*60)
    
    # Initialize extractor
    extractor = PDFTextExtractor()
    
    # Example PDF path (replace with your actual PDF)
    pdf_path = "sample.pdf"
    
    if os.path.exists(pdf_path):
        result = extractor.extract_text_from_pdf(pdf_path)
        
        if result:
            print(f"\n✓ Extraction Successful!")
            print(f"  Total pages: {result['total_pages']}")
            print(f"  Method: {result['extraction_method']}")
            print(f"  Total characters: {len(result['full_text'])}")
            
            # Display first page
            if result['text_per_page']:
                first_page = result['text_per_page'][0]
                print(f"\n  First page preview ({first_page['length']} characters):")
                print(f"  {first_page['text'][:200]}...")
    else:
        print(f"✗ PDF not found: {pdf_path}")
        print("  Please provide a valid PDF path")


def example_2_pipeline_with_tts():
    """Example 2: Extract PDF text with TTS"""
    print("\n" + "="*60)
    print("Example 2: PDF Processing with LLM + TTS")
    print("="*60)
    
    # Initialize pipeline with LLM and TTS
    pipeline = RealTimeOCRPipeline(
        output_file='pdf_output.txt',
        use_gpu=True,
        enable_llm_tts=True  # Enable TTS
    )
    
    pdf_path = "sample.pdf"
    
    if os.path.exists(pdf_path):
        # Process PDF with direct extraction
        print("\nProcessing PDF with LLM + TTS enabled...")
        result = pipeline.process_pdf(
            pdf_path=pdf_path,
            display=True,
            use_ocr=False  # Use fast direct extraction
        )
        
        if result:
            print("\n✓ PDF processing complete!")
            print(f"  Total pages: {result['total_pages']}")
    else:
        print(f"✗ PDF not found: {pdf_path}")


def example_3_ocr_processing():
    """Example 3: Process scanned PDF with OCR"""
    print("\n" + "="*60)
    print("Example 3: Scanned PDF OCR Processing")
    print("="*60)
    
    pipeline = RealTimeOCRPipeline(
        output_file='scanned_output.txt',
        use_gpu=True,
        enable_llm_tts=False  # Disable TTS for demo
    )
    
    pdf_path = "scanned_document.pdf"
    
    if os.path.exists(pdf_path):
        print("\nProcessing scanned PDF with OCR...")
        print("This will take longer as it converts pages to images and applies OCR")
        
        result = pipeline.process_pdf(
            pdf_path=pdf_path,
            display=True,
            use_ocr=True  # Use OCR for better accuracy on scanned docs
        )
        
        if result:
            print("\n✓ Scanned PDF processing complete!")
            print(f"  Total pages: {result['total_pages']}")
            
            # Display statistics
            for page in result['pages']:
                print(f"  Page {page['page_number']}: {page['total_detections']} text regions")
    else:
        print(f"✗ PDF not found: {pdf_path}")


def example_4_batch_processing():
    """Example 4: Batch process multiple PDFs"""
    print("\n" + "="*60)
    print("Example 4: Batch PDF Processing")
    print("="*60)
    
    pipeline = RealTimeOCRPipeline(
        output_file='batch_output.txt',
        use_gpu=True,
        enable_llm_tts=False
    )
    
    pdf_folder = "./pdfs"
    
    if os.path.exists(pdf_folder):
        print(f"\nProcessing all PDFs in: {pdf_folder}")
        
        results = pipeline.process_pdf_batch(
            pdf_folder=pdf_folder,
            display=False,
            use_ocr=False  # Use fast extraction
        )
        
        if results:
            print(f"\n✓ Batch processing complete!")
            print(f"  Processed {len(results)} PDFs")
            
            for result in results:
                print(f"\n  {os.path.basename(result['file_path'])}")
                print(f"    Pages: {result['total_pages']}")
    else:
        print(f"✗ Folder not found: {pdf_folder}")
        print("  Create a './pdfs' folder with PDF files to process")


def example_5_per_page_processing():
    """Example 5: Process each page separately"""
    print("\n" + "="*60)
    print("Example 5: Per-Page PDF Processing")
    print("="*60)
    
    extractor = PDFTextExtractor()
    pdf_path = "sample.pdf"
    
    if os.path.exists(pdf_path):
        result = extractor.extract_text_from_pdf(pdf_path)
        
        if result:
            print(f"\nProcessing {result['total_pages']} pages individually:\n")
            
            for page in result['text_per_page']:
                page_num = page['page_number']
                text = page['text']
                length = page['length']
                
                print(f"Page {page_num}:")
                print(f"  Length: {length} characters")
                print(f"  Preview: {text[:100]}...")
                print()
    else:
        print(f"✗ PDF not found: {pdf_path}")


def example_6_error_handling():
    """Example 6: Proper error handling"""
    print("\n" + "="*60)
    print("Example 6: Error Handling")
    print("="*60)
    
    extractor = PDFTextExtractor()
    
    # Test various error conditions
    test_cases = [
        ("nonexistent.pdf", "Non-existent file"),
        ("document.txt", "Wrong file type"),
        ("", "Empty path"),
    ]
    
    print("\nTesting error conditions:\n")
    
    for path, description in test_cases:
        print(f"Testing: {description}")
        result = extractor.extract_text_from_pdf(path)
        
        if result is None:
            print(f"  ✓ Handled gracefully\n")
        else:
            print(f"  Result: {result}\n")


def interactive_demo():
    """Interactive demo mode"""
    print("\n" + "="*60)
    print("Interactive PDF Processing Demo")
    print("="*60)
    
    print("\nChoose an example to run:")
    print("1. Simple text extraction")
    print("2. PDF processing with TTS")
    print("3. Scanned PDF OCR processing")
    print("4. Batch PDF processing")
    print("5. Per-page processing")
    print("6. Error handling demo")
    print("0. Exit")
    
    while True:
        try:
            choice = input("\nEnter choice (0-6): ").strip()
            
            if choice == "1":
                example_1_simple_text_extraction()
            elif choice == "2":
                example_2_pipeline_with_tts()
            elif choice == "3":
                example_3_ocr_processing()
            elif choice == "4":
                example_4_batch_processing()
            elif choice == "5":
                example_5_per_page_processing()
            elif choice == "6":
                example_6_error_handling()
            elif choice == "0":
                print("\nExiting demo...")
                break
            else:
                print("Please enter 0-6")
        
        except KeyboardInterrupt:
            print("\n\nDemo interrupted by user")
            break
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("PDF Text Detection - Comprehensive Examples")
    print("="*60)
    
    interactive_demo()
    
    print("\n" + "="*60)
    print("For more information, see PDF_PROCESSING_GUIDE.md")
    print("="*60)
