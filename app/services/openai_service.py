import openai
import json
from typing import List, Dict, Optional
from flask import current_app
from app.models.diagnosis import ICDCode, FollowUpQuestion

class OpenAIService:
    def __init__(self):
        self._client = None
        self._model = None
    
    @property
    def client(self):
        if self._client is None:
            self._client = openai.OpenAI(api_key=current_app.config['OPENAI_API_KEY'])
        return self._client
    
    @property
    def model(self):
        if self._model is None:
            self._model = current_app.config['OPENAI_MODEL']
        return self._model
    
    def extract_symptoms_and_generate_icd_codes(self, patient_data: Dict) -> List[ICDCode]:
        """Extract symptoms and generate initial ICD-11 codes with confidence scores"""
        
        print(f"DEBUG: Starting ICD code generation for patient data: {patient_data}")
        
        # Use the raw patient info if available, otherwise fall back to structured data
        patient_info_text = patient_data.get('raw_patient_info', '')
        if not patient_info_text:
            # Fallback to structured format if no raw info
            patient_info_text = f"""
            Name: {patient_data.get('name', 'N/A')}
            Age: {patient_data.get('age', 'N/A')}
            Gender: {patient_data.get('gender', 'N/A')}
            Medical History: {patient_data.get('medical_history', 'N/A')}
            Current Symptoms: {patient_data.get('current_symptoms', 'N/A')}
            Chief Complaint: {patient_data.get('chief_complaint', 'N/A')}
            Duration: {patient_data.get('duration_of_symptoms', 'N/A')}
            Severity: {patient_data.get('severity', 'N/A')}
            Additional Info: {patient_data.get('additional_info', 'N/A')}
            """
        
        print(f"DEBUG: Patient info text length: {len(patient_info_text)}")
        
        prompt = f"""
        You are a medical AI assistant with expertise in ICD-11 classification. Based on the patient information provided below, please:

        1. Extract and identify key symptoms and clinical findings
        2. Suggest 7-10 most relevant ICD-11 codes with confidence scores
        3. For each code, identify which symptoms match and which don't

        PATIENT INFORMATION:
        {patient_info_text}

        Please provide a JSON response with the following structure:
        {{
            "extracted_symptoms": ["symptom1", "symptom2", "symptom3"],
            "icd_codes": [
                {{
                    "code": "Valid ICD-11 code (e.g., 1A00, 8E64.0, etc.)",
                    "title": "Official ICD-11 condition name",
                    "description": "Brief clinical description",
                    "confidence_score": 0.85,
                    "matching_symptoms": ["symptom1", "symptom2"],
                    "non_matching_symptoms": ["symptom3", "symptom4"],
                    "category": "ICD-11 chapter/category name"
                }}
            ]
        }}

        Guidelines:
        - Use actual ICD-11 codes and official terminology
        - Confidence scores should reflect likelihood (0.1 to 1.0)
        - Include both common and differential diagnoses
        - Consider patient demographics (age, gender) in diagnosis
        - List symptoms that support each diagnosis and those that don't
        - Prioritize codes by confidence score (highest first)
        
        Focus on the most clinically relevant conditions based on the presenting symptoms and patient history.
        """

        try:
            print(f"DEBUG: Using OpenAI model: {self.model}")
            print(f"DEBUG: API key present: {bool(current_app.config.get('OPENAI_API_KEY'))}")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3
            )
            
            print(f"DEBUG: OpenAI response received. Response type: {type(response)}")
            
            response_content = response.choices[0].message.content
            print(f"DEBUG: Response content: {response_content[:500]}...")
            
            # Try to parse JSON, with better error handling
            try:
                result = json.loads(response_content)
                print(f"DEBUG: Successfully parsed JSON. Keys: {result.keys()}")
            except json.JSONDecodeError as json_err:
                print(f"DEBUG: JSON parsing error: {json_err}")
                print(f"DEBUG: Raw response content: {response_content}")
                # Try to extract JSON from response if it's wrapped in markdown
                if "```json" in response_content:
                    json_start = response_content.find("```json") + 7
                    json_end = response_content.find("```", json_start)
                    json_content = response_content[json_start:json_end].strip()
                    result = json.loads(json_content)
                else:
                    raise json_err
            
            icd_codes = []
            icd_codes_data = result.get('icd_codes', [])
            print(f"DEBUG: Found {len(icd_codes_data)} ICD codes in response")
            
            for i, code_data in enumerate(icd_codes_data):
                print(f"DEBUG: Processing ICD code {i+1}: {code_data.get('code', 'N/A')}")
                icd_code = ICDCode(
                    code=code_data.get('code', ''),
                    title=code_data.get('title', ''),
                    description=code_data.get('description', ''),
                    confidence_score=code_data.get('confidence_score', 0.0),
                    matching_symptoms=code_data.get('matching_symptoms', []),
                    non_matching_symptoms=code_data.get('non_matching_symptoms', []),
                    category=code_data.get('category', '')
                )
                icd_codes.append(icd_code)
            
            # Sort by confidence score (highest first)
            sorted_codes = sorted(icd_codes, key=lambda x: x.confidence_score, reverse=True)
            print(f"DEBUG: Returning {len(sorted_codes)} sorted ICD codes")
            return sorted_codes
            
        except Exception as e:
            print(f"ERROR: Exception in extract_symptoms_and_generate_icd_codes: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def generate_followup_questions(self, current_icd_codes: List[ICDCode], 
                                  questions_asked: List[Dict], 
                                  answers_given: List[Dict]) -> List[FollowUpQuestion]:
        """Generate 5 follow-up questions to narrow down ICD codes"""
        
        print(f"DEBUG: Generating follow-up questions for {len(current_icd_codes)} ICD codes")
        
        # Format current ICD codes for the prompt
        icd_codes_text = "\n".join([
            f"- {code.code}: {code.title} (Confidence: {code.confidence_score:.2f})"
            for code in current_icd_codes[:10]  # Limit to top 10 for clarity
        ])
        
        # Format previous Q&A if any
        previous_qa = ""
        if questions_asked and answers_given:
            qa_pairs = []
            for i, (q, a) in enumerate(zip(questions_asked, answers_given)):
                qa_pairs.append(f"Q{i+1}: {q.get('question', 'Unknown')} → A: {a.get('answer', 'Unknown')}")
            previous_qa = "\n".join(qa_pairs)
        
        prompt = f"""
        You are a medical AI assistant conducting differential diagnosis. You need to generate exactly 5 strategic follow-up questions to help narrow down from the current list of possible ICD-11 diagnoses.

        CURRENT POSSIBLE DIAGNOSES:
        {icd_codes_text}

        PREVIOUS QUESTIONS & ANSWERS:
        {previous_qa if previous_qa else "None - this is the first round of questions"}

        Your task is to generate 5 strategic questions that will help differentiate between these conditions. Focus on:
        1. Key symptoms that distinguish between the top diagnoses
        2. Timeline and onset patterns
        3. Associated symptoms or risk factors
        4. Physical examination findings
        5. Patient history details

        Each question should help eliminate or confirm specific diagnoses from the list above.

        Provide your response in this exact JSON format:
        {{
            "questions": [
                {{
                    "question": "Does the patient experience [specific symptom/characteristic] that would help distinguish between [condition A] and [condition B]?",
                    "question_type": "yes_no",
                    "options": null,
                    "related_icd_codes": ["code1", "code2"]
                }},
                {{
                    "question": "How would you describe the onset of symptoms?",
                    "question_type": "multiple_choice",
                    "options": ["Sudden/acute (minutes to hours)", "Gradual (days to weeks)", "Chronic (months to years)", "Intermittent/episodic"],
                    "related_icd_codes": ["code1", "code2", "code3"]
                }},
                {{
                    "question": "Please describe any additional symptoms or details that might help narrow the diagnosis:",
                    "question_type": "text",
                    "options": null,
                    "related_icd_codes": ["code1", "code2"]
                }}
            ]
        }}

        IMPORTANT: 
        - Generate exactly 5 questions
        - Make questions specific and clinically relevant
        - Use real ICD codes from the list above in related_icd_codes
        - Mix question types (yes_no, multiple_choice, text)
        - Each question should help distinguish between at least 2 diagnoses
        """

        try:
            print("DEBUG: Sending request to OpenAI for follow-up questions")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3
            )
            
            response_content = response.choices[0].message.content
            print(f"DEBUG: Received response for questions: {response_content[:200]}...")
            
            # Parse JSON response
            try:
                result = json.loads(response_content)
            except json.JSONDecodeError:
                # Try to extract JSON from markdown if needed
                if "```json" in response_content:
                    json_start = response_content.find("```json") + 7
                    json_end = response_content.find("```", json_start)
                    json_content = response_content[json_start:json_end].strip()
                    result = json.loads(json_content)
                else:
                    print(f"ERROR: Could not parse JSON from response: {response_content}")
                    return []
            
            questions = []
            questions_data = result.get('questions', [])
            print(f"DEBUG: Parsed {len(questions_data)} questions from response")
            
            for i, q_data in enumerate(questions_data[:5]):  # Ensure exactly 5 questions
                question = FollowUpQuestion(
                    question=q_data.get('question', f'Question {i+1}'),
                    question_type=q_data.get('question_type', 'text'),
                    options=q_data.get('options'),
                    related_icd_codes=q_data.get('related_icd_codes', [])
                )
                questions.append(question)
                print(f"DEBUG: Created question {i+1}: {question.question[:50]}...")
            
            return questions
            
        except Exception as e:
            print(f"ERROR: Exception in generate_followup_questions: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def update_icd_codes_based_on_answers(self, current_icd_codes: List[ICDCode], 
                                        questions_asked: List[Dict], 
                                        answers_given: List[Dict]) -> List[ICDCode]:
        """Update ICD code confidence scores based on follow-up answers"""
        
        icd_codes_text = "\n".join([
            f"- {code.code}: {code.title} (Current Confidence: {code.confidence_score})"
            for code in current_icd_codes
        ])
        
        qa_pairs = "\n".join([
            f"Q: {q['question']}\nA: {a['answer']}"
            for q, a in zip(questions_asked, answers_given)
        ])
        
        prompt = f"""
        You are a medical AI assistant. Based on the follow-up questions and answers, update the confidence scores for the ICD-11 codes and remove codes that are no longer relevant.

        Current ICD Codes:
        {icd_codes_text}

        Questions and Answers:
        {qa_pairs}

        Please provide updated ICD codes with new confidence scores in JSON format:
        {{
            "updated_icd_codes": [
                {{
                    "code": "ICD-11 code",
                    "title": "Condition name",
                    "description": "Brief description",
                    "confidence_score": 0.95,
                    "matching_symptoms": ["symptom1", "symptom2"],
                    "non_matching_symptoms": ["symptom3"],
                    "category": "Disease category",
                    "reasoning": "Why this confidence score based on answers"
                }}
            ]
        }}

        Only include codes with confidence scores above 0.3. Aim to narrow down to 3 or fewer codes if possible.
        """

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3
            )
            
            result = json.loads(response.choices[0].message.content)
            
            updated_codes = []
            for code_data in result.get('updated_icd_codes', []):
                icd_code = ICDCode(
                    code=code_data.get('code', ''),
                    title=code_data.get('title', ''),
                    description=code_data.get('description', ''),
                    confidence_score=code_data.get('confidence_score', 0.0),
                    matching_symptoms=code_data.get('matching_symptoms', []),
                    non_matching_symptoms=code_data.get('non_matching_symptoms', []),
                    category=code_data.get('category', '')
                )
                updated_codes.append(icd_code)
            
            return sorted(updated_codes, key=lambda x: x.confidence_score, reverse=True)
            
        except Exception as e:
            print(f"Error updating ICD codes: {e}")
            return current_icd_codes