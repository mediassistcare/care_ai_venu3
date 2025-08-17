import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    OPENAI_MODEL = 'gpt-4o-mini'  # Note: gpt-4.1-nano doesn't exist, using gpt-4o-mini instead
    
    # ICD-11 API Configuration
    ICD_API_BASE_URL = 'https://icdcdn.who.int'
    
    # Session configuration
    PERMANENT_SESSION_LIFETIME = 3600  # 1 hour