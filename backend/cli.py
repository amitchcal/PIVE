"""Local administrative commands. Never runs against a remote database by default."""
import argparse
from datetime import timedelta
from getpass import getpass
import json
import os
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from backend.config import Settings
from backend.domain import Brief, now, utc, RULE_VERSION, WEIGHTS, digest, score
from backend.storage import Owner,LoginSession,Idea,Offer,Rule,Score,Audit,engine_for,purge_expired
from backend.security import password_hash,validate_password,PASSWORD_HELP

def prompt_password_hash(label='Password'):
    """Retry user input without echoing passwords or writing a partial account."""
    while True:
        value=getpass(f'{label} (8–256 characters; typing is hidden): ').strip()
        try:validate_password(value)
        except ValueError:
            print(PASSWORD_HELP+' Please try again.')
            continue
        if getpass('Confirm password: ').strip()!=value:
            print('Passwords did not match. Please try again.')
            continue
        return password_hash(value)

def seed(db,owner):
    if db.scalar(select(Idea).where(Idea.owner_id==owner.id)):
        raise ValueError('Seed requires an empty owner portfolio; it never overwrites existing work')
    labels=[('AI for solopreneurs','digital','Independent consultants'),('AI Academy for executives','course','Business executives'),('Industry automation diagnostic','b2b_service','Electrical engineering firms')]
    for name,typ,audience in labels:
        brief=Brief(name='FICTIONAL — '+name,product_type=typ,original_text='Fictional QA seed, not a market recommendation.',audience=audience,problem='Fictional workflow bottleneck',outcome='Fictional time saving',description='Fictional offer for manual-evidence MVP verification only',geography='India',delivery_model='Remote',channel='Owner-managed outreach',price_minor=100000,assumptions='No real demand, interviews or sales have been imported.',test_budget_minor=200000)
        idea=Idea(owner_id=owner.id,payload={'name':brief.name},expires_at=owner.expires_at);db.add(idea);db.flush()
        offer=Offer(owner_id=owner.id,idea_id=idea.id,version=1,payload=brief.model_dump(mode='json'),expires_at=idea.expires_at);db.add(offer);db.flush()
        cutoff=now();context={'critical_missing':True};snapshot={'offer':offer.payload,'offer_id':offer.id,'offer_version':1,'evidence':[],'cutoff_at':cutoff.isoformat(),'rule_version':RULE_VERSION,'context':context}
        s=Score(owner_id=owner.id,offer_id=offer.id,payload={**score(offer.payload,[],cutoff,context),'input_snapshot':snapshot,'input_sha256':digest(snapshot),'cutoff_at':cutoff.isoformat()},expires_at=offer.expires_at);db.add(s);db.flush()
        db.add(Audit(owner_id=owner.id,payload={'action':'fixture.seeded','entity_id':idea.id,'metadata':{'fictional':True}},expires_at=idea.expires_at))
    db.add(Rule(owner_id=owner.id,payload={'version':RULE_VERSION,'weights':WEIGHTS,'basis':'PRD1.1 approved owner decisions'},expires_at=owner.expires_at))
    db.commit()

def main():
    parser=argparse.ArgumentParser(description='PIVE local owner administration')
    parser.add_argument('command',choices=['create-owner','reset-password','seed','purge'])
    parser.add_argument('--email')
    args=parser.parse_args();engine=engine_for(Settings().database_url)
    with Session(engine) as db:
        if args.command=='purge':print(json.dumps(purge_expired(db)));return
        email=(args.email or '').strip().lower()
        existing=db.scalar(select(Owner).where(Owner.email==email,Owner.expires_at>now())) if email else None
        if args.command=='seed' and not email:
            accounts=db.scalars(select(Owner).where(Owner.expires_at>now())).all()
            if len(accounts)==1:existing=accounts[0]
            else:raise SystemExit('Use --email to select the account for fictional seeding')
        if args.command=='create-owner':
            if existing:raise SystemExit('Account already exists; use reset-password')
            email=(args.email or input('Owner email: ')).strip().lower()
            if '@' not in email or len(email)>254:raise SystemExit('Valid owner email required')
            encoded=prompt_password_hash()
            db.add(Owner(email=email,password_hash=encoded));db.commit();print('Owner created. No password was logged.')
        elif args.command=='reset-password':
            if not existing:raise SystemExit('Local recovery requires the current owner email')
            existing.password_hash=prompt_password_hash('New password')
            from backend.auth_storage import AuthChallenge
            db.execute(delete(AuthChallenge).where(AuthChallenge.owner_id==existing.id))
            db.execute(delete(LoginSession).where(LoginSession.owner_id==existing.id))
            db.add(Audit(owner_id=existing.id,payload={'action':'auth.local_password_reset','metadata':{}},expires_at=min(now()+timedelta(days=90),utc(existing.expires_at))))
            db.commit();print('Password reset; all sessions revoked.')
        elif args.command=='seed':
            if not existing:raise SystemExit('Create the owner first')
            seed(db,existing);print('Seeded3 clearly fictional offers and PARK snapshots.')
    engine.dispose()

if __name__=='__main__':main()
