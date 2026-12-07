# VolunteerConnect – Live Shift Planner

A Django-based volunteer coordination portal with role-aware dashboards, event and shift management, capacity checks, overlap prevention, attendance, announcements, audit history, and live dashboard polling.

## Requirements
- Windows 10/11
- Python 3.11–3.13 recommended
- Internet for the first package installation (Bootstrap is not required; styling is local)

## Quick start (Windows)
1. Extract this ZIP.
2. Open the extracted `VolunteerConnect_Live_Shift_Planner` folder.
3. Double-click `run.bat`, or follow the manual commands below.
4. The browser opens at http://127.0.0.1:8000.

### Manual setup (PowerShell)
```powershell
cd path\to\VolunteerConnect_Live_Shift_Planner
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py runserver
```
If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```
Use a supported Python version (3.11–3.13). Do not use experimental Python builds for this project.

## First use
- Register a user. Public registration creates a **Volunteer** account.
- For demo Organizer / Zone Lead / Admin roles, create a Django superuser:
  `python manage.py createsuperuser`
- Open `/admin/`, sign in as superuser, open **Profiles**, and change a user's role.
- Create an Event, then create its Shift.
- Sign in as a volunteer in another browser/private window and sign up for that shift.

## Main routes
- `/` dashboard
- `/accounts/login/` login
- `/accounts/register/` registration
- `/events/` events
- `/shifts/` shifts
- `/announcements/` announcements
- `/audit/` audit history (staff/organizer roles)
- `/admin/` Django admin

## Notes
- SQLite is configured for a clean local demo. For production multi-worker deployment, use PostgreSQL.
- Live dashboard refresh uses lightweight polling. The dashboard shows the last successful refresh timestamp and a stale/disconnected message when polling fails.
- Capacity and duplicate signup are protected by database uniqueness constraints and transaction-based server-side validation. Overlapping active shifts are rejected.
- This is a student project starter implementation. Before public deployment, set a strong SECRET_KEY, DEBUG=False, secure ALLOWED_HOSTS, HTTPS, and PostgreSQL.
