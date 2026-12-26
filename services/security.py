import hashlib, hmac, secrets, time, os
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from models import SessionLocal, PersonIdentity, ProjectMembership, AccessGrant, now
from config import SECRET_KEY
KEY=(SECRET_KEY or secrets.token_hex(32)).encode()

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ':' + hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),180000).hex()

def verify_password(password, encoded):
    return hmac.compare_digest(hash_password(password,encoded.split(':')[0]),encoded)

def token(user):
    body=f'{user.id}.{int(time.time())+28800}'
    return body+'.'+hmac.new(KEY,body.encode(),hashlib.sha256).hexdigest()

def db_session():
    with SessionLocal() as db:
        try:
            yield db
        except Exception:
            db.rollback(); raise

def current_user(request: Request, db=Depends(db_session)):
    value=request.cookies.get('nexus_session','')
    try:
        uid,expiry,sig=value.split('.')
        body=f'{uid}.{expiry}'
        if int(expiry)<time.time() or not hmac.compare_digest(sig,hmac.new(KEY,body.encode(),hashlib.sha256).hexdigest()): raise ValueError()
        user=db.get(PersonIdentity,int(uid))
        if not user or not user.active: raise ValueError()
        return user
    except (ValueError,TypeError):
        raise HTTPException(401,'Please sign in with an active account')

def require(user,*roles):
    if user.role not in roles: raise HTTPException(403,'Your role is not authorised for this operation')

def can_access(db,user,project_id,write=False):
    if project_id is None: return user.role!='partner' or not write
    if not user.active: return False
    member=db.scalar(select(ProjectMembership).where(ProjectMembership.person_id==user.id,ProjectMembership.project_id==project_id,ProjectMembership.active==True))
    grants=db.scalars(select(AccessGrant).where(AccessGrant.person_id==user.id,AccessGrant.project_id==project_id,AccessGrant.active==True,AccessGrant.valid_from<=now(),AccessGrant.valid_until>=now())).all()
    return bool(member and any(g.permission=='write' or (not write and g.permission=='read') for g in grants))

def check_access(db,user,project_id,write=False):
    if not can_access(db,user,project_id,write): raise HTTPException(403,'Project access denied')
