from dataclasses import dataclass
from typing import List, Optional, Dict

@dataclass
class ICDCode:
    code: str
    title: str
    description: str
    confidence_score: float
    matching_symptoms: List[str]
    non_matching_symptoms: List[str]
    category: Optional[str] = None
    
    def to_dict(self):
        return {
            'code': self.code,
            'title': self.title,
            'description': self.description,
            'confidence_score': self.confidence_score,
            'matching_symptoms': self.matching_symptoms,
            'non_matching_symptoms': self.non_matching_symptoms,
            'category': self.category
        }

@dataclass
class DiagnosisSession:
    patient_id: str
    initial_icd_codes: List[ICDCode]
    current_icd_codes: List[ICDCode]
    questions_asked: List[Dict]
    answers_given: List[Dict]
    session_id: str
    created_at: str
    
    def to_dict(self):
        return {
            'patient_id': self.patient_id,
            'initial_icd_codes': [code.to_dict() for code in self.initial_icd_codes],
            'current_icd_codes': [code.to_dict() for code in self.current_icd_codes],
            'questions_asked': self.questions_asked,
            'answers_given': self.answers_given,
            'session_id': self.session_id,
            'created_at': self.created_at
        }

@dataclass
class FollowUpQuestion:
    question: str
    question_type: str
    options: Optional[List[str]] = None
    related_icd_codes: Optional[List[str]] = None
    
    def to_dict(self):
        return {
            'question': self.question,
            'question_type': self.question_type,
            'options': self.options,
            'related_icd_codes': self.related_icd_codes
        }