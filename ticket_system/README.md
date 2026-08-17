# Brodersen Helpdesk / Ticket Management System

Django 5.x based Helpdesk / Ticket Management System (Jira/Bugzilla jaisa) — 3 roles: **Admin**, **Employee**, **Developer**.

## Tech Stack
- Backend: Python 3.13, Django 5.x
- Database: PostgreSQL
- Frontend: Bootstrap 5, Django Templates, Chart.js, SweetAlert2, Bootstrap Icons

## Features included (Phase 1–5 as per requirement doc)
- Authentication: Signup, Login, Logout, Forgot Password (Admin resets), Change Password
- Roles: Admin / Employee / Developer with role-based dashboards & permissions
- Departments & Categories (Admin managed masters)
- User Management (Create/Edit/Delete/Reset Password) — Admin only
- Ticket Module: Create Ticket (auto ticket number `BRD-000001`), Attachments, Edit (only until assigned)
- Ticket Assignment (Admin assigns Developer + expected date + priority + remarks)
- Status Workflow: New → Assigned → In Progress → Resolved → Closed → Reopened
- Comments Module (per ticket, stores user/date/time)
- Ticket History (every action logged)
- In-app Notifications (bell icon, per-ticket)
- Search & Filters (ticket #, employee, department, status, developer, priority, date range)
- Reports: Open/Closed, Department-wise, Developer-wise, Monthly — export as **CSV / Excel / PDF**
- Profile management (photo, name, department, designation, email, phone, password)
- Same consistent Bootstrap-5 UI (sidebar + navbar) across all pages

## 1. Setup PostgreSQL (as requested)

```sql
CREATE DATABASE brodosondatabase;
CREATE USER brodosonuser WITH PASSWORD 'brod@123';
GRANT ALL PRIVILEGES ON DATABASE brodosondatabase TO brodosonuser;
ALTER ROLE brodosonuser SET client_encoding TO 'utf8';
ALTER ROLE brodosonuser SET default_transaction_isolation TO 'read committed';
ALTER ROLE brodosonuser SET timezone TO 'Asia/Kolkata';
-- PostgreSQL 15+ par yeh bhi chalayein (superuser se):
GRANT ALL ON SCHEMA public TO brodosonuser;
```

`config/settings.py` mein database already yeh config maan ke set hai:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'brodosondatabase',
        'USER': 'brodosonuser',
        'PASSWORD': 'brod@123',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```
Agar aapka DB username kuch aur hai (aapne message mein sirf database name + password diya tha), to `config/settings.py` mein `USER` field update kar dein — ya environment variables `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` set kar dein (in sabki default values already set hain).

## 2. Install & Run

```bash
# virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

pip install -r requirements.txt

python manage.py makemigrations
python manage.py migrate

# Admin user banane ke liye
python manage.py createsuperuser
# Note: createsuperuser se bana user ka role by default "Employee" set hoga.
# Django Admin panel (/admin/) khol ke us user ka "role" field "Admin" kar dein,
# taaki wo app ke andar bhi Admin dashboard access kar sake.

python manage.py runserver
```

App khulega: `http://127.0.0.1:8000/`
Django admin panel: `http://127.0.0.1:8000/admin/`

## 3. First-time data setup
1. `/admin/` panel se login karein (superuser se) aur us user ka `role = Admin` set karein.
2. App mein login karke **Departments** aur **Categories** add karein (Admin sidebar se).
3. Ab Employees signup kar sakte hain, Admin unhe/Developers ko Users section se manage kar sakta hai.

## Folder Structure
```
ticket_system/
├── manage.py
├── requirements.txt
├── config/            # settings, root urls, wsgi/asgi
├── accounts/          # User model, Department, auth, profile, admin user/dept mgmt
├── tickets/           # Ticket, Category, Assignment, Comment, Attachment, History
├── dashboard/         # Role-based dashboards (Admin/Employee/Developer)
├── notifications/     # In-app notifications
├── reports/           # Reports + CSV/Excel/PDF export
├── templates/          # All HTML templates (shared base.html UI)
├── static/             # CSS/JS
└── media/              # Uploaded attachments/profile pictures
```

## Future Features (not yet built, as per your doc — add later)
Email Notifications, OTP Login, WhatsApp Notification, Activity Logs, Role Permission Management, REST API, Mobile App, Dark Mode, SLA Management, Audit Logs.

## Notes
- `SECRET_KEY` aur `DEBUG=True` abhi development ke liye hain — production mein deploy karne se pehle inhe change/secure karein.
- Password reset by non-admins currently redirects to "contact Admin" (as per requirement, Admin has the Reset Password feature). Email-based reset baad mein add kiya ja sakta hai (Future Features list mein hai).
