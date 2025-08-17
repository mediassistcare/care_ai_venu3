import uuid
from datetime import datetime
from typing import List, Dict, Optional
from app.models.patient import Patient
from app.models.diagnosis import DiagnosisSession, ICDCode, FollowUpQuestion
from app.services.openai_service import OpenAIService

class DiagnosisService:
    def __init__(self):
        self._openai_service = None
        # In a real application, you'd use a database
        self.sessions = {}
    
    @property
    def openai_service(self):
        if self._openai_service is None:
            self._openai_service = OpenAIService()
        return self._openai_service
    
    def start_diagnosis_session(self, patient_data: Dict) -> str:
        """Start a new diagnosis session for a patient"""
        session_id = str(uuid.uuid4())
        
        # Generate initial ICD codes
        initial_icd_codes = self.openai_service.extract_symptoms_and_generate_icd_codes(patient_data)
        
        # Create diagnosis session
        session = DiagnosisSession(
            patient_id=patient_data.get('name', 'anonymous'),
            initial_icd_codes=initial_icd_codes,
            current_icd_codes=initial_icd_codes,
            questions_asked=[],
            answers_given=[],
            session_id=session_id,
            created_at=datetime.now().isoformat()
        )
        
        self.sessions[session_id] = session
        return session_id
    
    def get_session(self, session_id: str) -> Optional[DiagnosisSession]:
        """Get a diagnosis session by ID"""
        return self.sessions.get(session_id)
    
    def get_current_icd_codes(self, session_id: str) -> List[ICDCode]:
        """Get current ICD codes for a session"""
        session = self.get_session(session_id)
        if session:
            return session.current_icd_codes
        return []
    
    def generate_followup_questions(self, session_id: str) -> List[FollowUpQuestion]:
        """Generate follow-up questions for a session"""
        session = self.get_session(session_id)
        if not session:
            print("DEBUG: No session found for follow-up questions")
            return []
        
        print(f"DEBUG: Current ICD codes count: {len(session.current_icd_codes)}")
        print(f"DEBUG: Questions asked so far: {len(session.questions_asked)}")
        
        # Only stop generating questions if we already have 5 questions asked
        # Remove the "3 or fewer codes" condition to allow more questions
        if len(session.questions_asked) >= 5:
            print("DEBUG: Already asked 5 questions, stopping")
            return []
        
        # Always generate questions if we have more than 3 codes OR haven't asked 5 questions yet
        if len(session.current_icd_codes) > 3 or len(session.questions_asked) < 5:
            print("DEBUG: Generating follow-up questions")
            questions = self.openai_service.generate_followup_questions(
                session.current_icd_codes,
                session.questions_asked,
                session.answers_given
            )
            print(f"DEBUG: Generated {len(questions)} questions")
            return questions
        
        print("DEBUG: Conditions not met for question generation")
        return []
    
    def answer_question(self, session_id: str, question_id: int, answer: str) -> bool:
        """Record an answer to a follow-up question"""
        session = self.get_session(session_id)
        if not session or question_id >= len(session.questions_asked):
            return False
        
        # Record the answer
        answer_data = {
            'question_id': question_id,
            'answer': answer,
            'timestamp': datetime.now().isoformat()
        }
        session.answers_given.append(answer_data)
        
        # Update ICD codes based on all answers so far
        session.current_icd_codes = self.openai_service.update_icd_codes_based_on_answers(
            session.current_icd_codes,
            session.questions_asked,
            session.answers_given
        )
        
        return True
    
    def add_question_to_session(self, session_id: str, question: FollowUpQuestion) -> bool:
        """Add a question to the session"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        question_data = {
            'question': question.question,
            'question_type': question.question_type,
            'options': question.options,
            'related_icd_codes': question.related_icd_codes,
            'timestamp': datetime.now().isoformat()
        }
        session.questions_asked.append(question_data)
        return True
    
    def is_diagnosis_complete(self, session_id: str) -> bool:
        """Check if diagnosis is complete (3 or fewer codes or 5 questions asked)"""
        session = self.get_session(session_id)
        if not session:
            return True
        
        return len(session.current_icd_codes) <= 3 or len(session.questions_asked) >= 5
    
    def get_final_diagnosis(self, session_id: str) -> Dict:
        """Get the final diagnosis results"""
        session = self.get_session(session_id)
        if not session:
            return {}
        
        return {
            'session_id': session_id,
            'final_icd_codes': [code.to_dict() for code in session.current_icd_codes],
            'questions_asked': session.questions_asked,
            'answers_given': session.answers_given,
            'is_complete': self.is_diagnosis_complete(session_id),
            'total_questions': len(session.questions_asked),
            'initial_codes_count': len(session.initial_icd_codes),
            'final_codes_count': len(session.current_icd_codes)
        }