"""SMTP transport: no email bodies, links or credentials are logged."""
import os,smtplib,ssl
from email.message import EmailMessage
from email.utils import parseaddr

def mail_settings():
    return {key:os.getenv('PIVE_SMTP_'+key.upper(),'') for key in ['host','port','username','password','from','security']}

def mail_ready():
    c=mail_settings()
    local=c['security']=='local' and os.getenv('PIVE_AUTH_TEST_EMAIL')=='true' and os.getenv('PIVE_ORIGIN') in {'http://localhost:3100','http://localhost:43100'} and os.getenv('VERCEL')!='1' and os.getenv('PIVE_SERVERLESS')!='true' and c['host']=='auth-mail' and c['port']=='1025'
    return bool(c['host'] and c['port'].isdigit() and 1<=int(c['port'])<=65535 and (c['security'] in {'starttls','ssl'} or local) and '@' in parseaddr(c['from'])[1] and not any('\n' in x or '\r' in x for x in [c['host'],c['from']]))

def send_auth_email(recipient,purpose,link):
    if not mail_ready():raise RuntimeError('Email delivery is not configured')
    c=mail_settings();msg=EmailMessage()
    msg['From']=c['from'];msg['To']=recipient
    msg['Subject']='Verify your PIVE email' if purpose=='verify' else 'Reset your PIVE password'
    action='verify your email and create your private workspace' if purpose=='verify' else 'reset your password'
    minutes=30 if purpose=='verify' else 15
    msg.set_content(f'Use this link to {action}:\n\n{link}\n\nThis link expires in {minutes} minutes and works once. If you did not request it, ignore this email. Never share this link.\n')
    context=ssl.create_default_context()
    transport=smtplib.SMTP_SSL if c['security']=='ssl' else smtplib.SMTP
    kwargs={'timeout':15}
    if c['security']=='ssl':kwargs['context']=context
    with transport(c['host'],int(c['port']),**kwargs) as smtp:
        if c['security']=='starttls':smtp.ehlo();smtp.starttls(context=context);smtp.ehlo()
        if c['username']:smtp.login(c['username'],c['password'])
        smtp.send_message(msg)
