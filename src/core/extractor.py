import os
import fitz  # PyMuPDF
from PIL import Image
import pytesseract
import io
from src.core.exceptions import PDFReadingError, OCRPlatformError

class PDFExtractor:
    def __init__(self, image_output_dir=None):
        self.image_output_dir = image_output_dir
        if self.image_output_dir:
            os.makedirs(self.image_output_dir, exist_ok=True)

    def extract_content(self, pdf_path: str) -> str:
        """
        Extracts both selectable text and OCR'd text from images in a PDF.
        Returns a single string combining everything.
        """
        if not os.path.exists(pdf_path):
            raise PDFReadingError(f"PDF file not found: {pdf_path}")

        try:
            pdf_document = fitz.open(pdf_path)
        except Exception as e:
            raise PDFReadingError(f"Failed to open PDF: {e}")

        full_text_content = []

        try:
            for page_num, page in enumerate(pdf_document, start=1):
                selectable_text = page.get_text("text")
                page_content = [f"--- Page {page_num} ---", selectable_text]

                for img_index, img in enumerate(page.get_images(full=True), start=1):
                    xref = img[0]
                    pix = fitz.Pixmap(pdf_document, xref)

                    if pix.n >= 5:
                        pix = fitz.Pixmap(fitz.csRGB, pix)

                    img_data = pix.tobytes("png")
                    pil_image = Image.open(io.BytesIO(img_data))
                    
                    if self.image_output_dir:
                        img_filename = f"page{page_num}_img{img_index}.png"
                        pix.save(os.path.join(self.image_output_dir, img_filename))

                    try:
                        ocr_text = pytesseract.image_to_string(pil_image)
                    except Exception as ocr_err:
                        # Don't crash entire pipeline if one image fails, but warn?
                        # Or raise OCRPlatformError if Tesseract is missing
                        if "tesseract is not installed" in str(ocr_err).lower():
                             raise OCRPlatformError("Tesseract is not installed or not in PATH.")
                        continue 

                    if ocr_text.strip():
                        page_content.append(f"[Image {img_index} OCR]\n{ocr_text}")
                    
                    pix = None

                full_text_content.append("\n".join(page_content))
        except OCRPlatformError:
            raise
        except Exception as e:
            raise PDFReadingError(f"Error processing PDF content: {e}")
        
        return "\n".join(full_text_content)
