from flask import Blueprint, request, jsonify, session
from app.services.diagnosis_service import DiagnosisService

api_bp = Blueprint('api', __name__)

def get_diagnosis_service():
    """Get diagnosis service instance - lazy initialization"""
    if not hasattr(get_diagnosis_service, '_service'):
        get_diagnosis_service._service = DiagnosisService()
    return get_diagnosis_service._service

@api_bp.route('/start_diagnosis', methods=['POST'])
def start_diagnosis():
    """API endpoint to start a new diagnosis session"""
    try:
        patient_data = request.get_json()
        
        if not patient_data:
            return jsonify({'error': 'No patient data provided'}), 400
        
        diagnosis_service = get_diagnosis_service()
        session_id = diagnosis_service.start_diagnosis_session(patient_data)
        icd_codes = diagnosis_service.get_current_icd_codes(session_id)
        
        return jsonify({
            'session_id': session_id,
            'icd_codes': [code.to_dict() for code in icd_codes],
            'status': 'success'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/get_icd_codes/<session_id>', methods=['GET'])
def get_icd_codes(session_id):
    """Get current ICD codes for a session"""
    try:
        diagnosis_service = get_diagnosis_service()
        icd_codes = diagnosis_service.get_current_icd_codes(session_id)
        is_complete = diagnosis_service.is_diagnosis_complete(session_id)
        
        return jsonify({
            'icd_codes': [code.to_dict() for code in icd_codes],
            'is_complete': is_complete,
            'status': 'success'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/generate_questions/<session_id>', methods=['POST'])
def generate_questions(session_id):
    """Generate follow-up questions for a session"""
    try:
        diagnosis_service = get_diagnosis_service()
        questions = diagnosis_service.generate_followup_questions(session_id)
        
        # Add questions to session
        for question in questions:
            diagnosis_service.add_question_to_session(session_id, question)
        
        return jsonify({
            'questions': [q.to_dict() for q in questions],
            'status': 'success'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/submit_answer/<session_id>', methods=['POST'])
def submit_answer(session_id):
    """Submit an answer to a follow-up question"""
    try:
        data = request.get_json()
        question_id = data.get('question_id')
        answer = data.get('answer')
        
        if question_id is None or answer is None:
            return jsonify({'error': 'Missing question_id or answer'}), 400
        
        diagnosis_service = get_diagnosis_service()
        success = diagnosis_service.answer_question(session_id, question_id, answer)
        
        if not success:
            return jsonify({'error': 'Failed to record answer'}), 400
        
        # Get updated ICD codes
        updated_codes = diagnosis_service.get_current_icd_codes(session_id)
        is_complete = diagnosis_service.is_diagnosis_complete(session_id)
        
        return jsonify({
            'updated_icd_codes': [code.to_dict() for code in updated_codes],
            'is_complete': is_complete,
            'status': 'success'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/final_diagnosis/<session_id>', methods=['GET'])
def get_final_diagnosis(session_id):
    """Get the final diagnosis results"""
    try:
        diagnosis_service = get_diagnosis_service()
        results = diagnosis_service.get_final_diagnosis(session_id)
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/session_status/<session_id>', methods=['GET'])
def get_session_status(session_id):
    """Get the status of a diagnosis session"""
    try:
        diagnosis_service = get_diagnosis_service()
        session_obj = diagnosis_service.get_session(session_id)
        
        if not session_obj:
            return jsonify({'error': 'Session not found'}), 404
        
        return jsonify({
            'session_id': session_id,
            'questions_asked': len(session_obj.questions_asked),
            'answers_given': len(session_obj.answers_given),
            'current_icd_count': len(session_obj.current_icd_codes),
            'is_complete': diagnosis_service.is_diagnosis_complete(session_id),
            'status': 'active'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500