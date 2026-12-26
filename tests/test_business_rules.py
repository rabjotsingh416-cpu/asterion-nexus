from datetime import datetime,timedelta,timezone
from conftest import login

def post(c,url,body):
    r=c.post(url,json=body); assert r.status_code==200,r.text; return r.json()

def test_versions_and_approval(client):
    login(client,'steward')
    v=post(client,'/api/knowledge/1/versions',{'variant_id':1,'content':'Revised controlled guidance'})
    vid=v['id']; path=f'/api/knowledge/versions/{vid}'
    assert client.post(path+'/review',json={'decision':'approve','reason':'Self-review'}).status_code==403
    assert client.post(path+'/publish',json={}).status_code==409
    login(client,'lead'); post(client,path+'/review',{'decision':'approve','reason':'Technically sound'})
    login(client,'reviewer'); assert post(client,path+'/review',{'decision':'reject','reason':'Needs clarification'})['status']=='conflict'
    login(client,'steward'); assert client.post(path+'/publish',json={}).status_code==409
    login(client,'reviewer'); assert post(client,path+'/review',{'decision':'approve','reason':'Concern resolved'})['status']=='ready'
    login(client,'steward'); assert post(client,path+'/publish',{})['status']=='approved'
    versions=client.get('/api/knowledge/1').json()['variants'][0]['versions']; assert {x['status'] for x in versions}=={'approved','superseded'}
    assert versions[1]['effective_until']

def test_reservations(client):
    login(client,'manager'); d=datetime.now(timezone.utc)+timedelta(days=2)
    body={'project_id':1,'specialist_id':2,'starts_at':d.isoformat(),'ends_at':(d+timedelta(hours=2)).isoformat()}
    assert client.post('/api/reservations',json=body).status_code==409
    body['specialist_id']=1; assert post(client,'/api/reservations',body)['status']=='confirmed'
    body['project_id']=2; r=client.post('/api/reservations',json=body); assert r.status_code==409 and 'Overlapping' in r.text
    assert 'reservation.confirmed' in [x['action'] for x in client.get('/api/audit').json()]

def test_inspection_sync_signature_conflict(client):
    login(client,'specialist'); payload={'project_id':1,'reservation_id':1,'version_id':1,'title':'Turbine inspection','findings':'Initial findings','evidence':'Photo ref 1','submission_id':'unique-001','base_revision':0}
    a=post(client,'/api/sync',payload); assert a['status']=='accepted'; iid=a['inspection_id']
    assert post(client,'/api/sync',payload)['status']=='duplicate'
    assert len(client.get('/api/inspections').json())==1
    login(client,'client'); signed=post(client,f'/api/inspections/{iid}/sign',{'signature':'Taylor Brooks','base_revision':1})
    login(client,'manager'); post(client,f'/api/inspections/{iid}/revise',{'findings':'Updated findings','base_revision':1})
    login(client,'specialist'); stale={**payload,'submission_id':'unique-002','inspection_id':iid,'base_revision':1,'findings':'Offline correction'}
    conflict=post(client,'/api/sync',stale); assert conflict['status']=='conflict'
    login(client,'manager'); post(client,f"/api/sync/conflicts/{conflict['conflict_id']}/resolve",{'resolution':'Merged evidence','findings':'Consolidated findings'})
    result=client.get(f'/api/inspections/{iid}').json(); assert result['current_revision']==3
    assert result['revisions'][0]['signed_snapshot']['digest']==signed['digest']
    assert result['revisions'][0]['findings']=='Initial findings'

def test_ownership_withdrawal(client):
    login(client,'partner'); r=client.get('/api/knowledge/1').json(); ownership=next(x for x in r['ownership'] if x['organisation_id']==2)
    assert post(client,f"/api/knowledge/ownership/{ownership['id']}/withdraw",{})['status']=='withdrawal_requested'
    assert client.get('/api/knowledge/1').json()['variants'][0]['versions'][0]['status']=='approved'
