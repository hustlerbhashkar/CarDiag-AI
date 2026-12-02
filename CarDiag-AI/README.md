# CarDiag-AI
## Intelligent Car Fault Diagnosis Expert System

A local full-stack web application for an academic demonstration of symbolic AI. The React interface sends each observation to a FastAPI server. Python evaluates the production rules and SQLite stores the knowledge base, vehicles, consultations, results and reasoning traces.

## Run on Windows 11

1. Install Python 3.11 or newer. Python 3.12 is a tested choice. Enable the Python launcher or add Python to PATH during installation.
2. Right-click the ZIP and select **Extract All**. Open the extracted **CarDiag-AI** folder and double-click **Start_CarDiag.bat**.
3. The first start creates a project-specific virtual environment and downloads dependencies. Keep the terminal open while you use the application. The browser opens at **http://127.0.0.1:8000**. If it does not open automatically, enter that address yourself.
4. Click **Start Diagnosis**, select a subsystem and save a vehicle. To enable the next step, select the saved vehicle and a subsystem.
5. For **Administration**, enter the temporary administrator password printed in the launcher window. The password changes at each restart. Set the environment variable below to supply a persistent password.

The compiled React interface is included. Node.js is only needed to edit or rebuild the frontend. After dependencies are installed, the diagnostic flow, fonts, images, dashboard, reports and administration work locally. The online references and the standard Swagger documentation renderer may require internet access.

On macOS or Linux, type `python3 start.py` in the project folder. Stop the server using Ctrl+C. Launch from the same folder and use the same browser profile and address to revisit your records.

## Classroom demonstration

**Cooling-system case.** Save a petrol vehicle. Choose **Cooling**, select **None of these** on the immediate-hazard screen, then answer **Yes** to the temperature warning and **Low** for last known coolant level. Generate the report. R4 fires with a heuristic CF of 0.82. Open **How AI Reached This Diagnosis** and expand R5. Its normal-coolant condition contradicts the observed low level. Download the PDF, save to history, then open the dashboard.

**Inconclusive case.** Repeat the cooling case and choose **Unknown** for coolant level. The result names the missing observation. **Previous** allows the original answer to be revised before finalization.

**Multi-step proof.** Use a petrol vehicle and select **Battery**. Answer using low voltage, dim dashboard lights and a clicking sound. Use **Unknown** for other readings or starting observations you do not have. I1 derives weak 12 V supply. R11 consumes that fact and supports a discharged-battery hypothesis. The path has CF 0.90 × 0.72 = 0.648. The report rounds the display to two decimal places.

**Safety stop.** On a new simulated case, select **Smoke or fire**. The warning appears on selection. Press **Next** to end symptom questioning, then generate the safety record.

## Explain it in a viva

- **Where is the AI?** Open `backend/engine.py`. The engine turns observations into facts, applies explicit IF–THEN rules and checks the evidence for each goal.
- **What does forward chaining do?** It starts with user observations, fires satisfied rules, adds derived facts and repeats to a fixed point. Partial matches produce candidate goals without proving a fault.
- **What does backward chaining do?** It begins with a candidate fault, checks its necessary premises and recurses into rules that can establish intermediate facts. If an observable premise is missing, it requests a relevant follow-up. Alternatives are considered when a proof fails.
- **How is uncertainty handled?** Unknown observations satisfy no premise. A rule must be fully supported to produce a finding. The engine uses the weakest premise confidence times the rule weight. For multiple proofs of the same fault, disjoint evidence paths can accumulate; overlapping observations cannot count twice. “High” starts at 0.80 and “Medium” at 0.60. These thresholds are illustrative.
- **Why can a saved report survive an admin edit?** Starting a consultation captures a database snapshot of the rule set. Completing it stores its report and trace in one transaction. New consultations read the updated knowledge base.
- **Does it know the exact fault for a particular model?** The rule scope uses fuel type and symptom category. Make, model, year, mileage and transmission are recorded for context. Electric and hybrid vehicles have intentionally limited coverage. The software does not read OBD-II or sensors. A mechanic must confirm the cause.

## Project map

| File or folder | Responsibility |
| --- | --- |
| backend/seed.py | Observable facts, ten synopsis rules, ten fault definitions and the two-rule teaching example |
| backend/engine.py | Forward propagation, recursive proof search, conflict handling and certainty factors |
| backend/db.py | SQLAlchemy models, SQLite configuration and first-run seeding |
| backend/schemas.py | Pydantic request and rule validation |
| backend/app.py | REST endpoints, browser workspace ownership, administrator checks and immutable report snapshots |
| backend/pdf.py | Server-side PDF report generation |
| frontend/src/Consultation.tsx | Vehicle form, adaptive questions, results and explanation pages |
| frontend/src/Admin.tsx | Authenticated rule editor, symptom/fault forms and session monitoring |
| frontend/src/Workspace.tsx | Dashboard, charts, history, knowledge-base browser and academic documentation |
| frontend/dist | Prebuilt application served by FastAPI |
| tests | Engine and API regression tests using synthetic vehicles and an isolated test database |

## Configuration

| Environment variable | Use |
| --- | --- |
| CARDIAG_ADMIN_PASSWORD | Administrator password of 12 or more characters. The launcher generates a temporary password if unset. Direct Uvicorn startup leaves admin sign-in disabled when unset. |
| CARDIAG_DATA_DIR | Directory for the SQLite database. Defaults to data inside the project. |
| CARDIAG_SECURE_COOKIES | Set to 1 for an HTTPS deployment. Leave unset for local HTTP. |
| CARDIAG_NO_BROWSER | Set to 1 to disable automatic browser opening. |

The launcher binds to the loopback interface. Each browser profile owns a workspace using an HttpOnly cookie. Clearing that cookie separates the browser from its previous records. The SQLite file contains stored vehicle information. Copy the data directory while the server is stopped to back it up. Keep the database and administrator password outside source control. A shared public deployment requires a Python ASGI host, persistent writable storage and HTTPS.

## Development

From the project directory, use an activated Python virtual environment.

```sh
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

The UI is served at the root. FastAPI provides Swagger UI at `/docs` and the machine-readable API specification at `/openapi.json`. Create a workspace with `POST /api/workspace` first. Retain its session cookie. Send JSON on API mutations. The admin endpoints enforce permission on the server.

For frontend changes, use Node.js 22 LTS or newer, open another terminal, then run:

```sh
cd frontend
npm ci
npm run dev
```

Vite proxies API requests to port 8000. Run `npm run build` to refresh the included frontend build, then restart FastAPI.

## References

- Project brief supplied with the assignment, rules R1–R10.
- Poole and Mackworth, *Artificial Intelligence: Foundations of Computational Agents*, section 5.3. https://www.cs.ubc.ca/~poole/aibook/3e/html/ArtInt3e.Ch5.S3.html
- U.S. Fire Administration, vehicle fire safety. https://www.usfa.fema.gov/prevention/vehicle-fires/
- AAA, overheating signs and response. https://ww2.aaa.com/autorepair/articles/car-overheating-8-causes-and-solutions
- Michelin, braking emergencies. https://www.michelin.ca/en/auto/learn/car-emergencies/brake-problems
- FastAPI and SQLAlchemy documentation. https://fastapi.tiangolo.com/ and https://docs.sqlalchemy.org/en/20/
