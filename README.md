# BashIt Operations

Operations repo for dispatching lead work to vendors and captains.

## Features
- Syncs new leads from the WhatsApp lead repo.
- Maps each lead to operational tasks, vendors, and captain assignment.
- Maintains lead-to-vendor and lead-to-captain mappings.
- Exposes API endpoints for downstream repos.

## Run

```bash
pip install -r requirements.txt
python app.py
```

Open:
- http://localhost:8001/
- http://localhost:8001/api/assignments
- http://localhost:8001/api/leads
