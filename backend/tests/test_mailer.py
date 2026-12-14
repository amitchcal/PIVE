import pytest
from backend.mailer import mail_ready,send_auth_email

@pytest.fixture
def smtp(monkeypatch):
    values={'PIVE_SMTP_HOST':'auth-mail','PIVE_SMTP_PORT':'1025','PIVE_SMTP_FROM':'qa@example.test','PIVE_SMTP_SECURITY':'local','PIVE_AUTH_TEST_EMAIL':'true','PIVE_ORIGIN':'http://localhost:43100'}
    for key,value in values.items():monkeypatch.setenv(key,value)
    monkeypatch.delenv('VERCEL',raising=False);monkeypatch.delenv('PIVE_SERVERLESS',raising=False)

def test_plaintext_inbox_is_explicit_local_qa_only(smtp,monkeypatch):
    assert mail_ready()
    monkeypatch.setenv('VERCEL','1');assert not mail_ready()
    monkeypatch.delenv('VERCEL');monkeypatch.setenv('PIVE_SERVERLESS','true');assert not mail_ready()

@pytest.mark.parametrize('key,value',[('PIVE_ORIGIN','https://pive.example.com'),('PIVE_SMTP_HOST','smtp.other.test'),('PIVE_AUTH_TEST_EMAIL','false'),('PIVE_SMTP_PORT','25')])
def test_plaintext_guard_rejects_other_contexts(smtp,monkeypatch,key,value):
    monkeypatch.setenv(key,value);assert not mail_ready()

def test_hostinger_ssl_config_is_accepted_without_sending(smtp,monkeypatch):
    monkeypatch.setenv('PIVE_SMTP_HOST','smtp.hostinger.com');monkeypatch.setenv('PIVE_SMTP_PORT','465');monkeypatch.setenv('PIVE_SMTP_SECURITY','ssl');monkeypatch.setenv('VERCEL','1');assert mail_ready()

def test_smtp_message_transport_does_not_print_secret_links(smtp,monkeypatch,capsys):
    messages=[]
    class FakeSMTP:
        def __init__(self,*args,**kwargs):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def send_message(self,message):messages.append(message)
    monkeypatch.setattr('backend.mailer.smtplib.SMTP',FakeSMTP)
    send_auth_email('user@example.test','reset','https://app.example.test/#auth=reset&token=fictional-secret')
    assert messages[0]['To']=='user@example.test' and '15 minutes' in messages[0].get_content()
    assert not capsys.readouterr().out
