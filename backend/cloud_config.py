"""Vercel settings are derived from configured system variables, never Host headers."""
import os,re
from sqlalchemy.engine import make_url
from backend.config import Settings

def vercel_settings(environ=None):
    env=os.environ if environ is None else environ
    url=env.get('DATABASE_URL','')
    if not url:raise ValueError('Configure the server-only DATABASE_URL before deployment')
    parsed=make_url(url)
    if parsed.get_backend_name()!='postgresql' or parsed.query.get('sslmode') not in {'require','verify-full','verify-ca'}:raise ValueError('Vercel requires an encrypted PostgreSQL connection')
    origins=[]
    if env.get('PIVE_ORIGIN'):origins.append(env['PIVE_ORIGIN'])
    for key in ['VERCEL_PROJECT_PRODUCTION_URL','VERCEL_URL']:
        value=env.get(key,'')
        if value:
            if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?',value) or '..' in value:raise ValueError('Invalid Vercel hostname')
            origins.append('https://'+value)
    origins=list(dict.fromkeys(origins))
    if not origins or any(not re.fullmatch(r'https://[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?',o) for o in origins):raise ValueError('Configure an exact HTTPS app origin')
    s=Settings(database_url=url,origin=origins[0],secure_cookies=True,maintenance=False,serverless=True,additional_origins=tuple(origins[1:]))
    s.maintenance=False;s.serverless=True;s.secure_cookies=True
    s.auth_public_origin=env.get('PIVE_AUTH_PUBLIC_ORIGIN','') or s.origin
    if not re.fullmatch(r'https://[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?',s.auth_public_origin):raise ValueError('Configure an exact HTTPS authentication email origin')
    # No provider costs, test payment callbacks, or outbound workflow dispatch in this release.
    s.allow_paid_research=False;s.allow_n8n_dispatch=False;s.razorpay_test_enabled=False;s.razorpay_test_api_enabled=False
    return s
