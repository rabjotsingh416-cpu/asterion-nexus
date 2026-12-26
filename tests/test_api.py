from conftest import login
from models import Base

def test_model_coverage(client):
    assert len(Base.metadata.tables)==23
    assert client.get('/').status_code==200
    assert client.get('/health').json()=={'status':'ok'}
    assert client.get('/api/knowledge').status_code==401
    assert client.post('/api/auth/login',json={'username':'manager','password':'wrong'}).status_code==401

def test_project_and_metadata_access(client):
    login(client,'partner')
    assert all('Orion' not in p['name'] for p in client.get('/api/projects').json())
    assert all('Orion' not in r['title'] for r in client.get('/api/knowledge').json())
    assert client.get('/api/knowledge/2').status_code==404
    assert client.get('/api/projects/2').status_code==403
    assert client.get('/api/dashboard').json()['projects']==1

def test_collaboration_and_revocation(client):
    login(client,'manager')
    assert client.post('/api/projects/1/decisions',json={'decision':'Inspect joints before release'}).status_code==200
    assert client.get('/api/projects/1').json()['decisions'][0]['text']=='Inspect joints before release'
    assert client.post('/api/projects/1/access',json={'person_id':6,'active':False}).status_code==200
    assert 'access.changed' in [x['action'] for x in client.get('/api/audit').json()]
    login(client,'partner')
    assert client.get('/api/projects/1').status_code==403
