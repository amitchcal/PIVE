"""Host-side administrator tools. Require Docker CLI, Python and ops/requirements.txt.
Only operate the explicitly named PIVE Compose project, never n8n or existing restore DBs.
"""
import argparse,base64,hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timedelta,timezone
from cryptography.fernet import Fernet,InvalidToken
MAX_DUMP=64*1024*1024
MAX_ARCHIVE=128*1024*1024
UTC=timezone.utc

def instant(value):
    dt=datetime.fromisoformat(value)
    if dt.tzinfo is None:raise ValueError('Timezone required')
    return dt.astimezone(UTC)

def encrypt_backup(key,dump,metadata,at=None):
    at=at or datetime.now(UTC)
    if len(dump)>MAX_DUMP:raise ValueError('Dump exceeds the reviewed 64 MiB limit')
    expiry=at+timedelta(days=7)
    if metadata.get('earliest_record_expiry'):expiry=min(expiry,instant(metadata['earliest_record_expiry'])-timedelta(hours=1))
    if expiry<=at:raise ValueError('Source expiry too near: purge expired records or omit backup; never extend retention')
    content={'format':'pive-backup-v1','created_at':at.isoformat(),'delete_by':expiry.isoformat(),'dump_sha256':hashlib.sha256(dump).hexdigest(),'metadata':metadata,'dump':base64.b64encode(dump).decode()}
    return Fernet(key).encrypt(json.dumps(content,separators=(',',':')).encode())

def decrypt_backup(key,token,at=None,allow_expired=False):
    at=at or datetime.now(UTC)
    if len(token)>MAX_ARCHIVE:raise ValueError('Archive exceeds reviewed size')
    content=json.loads(Fernet(key).decrypt(token))
    if content.get('format')!='pive-backup-v1':raise ValueError('Unknown backup format')
    created=instant(content['created_at']);expires=instant(content['delete_by'])
    if created>at+timedelta(minutes=5) or expires>created+timedelta(days=7):raise ValueError('Invalid backup clock/lifetime')
    earliest=content['metadata'].get('earliest_record_expiry')
    if earliest and expires>instant(earliest)-timedelta(hours=1):raise ValueError('Backup exceeds earliest source retention')
    if not allow_expired and expires<=at:raise ValueError('Backup expired; restore refused')
    dump=base64.b64decode(content.pop('dump'),validate=True)
    if len(dump)>MAX_DUMP or hashlib.sha256(dump).hexdigest()!=content['dump_sha256']:raise ValueError('Dump integrity mismatch')
    return content,dump

class Compose:
    def __init__(self,file,env,project):
        if not re.fullmatch(r'pive-[a-z0-9-]{1,40}',project):raise ValueError('Explicit PIVE project required')
        if project=='pive-m1':raise ValueError('Use a separately reviewed staging/production configuration, not the main local stack')
        self.base=['docker','compose','--env-file',str(Path(env).resolve()),'-f',str(Path(file).resolve()),'-p',project]
    def command(self,*parts):return self.base+list(parts)
    def run(self,*parts,input=None,timeout=120):
        r=subprocess.run(self.command(*parts),input=input,capture_output=True,timeout=timeout)
        if r.returncode:raise RuntimeError('PIVE operation failed; inspect local service status without printing secrets')
        return r.stdout
    def sql(self,query,database='postgres'):
        return self.run('exec','-T','db','psql','-U','pive_admin','-d',database,'-v','ON_ERROR_STOP=1','-t','-A','-c',query).decode().strip()
    def metadata(self,database=None):
        args=['exec','-T','api','python','-m','backend.ops','metadata']
        if database:args+=['--database',database]
        return json.loads(self.run(*args))

