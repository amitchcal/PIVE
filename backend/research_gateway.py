import ipaddress,socket
from urllib.parse import urlsplit
import httpx
from backend.domain import canonical
from backend.research_signing import signed_headers
from backend.research_providers import ProviderFailure,retry_delay

def prepare_job(run,settings):
    if len(settings.callback_secret)<32:raise ProviderFailure('CALLBACK_SECRET_NOT_CONFIGURED')
    paid=settings.allow_paid_research and settings.model_max_attempt_minor>0 and run.payload['ceiling_inr_minor']>=3*settings.model_max_attempt_minor
    body={'run_id':run.id,'provider':run.payload['provider'],'purpose':run.payload['purpose'],'offer_id':run.offer_id,'offer_version':run.payload['offer_version'],'queries':run.payload['queries'],'sources':run.payload['sources'],'ceiling_inr_minor':run.payload['ceiling_inr_minor'],'paid_calls_authorized':paid,'execution_mode':'approved_live' if paid else 'mock_only','max_attempts':3,'expires_at':run.expires_at.isoformat()}
    raw=canonical(body).encode()
    return {'body':body,'raw_body_utf8':raw.decode(),'headers':signed_headers(raw,settings.callback_secret,settings.callback_key_id,'job'),'callback_path':'/api/v1/webhooks/n8n','note':'Prepared only. This does not modify or execute an n8n workflow. Receiver must verify the job-domain signature before work.'}

def send_job(envelope,settings,transport=None,resolver=socket.getaddrinfo):
    if not settings.allow_n8n_dispatch:raise ProviderFailure('N8N_DISPATCH_DISABLED')
    p=urlsplit(settings.n8n_job_url)
    if p.scheme!='https' or p.hostname!=settings.n8n_allowed_host or not p.hostname or p.username or p.password or p.port not in {None,443} or not p.path.startswith('/webhook/pive-'):
        raise ProviderFailure('N8N_ENDPOINT_NOT_APPROVED')
    try:
        addresses=resolver(p.hostname,443,type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):raise ProviderFailure('N8N_PRIVATE_ADDRESS_REJECTED')
        # Redirects are never followed. The explicitly allowlisted host is operator-controlled.
        with httpx.Client(timeout=10,transport=transport,follow_redirects=False) as client:
            response=client.post(settings.n8n_job_url,content=envelope['raw_body_utf8'].encode(),headers=envelope['headers']|{'Content-Type':'application/json','Idempotency-Key':envelope['body']['run_id']})
        if response.status_code==429:raise ProviderFailure('RATE_LIMIT',True,retry_delay(response))
        if response.status_code>=500:raise ProviderFailure('PROVIDER_UNAVAILABLE',True)
        if not 200<=response.status_code<300:raise ProviderFailure('N8N_DISPATCH_REJECTED')
    except (httpx.RequestError,OSError):raise ProviderFailure('N8N_DISPATCH_UNCONFIRMED',True) from None
