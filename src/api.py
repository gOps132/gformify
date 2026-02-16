import os
import logging
from src.extraction import PDFExtractor
from src.parsing import QuizParser
from src.forms import GoogleFormBuilder

import argparse
import sys

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class PDFToFormPipeline:
    def __init__(self, credentials_file: str = None):
        self.extractor = PDFExtractor(image_output_dir="data/output/images")
        self.parser = QuizParser()
        self.form_builder = GoogleFormBuilder(credentials_file)

    def run(self, pdf_path: str, quiz_title: str = "Converted Quiz") -> str:
        """
        Runs the full pipeline: PDF -> Text -> JSON -> Google Form.
        Returns the URL of the created form.
        """
        logging.info(f"Extracting content from {pdf_path}...")
        raw_text = self.extractor.extract_content(pdf_path)
        
        with open("data/output/debug_extracted.txt", "w") as f:
            f.write(raw_text)

        logging.info("Parsing extracted content...")
        quiz_data = self.parser.parse_text(raw_text)
        logging.info(f"Parsed {len(quiz_data)} questions.")
        
        if not quiz_data:
            raise ValueError("No questions parsed from PDF.")

        logging.info(f"Creating Google Form '{quiz_title}'...")
        form_url = self.form_builder.create_quiz(quiz_data, title=quiz_title)
        
        logging.info("Pipeline Complete!")
        return form_url

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert PDF Exam to Google Form Quiz")
    parser.add_argument("pdf_path", help="Path to the PDF file")
    parser.add_argument("--title", default="My PDF Quiz", help="Title of the Google Form")
    parser.add_argument("--credentials", help="Path to Google Cloud client secret (optional, auto-detected)")
    
    args = parser.parse_args()
    
    try:
        pipeline = PDFToFormPipeline(args.credentials)
        url = pipeline.run(args.pdf_path, args.title)
        print(f"\nSUCCESS! Form URL: {url}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
