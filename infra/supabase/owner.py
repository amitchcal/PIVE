"""Local-only owner administration against the private cloud runtime connection."""
import argparse,os,sys
from infra.supabase.bootstrap import load_private

def main():
 p=argparse.ArgumentParser();p.add_argument('command',choices=['create-owner','reset-password']);p.add_argument('--email',required=True);p.add_argument('--env-file',default='.env.supabase');args=p.parse_args();values=load_private(args.env_file)
 if not values.get('RUNTIME_DATABASE_URL'):raise SystemExit('Database bootstrap must complete first')
 os.environ['DATABASE_URL']=values['RUNTIME_DATABASE_URL'];os.environ['PIVE_DATABASE_SCHEMA']='pive';os.environ['PIVE_SERVERLESS']='true'
 from backend.cli import main as owner_command
 sys.argv=['pive-owner',args.command,'--email',args.email];owner_command()
if __name__=='__main__':main()
