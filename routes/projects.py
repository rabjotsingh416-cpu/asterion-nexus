import json
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from models import *
from services.security import db_session,current_user,require,check_access,can_access
from services.common import get,rows,audit,lock
from services.integration import hr_status,project_status
router=APIRouter(prefix='/api/projects',tags=['Project Collaboration'])
@router.get('')
def projects(db=Depends(db_session),user=Depends(current_user)):
    return [p.as_dict() for p in rows(db,Project) if can_access(db,user,p.id)]
@router.get('/{pid}')
def project(pid:int,db=Depends(db_session),user=Depends(current_user)):
    check_access(db,user,pid); p=get(db,Project,pid); members=[]
    for m in db.scalars(select(ProjectMembership).where(ProjectMembership.project_id==pid,ProjectMembership.active==True)):
        if user.role=='partner' and m.person_id!=user.id: continue
        members.append({**m.as_dict(),'name':get(db,PersonIdentity,m.person_id).name})
    return {**p.as_dict(),'decisions':json.loads(p.decisions),'members':members}
@router.post('/{pid}/decisions')
def decision(pid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'manager','employee','partner','lead'); lock(db); check_access(db,user,pid,True); p=get(db,Project,pid); msg=str(data.get('decision','')).strip()
    if not msg: raise HTTPException(422,'Decision text required')
    decisions=json.loads(p.decisions); decisions.append({'text':msg,'actor':user.name,'time':now()}); p.decisions=json.dumps(decisions); audit(db,user,'project.decision',p,pid); db.commit(); return {'message':'Decision recorded'}
@router.post('/{pid}/access')
def change_access(pid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'manager'); check_access(db,user,pid,True); person=get(db,PersonIdentity,int(data['person_id'])); active=data.get('active') is True
    m=db.scalar(select(ProjectMembership).where(ProjectMembership.person_id==person.id,ProjectMembership.project_id==pid))
    if not m: raise HTTPException(404,'Membership not found; use simulated source data')
    m.active=active
    for g in db.scalars(select(AccessGrant).where(AccessGrant.person_id==person.id,AccessGrant.project_id==pid)): g.active=active
    audit(db,user,'access.changed',m,pid,str(active)); db.commit(); return m.as_dict()
@router.get('/{pid}/integration')
def integration(pid:int,db=Depends(db_session),user=Depends(current_user)):
    check_access(db,user,pid); return {'hr':hr_status(db,user.id),'project':project_status(db,user,pid),'client':{'source':'Client Authorisation (simulated)','project_scoped':True}}
