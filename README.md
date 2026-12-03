# MediBook: Doctor Appointment System

A Django web app where patients find doctors, see live availability and book appointments online. Doctors manage their schedules and patient visits. Admins manage doctors, patients and bookings.

## Features

**Patients:** sign up, search doctors by name or speciality, pick a free slot for the next 14 days, view or cancel appointments.
**Doctors:** dashboard (today / upcoming / past), confirm, complete or cancel visits, set weekly hours, edit their profile.
**Admins:** overview stats, add doctors and specialities, hide or show doctors, manage patients, change any booking's status. The full Django admin is at `/admin/`.

A doctor can never be double-booked for the same slot. The database enforces this.

## Tech stack
Python 3.12 · Django 5 · SQLite locally / PostgreSQL in production · WhiteNoise · Gunicorn · Render

## Run locally

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed             # demo doctors + admin
python manage.py runserver
```

Open http://127.0.0.1:8000

### Demo logins
| Role    | Username | Password  |
|---------|----------|-----------|
| Admin   | admin    | admin123  |
| Doctor  | anita (also rahul, fatima, arjun, meera, sameer) | doctor123 |
| Patient | sign up from the site | — |

## Project structure
```
docbook/        project settings & URLs
core/
  models.py     User (role), Specialization, Doctor, Availability, Appointment
  views.py      public, patient, doctor and admin views
  templates/    HTML pages
  static/       style.css
  management/commands/seed.py   demo data
build.sh        Render build script
render.yaml     Render blueprint
```
