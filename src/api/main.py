from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from pydantic import BaseModel
from typing import List, Optional
import shutil
import os
import tempfile
import logging

# Prims Kernal: Clean Code imports
from src.core.extractor import PDFExtractor
from src.core.parser import QuizParser
from src.core.cleaner import Cleaner

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="PDF to Quiz API")

class Option(BaseModel):
    value: str
    text: str

class Question(BaseModel):
    id: int
    question: str
    options: List[Option]
    correct_answer: Optional[str] = None
    explanation: Optional[str] = None

@app.post("/convert", response_model=List[Question])
async def convert_pdf(
    file: UploadFile = File(...),
    api_key: Optional[str] = Form(None)
):
    """
    Upload a PDF and get structured Quiz JSON back.
    Uses AI cleaning if api_key is provided, otherwise Regex.
    """
    tmp_path = None
    try:
        # Save temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = tmp.name

        logger.info(f"Processing uploaded file: {file.filename}")

        # 1. Extract
        # Note: We skip image extraction for now to keep API stateless/clean
        extractor = PDFExtractor(image_output_dir=None) 
        raw_text = extractor.extract_content(tmp_path)
        
        # 2. Parse
        if api_key:
            logger.info("Using AI Parsing...")
            cleaner = Cleaner(api_key)
            data = cleaner.clean_and_parse(raw_text)
        else:
            logger.info("Using Regex Parsing...")
            parser = QuizParser()
            data = parser.parse_text(raw_text)
            
        return data

    except Exception as e:
        logger.error(f"Error processing PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

@app.get("/health")
def health_check():
    return {"status": "ok"}
