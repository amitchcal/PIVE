"""Local administrator-only snapshot/monitor primitives. No public route or secrets output."""
import argparse,json,hashlib,sys
from datetime import datetime
from sqlalchemy import select,text,func
from sqlalchemy.orm import Session
from sqlalchemy.engine import make_url
from backend.config import Settings
from backend.storage import Base,engine_for
from backend.domain import now,utc,RULE_SHA256

def metadata(connection):
    tables={};minimum=None
    for table in Base.metadata.sorted_tables:
        # Authentication sessions are deliberately not recoverable from backup.
        hasher=hashlib.sha256();hasher.update(b'[');count=0
        rows=[] if table.name in {'sessions','request_limits','auth_challenges'} else connection.execution_options(yield_per=500).execute(select(table).order_by(table.c.id)).mappings()
        for raw in rows:
            row=dict(raw)
            if row.get('expires_at') is not None:
                expiry=utc(row['expires_at']);minimum=min(minimum,expiry) if minimum else expiry
            if count:hasher.update(b',')
            hasher.update(json.dumps(row,default=lambda v:utc(v).isoformat() if isinstance(v,datetime) else str(v),sort_keys=True,separators=(',',':')).encode());count+=1
        hasher.update(b']')
        tables[table.name]={'rows':count,'sha256':hasher.hexdigest()}
    return {'tables':tables,'earliest_record_expiry':minimum.isoformat() if minimum else None,'sessions_excluded':True,'scoring_sha256':RULE_SHA256}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['snapshot','metadata','monitor']);parser.add_argument('--database');args=parser.parse_args()
    url=make_url(Settings().database_url)
    if args.database:
        import re
        if not re.fullmatch(r'pive_restore_[a-z0-9_]{1,40}',args.database):raise SystemExit('Only a disposable restore database override is allowed')
        url=url.set(database=args.database)
    engine=engine_for(url.render_as_string(hide_password=False))
    try:
        with engine.connect().execution_options(isolation_level='REPEATABLE READ') as connection:
            with connection.begin():
                if args.command in {'snapshot','metadata'}:
                    result=metadata(connection)
                    if args.command=='snapshot':result['snapshot_id']=connection.scalar(text('SELECT pg_export_snapshot()'))
                    print(json.dumps(result),flush=True)
                    if args.command=='snapshot':
                        # Hold exported snapshot until pg_dump finishes; closed stdin releases it.
                        sys.stdin.readline()
                else:
                    counts={};expired={}
                    for table in Base.metadata.sorted_tables:
                        counts[table.name]=connection.scalar(select(func.count()).select_from(table))
                        if 'expires_at' in table.c:expired[table.name]=connection.scalar(select(func.count()).select_from(table).where(table.c.expires_at<=now()))
                    from backend.research_storage import ResearchBudget
                    budgets=[{'cap_minor':r.cap_minor,'reserved_minor':r.reserved_minor,'settled_minor':r.settled_minor} for r in Session(bind=connection).scalars(select(ResearchBudget).where(ResearchBudget.expires_at>now())).all()]
                    s=Settings();print(json.dumps({'at':now().isoformat(),'database_ready':True,'database_bytes':connection.scalar(text('SELECT pg_database_size(current_database())')),'row_counts':counts,'expired_rows_pending_purge':sum(expired.values()),'research_budgets':budgets,'paid_research_enabled':s.allow_paid_research,'outbound_n8n_enabled':s.allow_n8n_dispatch,'test_payment_callback_enabled':s.razorpay_test_enabled,'test_payment_api_enabled':s.razorpay_test_api_enabled}))
    finally:engine.dispose()
if __name__=='__main__':main()
