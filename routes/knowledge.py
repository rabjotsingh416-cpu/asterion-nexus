from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from models import *
from services.security import db_session,current_user,require,can_access,check_access
from services.common import get,rows,audit,lock
router=APIRouter(prefix='/api/knowledge',tags=['Knowledge Management'])

def visible(db,user,r,write=False):
    if r.project_id is None:
        return r.classification=='shared' or user.role!='partner'
    return can_access(db,user,r.project_id,write)
def resource(db,user,rid,write=False):
    r=get(db,KnowledgeResource,rid)
    if not visible(db,user,r,write): raise HTTPException(404,'Resource not found')
    return r

def version(db,user,vid,write=False):
    v=get(db,DocumentVersion,vid); var=get(db,ResourceVariant,v.variant_id)
    return v,var,resource(db,user,var.resource_id,write)

@router.get('')
def search(q:str='',db=Depends(db_session),user=Depends(current_user)):
    return [r.as_dict() for r in rows(db,KnowledgeResource) if visible(db,user,r) and q.lower() in (r.title+' '+r.description).lower()]
@router.get('/{rid}')
def detail(rid:int,db=Depends(db_session),user=Depends(current_user)):
    r=resource(db,user,rid); variants=db.scalars(select(ResourceVariant).where(ResourceVariant.resource_id==rid)).all()
    result=[]
    for var in variants:
        vs=db.scalars(select(DocumentVersion).where(DocumentVersion.variant_id==var.id).order_by(DocumentVersion.number.desc())).all()
        item=var.as_dict(); item['versions']=[]
        for v in vs:
            if v.status not in ('approved','superseded') and user.role not in ('steward','lead') and v.author_id!=user.id: continue
            d=v.as_dict(); d['approvals']=[a.as_dict() for a in db.scalars(select(ApprovalDecision).where(ApprovalDecision.version_id==v.id))]; d['exceptions']=[e.as_dict() for e in db.scalars(select(ExceptionAuthorisation).where(ExceptionAuthorisation.version_id==v.id))]; item['versions'].append(d)
        result.append(item)
    return {**r.as_dict(),'variants':result,'ownership':[o.as_dict() for o in db.scalars(select(OwnershipAllocation).where(OwnershipAllocation.resource_id==rid))]}
@router.post('')
def create(data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'employee','partner','steward','lead'); pid=int(data.get('project_id') or 0) or None
    if pid: check_access(db,user,int(pid),True); pid=int(pid)
    if user.role=='partner' and not pid: raise HTTPException(403,'Partner contributions must be project-scoped')
    title=str(data.get('title','')).strip(); content=str(data.get('content','')).strip()
    if not title or not content: raise HTTPException(422,'Title and document content are required')
    classification='restricted' if pid else 'internal'
    r=KnowledgeResource(title=title,description=str(data.get('description','')),project_id=pid,classification=classification,created_by=user.id); db.add(r); db.flush()
    var=ResourceVariant(resource_id=r.id,region=str(data.get('region','Global')),equipment=str(data.get('equipment','General'))); db.add(var); db.flush()
    db.add(DocumentVersion(variant_id=var.id,number=1,content=content,author_id=user.id)); db.add(OwnershipAllocation(resource_id=r.id,organisation_id=user.organisation_id,restriction=str(data.get('restriction','Internal/project use only')))); audit(db,user,'knowledge.submitted',r,pid); db.commit(); return r.as_dict()
@router.post('/{rid}/versions')
def new_version(rid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'steward'); lock(db); r=resource(db,user,rid,True); content=str(data.get('content','')).strip()
    if not content: raise HTTPException(422,'Document content required')
    if data.get('variant_id'):
        var=get(db,ResourceVariant,int(data['variant_id']))
        if var.resource_id!=rid: raise HTTPException(422,'Incorrect variant')
    else:
        var=ResourceVariant(resource_id=rid,region=str(data.get('region','Global')),equipment=str(data.get('equipment','General'))); db.add(var); db.flush()
    n=db.scalar(select(func.max(DocumentVersion.number)).where(DocumentVersion.variant_id==var.id)) or 0
    v=DocumentVersion(variant_id=var.id,number=n+1,content=content,author_id=user.id); db.add(v); audit(db,user,'version.created',v,r.project_id); db.commit(); return v.as_dict()
