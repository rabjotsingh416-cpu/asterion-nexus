# Asterion Nexus — CP70055E Coursework 2

Component-based responsive engineering operations application, based on Coursework 1 sections 6–8. All identities, projects and content are fictional. This is an academic prototype, not production software.

## Run locally (Windows / VS Code)

1. Extract the ZIP and open the `asterion-nexus` directory in VS Code.
2. Open a terminal in that folder. Python 3.11+ is recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8000/ in Chrome or Edge. The SQLite database (`nexus.db`) and fictional seed records are created automatically on the first run. To reset the demo, stop the server, delete `nexus.db`, and restart. No database server is required. On macOS/Linux use `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt` and `.venv/bin/python app.py`.

## Demonstration accounts

All demo accounts share the password `NexusDemo2027!`.

| Username | Role | Main demonstration |
| --- | --- | --- |
| employee | Employee | Search and contribute guidance |
| steward | Knowledge Steward | Version creation, review, publication, withdrawal requests |
| manager | Project Manager | Specialist eligibility, reservations, project access, reconciliation |
| lead | Regional Engineering Lead | Document review and urgent exceptions |
| reviewer | Regional Engineering Lead | Independent second reviewer |
| specialist | Specialist | Record inspections and offline submissions |
| partner | External Partner | Restricted project access, contributions and withdrawal |
| client | Client Representative | Review and sign inspections |
| expired | Specialist | Demonstration of expired certification |

The accounts are public demonstration credentials. Do not enter real client data or deploy this prototype as a production service.

## Architecture and model traceability

The brief requires a REST API but does not prescribe Flask. This implementation uses FastAPI, SQLAlchemy, SQLite, HTML, CSS and vanilla JavaScript (no external CSS/CDN dependency), IndexedDB and a service worker. FastAPI routes are the API gateway; domain routers and service modules implement the business components. `models/` contains the 23 Coursework 1 classes with primary/foreign keys and constraints. The 23 tables are verified by an automated test. The web shell contains multiple responsive views instead of separate HTML templates. `static/js/app.js` invokes JSON REST endpoints. `services/integration.py` simulates HR, project and client systems.

| Coursework 1 rule | Implementation |
| --- | --- |
| BR01 | Knowledge versions, effective periods, superseded history |
| BR02 | Ownership allocations and restrictions; withdrawal requests retained |
| BR03 | Per-version independent reviewer decisions, conflict status, publication gate |
| BR04 | Current employment, experience, skill, certification coverage, client approval and availability |
| BR05 | Half-open time intervals and SQLite write transaction before booking check |
| BR06 | Authenticated identity, active membership and time-bounded project grant; filtered metadata and counts |
| BR07 | New inspection revisions, separate immutable signed snapshot and SHA-256 digest |
| BR08 | IndexedDB queue, unique submission key, stale-revision conflict and manager reconciliation |
| BR09 | Audit events and typed references written with business transactions |

## Demonstration / evidence checklist

1. Login as manager; capture dashboard, project list and responsive mobile viewport (DevTools device toolbar).
2. Login as partner. Search for Orion: restricted resource titles and projects are not returned. The partner can see Northstar and shared guidance.
3. Login as employee, create a knowledge contribution. Log in as steward and open the new resource; submit an approval. Log in as lead, approve. Steward can publish. To test disagreement, have one reviewer reject and the other approve; publication is blocked. Change the rejecting review to approve and then publish. Create another version and show retained old guidance.
4. Login as manager. In Reservations, select the expired specialist; eligibility returns the certification error. Select Sam Patel, pick tomorrow's date and confirm; attempt the same period for the other project and observe rejection. Times are UTC.
5. Login as specialist. In Inspections select the seeded Northstar reservation (ID 1), approved version 1, and enter findings. Save. The initial seed booking covers the startup period; if required create a fresh reservation as manager and use its ID.
6. Login as client; open inspection, type the demo signer name, sign the current revision. Login as manager and create a correction. Show the unchanged prior signed snapshot and digest.
7. Login as specialist, visit Offline Sync, then turn off connectivity using browser DevTools Network > Offline. Save a submission with project 1, inspection ID and its base revision. Reconnect and synchronise. To demonstrate conflict, save a draft with an older base revision. Login as manager and resolve it in Offline Sync. To demonstrate duplicate protection, submit the same JSON including submission_id twice via API docs.
8. Login as manager or steward and show Audit History. Use `/docs` for the generated interactive API documentation (authenticate through the browser UI first, or call `/api/auth/login` in Swagger).
9. Run automated tests and capture the terminal output. Upload the source to GitHub; deploy separately and capture the running URL.

