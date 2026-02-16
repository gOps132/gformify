import argparse
import sys
import os
import logging
from src.core.extractor import PDFExtractor
from src.core.parser import QuizParser
from src.adapters.google_forms import GoogleFormBuilder
from src.core.cleaner import Cleaner
from dotenv import load_dotenv

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
load_dotenv()

class PDFToFormPipeline:
    def __init__(self, credentials_file: str = None, google_api_key: str = None):
        self.extractor = PDFExtractor(image_output_dir="data/output/images")
        
        # Strategy: Use AI if key provided, else Regex
        if google_api_key:
            logging.info("Using AI Cleaning (Gemini 2.5 Flash) 🤖")
            self.cleaner = Cleaner(google_api_key)
            self.parser = None 
        else:
            logging.info("Using Regex Parser 🧠")
            self.cleaner = None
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

        logging.info("Parsing/Cleaning content...")
        
        if self.cleaner:
            try:
                quiz_data = self.cleaner.clean_and_parse(raw_text)
            except Exception as e:
                logging.error(f"AI Cleaning failed: {e}. Falling back to Regex.")
                self.parser = QuizParser()
                quiz_data = self.parser.parse_text(raw_text)
        else:
            quiz_data = self.parser.parse_text(raw_text)
            
        logging.info(f"Parsed {len(quiz_data)} questions.")
        
        if not quiz_data:
            raise ValueError("No questions parsed from PDF.")

        logging.info(f"Creating Google Form '{quiz_title}'...")
        form_url = self.form_builder.create_quiz(quiz_data, title=quiz_title)
        
        logging.info("Pipeline Complete!")
        return form_url

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="gformify: Convert PDF Exam to Google Form Quiz")
    parser.add_argument("pdf_path", help="Path to the PDF file")
    parser.add_argument("--title", default="My PDF Quiz", help="Title of the Google Form")
    parser.add_argument("--credentials", help="Path to Google Cloud client secret (optional, auto-detected)")
    parser.add_argument("--api-key", help="Google Gemini API Key (optional, or set GOOGLE_API_KEY env)")
    
    args = parser.parse_args()
    
    # Auto-detect env var for API Key if not passed as arg
    api_key = args.api_key or os.getenv("GOOGLE_API_KEY")
    
    try:
        pipeline = PDFToFormPipeline(args.credentials, google_api_key=api_key)
        url = pipeline.run(args.pdf_path, args.title)
        print(f"\nSUCCESS! Form URL: {url}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
