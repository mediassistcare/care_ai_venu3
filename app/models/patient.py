from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

@dataclass
class Patient:
    name: str
    age: int
    gender: str
    medical_history: str
    current_symptoms: str
    demographics: Optional[str] = None
    chief_complaint: Optional[str] = None
    duration_of_symptoms: Optional[str] = None
    severity: Optional[str] = None
    additional_info: Optional[str] = None
    
    def to_dict(self):
        return {
            'name': self.name,
            'age': self.age,
            'gender': self.gender,
            'medical_history': self.medical_history,
            'current_symptoms': self.current_symptoms,
            'demographics': self.demographics,
            'chief_complaint': self.chief_complaint,
            'duration_of_symptoms': self.duration_of_symptoms,
            'severity': self.severity,
            'additional_info': self.additional_info
        }