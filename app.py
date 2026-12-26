from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from config import BASE_DIR
from models import Base, engine, SessionLocal
from seed import seed
from routes import auth, knowledge, specialists, projects, inspections, audit

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with SessionLocal() as db: seed(db)
    yield
app=FastAPI(title='Asterion Nexus',version='1.0.0',lifespan=lifespan)
@app.middleware('http')
async def protection(request:Request,call_next):
    # Same-origin JSON mutation requests; prevent cross-site form submissions.
    if request.method in ('POST','PUT','PATCH','DELETE') and request.url.path.startswith('/api/'):
        if request.headers.get('sec-fetch-site')=='cross-site': return JSONResponse({'detail':'Cross-site request rejected'},403)
        if request.headers.get('origin') and request.headers['origin'].split('://')[-1]!=request.headers.get('host'): return JSONResponse({'detail':'Origin mismatch'},403)
    response=await call_next(request)
    if request.url.path.startswith('/api/'): response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    return response
@app.exception_handler(IntegrityError)
async def integrity_error(request,exc): return JSONResponse({'detail':'Database constraint rejected the operation'},409)
@app.exception_handler(KeyError)
async def missing(request,exc): return JSONResponse({'detail':f'Missing field: {exc.args[0]}'},422)
@app.exception_handler(ValueError)
async def invalid(request,exc): return JSONResponse({'detail':'Invalid field value'},422)
for module in (auth,knowledge,specialists,projects,inspections,audit): app.include_router(module.router)
app.mount('/static',StaticFiles(directory=BASE_DIR/'static'),name='static')
@app.get('/',include_in_schema=False)
def index(): return FileResponse(BASE_DIR/'templates'/'index.html')
@app.get('/sw.js',include_in_schema=False)
def worker(): return FileResponse(BASE_DIR/'static'/'sw.js',media_type='application/javascript',headers={'Cache-Control':'no-cache'})
@app.get('/health')
def health(): return {'status':'ok'}
if __name__=='__main__':
    import uvicorn
    uvicorn.run('app:app',host='127.0.0.1',port=8000)
