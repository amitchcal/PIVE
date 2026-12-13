"""Read-only test-key adapter. Fixed origin; no redirects or payment mutations."""
import httpx,re
from backend.research_core import ResearchError

def fetch_test_entities(key_id,key_secret,payment_refs,transport=None):
    if not re.fullmatch(r'rzp_test_[A-Za-z0-9]+',key_id) or not key_secret:raise ResearchError('TEST_API_CREDENTIALS_UNAVAILABLE',503)
    result=[]
    try:
        with httpx.Client(base_url='https://api.razorpay.com/v1/',auth=(key_id,key_secret),timeout=10,follow_redirects=False,transport=transport,trust_env=False) as client:
            def get(path):
                with client.stream('GET',path) as response:
                    if response.status_code!=200:raise ResearchError('TEST_PROVIDER_READ_FAILED',502)
                    raw=bytearray()
                    for chunk in response.iter_bytes():
                        raw.extend(chunk)
                        if len(raw)>1024*1024:raise ResearchError('TEST_PROVIDER_RESPONSE_TOO_LARGE',502)
                    import json
                    try:return json.loads(raw)
                    except (ValueError,UnicodeError):raise ResearchError('INVALID_TEST_PROVIDER_RESPONSE',502)
            for ref in payment_refs:
                if not re.fullmatch(r'pay_[A-Za-z0-9]{1,80}',ref):raise ResearchError('INVALID_PROVIDER_REFERENCE',422)
                payment=get('payments/'+ref)
                if not isinstance(payment,dict) or payment.get('id')!=ref or payment.get('entity')!='payment':raise ResearchError('TEST_PROVIDER_PAYMENT_MISMATCH',502)
                refunds=[]
                for skip in range(0,1000,100):
                    page=get('payments/'+ref+'/refunds?count=100&skip='+str(skip))
                    if not isinstance(page,dict) or not isinstance(page.get('items'),list) or len(page['items'])>100:raise ResearchError('INVALID_TEST_REFUND_PAGE',502)
                    refunds.extend(page['items'])
                    if len(page['items'])<100:break
                else:raise ResearchError('TEST_REFUND_PAGE_LIMIT_INCOMPLETE',502)
                result.append((payment,refunds))
    except httpx.HTTPError:raise ResearchError('TEST_PROVIDER_READ_FAILED',502)
    # Normalize using the same rules as webhook ingress; no PII escapes this function.
    from backend.payment_routes import normalize_event
    from backend.domain import now
    payments=[];refunds=[]
    def normalized(kind,e):return normalize_event({'entity':'event','account_id':'acc_TestRead','event':kind,'created_at':int(now().timestamp()),'payload':{'refund' if kind.startswith('refund.') else 'payment':{'entity':e}}})
    for p,rs in result:
        if p.get('status')=='captured':
            n=normalized('payment.captured',p);payments.append({'payment_ref':n['payment_ref'],'amount':n['amount'],'currency':n['currency']})
        for r in rs:
            if not isinstance(r,dict) or r.get('payment_id')!=p['id']:raise ResearchError('TEST_PROVIDER_REFUND_MISMATCH',502)
            if r.get('status')=='processed':
                n=normalized('refund.processed',r);refunds.append({'refund_ref':n['entity_ref'],'payment_ref':n['payment_ref'],'amount':n['amount'],'currency':n['currency']})
    return {'payments':payments,'refunds':refunds,'test_only':True,'provider_api_verified_for_requested_ids':True,'complete_account_statement':False,'scope':'Requested retained ledger payments only; owner must independently confirm account completeness and cutoff. Current API state is not a historical-cutoff statement.'}
