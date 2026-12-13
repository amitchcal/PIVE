"""Explicit fictional restore-only independent guard/financial checks."""
import argparse,os,re
from sqlalchemy.engine import make_url
from backend.config import Settings

def main():
 p=argparse.ArgumentParser();p.add_argument('--database',required=True);p.add_argument('--check',choices=['scores','commercial','payments'],required=True);args=p.parse_args()
 if not re.fullmatch(r'pive_restore_[a-z0-9_]{1,40}',args.database):raise SystemExit('Only an isolated restore target is allowed')
 os.environ['DATABASE_URL']=make_url(Settings().database_url).set(database=args.database).render_as_string(hide_password=False)
 if args.check=='scores':from backend.qa_postgres import main as audit
 elif args.check=='commercial':from backend.qa_commercial import main as audit
 else:from backend.qa_payments import main as audit
 audit()
if __name__=='__main__':main()
