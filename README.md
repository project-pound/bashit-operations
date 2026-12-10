# PartyPup Operations Web App

Staff-only web console for vendor application review, PartyPup order dispatch monitoring, customer transactions, and vendor payout ledger entries. The PartyPup backend is the only source of order and financial data; this app does not maintain a second database.

## First-time setup

1. In the existing Firebase `partypup` project, add a **Web app** named `PartyPup Operations` and copy its `apiKey`, `appId`, `projectId`, and `messagingSenderId` values.
2. Configure the backend with that same Firebase project and Admin SDK credentials.
3. Give staff accounts the `staff` or `admin` custom claim through the trusted Firebase Admin process. Do not create staff claims from this web app. The backend enforces the claim on every data/action route.
4. Add the deployed operations web domain to Firebase Authentication's authorized domains. For local use, `localhost` is normally authorized.
5. Set environment variables in PowerShell (do not commit them):

```powershell
$env:PARTYPUP_API_URL = 'http://127.0.0.1:8000'
$env:FIREBASE_PROJECT_ID = 'partypup'
$env:FIREBASE_API_KEY = '<Firebase Web API key>'
$env:FIREBASE_WEB_APP_ID = '<Firebase Web app ID>'
$env:FIREBASE_MESSAGING_SENDER_ID = '501697332307'
$env:PORT = '8004'
```

Install dependencies and run:

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open `http://localhost:8004`. The Flask server only serves the UI and forwards authenticated requests to `/api/v1/admin/vendors/*`; the backend verifies Firebase tokens and staff authorization. No admin password, service-account key, or payout credential is stored in this repo.

## Available views

- Review vendor branches and offerings; approve/publish, reject, or request corrections.
- Monitor live dispatch waterfall status and event details.
- Review customer gateway transactions and the append-only vendor payout ledger.
- Record a payout that has already been made. This records the ledger entry; it does not initiate a bank transfer.

The former SQLite demo data and local demo passwords have been removed. Do not restore the old `operations.db` workflow; it duplicated order state outside PartyPup backend.