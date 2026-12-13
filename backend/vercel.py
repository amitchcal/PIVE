import os
os.environ['PIVE_SERVERLESS']='true'
os.environ.setdefault('PIVE_DATABASE_SCHEMA','pive')
if os.environ['PIVE_DATABASE_SCHEMA']!='pive':raise ValueError('Vercel deployment uses the private pive schema')
from backend.cloud_config import vercel_settings
from backend.main import create_app
app=create_app(vercel_settings())
