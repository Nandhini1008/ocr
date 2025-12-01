# PDF Text Detection Quick Start

## What's New?

`ocr_order.py` now includes **complete PDF text detection and extraction** capabilities!

## Quick Setup

1. **Install PDF dependencies:**

   ```bash
   pip install PyPDF2 pdf2image
   ```

2. **Install poppler (required for pdf2image):**
   - **Windows**: `pip install python-poppler-service`
   - **Linux**: `sudo apt-get install poppler-utils`
   - **macOS**: `brew install poppler`

## Quick Start

### Option 1: Run from Menu

```bash
python ocr_order.py
```

Then choose:

- **Mode 7**: Extract text from single PDF (fast)
- **Mode 8**: Process single PDF with OCR (accurate)
- **Mode 9**: Batch extract PDFs (fast)
- **Mode 10**: Batch process PDFs with OCR (accurate)

### Option 2: Use in Your Code

```python
from ocr_order import RealTimeOCRPipeline, PDFTextExtractor

# Initialize
pipeline = RealTimeOCRPipeline(enable_llm_tts=True)

# Process PDF
result = pipeline.process_pdf('document.pdf', use_ocr=False)
print(result['full_text'])
```

## Processing Methods

### Direct Extraction (Fast)

- Uses PyPDF2 to extract text directly from PDF
- Fast (100-500ms per page)
- Perfect for text-based PDFs
- Preserves document structure

### OCR Processing (Accurate)

- Converts PDF pages to images
- Uses CRAFT + PaddleOCR for text detection
- Slower but more accurate (2-5 seconds per page)
- Great for scanned documents
- Supports LLM + TTS

## Examples

### Extract text and print it

```python
extractor = PDFTextExtractor()
result = extractor.extract_text_from_pdf('invoice.pdf')
print(result['full_text'])
```

### Extract and speak aloud

```python
pipeline = RealTimeOCRPipeline(enable_llm_tts=True)
pipeline.process_pdf('document.pdf', use_ocr=False)
```

### Process scanned document

```python
result = pipeline.process_pdf('scanned.pdf', use_ocr=True)
for page in result['pages']:
    print(f"Page {page['page_number']}: {page['total_detections']} text regions")
```

### Batch process folder

```python
results = pipeline.process_pdf_batch('./pdfs/', use_ocr=True)
print(f"Processed {len(results)} PDFs")
```

## Output

Results are automatically saved to `output.txt` in the format:

```
PDF Processing Results - document.pdf
Timestamp: 2025-11-29 10:30:45
Total Pages: 5
==================================================

[Extracted text content...]
```

## Performance Tips

| Task            | Method | Speed | Best For           |
| --------------- | ------ | ----- | ------------------ |
| Text-based PDF  | Direct | Fast  | Normal PDFs        |
| Scanned PDF     | OCR    | Slow  | Scanned documents  |
| Large batch     | Direct | Fast  | Multiple documents |
| Accuracy needed | OCR    | Slow  | Important content  |

## Features

✅ Direct PDF text extraction
✅ OCR-based page processing
✅ Batch processing
✅ LLM text refinement
✅ Text-to-Speech output
✅ Reading order preservation
✅ Automatic file saving

## Troubleshooting

**"ImportError: No module named PyPDF2"**

```bash
pip install PyPDF2
```

**"No module named pdf2image"**

```bash
pip install pdf2image
# Then install poppler for your OS
```

**"PDF processing is slow"**

- Use direct extraction (Mode 7) instead of OCR
- Enable GPU: `use_gpu=True`
- Disable TTS: `enable_llm_tts=False`

**"No text extracted"**

- Try OCR mode for scanned documents
- Check PDF format compatibility
- Verify PDF is not encrypted

## Examples Script

Run the comprehensive examples:

```bash
python pdf_examples.py
```

This opens an interactive menu with 6 different examples.

## Full Documentation

See `PDF_PROCESSING_GUIDE.md` for complete documentation including:

- Detailed API reference
- All available methods
- Advanced usage
- Performance benchmarks
- Integration with other features

## New Processing Modes

| Mode | Type                | With LLM+TTS |
| ---- | ------------------- | ------------ |
| 7    | Single PDF - Direct | No           |
| 8    | Single PDF - OCR    | Yes          |
| 9    | Batch PDF - Direct  | No           |
| 10   | Batch PDF - OCR     | Yes          |

## Key Classes

### PDFTextExtractor

- `extract_text_from_pdf(pdf_path)` - Direct extraction
- `process_pdf_with_ocr(pdf_path, ocr_pipeline)` - OCR processing

### RealTimeOCRPipeline

- `process_pdf(pdf_path, use_ocr)` - Single PDF
- `process_pdf_batch(folder, use_ocr)` - Multiple PDFs

## Integration Points

PDF processing integrates with:

- **LLM Processing**: Refines extracted text
- **Text-to-Speech**: Reads results aloud
- **Reading Order**: Maintains text structure
- **File Output**: Saves to output.txt

## Requirements

```
PyPDF2==4.1.1
pdf2image==1.17.1
PaddleOCR>=2.7.0
torch>=2.0
poppler-utils (system dependency)
```

## Questions?

1. Check `PDF_PROCESSING_GUIDE.md` for detailed docs
2. Run `pdf_examples.py` to see code examples
3. Check the menu system in `ocr_order.py` (modes 7-10)
4. Review the `PDFTextExtractor` class implementation

Happy PDF processing! 📄✨
