from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from models import PersonIdentity
from services.security import db_session, current_user, verify_password, token
from config import COOKIE_SECURE
router=APIRouter(prefix='/api/auth',tags=['Identity and Access'])
@router.post('/login')
def login(data:dict,response:Response,db=Depends(db_session)):
    user=db.scalar(select(PersonIdentity).where(PersonIdentity.username==str(data.get('username',''))))
    if not user or not user.active or not verify_password(str(data.get('password','')),user.password_hash): raise HTTPException(401,'Invalid credentials or inactive account')
    response.set_cookie('nexus_session',token(user),httponly=True,secure=COOKIE_SECURE,samesite='strict',max_age=28800)
    return user.as_dict()
@router.post('/logout')
def logout(response:Response):
    response.delete_cookie('nexus_session'); return {'message':'Signed out'}
@router.get('/me')
def me(user=Depends(current_user)): return user.as_dict()