## REST API

Open http://127.0.0.1:8000/docs for OpenAPI endpoints, including authentication, knowledge resources/versions/reviews, specialists/eligibility/reservations, projects, inspections/signatures, sync/conflict resolution, dashboard and audit history. `GET /health` is a public health check. Login is cookie based with HMAC-signed, expiring, HttpOnly cookies; passwords are PBKDF2 hashes. All write requests use JSON.

## Testing

Stop the application if desired (tests use an isolated temporary database):

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The seven automated tests cover model count and HTTP authentication, metadata access, collaboration/revocation, version/approval conflicts, eligibility/overlap, inspection/signature/sync conflict/duplicate handling and ownership withdrawal. They do not replace manual mobile/browser or deployment testing.

## GitHub and deployment

Create a GitHub repository, then from this folder (replace the example URL):

```bash
git init
git add .
git commit -m "Implement Asterion Nexus coursework 2"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/asterion-nexus.git
git push -u origin main
```

Use Render or another Python web host. `render.yaml` is a starter deployment configuration. Build: `pip install -r requirements.txt`. Start: `uvicorn app:app --host 0.0.0.0 --port $PORT`. Set a strong random `SECRET_KEY` and `COOKIE_SECURE=true` for HTTPS. For persistent SQLite storage configure a persistent disk and set `DATABASE_URL=sqlite:////absolute/path/on/disk/nexus.db`. Without persistent storage a redeployment may reset data. Use a single application process for the demo. No hosting account has been connected; actual deployment and GitHub upload must be completed by the student. Keep the public deployment fictional and avoid exposing sensitive information. Include the actual GitHub link and deployment screenshots in the final PDF report.

## Scope decisions and limitations

- Two independent reviewer approvals are a demonstration policy; author self-review is prohibited. A steward publishes explicitly. Competing ready/conflicting versions block publication. No production-grade document editing, file upload, translation/section-level ownership or automated dependency-impact analysis is provided; document/evidence content is text.
- Withdrawal requests preserve historical material and block new publication; a full contractual withdrawal adjudication workflow is not implemented. Project decisions are text records.
- Client sign-off is an authenticated typed-name demonstration, not a qualified digital signature. Offline inspection findings can be queued and later signed online; offline cryptographic client signing and protected guidance download are not implemented. Offline queue data is local to the browser, not encrypted; use only fictional data. Local cached IDs are not authority and the server rechecks permissions on sync. Invalid or stale authority is rejected, not silently accepted. A production-grade quarantine process for revoked access and offline evidence needs further work.
- External adapters use simulated local tables. No live HR/client systems, identity federation, production security certification or full conflict policy for inconsistent external source feeds is implemented. Membership changes are project-scoped. Dashboard totals are scoped to current project access, not advanced privacy-preserving analytics.
- SQLite and a single process are appropriate for the coursework demonstration, not a multi-office production deployment. Server-side checks and ORM constraints do not prevent direct administrative database modification. A production release would need migrations, robust authorization and session revocation, encryption, protected offline storage, security testing, and independent audit retention.
- The application is an implementation of the specified type model with practical attribute/relationship choices, not a literal generated copy of every UML attribute. The developer should understand and justify these decisions in the report.
