"""Bounded normalization. Provider activity remains contextual until separate review."""
import csv,io,json,re
from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation
from backend.research_core import ResearchError

def fail(code='INVALID_MARKET_EXPORT'):raise ResearchError(code,422)
def integer(value):
    if isinstance(value,bool):fail()
    try:v=Decimal(str(value))
    except InvalidOperation:fail()
    if not v.is_finite() or v<0 or v!=v.to_integral_value() or v>10**15:fail()
    return int(v)

def load_text(raw):
    if not raw or len(raw)>10*1024*1024:raise ResearchError('MARKET_FILE_SIZE_INVALID',413)
    try:text=raw.decode('utf-8-sig')
    except UnicodeError:fail('MARKET_EXPORT_MUST_BE_UTF8')
    if '\x00' in text:fail('BINARY_MARKET_EXPORT_REJECTED')
    return text

def trends(text,scope):
    lines=text.splitlines();header=None
    for i,line in enumerate(lines[:30]):
        cells=next(csv.reader([line]))
        if cells and cells[0].strip().lower() in {'date','day','week','month'}:header=i;break
    if header is None:fail('TRENDS_DATE_HEADER_REQUIRED')
    rows=list(csv.reader(lines[header:]));fields=[s.strip() for s in rows[0]]
    if not 2<=len(fields)<=7 or len(set(fields))!=len(fields):fail('TRENDS_COLUMNS_INVALID')
    partial_index=next((i for i,n in enumerate(fields) if n.lower()=='ispartial'),None)
    series={i:[] for i in range(1,len(fields)) if i!=partial_index};seen=set()
    if len(rows)>5001:fail('TRENDS_MAXIMUM_5000_ROWS')
    for row in rows[1:]:
        if not any(row):continue
        if len(row)!=len(fields):fail('TRENDS_ROW_WIDTH_MISMATCH')
        date_value=row[0].strip()
        monthly=bool(re.fullmatch(r'\d{4}-\d{2}',date_value))
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date_value) and not (monthly and fields[0].lower()=='month'):fail('TRENDS_DATE_FORMAT_UNSUPPORTED')
        try:point=datetime.fromisoformat(date_value+'-01' if monthly else date_value).replace(tzinfo=timezone.utc)
        except ValueError:fail('TRENDS_DATE_INVALID')
        if not scope.window_start.date()<=point.date()<=scope.window_end.date():fail('TRENDS_POINT_OUTSIDE_DECLARED_WINDOW')
        if point in seen:fail('TRENDS_DUPLICATE_DATE')
        seen.add(point)
        partial=partial_index is not None and row[partial_index].strip().lower() in {'true','1'}
        if partial_index is not None and row[partial_index].strip().lower() not in {'true','false','1','0',''}:fail('TRENDS_PARTIAL_FLAG_INVALID')
        for i in series:
            value=row[i].strip();censored=value=='<1'
            numeric=None if censored else integer(value)
            if numeric is not None and numeric>100:fail('TRENDS_INDEX_OUTSIDE_0_100')
            series[i].append({'date':date_value,'value':numeric,'display':value,'censored':censored,'partial':partial})
    if not seen:fail('TRENDS_EMPTY_SERIES')
    return [{'category':'demand','title':fields[i][:300],'kind':'relative_interest','series':sorted(points,key=lambda p:p['date']),'unit':'relative_index_0_100','score_eligible':False,'interpretation':'Relative normalized interest; 0 may reflect insufficient data. <1 is censored, not replaced by a guessed value. Never monthly searches.'} for i,points in series.items()]

def google_ads(data):
    results=data.get('results')
    if not isinstance(results,list) or not 1<=len(results)<=100:fail('ADS_REQUIRES_1_TO_100_RESULTS')
    out=[]
    for row in results:
        term=row.get('text');metrics=row.get('keywordMetrics',{})
        if not isinstance(term,str) or not 1<=len(term)<=500:fail('ADS_KEYWORD_INVALID')
        close=row.get('closeVariants',[])
        if not isinstance(close,list) or len(close)>100 or any(not isinstance(s,str) or len(s)>500 for s in close):fail('ADS_CLOSE_VARIANTS_INVALID')
        value=integer(metrics['avgMonthlySearches']) if metrics.get('avgMonthlySearches') is not None else None
        out.append({'category':'demand','title':term[:300],'kind':'keyword_historical_metrics','keyword':term,'close_variants':close,'value':value,'unit':'monthly_searches','score_eligible':value is not None,'interpretation':'Provider average for the declared historical window, not unique buyers. Review intent, geography and overlap before promotion; do not sum overlapping groups.'})
    return out

def youtube(data):
    items=data.get('items')
    if not isinstance(items,list) or not 1<=len(items)<=50:fail('YOUTUBE_REQUIRES_1_TO_50_ITEMS')
    out=[]
    for row in items:
        snippet=row.get('snippet',{});id_=row.get('id','')
        if not isinstance(id_,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',id_):fail('YOUTUBE_ID_INVALID')
        if 'topLevelComment' in snippet:
            comment=snippet['topLevelComment'].get('snippet',{});video=snippet.get('videoId','')
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',video):fail('YOUTUBE_VIDEO_ID_INVALID')
            quote=comment.get('textOriginal',comment.get('textDisplay',''))
            if not isinstance(quote,str) or not quote or len(quote)>10000:fail('YOUTUBE_COMMENT_INVALID')
            out.append({'category':'pain','title':'Public comment context','kind':'public_comment','excerpt':quote[:5000],'source_ref':f'https://www.youtube.com/watch?v={video}&lc={id_}','unit':'qualitative_context','score_eligible':False,'interpretation':'Convenience sample; not a qualified interview or representative pain denominator. Author identity not stored.'})
        else:
            stats=row.get('statistics',{});title=snippet.get('title','Public video')
            if not isinstance(title,str):fail()
            values={k:integer(stats[k]) for k in ['viewCount','likeCount','commentCount'] if k in stats}
            out.append({'category':'reach','title':title[:300],'kind':'public_video_metrics','video_id':id_,'source_ref':f'https://www.youtube.com/watch?v={id_}','metrics':values,'unit':'public_activity','score_eligible':False,'interpretation':'Views/likes/comments are activity, not unique qualified buyers, qualified acquisition cost, or search volume.'})
    return out

def parse_market(name,raw,scope):
    text=load_text(raw);suffix=name.lower().rsplit('.',1)[-1]
    try:
        if scope.provider=='trends':
            if suffix!='csv':fail('TRENDS_REQUIRES_CSV')
            return trends(text,scope),text
        if scope.provider in {'google_ads','youtube'}:
            if suffix!='json':fail('PROVIDER_REQUIRES_JSON_EXPORT')
            data=json.loads(text)
            if not isinstance(data,dict):fail()
            items=google_ads(data) if scope.provider=='google_ads' else youtube(data)
            # YouTube exports retain only normalized content, without author/account payloads.
            return items,json.dumps({'normalized':items}) if scope.provider=='youtube' else text
        if scope.provider=='google_drive':
            if suffix not in {'txt','md','json','csv'}:fail('DRIVE_REQUIRES_UTF8_TXT_MD_JSON_CSV')
            return [{'category':'alternative','title':name[:300],'kind':'drive_document','excerpt':text[:5000],'unit':'unverified_document','score_eligible':False,'interpretation':'Owner-downloaded file; folder/revision declaration is not API verification. Review and map facts separately.'}],text
        fail('USE_MANUAL_OBSERVATION_FOR_THIS_SOURCE')
    except (ValueError,KeyError,TypeError,AttributeError,OverflowError,csv.Error):fail()
