/* Device-local queue, isolated by signed-in account. No credentials are cached. */
const Offline = (()=>{
  function database(){return new Promise((resolve,reject)=>{const r=indexedDB.open('asterion-nexus',1);r.onupgradeneeded=()=>r.result.createObjectStore('queue',{keyPath:'submission_id'});r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}
  async function tx(mode,fn){const db=await database();return new Promise((resolve,reject)=>{const t=db.transaction('queue',mode);let result;const req=fn(t.objectStore('queue'));req.onsuccess=()=>result=req.result;t.oncomplete=()=>{db.close();resolve(result)};t.onerror=()=>{db.close();reject(t.error)};});}
  return {save:x=>tx('readwrite',s=>s.put(x)),list:async uid=>(await tx('readonly',s=>s.getAll())).filter(x=>x.owner===uid),remove:id=>tx('readwrite',s=>s.delete(id))};
})();
if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(console.warn);
