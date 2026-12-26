from datetime import datetime,timedelta,timezone
from models import *
from services.security import hash_password
from sqlalchemy import select

def seed(db):
    if db.scalar(select(PersonIdentity.id).limit(1)): return
    def add(cls,**kwargs):
        x=cls(**kwargs); db.add(x); db.flush(); return x
    org=add(Organisation,name='Asterion Global',region='London'); partner=add(Organisation,name='Meridian Engineering',region='Singapore',kind='partner'); client=add(Organisation,name='Northstar Energy',region='UK',kind='client')
    pw=hash_password('NexusDemo2027!')
    people={}
    for username,name,role,organisation in [('employee','Alex Morgan','employee',org),('steward','Priya Shah','steward',org),('manager','Daniel Chen','manager',org),('lead','Emma Wilson','lead',org),('specialist','Sam Patel','specialist',org),('partner','Jordan Lee','partner',partner),('client','Taylor Brooks','client',client),('reviewer','Morgan Reed','lead',org),('expired','Chris Bell','specialist',org)]:
        people[username]=add(PersonIdentity,name=name,username=username,role=role,organisation_id=organisation.id,password_hash=pw)
    p=add(Project,name='Northstar Turbine Inspection',client='Northstar Energy',description='Condition monitoring and structural inspection.',restricted=True,required_skill='Structural',min_experience=3)
    p2=add(Project,name='Orion Confidential Survey',client='Orion Infrastructure',description='Restricted engineering survey.',restricted=True,required_skill='Structural',min_experience=3)
    d=datetime.now(timezone.utc).replace(tzinfo=None); fmt=lambda x:x.isoformat(timespec='seconds'); start=fmt(d-timedelta(days=365)); end=fmt(d+timedelta(days=365)); expired=fmt(d-timedelta(days=1))
    for key,u in people.items():
        for proj in ([p] if key in ('partner','client','expired') else [p,p2]):
            add(ProjectMembership,person_id=u.id,project_id=proj.id,role=u.role); add(AccessGrant,person_id=u.id,project_id=proj.id,permission='write',valid_from=start,valid_until=end)
    for key,valid in [('specialist',end),('expired',expired)]:
        s=add(SpecialistProfile,person_id=people[key].id,skills='Structural, vibration analysis',experience_years=8)
        add(Certification,specialist_id=s.id,qualification='Structural',valid_from=start,valid_until=valid)
        for proj in [p,p2]: add(ClientAcceptance,specialist_id=s.id,project_id=proj.id,valid_until=end)
        add(AvailabilitySlot,specialist_id=s.id,starts_at=start,ends_at=end,office='London')
        if key=='specialist':
            add(Reservation,specialist_id=s.id,project_id=p.id,requested_by=people['manager'].id,starts_at=fmt(d-timedelta(hours=2)),ends_at=fmt(d+timedelta(hours=4)))
    for title,proj,classification in [('Turbine structural inspection procedure',p,'restricted'),('Orion client-specific inspection guidance',p2,'restricted'),('General field safety checklist',None,'shared')]:
        r=add(KnowledgeResource,title=title,description='Controlled engineering guidance',project_id=proj.id if proj else None,classification=classification,created_by=people['employee'].id)
        v=add(ResourceVariant,resource_id=r.id,region='UK',equipment='General'); ver=add(DocumentVersion,variant_id=v.id,number=1,content='Verify equipment isolation. Inspect structural joints and record findings. Escalate deviations.',author_id=people['employee'].id,status='approved',effective_from=start)
        add(OwnershipAllocation,resource_id=r.id,organisation_id=org.id,restriction='Approved project use only' if proj else 'Shared guidance')
        for reviewer in ('steward','lead'): add(ApprovalDecision,version_id=ver.id,reviewer_id=people[reviewer].id,decision='approve',reason='Initial controlled release')
        if proj==p: add(OwnershipAllocation,resource_id=r.id,organisation_id=partner.id,restriction='Do not reuse outside Northstar project')
    db.commit()
if __name__=='__main__':
    Base.metadata.create_all(engine)
    with SessionLocal() as db: seed(db)
