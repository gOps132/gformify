import os
import json
import logging
import google.generativeai as genai
from typing import List, Dict
from src.core.exceptions import AIProcessingError
import concurrent.futures

# PRISM: Senior Engineer Logic - Selecting Model based on User constraints
# Choice: Gemini 2.5 Flash
# Reason:
# - Context Window: 1M tokens (plenty for long PDFs)
# - Reasoning: Excellent balance of speed and multimodal reasoning.
# - Rate Limits: 10-15 RPM / 250 RPD is sufficient for our batch size.

MODEL_NAME = "gemini-2.5-flash"

class Cleaner:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            logging.warning("No GOOGLE_API_KEY found. AI Cleaning will be disabled unless key provided.")
            return
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(MODEL_NAME)



    def _process_batch(self, batch_data) -> List[Dict]:
        """
        Helper to process a single batch.
        batch_data is a tuple (index, text)
        """
        i, chunk_text = batch_data
        logging.info(f"Processing Batch {i+1} (Size: {len(chunk_text)} chars)...")
        
        prompt = f"""
            You are an expert exam digitizer. 
            Your task is to extract multiple-choice questions from messy OCR text into structured JSON.

            ### CRITICAL LAYOUT INFO
            - The text structure is often: **[Answer/Explanation for Q(N)]** followed by **[Question Q(N) Text]**.
            - OR it might be **[Question Q(N)]** followed by **[Answer/Explanation]**.
            - You must intelligently identify the `question` text vs the `explanation`.
            - **Do NOT** include the "Explanation" or "The correct answer is..." text inside the `question` field.
            - **Do NOT** include the "Page X" markers in any field.

            ### Extraction Rules
            1. **Identify Questions**: Look for patterns like "1. ", "2. ", etc.
            2. **Clean Question Text**: 
               - Remove any preceding "Explanation" or "Correct Answer" text.
               - Remove any "Page X" headers.
            3. **Extract Options**:
               - Options often start with "A.", "B.", "C.", "D.".
               - If options have (True)/(False) or (Correct)/(Incorrect) appended, **REMOVE** that meta-text from the `text` field.
               - Example: "A. Option Text (Correct)" -> value="A", text="Option Text".
            4. **Extract Logic**:
               - `correct_answer`: Extract from lines like "The correct answer is A".
               - `explanation`: Extract the detailed explanation text.
            5. **Output JSON**:
               - Return a generic array of objects.
               - Keys: `id` (integer), `question` (string), `options` (array of {{value, text}}), `correct_answer` (string or null), `explanation` (string).

            ### Raw OCR Content
            {chunk_text}
            """
            
        try:
            response = self.model.generate_content(prompt)
            text = response.text.replace("```json", "").replace("```", "").strip()
            if not text: return []
            
            return json.loads(text)
                
        except Exception as e:
            logging.warning(f"Failed to parse Batch {i+1}: {e}")
            raise AIProcessingError(f"Gemini API Error on Batch {i+1}: {e}")

    def clean_and_parse(self, raw_text: str) -> List[Dict]:
        """
        Uses Gemini to parse raw text into structured Quiz JSON.
        Chunks text by page groups to balance context window usage and speed.
        """
        if not self.api_key:
            raise ValueError("Google API Key required for AI cleaning.")

        # Chunking Strategy: Split by "--- Page " marker
        raw_pages = raw_text.split("--- Page ")
        
        # Group pages into larger batches (e.g., 15 pages per batch)
        # Gemini Flash 2.5 handles large context easily.
        BATCH_SIZE = 15 
        batches = []
        current_batch = []
        
        for i, page_content in enumerate(raw_pages):
            if not page_content.strip(): continue
            # Re-add marker
            full_page = f"--- Page {page_content}" if i > 0 else page_content
            current_batch.append(full_page)
            
            if len(current_batch) >= BATCH_SIZE:
                batches.append("\n".join(current_batch))
                current_batch = []
        
        if current_batch:
            batches.append("\n".join(current_batch))
        
        all_questions = []

        # Prepare batch data with indices for processing
        batch_tasks = list(enumerate(batches))

        # Use ThreadPoolExecutor for I/O-bound API calls
        # Limit to 5 workers to respect RPM limits
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            # Map returns results in order
            results = executor.map(self._process_batch, batch_tasks)
            
            try:
                for batch_qs in results:
                    all_questions.extend(batch_qs)
            except Exception as e:
                # If any batch fails, the whole pipeline should probably fail 
                # (or we could continue partials, but let's stick to strict error handling for now)
                raise

        return self._post_process_ids(all_questions)

    def _post_process_ids(self, questions: List[Dict]) -> List[Dict]:
        # Re-index IDs to ensure sequential order 1..N
        for idx, q in enumerate(questions, 1):
            q['id'] = idx
        return questions
