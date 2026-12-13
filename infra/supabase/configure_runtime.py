"""Complete a locally stored runtime URL without displaying credentials."""
import argparse,re
from pathlib import Path
from sqlalchemy.engine import URL
from infra.supabase.bootstrap import load_private

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--pooler-host',required=True)
    parser.add_argument('--env-file',default='.env.supabase')
    args=parser.parse_args();path=Path(args.env_file);values=load_private(path)
    if not re.fullmatch(r'[a-z0-9.-]+\.pooler\.supabase\.com',args.pooler_host):raise SystemExit('Copy the exact transaction pooler hostname from Supabase Connect')
    ref=values.get('PIVE_SUPABASE_PROJECT_REF','');password=values.get('PIVE_RUNTIME_PASSWORD','')
    if not re.fullmatch(r'[a-z]{20}',ref) or not password:raise SystemExit('Private project reference and runtime password are required')
    url=URL.create('postgresql+psycopg',username='pive_runtime.'+ref,password=password,host=args.pooler_host,port=6543,database='postgres',query={'sslmode':'require'})
    values['RUNTIME_DATABASE_URL']=url.render_as_string(hide_password=False)
    values['PIVE_SUPABASE_POOLER_HOST']=args.pooler_host
    path.write_text('\n'.join(k+'='+v for k,v in values.items())+'\n',encoding='utf-8')
    print('Runtime connection saved privately. No credentials displayed.')

if __name__=='__main__':main()
