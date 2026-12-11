# PartyPup Operations Web App

Staff console for reviewing vendor branches, monitoring order dispatches and customer payments, and recording vendor payouts. PartyPup backend remains the source of truth; this app does not store a second copy of operational data.

## One-time Firebase setup

1. In Firebase Console, open the existing `partypup` project. Under **Project settings > General > Your apps**, register a **Web app** named `PartyPup Operations`.
2. Copy that Web app's `apiKey`, `appId`, `projectId`, and `messagingSenderId` from its Firebase config. Use the Web app values here; do not use the Android app ID or a service-account key as `FIREBASE_API_KEY`.
3. In **Authentication > Sign-in method**, enable **Email/Password**. Create a Firebase Auth user for each staff member who needs the console.
4. Provision the staff role from a trusted machine using Firebase Admin SDK. This command preserves existing custom claims. Set the service-account path to a protected JSON file already used by the backend; never commit or share that JSON.

From PowerShell, replace the email and JSON path, then run from the backend repo:

```powershell
Set-Location 'C:\Users\anujq\OneDrive\Documents\project_pound\partypup_backend'
$env:GOOGLE_APPLICATION_CREDENTIALS = 'C:\secure\partypup-service-account.json'
$backendPython = Join-Path (Get-Location) '.venv\Scripts\python.exe'
& $backendPython -c "import os, firebase_admin; from firebase_admin import auth, credentials; app=firebase_admin.initialize_app(credentials.Certificate(os.environ['GOOGLE_APPLICATION_CREDENTIALS']), {'projectId':'partypup'}); user=auth.get_user_by_email('staff@example.com', app=app); claims=dict(user.custom_claims or {}); claims['role']='staff'; auth.set_custom_user_claims(user.uid, claims, app=app); print('Staff role set for', user.uid)"
```

The backend accepts `role=staff` or `role=admin`. Sign out and back into the Operations web app after setting the claim so Firebase issues a fresh token. Do not add the role through the web app or a mobile client.

## Run locally

Start the backend first. Use its actual local address and port; the example below uses port `8001`.

```powershell
Set-Location 'C:\Users\anujq\OneDrive\Documents\project_pound\bashit_operations'
$env:PARTYPUP_API_URL = 'http://127.0.0.1:8001'
$env:FIREBASE_PROJECT_ID = 'partypup'
$env:FIREBASE_API_KEY = '<apiKey from PartyPup Operations Web app config>'
$env:FIREBASE_WEB_APP_ID = '<appId from PartyPup Operations Web app config>'
$env:FIREBASE_MESSAGING_SENDER_ID = '501697332307'
$env:FIREBASE_AUTH_DOMAIN = 'partypup.firebaseapp.com'
$env:PORT = '8004'
python -m pip install -r requirements.txt
python app.py
```

Keep that PowerShell window open and visit `http://localhost:8004`. The console forwards authenticated staff requests to the backend; every staff action is authorized by the backend's Firebase token check. For a deployed console, set the same environment variables in its host and add the deployed hostname under **Firebase Authentication > Settings > Authorized domains**. `localhost` is used for local development.

## Review and publish a vendor

1. Sign in with the Firebase staff account.
2. Open **Vendors > Applications awaiting review**, then select **Approve & publish** on the vendor card.
3. Review the generated catalog configuration in the dialog. Check that its primary category matches every submitted offering and that prices, units, locality, radius, travel charge, working days, lead time, and tax settings are correct.
4. Select **Confirm**. Success closes the dialog and reloads the lists. If validation or the backend rejects the request, the dialog now displays the exact error and any validation details; correct the catalog JSON and confirm again.

Rejection and correction requests require a review note. Approved vendors appear in the Approved vendors list. If the application is missing, ask the vendor to submit it and use **Refresh data**.

## Troubleshooting

- **`auth/api-key-not-valid`**: use the `apiKey` and `appId` from the registered Web app config, set them in the same PowerShell window that starts `python app.py`, and restart the server after changing them. Do not use the Android `mobilesdk_app_id` as the Web app ID. Check that the Google Cloud key still exists, has no application restriction blocking `localhost`, and allows Identity Toolkit API.
- **Staff access denied / HTTP 403**: confirm the signed-in user's Firebase custom claims include `role: staff` or `role: admin`, then sign out and back in.
- **Backend unavailable / HTTP 502**: check that the backend is running and `PARTYPUP_API_URL` points to the correct host and port.
- **Catalog validation errors**: read the dialog details; the configuration must contain one service entry for each submitted service and use the same primary category.

## Operations views

- Review vendor branches and offerings; approve/publish, reject, or request corrections.
- Monitor dispatch waterfall status and event details.
- Review customer gateway transactions and the vendor payout ledger.
- Record a payout that has already been made. This writes a ledger record; it does not initiate a bank transfer.

The former SQLite demo database and demo credentials have been removed. Do not restore the old `operations.db` flow; it duplicated order state outside the backend.