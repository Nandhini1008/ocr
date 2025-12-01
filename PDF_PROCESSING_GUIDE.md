# PDF Text Detection and Processing Guide

## Overview

The updated `ocr_order.py` now includes comprehensive PDF text detection and processing capabilities. You can extract text from PDF files using two methods:

1. **Direct Text Extraction** (PyPDF2) - Fast, extracts text directly from PDF
2. **OCR-Based Processing** (pdf2image + PaddleOCR) - Converts PDF pages to images and applies OCR for visual text detection

## Installation Requirements

Install the required PDF processing libraries:

```bash
pip install PyPDF2 pdf2image
```

**Note for pdf2image**: You also need to install poppler-utils

- **Windows**: `pip install python-poppler-service`
- **Linux**: `sudo apt-get install poppler-utils`
- **macOS**: `brew install poppler`

## Usage Modes

The application now supports 10 processing modes (up from 6):

### Image Processing Modes (1-6)

- **Mode 1**: Camera - Real-time OCR with LLM + TTS
- **Mode 2**: Single Image - OCR with LLM + TTS
- **Mode 3**: Batch Images - OCR with LLM + TTS
- **Mode 4**: Camera - Real-time OCR only
- **Mode 5**: Single Image - OCR only
- **Mode 6**: Batch Images - OCR only

### PDF Processing Modes (7-10)

#### Mode 7: Single PDF - Direct Text Extraction

Extract text directly from a PDF file without OCR.

```bash
# When prompted, choose mode 7
# Enter the path to your PDF file
```

**Features:**

- Fast extraction using PyPDF2
- Preserves text structure
- Works well with text-based PDFs
- Results saved to `output.txt`

#### Mode 8: Single PDF - OCR Processing

Convert PDF pages to images and process with OCR.

```bash
# When prompted, choose mode 8
# Enter the path to your PDF file
```

**Features:**

- Processes each PDF page as an image
- Uses CRAFT text detection + PaddleOCR recognition
- Applies LLM processing and TTS
- Better for scanned documents
- More accurate for complex layouts

#### Mode 9: Batch PDF - Direct Text Extraction

Process multiple PDF files with direct text extraction.

```bash
# When prompted, choose mode 9
# Enter the folder path containing PDF files
```

#### Mode 10: Batch PDF - OCR Processing

Process multiple PDF files with OCR.

```bash
# When prompted, choose mode 10
# Enter the folder path containing PDF files
```

## API Usage

### Single PDF Processing

```python
from ocr_order import RealTimeOCRPipeline

# Initialize pipeline
pipeline = RealTimeOCRPipeline(output_file='output.txt', use_gpu=True)

# Method 1: Direct text extraction
results = pipeline.process_pdf(
    pdf_path='document.pdf',
    display=True,
    use_ocr=False  # Direct extraction
)

# Method 2: OCR-based processing
results = pipeline.process_pdf(
    pdf_path='document.pdf',
    display=True,
    use_ocr=True   # Convert to images and apply OCR
)
```

### Batch PDF Processing

```python
# Process all PDFs in a folder
results = pipeline.process_pdf_batch(
    pdf_folder='./pdfs/',
    display=True,
    use_ocr=True
)
```

### Direct PDF Text Extraction

```python
from ocr_order import PDFTextExtractor

extractor = PDFTextExtractor()

# Extract text directly from PDF
result = extractor.extract_text_from_pdf('document.pdf')

# Access results
print(f"Total pages: {result['total_pages']}")
print(f"Full text: {result['full_text']}")
print(f"Extraction method: {result['extraction_method']}")

# Per-page results
for page in result['text_per_page']:
    print(f"Page {page['page_number']}: {page['length']} characters")
```

### PDF OCR Processing

```python
# Process PDF with OCR
results = extractor.process_pdf_with_ocr(
    pdf_path='document.pdf',
    ocr_pipeline=pipeline
)

# Access OCR results
for page in results['pages']:
    print(f"Page {page['page_number']}: {page['total_detections']} text regions detected")
    for detection in page['text_detections']:
        print(f"  - {detection['text']}")
```

