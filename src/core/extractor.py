import os
import fitz  # PyMuPDF
from PIL import Image
import pytesseract
import io
import concurrent.futures
from src.core.exceptions import PDFReadingError, OCRPlatformError

def _process_page(page_num, input_pdf_path, image_output_dir):
    """
    Helper function for parallel processing.
    Must be top-level to be picklable by ProcessPoolExecutor.
    """
    try:
        # Re-open PDF in each process (fitz objects are not picklable)
        doc = fitz.open(input_pdf_path)
        page = doc.load_page(page_num - 1)
        
        selectable_text = page.get_text("text")
        page_content = [f"--- Page {page_num} ---", selectable_text]

        for img_index, img in enumerate(page.get_images(full=True), start=1):
            xref = img[0]
            pix = fitz.Pixmap(doc, xref)

            if pix.n >= 5:
                pix = fitz.Pixmap(fitz.csRGB, pix)

            img_data = pix.tobytes("png")
            pil_image = Image.open(io.BytesIO(img_data))
            
            if image_output_dir:
                img_filename = f"page{page_num}_img{img_index}.png"
                pix.save(os.path.join(image_output_dir, img_filename))

            try:
                ocr_text = pytesseract.image_to_string(pil_image)
            except Exception as ocr_err:
                if "tesseract is not installed" in str(ocr_err).lower():
                        raise OCRPlatformError("Tesseract is not installed or not in PATH.")
                continue 

            if ocr_text.strip():
                page_content.append(f"[Image {img_index} OCR]\n{ocr_text}")
            
            pix = None
        
        doc.close()
        return "\n".join(page_content)

    except Exception as e:
        # Return error as string to be handled by main thread, or raise
        raise PDFReadingError(f"Error on page {page_num}: {e}")

class PDFExtractor:
    def __init__(self, image_output_dir=None):
        self.image_output_dir = image_output_dir
        if self.image_output_dir:
            os.makedirs(self.image_output_dir, exist_ok=True)

    def extract_content(self, pdf_path: str) -> str:
        """
        Extracts both selectable text and OCR'd text from images in a PDF.
        Uses process-based parallelism for OCR speedup.
        """
        if not os.path.exists(pdf_path):
            raise PDFReadingError(f"PDF file not found: {pdf_path}")

        try:
            # Just open to get page count
            pdf_document = fitz.open(pdf_path)
            num_pages = len(pdf_document)
            pdf_document.close()
        except Exception as e:
            raise PDFReadingError(f"Failed to open PDF: {e}")

        full_text_content = []

        # Use ProcessPoolExecutor for CPU-bound OCR work
        # Max workers = CPU count (default)
        with concurrent.futures.ProcessPoolExecutor() as executor:
            # Prepare arguments for each page
            futures = [
                executor.submit(_process_page, page_num, pdf_path, self.image_output_dir)
                for page_num in range(1, num_pages + 1)
            ]
            
            for future in concurrent.futures.as_completed(futures):
                try:
                    page_text = future.result()
                    full_text_content.append(page_text)
                except OCRPlatformError:
                    raise
                except Exception as e:
                    # Log/Warn but continue? Or fail? 
                    # For now, let's raise to be safe as per error handling plan
                    raise PDFReadingError(f"Parallel processing failed: {e}")

        # Sort pages? threaded execution usually returns out of order?
        # A: as_completed returns in completion order. 
        # Better: use map to preserve order, OR re-sort.
        # Let's map for simplicity if we want ordered output.
        
        # ACTUALLY: as_completed is better for progress bars, but map protects order.
        # We need order. Let's start over with map logic.
        
        with concurrent.futures.ProcessPoolExecutor() as executor:
             results = executor.map(_process_page, range(1, num_pages + 1), [pdf_path]*num_pages, [self.image_output_dir]*num_pages)
             
             # Unroll iterator to catch exceptions
             try:
                 full_text_content = list(results)
             except Exception as e:
                 raise PDFReadingError(f"Parallel processing failed: {e}")

        return "\n".join(full_text_content)
