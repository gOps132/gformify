import re
from typing import List, Dict, Optional

class QuizParser:
    def parse_text(self, content: str) -> List[Dict]:
        questions = {}
        lines = content.split('\n')
        
        current_q_id = None
        capture_mode = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            q_match = re.match(r'^(\d+)\.\s+(.*)', line)
            
            if q_match:
                q_num = int(q_match.group(1))
                rest = q_match.group(2)
                
                # Heuristic: Detect Answer/Explanation block
                is_answer_block = "The correct answer is" in line
                
                if not is_answer_block:
                    idx = lines.index(line) if line in lines else -1
                    if idx != -1 and idx + 1 < len(lines):
                         if "The correct answer is" in lines[idx+1]:
                             is_answer_block = True

                if is_answer_block:
                     if q_num not in questions: questions[q_num] = {}
                     if 'explanations' not in questions[q_num]:
                         questions[q_num]['explanations'] = []
                     
                     current_q_id = q_num
                     capture_mode = 'ANSWER_KEY'
                     if rest: questions[q_num]['explanations'].append(rest)
                else:
                    if q_num not in questions: questions[q_num] = {}
                    if 'question_text' not in questions[q_num]:
                        questions[q_num]['question_text'] = []
                    if 'options' not in questions[q_num]:
                        questions[q_num]['options'] = []
                        
                    questions[q_num]['question_text'] = [rest] if rest else []
                    current_q_id = q_num
                    capture_mode = 'QUESTION'
                continue

            if current_q_id is None:
                continue

            if capture_mode == 'QUESTION':
                opt_match = re.match(r'^[@O]?([A-D])\.\s+(.*)', line)
                
                if opt_match:
                    questions[current_q_id]['options'].append({
                        "value": opt_match.group(1),
                        "text": opt_match.group(2)
                    })
                elif re.match(r'^(Cancel Marking|Previous|Next)', line):
                    pass
                else:
                    if 'question_text' not in questions[current_q_id]:
                         questions[current_q_id]['question_text'] = []
                    questions[current_q_id]['question_text'].append(line)

            elif capture_mode == 'ANSWER_KEY':
                if line.startswith('[Image') or line.startswith('--- Page'):
                    continue
                
                match = re.search(r'The correct answer is\s+([A-D]|[a-d])', line)
                if match:
                    questions[current_q_id]['correct_answer'] = match.group(1).upper()
                
                if 'explanations' not in questions[current_q_id]: 
                     questions[current_q_id]['explanations'] = []
                questions[current_q_id]['explanations'].append(line)

        return self._post_process(questions)

    def _post_process(self, questions_dict: Dict) -> List[Dict]:
        final_data = []
        for q_id in sorted(questions_dict.keys()):
            q = questions_dict[q_id]
            
            if 'question_text' not in q or not q.get('options'):
                continue

            unique_options = {}
            for opt in q['options']:
                label = opt['value'].replace('O', 'A')
                if label not in unique_options:
                    unique_options[label] = opt['text']
            
            cleaned_options = [{"value": k, "text": v} for k, v in sorted(unique_options.items())]

            q_text = " ".join(q['question_text']).strip()
            explanation = "\n".join(q.get('explanations', [])).strip()
            
            correct_answer = q.get('correct_answer')
            if not correct_answer:
                 ans_match = re.search(r'The correct answer is\s+([A-D]|[a-d])', explanation)
                 if ans_match:
                     correct_answer = ans_match.group(1).upper()

            final_data.append({
                "id": q_id,
                "question": q_text,
                "options": cleaned_options,
                "correct_answer": correct_answer,
                "explanation": explanation
            })
        
        return final_data
