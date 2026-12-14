import os
from dataclasses import dataclass,field

@dataclass
class Settings:
    database_url: str=os.getenv('DATABASE_URL','postgresql+psycopg://pive:pive-local@localhost:5432/pive')
    secure_cookies: bool=os.getenv('COOKIE_SECURE','true').lower()=='true'
    origin: str=os.getenv('PIVE_ORIGIN','http://localhost:3000')
    testing: bool=False
    maintenance: bool=True
    allow_paid_research: bool=False
    allow_n8n_dispatch: bool=False
    model_max_attempt_minor: int=0
    openai_model: str=''
    gemini_model: str=''
    callback_key_id: str='local-v1'
    callback_secret: str=field(default_factory=lambda:os.getenv('PIVE_N8N_CALLBACK_SECRET',''),repr=False)
    previous_callback_key_id: str='previous'
    previous_callback_secret: str=field(default='',repr=False)
    n8n_job_url: str=''
    n8n_allowed_host: str=''

    razorpay_test_enabled: bool=False
    razorpay_test_account: str=''
    razorpay_test_secret: str=field(default='',repr=False)

    razorpay_test_api_enabled: bool=False
    razorpay_test_key_id: str=field(default='',repr=False)
    razorpay_test_key_secret: str=field(default='',repr=False)

    cron_secret: str=field(default_factory=lambda:os.getenv('CRON_SECRET',''),repr=False)
    serverless: bool=False
    additional_origins: tuple[str,...]=()
    auth_public_origin: str=''

    def __post_init__(self):
        # Explicit PIVE-prefixed configuration only; unrelated user/API credentials are never discovered.
        if not self.testing:
            self.serverless=self.serverless or os.getenv('PIVE_SERVERLESS','false').lower()=='true'
            self.razorpay_test_api_enabled=os.getenv('PIVE_RAZORPAY_TEST_API_ENABLED','false').lower()=='true'
            self.razorpay_test_key_id=os.getenv('PIVE_RAZORPAY_TEST_KEY_ID','')
            self.razorpay_test_key_secret=os.getenv('PIVE_RAZORPAY_TEST_KEY_SECRET','')
            self.razorpay_test_enabled=os.getenv('PIVE_RAZORPAY_TEST_ENABLED','false').lower()=='true'
            self.razorpay_test_account=os.getenv('PIVE_RAZORPAY_TEST_ACCOUNT','')
            self.razorpay_test_secret=os.getenv('PIVE_RAZORPAY_TEST_WEBHOOK_SECRET','')
            self.allow_paid_research=os.getenv('PIVE_ALLOW_PAID_RESEARCH','false').lower()=='true'
            self.allow_n8n_dispatch=os.getenv('PIVE_ALLOW_N8N_DISPATCH','false').lower()=='true'
            self.model_max_attempt_minor=int(os.getenv('PIVE_MODEL_MAX_ATTEMPT_INR_MINOR','0'))
            self.openai_model=os.getenv('PIVE_OPENAI_MODEL','')
            self.gemini_model=os.getenv('PIVE_GEMINI_MODEL','')
            self.n8n_job_url=os.getenv('PIVE_N8N_JOB_URL','')
            self.n8n_allowed_host=os.getenv('PIVE_N8N_ALLOWED_HOST','')
            self.previous_callback_key_id=os.getenv('PIVE_PREVIOUS_CALLBACK_KEY_ID','previous')
            self.previous_callback_secret=os.getenv('PIVE_PREVIOUS_CALLBACK_SECRET','')
