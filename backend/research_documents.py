import hashlib,json,re
from pydantic import ValidationError
from backend.research_contracts import SourceArtifact,AgentResult
from backend.research_core import ResearchError

def parse_export(name,raw):
    suffix=name.lower().rsplit('.',1)[-1]
    if suffix not in {'md','txt','json'}:raise ResearchError('RESEARCH_EXPORT_REQUIRES_MD_TXT_OR_JSON',415)
    if not raw or len(raw)>10*1024*1024:raise ResearchError('RESEARCH_EXPORT_SIZE_INVALID',413)
    try:text=raw.decode('utf-8-sig')
    except UnicodeError:raise ResearchError('RESEARCH_EXPORT_MUST_BE_UTF8',422)
    if '\x00' in text:raise ResearchError('BINARY_RESEARCH_EXPORT_REJECTED',415)
    sources=[];export_result=None
    if suffix=='json':
        try:
            data=json.loads(text)
            if not isinstance(data,dict) or not set(data)<={'title','sources','claims','suggestions','gaps','limitations'}:raise ValueError()
            if len(data.get('sources',[]))>20:raise ValueError()
            sources=[SourceArtifact.model_validate(s).model_dump(mode='json') for s in data.get('sources',[])]
            export_result=AgentResult.model_validate({k:data[k] for k in ['claims','suggestions','gaps','limitations'] if k in data}).model_dump(mode='json')
        except (ValueError,TypeError,ValidationError):raise ResearchError('INVALID_STRUCTURED_RESEARCH_EXPORT',422)
    references=list(dict.fromkeys(re.findall(r'https?://[^\s<>\]\)\"\']+',text)))[:100]
    return {'filename':name[:200],'format':suffix,'text':text,'artifact_sha256':hashlib.sha256(raw).hexdigest(),'sources':sources,'references':references,'export_result':export_result,'verification_status':'unverified_research_report','limitations':'Report links are references, not primary verification. No URL is fetched and no API entitlement is implied.'}