## Output Format

### Direct Extraction Output

```
{
    'file_path': 'document.pdf',
    'total_pages': 5,
    'full_text': '...extracted text...',
    'extraction_method': 'PyPDF2',
    'timestamp': '2025-11-29 10:30:45',
    'text_per_page': [
        {
            'page_number': 1,
            'text': '...page text...',
            'length': 1250
        },
        ...
    ]
}
```

### OCR Processing Output

```
{
    'file_path': 'document.pdf',
    'total_pages': 5,
    'timestamp': '2025-11-29 10:30:45',
    'pages': [
        {
            'page_number': 1,
            'text_detections': [...],
            'total_detections': 15
        },
        ...
    ]
}
```

## Examples

### Example 1: Extract text from a PDF and speak it

```python
from ocr_order import RealTimeOCRPipeline

pipeline = RealTimeOCRPipeline(enable_llm_tts=True)
result = pipeline.process_pdf('invoice.pdf', use_ocr=False)

# Results will be automatically saved and spoken if TTS is enabled
```

### Example 2: Process scanned documents

```python
# For scanned PDFs, use OCR mode
results = pipeline.process_pdf('scanned_document.pdf', use_ocr=True)

# This will:
# 1. Convert PDF pages to images
# 2. Detect text regions with CRAFT
# 3. Recognize text with PaddleOCR
# 4. Process with LLM for clarity
# 5. Optionally speak results with TTS
```

### Example 3: Batch process multiple documents

```python
# Process all PDFs in a folder with OCR
results = pipeline.process_pdf_batch('./documents/', use_ocr=True)

print(f"Processed {len(results)} PDFs")
for pdf_result in results:
    print(f"{pdf_result['file_path']}: {pdf_result['total_pages']} pages")
```

## Performance Tips

1. **For text-based PDFs**: Use direct extraction (Mode 7 or 9) - it's faster
2. **For scanned documents**: Use OCR mode (Mode 8 or 10) - more accurate
3. **For large PDFs**: Process in batch mode to handle multiple files efficiently
4. **Enable GPU**: Set `use_gpu=True` for faster OCR processing
5. **Disable TTS**: If you don't need audio output, set `enable_llm_tts=False`

## Troubleshooting

### "PyPDF2 import failed"

```bash
pip install PyPDF2
```

### "pdf2image import failed"

```bash
pip install pdf2image
# Also install poppler:
# Windows: pip install python-poppler-service
# Linux: sudo apt-get install poppler-utils
# macOS: brew install poppler
```

### "No text found in PDF"

- Try switching between extraction methods
- Direct extraction for text-based PDFs
- OCR mode for scanned documents

### "PDF processing is slow"

- Enable GPU: Use `use_gpu=True`
- Disable TTS: Set `enable_llm_tts=False`
- Use direct extraction instead of OCR for text-based PDFs

## Integration with Existing Features

The PDF processing integrates seamlessly with existing features:

- **LLM Processing**: Text extracted from PDFs can be processed with LLM for better clarity
- **Text-to-Speech**: Extracted text can be read aloud using TTS
- **Reading Order**: Detected text regions maintain proper reading order
- **Output File**: All results are saved to the configured output file

## Supported PDF Types

1. **Text-based PDFs**: Fully supported with direct extraction
2. **Scanned PDFs**: Supported with OCR mode
3. **Mixed PDFs**: Automatically handled by combining both methods
4. **Encrypted PDFs**: May require password (support can be added if needed)

## Performance Benchmarks

- **Direct extraction**: ~100-500ms per page (depending on PDF size)
- **OCR processing**: ~2-5 seconds per page (with GPU)
- **Batch processing**: Linear scaling with number of PDFs

## Future Enhancements

Potential additions to PDF processing:

- Support for encrypted PDFs with password
- Table extraction and formatting
- Image extraction from PDFs
- Handwriting recognition for scanned documents
- PDF annotation and markup support
