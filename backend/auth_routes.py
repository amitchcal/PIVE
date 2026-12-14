"""Verified signup, single-use recovery and authenticated password changes."""
import re
from datetime import timedelta
from urllib.parse import urlencode
from fastapi import Depends,HTTPException,Request,Response
from pydantic import Field,field_validator
from sqlalchemy import select,delete
from sqlalchemy.orm import Session
from backend.domain import Strict
from backend.storage import Owner,LoginSession
from backend.auth_storage import AuthChallenge
from backend.domain import now,utc
from backend.security import secret,token_hash,password_hash,validate_password,verify
from backend.mailer import mail_ready,send_auth_email

class EmailInput(Strict):
    email:str=Field(min_length=3,max_length=320)
    @field_validator('email')
    @classmethod
    def email_address(cls,value):
        value=value.strip().lower()
        if len(value)>254 or not re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+",value) or '..' in value or value.startswith('.') or '.@' in value:raise ValueError('Enter a valid email address')
        return value
class SignupInput(EmailInput):
    password:str=Field(min_length=1,max_length=1024)
class TokenInput(Strict):
    token:str=Field(min_length=32,max_length=128)
class ResetInput(TokenInput):
    new_password:str=Field(min_length=1,max_length=1024)
class ChangeInput(Strict):
    current_password:str=Field(min_length=1,max_length=1024)
    new_password:str=Field(min_length=1,max_length=1024)

def install_auth(app,settings,db_session,owner,throttle,audit):
    def same_origin(request):
        if request.headers.get('origin') not in (settings.origin,*settings.additional_origins):raise HTTPException(403,'Same-origin request required')
    def limited(request,purpose):
        same_origin(request);throttle((purpose,request.client.host if request.client else 'local'),5,900)
    def delivery():
        # Injection is possible only in explicit local testing mode, never through an HTTP route.
        injected=getattr(app.state,'auth_mailer',None) if settings.testing else None
        if injected:return injected
        if not mail_ready():raise HTTPException(503,'Email delivery is not configured. Contact the application administrator.')
        return send_auth_email
    def encode(value):
        try:return password_hash(validate_password(value))
        except ValueError as exc:raise HTTPException(422,str(exc))
    def send(deliver,email,purpose,raw):
        origin=getattr(settings,'auth_public_origin','') or settings.origin
        link=origin+'/#'+urlencode({'auth':purpose,'token':raw})
        try:deliver(email,purpose,link)
        except Exception:raise HTTPException(503,'Email could not be sent. Please try again later.')
    def clear_cookies(response):
        response.delete_cookie('pive_session',path='/',secure=settings.secure_cookies,httponly=True,samesite='lax')
        response.delete_cookie('pive_csrf',path='/',secure=settings.secure_cookies,samesite='lax')
    def revoke(db,account):
        db.execute(delete(LoginSession).where(LoginSession.owner_id==account.id))
        db.execute(delete(AuthChallenge).where(AuthChallenge.owner_id==account.id))

    @app.post('/api/v1/auth/signup',status_code=202)
    def signup(body:SignupInput,request:Request,db:Session=Depends(db_session,scope='function')):
        limited(request,'signup');deliver=delivery();encoded=encode(body.password)
        account=db.scalar(select(Owner).where(Owner.email==body.email))
        if not account:
            raw=secret();db.add(AuthChallenge(id=token_hash(raw),purpose='verify',email=body.email,pending_password_hash=encoded))
            db.flush();send(deliver,body.email,'verify',raw)
        return {'message':'If this email can be registered, a verification link has been sent. Check your inbox. Existing users can sign in or reset their password.'}

    @app.post('/api/v1/auth/verify-email')
    def verify_email(body:TokenInput,request:Request,db:Session=Depends(db_session,scope='function')):
        limited(request,'verify-email')
        challenge=db.scalar(select(AuthChallenge).where(AuthChallenge.id==token_hash(body.token)).with_for_update())
        if not challenge or challenge.purpose!='verify' or utc(challenge.expires_at)<=now():raise HTTPException(400,'Verification link is invalid or expired. Request signup again.')
        if db.scalar(select(Owner).where(Owner.email==challenge.email)):raise HTTPException(400,'Verification link is invalid or already used. Sign in or reset your password.')
        account=Owner(email=challenge.email,password_hash=challenge.pending_password_hash)
        db.add(account);db.flush()
        db.execute(delete(AuthChallenge).where(AuthChallenge.email==challenge.email,AuthChallenge.purpose=='verify'))
        audit(db,account,'auth.signup_verified')
        return {'message':'Email verified. You can now sign in.'}

    @app.post('/api/v1/auth/forgot-password',status_code=202)
    def forgot(body:EmailInput,request:Request,db:Session=Depends(db_session,scope='function')):
        limited(request,'forgot-password');deliver=delivery()
        account=db.scalar(select(Owner).where(Owner.email==body.email,Owner.expires_at>now()).with_for_update())
        if account:
            db.execute(delete(AuthChallenge).where(AuthChallenge.owner_id==account.id,AuthChallenge.purpose=='reset'))
            raw=secret();db.add(AuthChallenge(id=token_hash(raw),purpose='reset',email=account.email,owner_id=account.id,expires_at=min(now()+timedelta(minutes=15),utc(account.expires_at))))
            db.flush();send(deliver,account.email,'reset',raw)
        return {'message':'If an active account matches this email, a password reset link has been sent.'}

    @app.post('/api/v1/auth/reset-password')
    def reset(body:ResetInput,request:Request,response:Response,db:Session=Depends(db_session,scope='function')):
        limited(request,'reset-password');encoded=encode(body.new_password)
        # Lock the account before the challenge consistently with change-password.
        candidate=db.get(AuthChallenge,token_hash(body.token))
        account=db.scalar(select(Owner).where(Owner.id==candidate.owner_id).with_for_update()) if candidate and candidate.owner_id else None
        challenge=db.scalar(select(AuthChallenge).where(AuthChallenge.id==token_hash(body.token)).with_for_update().execution_options(populate_existing=True))
        if not account or utc(account.expires_at)<=now() or not challenge or challenge.purpose!='reset' or utc(challenge.expires_at)<=now():raise HTTPException(400,'Reset link is invalid or expired. Request a new link.')
        account.password_hash=encoded;revoke(db,account);audit(db,account,'auth.password_reset');clear_cookies(response)
        return {'message':'Password reset. Sign in with your new password.'}

    @app.post('/api/v1/auth/change-password')
    def change(body:ChangeInput,response:Response,account=Depends(owner),db:Session=Depends(db_session,scope='function')):
        account=db.scalar(select(Owner).where(Owner.id==account.id).with_for_update().execution_options(populate_existing=True))
        throttle(('change-password',account.id),5,900)
        if not verify(body.current_password,account.password_hash):raise HTTPException(400,'Current password is incorrect')
        if verify(body.new_password,account.password_hash):raise HTTPException(422,'Choose a different new password')
        account.password_hash=encode(body.new_password);revoke(db,account);audit(db,account,'auth.password_changed');clear_cookies(response)
        return {'message':'Password changed. All sessions were signed out. Sign in again.'}