@router.post('/versions/{vid}/review')
def review(vid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'steward','lead'); lock(db); v,var,r=version(db,user,vid,True)
    if v.status not in ('pending','conflict','ready'): raise HTTPException(409,'Version is not open for review')
    if v.author_id==user.id: raise HTTPException(403,'Authors cannot review their own version')
    decision=data.get('decision'); reason=str(data.get('reason','')).strip()
    if decision not in ('approve','reject') or not reason: raise HTTPException(422,'Decision and reason required')
    a=ApprovalDecision(version_id=vid,reviewer_id=user.id,decision=decision,reason=reason); db.add(a); db.flush()
    latest={d.reviewer_id:d.decision for d in db.scalars(select(ApprovalDecision).where(ApprovalDecision.version_id==vid).order_by(ApprovalDecision.id))}
    v.status='conflict' if len(set(latest.values()))>1 else ('ready' if len(latest)>=2 and decision=='approve' else 'rejected' if len(latest)>=2 and decision=='reject' else 'pending')
    audit(db,user,'version.reviewed',a,r.project_id,decision); db.commit(); return v.as_dict()
@router.post('/versions/{vid}/publish')
def publish(vid:int,db=Depends(db_session),user=Depends(current_user)):
    require(user,'steward'); lock(db); v,var,r=version(db,user,vid,True)
    if v.status!='ready': raise HTTPException(409,'Two independent approvals required; resolve conflicting decisions first')
    if db.scalar(select(DocumentVersion).where(DocumentVersion.variant_id==var.id,DocumentVersion.id!=vid,DocumentVersion.status.in_(['ready','conflict']))): raise HTTPException(409,'Competing version requires review resolution before publication')
    if db.scalar(select(OwnershipAllocation).where(OwnershipAllocation.resource_id==r.id,OwnershipAllocation.status!='active')): raise HTTPException(409,'Resolve ownership withdrawal before publication')
    for old in db.scalars(select(DocumentVersion).where(DocumentVersion.variant_id==var.id,DocumentVersion.status=='approved')):
        old.status='superseded'; old.effective_until=now()
    v.status='approved'; v.effective_from=now(); audit(db,user,'version.published',v,r.project_id); db.commit(); return v.as_dict()
@router.post('/ownership/{oid}/withdraw')
def withdraw(oid:int,db=Depends(db_session),user=Depends(current_user)):
    require(user,'partner','steward'); o=get(db,OwnershipAllocation,oid); r=resource(db,user,o.resource_id,True)
    if user.role=='partner' and o.organisation_id!=user.organisation_id: raise HTTPException(403,'Not your contribution')
    o.status='withdrawal_requested'; audit(db,user,'ownership.withdrawal_requested',o,r.project_id); db.commit(); return o.as_dict()
@router.post('/versions/{vid}/exception')
def exception(vid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    require(user,'lead'); v,var,r=version(db,user,vid,True); reason=str(data.get('reason','')).strip()
    if not reason: raise HTTPException(422,'Reason required')
    e=ExceptionAuthorisation(version_id=vid,requested_by=user.id,reason=reason); db.add(e); audit(db,user,'exception.requested',e,r.project_id); db.commit(); return e.as_dict()
@router.post('/exceptions/{eid}/authorise')
def authorise(eid:int,data:dict,db=Depends(db_session),user=Depends(current_user)):
    from services.eligibility import timestamp
    require(user,'steward'); e=get(db,ExceptionAuthorisation,eid); v,var,r=version(db,user,e.version_id,True)
    expiry=timestamp(data.get('expires_at',''))
    if e.status!='pending' or e.requested_by==user.id or expiry<=now(): raise HTTPException(409,'Invalid exception authorisation')
    e.status='authorised'; e.authorised_by=user.id; e.expires_at=expiry; audit(db,user,'exception.authorised',e,r.project_id); db.commit(); return e.as_dict()
