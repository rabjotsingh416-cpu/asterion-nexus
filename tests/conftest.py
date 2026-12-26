import os, tempfile
from pathlib import Path
# Set database URL before importing application modules.
TEST_DIR=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+str(Path(TEST_DIR.name)/'test.db')
os.environ['COOKIE_SECURE']='false'
import pytest
from fastapi.testclient import TestClient
from app import app
from models import Base, engine
@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as c: yield c

def login(c,username):
    r=c.post('/api/auth/login',json={'username':username,'password':'NexusDemo2027!'})
    assert r.status_code==200,r.text
    return r.json()
