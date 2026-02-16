import os
import fitz  # PyMuPDF
from PIL import Image
import pytesseract
import io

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
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        pdf_document = fitz.open(pdf_path)
        full_text_content = []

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

                ocr_text = pytesseract.image_to_string(pil_image)
                if ocr_text.strip():
                    page_content.append(f"[Image {img_index} OCR]\n{ocr_text}")
                
                pix = None

            full_text_content.append("\n".join(page_content))
        
        return "\n".join(full_text_content)
