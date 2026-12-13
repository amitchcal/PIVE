"""Read-only HTTP contracts; production collection is disabled until separately approved.

Tests inject MockTransport and fictional tokens. No environment credential discovery.
"""
import json,re
import httpx
from backend.research_providers import ProviderFailure,retry_delay

class ReadOnlyHTTP:
    def __init__(self,approved=False,transport=None):self.approved=approved;self.transport=transport
    def request(self,method,url,**kwargs):
        if not self.approved:raise ProviderFailure('MARKET_CONNECTOR_NOT_APPROVED',charge_possible=False)
        try:
            with httpx.Client(timeout=15,follow_redirects=False,transport=self.transport) as client:
                with client.stream(method,url,**kwargs) as response:
                    if response.status_code==429:raise ProviderFailure('QUOTA_EXHAUSTED',True,retry_delay(response))
                    if response.status_code in {401,403}:raise ProviderFailure('ACCESS_DENIED_OR_QUOTA')
                    if response.status_code>=500:raise ProviderFailure('PROVIDER_UNAVAILABLE',True)
                    if not 200<=response.status_code<300:raise ProviderFailure('PROVIDER_RESPONSE_REJECTED')
                    raw=bytearray()
                    for chunk in response.iter_bytes():
                        raw.extend(chunk)
                        if len(raw)>10*1024*1024:raise ProviderFailure('PROVIDER_EXPORT_TOO_LARGE')
                    return bytes(raw)
        except httpx.TimeoutException:raise ProviderFailure('TIMEOUT',True) from None
        except httpx.RequestError:raise ProviderFailure('PROVIDER_UNAVAILABLE',True) from None
    def json(self,*args,**kwargs):
        try:
            data=json.loads(self.request(*args,**kwargs))
            if not isinstance(data,dict):raise ValueError()
            return data
        except (ValueError,TypeError):raise ProviderFailure('INVALID_PROVIDER_OUTPUT') from None

def valid(value,pattern):
    if not re.fullmatch(pattern,value):raise ProviderFailure('INVALID_PROVIDER_IDENTIFIER',charge_possible=False)
    return value

class GoogleAdsAdapter(ReadOnlyHTTP):
    def historical_metrics(self,*,access_token,developer_token,customer_id,api_version,keywords,geo_ids,language_id,approved_customers):
        valid(customer_id,r'\d{10}');valid(api_version,r'v\d{1,3}');valid(language_id,r'\d{1,12}')
        if customer_id not in approved_customers or not 1<=len(keywords)<=20 or any(not isinstance(k,str) or not 1<=len(k)<=500 for k in keywords):raise ProviderFailure('ADS_REQUEST_NOT_APPROVED',charge_possible=False)
        if not 1<=len(geo_ids)<=10:raise ProviderFailure('ADS_GEO_REQUIRED',charge_possible=False)
        geos=['geoTargetConstants/'+valid(g,r'\d{1,12}') for g in geo_ids]
        return self.json('POST',f'https://googleads.googleapis.com/{api_version}/customers/{customer_id}:generateKeywordHistoricalMetrics',headers={'Authorization':'Bearer '+access_token,'developer-token':developer_token},json={'keywords':keywords,'geoTargetConstants':geos,'language':'languageConstants/'+language_id,'keywordPlanNetwork':'GOOGLE_SEARCH'})

class YouTubeAdapter(ReadOnlyHTTP):
    # No search fan-out or pagination. Caller selects at most50 explicit public video IDs.
    def videos(self,*,api_key,video_ids):
        if not 1<=len(video_ids)<=50:raise ProviderFailure('YOUTUBE_ID_LIMIT',charge_possible=False)
        ids=[valid(i,r'[A-Za-z0-9_-]{11}') for i in video_ids]
        return self.json('GET','https://www.googleapis.com/youtube/v3/videos',headers={'X-Goog-Api-Key':api_key},params={'part':'snippet,statistics','id':','.join(ids),'maxResults':50})
    def comments(self,*,api_key,video_id):
        valid(video_id,r'[A-Za-z0-9_-]{11}')
        return self.json('GET','https://www.googleapis.com/youtube/v3/commentThreads',headers={'X-Goog-Api-Key':api_key},params={'part':'snippet','videoId':video_id,'maxResults':20,'textFormat':'plainText'})

class DriveAdapter(ReadOnlyHTTP):
    def download(self,*,access_token,file_id,allowed_files,allowed_folder):
        valid(file_id,r'[A-Za-z0-9_-]{1,200}');valid(allowed_folder,r'[A-Za-z0-9_-]{1,200}')
        if file_id not in allowed_files:raise ProviderFailure('DRIVE_FILE_NOT_APPROVED',charge_possible=False)
        headers={'Authorization':'Bearer '+access_token};base='https://www.googleapis.com/drive/v3/files/'+file_id
        meta=self.json('GET',base,headers=headers,params={'fields':'id,name,mimeType,parents,trashed,modifiedTime,version,size,shortcutDetails'})
        if meta.get('id')!=file_id or meta.get('trashed') is not False or allowed_folder not in meta.get('parents',[]) or 'shortcutDetails' in meta:raise ProviderFailure('DRIVE_FOLDER_OR_FILE_NOT_APPROVED',charge_possible=False)
        mime=meta.get('mimeType','')
        if mime=='application/vnd.google-apps.document':raw=self.request('GET',base+'/export',headers=headers,params={'mimeType':'text/plain'})
        elif mime in {'text/plain','text/markdown','text/csv','application/json'}:
            if int(meta.get('size','0'))>10*1024*1024:raise ProviderFailure('PROVIDER_EXPORT_TOO_LARGE')
            raw=self.request('GET',base,headers=headers,params={'alt':'media'})
        else:raise ProviderFailure('DRIVE_MIME_NOT_APPROVED',charge_possible=False)
        return meta,raw
