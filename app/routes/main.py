from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from app.services.diagnosis_service import DiagnosisService
from app.models.patient import Patient

main_bp = Blueprint('main', __name__)

def get_diagnosis_service():
    """Get diagnosis service instance - lazy initialization"""
    if not hasattr(get_diagnosis_service, '_service'):
        get_diagnosis_service._service = DiagnosisService()
    return get_diagnosis_service._service

@main_bp.route('/')
def index():
    """Home page with patient form"""
    return render_template('index.html')

@main_bp.route('/patient_form')
def patient_form():
    """Patient information form"""
    return render_template('patient_form.html')

@main_bp.route('/submit_patient', methods=['POST'])
def submit_patient():
    """Process patient information and start diagnosis"""
    try:
        # Get the raw patient information from the single text box
        raw_patient_info = request.form.get('patient_info', '').strip()
        
        print(f"DEBUG: Received patient info, length: {len(raw_patient_info)}")
        print(f"DEBUG: First 200 chars: {raw_patient_info[:200]}...")
        
        if not raw_patient_info or len(raw_patient_info) < 50:
            flash('Please provide more detailed patient information (at least 50 characters).', 'error')
            return redirect(url_for('main.patient_form'))
        
        # Create a structured patient data object for the AI
        patient_data = {
            'raw_patient_info': raw_patient_info,
            'name': 'Patient',  # Default name
            'age': 'Unknown',
            'gender': 'Unknown',
            'medical_history': raw_patient_info,
            'current_symptoms': raw_patient_info,
            'chief_complaint': raw_patient_info,
            'duration_of_symptoms': 'Unknown',
            'severity': 'Unknown',
            'additional_info': raw_patient_info
        }
        
        print(f"DEBUG: Created patient_data structure")
        
        # Start diagnosis session
        diagnosis_service = get_diagnosis_service()
        print(f"DEBUG: Got diagnosis service: {type(diagnosis_service)}")
        
        session_id = diagnosis_service.start_diagnosis_session(patient_data)
        print(f"DEBUG: Created session with ID: {session_id}")
        
        session['diagnosis_session_id'] = session_id
        
        return redirect(url_for('main.diagnosis_results'))
        
    except Exception as e:
        print(f"ERROR: Exception in submit_patient: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        flash(f'Error processing patient data: {str(e)}', 'error')
        return redirect(url_for('main.patient_form'))

@main_bp.route('/diagnosis_results')
def diagnosis_results():
    """Show initial ICD codes and diagnosis results"""
    session_id = session.get('diagnosis_session_id')
    if not session_id:
        flash('No active diagnosis session found', 'error')
        return redirect(url_for('main.index'))
    
    diagnosis_service = get_diagnosis_service()
    current_icd_codes = diagnosis_service.get_current_icd_codes(session_id)
    
    # Check if we should show follow-up questions button
    # Show button if we haven't asked 5 questions yet
    session_obj = diagnosis_service.get_session(session_id)
    questions_asked_count = len(session_obj.questions_asked) if session_obj else 0
    show_followup_button = questions_asked_count < 5
    
    print(f"DEBUG: diagnosis_results - ICD codes: {len(current_icd_codes)}, Questions asked: {questions_asked_count}")
    
    return render_template('diagnosis_results.html', 
                         icd_codes=current_icd_codes,
                         session_id=session_id,
                         show_followup_button=show_followup_button,
                         questions_asked_count=questions_asked_count)

@main_bp.route('/followup_questions')
def followup_questions():
    """Generate and show follow-up questions"""
    session_id = session.get('diagnosis_session_id')
    if not session_id:
        flash('No active diagnosis session found', 'error')
        return redirect(url_for('main.index'))
    
    diagnosis_service = get_diagnosis_service()
    
    # Check if diagnosis is already complete
    if diagnosis_service.is_diagnosis_complete(session_id):
        return redirect(url_for('main.final_diagnosis'))
    
    # Generate follow-up questions
    questions = diagnosis_service.generate_followup_questions(session_id)
    
    if not questions:
        return redirect(url_for('main.final_diagnosis'))
    
    # Add questions to session
    for question in questions:
        diagnosis_service.add_question_to_session(session_id, question)
    
    return render_template('followup_questions.html', 
                         questions=questions,
                         session_id=session_id)

@main_bp.route('/submit_answers', methods=['POST'])
def submit_answers():
    """Process follow-up question answers"""
    session_id = session.get('diagnosis_session_id')
    if not session_id:
        flash('No active diagnosis session found', 'error')
        return redirect(url_for('main.index'))
    
    try:
        diagnosis_service = get_diagnosis_service()
        
        # Process all answers
        for key, value in request.form.items():
            if key.startswith('question_'):
                question_id = int(key.split('_')[1])
                diagnosis_service.answer_question(session_id, question_id, value)
        
        # Check if we need more questions or if diagnosis is complete
        if diagnosis_service.is_diagnosis_complete(session_id):
            return redirect(url_for('main.final_diagnosis'))
        else:
            return redirect(url_for('main.followup_questions'))
            
    except Exception as e:
        flash(f'Error processing answers: {str(e)}', 'error')
        return redirect(url_for('main.followup_questions'))

@main_bp.route('/final_diagnosis')
def final_diagnosis():
    """Show final diagnosis results"""
    session_id = session.get('diagnosis_session_id')
    if not session_id:
        flash('No active diagnosis session found', 'error')
        return redirect(url_for('main.index'))
    
    diagnosis_service = get_diagnosis_service()
    final_results = diagnosis_service.get_final_diagnosis(session_id)
    
    return render_template('final_diagnosis.html', results=final_results)

@main_bp.route('/new_diagnosis')
def new_diagnosis():
    """Start a new diagnosis session"""
    session.pop('diagnosis_session_id', None)
    return redirect(url_for('main.index'))