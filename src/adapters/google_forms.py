import os
import json
import logging
from typing import List, Dict

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

import glob

SCOPES = [
    "https://www.googleapis.com/auth/forms.body",
    "https://www.googleapis.com/auth/drive.file",
]

class GoogleFormBuilder:
    def __init__(self, credentials_file: str = None, token_file: str = "token.json"):
        self.credentials_file = credentials_file or self._find_credentials()
        self.token_file = token_file
        self.service = self._authenticate()

    def _find_credentials(self) -> str:
        # Auto-discover client secret
        secrets = glob.glob(".secrets/client_secret*.json")
        if not secrets:
            raise FileNotFoundError("No client_secret found in .secrets/")
        return secrets[0]

    def _authenticate(self):
        creds = None
        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open(self.token_file, "w") as token:
                token.write(creds.to_json())
        
        return build("forms", "v1", credentials=creds)

from src.core.exceptions import GoogleIntegrationError

# ... (imports)

    def create_quiz(self, quiz_data: List[Dict], title: str = "Generated Quiz") -> str:
        """
        Creates a Google Form Quiz and returns the Edit URL.
        """
        if not quiz_data:
            raise ValueError("No quiz data provided")

        try:
            # 1. Create Form
            form_info = {"info": {"title": title, "documentTitle": title}}
            form = self.service.forms().create(body=form_info).execute()
            form_id = form["formId"]
            
            # 2. Convert to Quiz
            self._update_to_quiz_mode(form_id)
            
            # 3. Add Questions
            self._batch_add_questions(form_id, quiz_data)
            
            return f"https://docs.google.com/forms/d/{form_id}/edit"
            
        except Exception as e:
            logging.error(f"Google Forms API Error: {e}")
            raise GoogleIntegrationError(f"Failed to create Google Form: {e}")

    def _update_to_quiz_mode(self, form_id: str):
        update = {
            "requests": [{
                "updateSettings": {
                    "settings": {"quizSettings": {"isQuiz": True}},
                    "updateMask": "quizSettings.isQuiz"
                }
            }]
        }
        self.service.forms().batchUpdate(formId=form_id, body=update).execute()

    def _batch_add_questions(self, form_id: str, questions: List[Dict]):
        requests = []
        
        for q in questions:
            if not q.get('options'): 
                continue

            create_item_request = self._build_question_item(q, len(requests))
            requests.append(create_item_request)

        if requests:
            # Batch items (Google has a limit, but typically ~100 requests per batch is fine)
            batch_body = {"requests": requests}
            self.service.forms().batchUpdate(formId=form_id, body=batch_body).execute()
            logging.info(f"Added {len(requests)} questions to form {form_id}")

    def _build_question_item(self, q: Dict, index: int) -> Dict:
        # Map Options
        api_options = []
        answer_key_idx = -1
        
        for i, opt in enumerate(q['options']):
            val = opt['value'].strip()
            txt = opt['text'].strip()
            
            # If value and text are same (un-numbered options like True/False), just show text
            if val.lower() == txt.lower():
                display_val = txt
            else:
                display_val = f"{val}. {txt}"

            api_options.append({"value": display_val})
            
            if q.get('correct_answer') == val:
                answer_key_idx = i
        
        # Feedback
        feedback = q.get('explanation') or "Incorrect."
        
        # Construct Item
        question_item = {
            "question": {
                "required": True,
                "grading": {
                    "pointValue": 1,
                    "correctAnswers": {
                        "answers": [{"value": api_options[answer_key_idx]['value']}] if answer_key_idx >= 0 else []
                    },
                    "whenRight": {"text": "Correct!"},
                    "whenWrong": {"text": feedback}
                },
                "choiceQuestion": {
                    "type": "RADIO",
                    "options": api_options,
                    "shuffle": False
                }
            }
        }

        return {
            "createItem": {
                "item": {
                    "title": f"{q['id']}. {q['question']}",
                    "questionItem": question_item
                },
                "location": {
                    "index": index
                }
            }
        }