def backup(compose,key,folder):
    folder=Path(folder).resolve();folder.mkdir(parents=True,exist_ok=True)
    process=subprocess.Popen(compose.command('exec','-T','api','python','-m','backend.ops','snapshot'),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try:
        # Local trusted helper; bounded stream output. pg_dump uses this same exported snapshot.
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(process.stdout.readline,1024*1024)
            try:raw=future.result(timeout=30)
            except concurrent.futures.TimeoutError:process.kill();raise RuntimeError('Snapshot helper timed out')
        meta=json.loads(raw);snapshot=meta.pop('snapshot_id')
        if not re.fullmatch(r'[0-9A-Fa-f-]+',snapshot):raise ValueError('Invalid snapshot identifier')
        dumper=subprocess.Popen(compose.command('exec','-T','db','pg_dump','-U','pive_admin','-d','pive','-Fc','--no-owner','--exclude-table-data=public.sessions','--exclude-table-data=public.request_limits','--exclude-table-data=public.auth_challenges','--snapshot='+snapshot),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(dumper.stdout.read,MAX_DUMP+1)
                try:dump=future.result(timeout=120)
                except concurrent.futures.TimeoutError:dumper.kill();raise RuntimeError('Dump timed out')
            if len(dump)>MAX_DUMP:dumper.kill();raise ValueError('Dump exceeds reviewed limit')
            if dumper.wait(timeout=10):raise RuntimeError('pg_dump failed')
        finally:
            if dumper.poll() is None:dumper.kill()
        schema=compose.sql('SELECT version_num FROM alembic_version','pive');meta['schema_revision']=schema
        token=encrypt_backup(key,dump,meta);details,_=decrypt_backup(key,token)
        path=folder/('pive-backup-'+datetime.now(UTC).strftime('%Y%m%dT%H%M%S')+'-'+os.urandom(4).hex()+'.pive')
        with path.open('xb') as f:f.write(token)
        os.chmod(path,0o600)
        return {'archive':path.name,'bytes':len(token),'sha256':hashlib.sha256(token).hexdigest(),'delete_by':details['delete_by'],'no_plaintext_dump_written':True,'schema_revision':schema}
    finally:
        if process.stdin and process.poll() is None:
            try:process.stdin.write(b'complete\n');process.stdin.flush();process.stdin.close()
            except BrokenPipeError:pass
        try:process.wait(timeout=10)
        except subprocess.TimeoutExpired:process.kill();process.wait()

def restore(compose,key,path,target):
    if not re.fullmatch(r'pive_restore_[a-z0-9_]{1,40}',target):raise ValueError('Restore must target a new pive_restore_ database')
    path=Path(path)
    if path.stat().st_size>MAX_ARCHIVE:raise ValueError('Archive too large')
    manifest,dump=decrypt_backup(key,path.read_bytes())
    if compose.sql("SELECT count(*) FROM pg_database WHERE datname='"+target+"'")!='0':raise ValueError('Restore target already exists; refusing overwrite')
    started=time.monotonic();compose.sql('CREATE DATABASE '+target)
    # No clean/drop flag. A failed restore remains isolated for explicit investigation.
    compose.run('exec','-T','db','pg_restore','-U','pive_admin','-d',target,'--exit-on-error','--single-transaction','--no-owner',input=dump)
    restored=compose.metadata(target)
    expected={k:v for k,v in manifest['metadata'].items() if k!='schema_revision'}
    if restored!=expected:raise ValueError('Restored data hashes or expiries mismatch; do not promote')
    if compose.sql('SELECT version_num FROM alembic_version',target)!=manifest['metadata']['schema_revision']:raise ValueError('Schema revision mismatch')
    guards=int(compose.sql("SELECT count(*) FROM information_schema.role_table_grants WHERE grantee='pive_runtime' AND privilege_type='UPDATE' AND table_name IN ('scores','evidence','analytics_snapshots','payment_events','payment_reconciliations')",target))
    if guards:raise ValueError('Restored immutable runtime grants invalid')
    return {'database':target,'table_hashes_match':True,'earliest_expiries_preserved':True,'sessions_restored':0,'immutable_update_grants':0,'schema_revision':manifest['metadata']['schema_revision'],'elapsed_seconds':round(time.monotonic()-started,3),'database_not_promoted':True}

def prune(key,folder,at=None):
    at=at or datetime.now(UTC);folder=Path(folder).resolve();deleted=[]
    for path in folder.glob('pive-backup-*.pive'):
        if path.is_symlink() or path.resolve().parent!=folder:raise ValueError('Unsafe backup path')
        if path.stat().st_size>MAX_ARCHIVE:raise ValueError('Oversized backup; manual review')
        manifest,_=decrypt_backup(key,path.read_bytes(),at=at,allow_expired=True)
        if instant(manifest['delete_by'])<=at:path.unlink();deleted.append(path.name)
    return {'deleted_expired_archives':deleted}

def main():
    p=argparse.ArgumentParser(description='PIVE local administrator recovery tools')
    p.add_argument('command',choices=['keygen','backup','restore','prune','monitor']);p.add_argument('--compose',default='infra/staging/compose.yaml');p.add_argument('--env',default='work/m7-staging.env');p.add_argument('--project',default='pive-m7-staging');p.add_argument('--key-file',default='work/m7-backup.key');p.add_argument('--folder',default='work/m7-backups');p.add_argument('--archive');p.add_argument('--target');args=p.parse_args();key_path=Path(args.key_file)
    if args.command=='keygen':
        key_path.parent.mkdir(parents=True,exist_ok=True)
        with key_path.open('xb') as f:f.write(Fernet.generate_key())
        os.chmod(key_path,0o600);print('Backup key created privately; store a separate protected recovery copy.');return
    if args.command=='prune':print(json.dumps(prune(key_path.read_bytes(),args.folder)));return
    compose=Compose(args.compose,args.env,args.project)
    if args.command=='monitor':
        db=json.loads(compose.run('exec','-T','api','python','-m','backend.ops','monitor'))
        raw=[json.loads(line) for line in compose.run('ps','--format','json').decode().splitlines() if line.strip()]
        db['containers']=[{k:r.get(k) for k in ['Service','State','Health','Status']} for r in raw]
        db['alerts']=['SERVICE_UNAVAILABLE:'+name for name in ['db','api','frontend','proxy'] if not any(r.get('Service')==name and r.get('State')=='running' and r.get('Health') in {'healthy','',None} for r in raw)]
        if db['expired_rows_pending_purge']:db['alerts'].append('EXPIRED_ROWS_PENDING_PURGE')
        backups=list(Path(args.folder).glob('pive-backup-*.pive'))
        if backups and key_path.exists():
            manifests=[decrypt_backup(key_path.read_bytes(),b.read_bytes(),allow_expired=True)[0] for b in backups]
            db['latest_backup_age_seconds']=(datetime.now(UTC)-max(instant(m['created_at']) for m in manifests)).total_seconds()
            if db['latest_backup_age_seconds']>86400:db['alerts'].append('BACKUP_OLDER_THAN_PROPOSED_24H_TARGET')
        else:db['alerts'].append('NO_ENCRYPTED_BACKUP')
        db['host_disk_free_bytes']=__import__('shutil').disk_usage(Path(args.folder).resolve().parent).free
        if db['host_disk_free_bytes']<10*1024**3:db['alerts'].append('HOST_DISK_BELOW_PROPOSED_10G_HEADROOM')
        db['resources']=compose.run('stats','--no-stream','--format','json').decode()
        print(json.dumps(db))
        if db['alerts']:raise SystemExit(2)
        return
    key=key_path.read_bytes()
    if args.command=='backup':result=backup(compose,key,args.folder)
    else:
        if not args.archive or not args.target:p.error('Restore requires --archive and --target')
        result=restore(compose,key,args.archive,args.target)
    print(json.dumps(result))
if __name__=='__main__':
    try:main()
    except (ValueError,RuntimeError,InvalidToken,subprocess.SubprocessError,OSError) as e:
        print('PIVE operation refused or failed: '+(str(e) if isinstance(e,(ValueError,RuntimeError)) else type(e).__name__),file=sys.stderr);raise SystemExit(1)
