# PawPoint: Pet Care and Veterinary Appointment System

A database-driven web application built with **Python, Django, SQLite, HTML, CSS and JavaScript**
for the Combined DBMS + Full Stack project.

Pet owners register, add their pets and book appointments. Administrators manage the clinic's services,
doctors, users and every appointment.

## Features

| Area | What it does |
|---|---|
| Login and roles | Sign up, log in, log out, "Remember me". Two roles with server-side access control: **Admin** and **Customer**. |
| Customer | Add, edit and delete own pets. Book an appointment, edit or cancel an upcoming one. Upload and download own documents. |
| Admin | Add, edit and delete services, doctors (with the services each performs) and users. See, edit and delete every appointment, pet and document. Mark an appointment Completed after its time has passed. |
| Booking rules | A pet cannot have two active bookings at the same time. A vet cannot be double-booked. A cancelled booking frees its slot. Sundays are closed. |
| AJAX (Fetch API) | The booking form loads the vets for the chosen service (`/api/vets/`) and hides already-taken times (`/api/taken-slots/`) without reloading the page. |
| Validation and security | Django forms and model validation, client-side checks in JavaScript, CSRF tokens on every form, hashed passwords, file type and size checks on uploads. |

## Database (6 application tables)

`clinic_pet`, `clinic_vet`, `clinic_service`, `clinic_vetservice` (junction table for the many-to-many between
vets and services), `clinic_appointment`, `clinic_document`. The ER diagram, relational schema, constraints and
normalization are in `docs/database_design.md` and `docs/er_diagram.png`. The 12+ SQL queries for DB Browser for
SQLite are in `docs/sql_queries.sql`.

## Setup

You need Python 3.12 or newer.

```bash
# 1. Get the code
git clone https://github.com/<your-username>/pawpoint.git
cd pawpoint

# 2. (Recommended) create a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

# 3. Install Django
pip install -r requirements.txt

# 4. Create the database tables
python manage.py makemigrations
python manage.py migrate

# 5. Create the two roles and sample services and doctors
python manage.py create_roles
python manage.py seed_data

# 6. Create the main admin account (a superuser)
python manage.py createsuperuser

# 7. Run the site
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

If `db.sqlite3` is included in your copy, steps 4 to 6 are already done: just run `python manage.py migrate`
(it applies only the migrations that are missing) and `python manage.py runserver`.

## Logging in

| Role | How to get one |
|---|---|
| Admin (main admin) | The account made with `createsuperuser`. |
| Admin (other) | Log in as the main admin, open the dashboard, and add a user with Role = Admin. Other admins cannot edit or delete the main admin. |
| Customer | Use **Sign up** on the site. Every new account is a Customer. |

## Project layout

```
manage.py
pawpoint/            project settings and root URLs
clinic/              the application
    models.py        Pet, Vet, Service, VetService, Appointment, Document
    forms.py         ModelForms and validation
    views.py         page logic, CRUD, role checks, JSON (AJAX) endpoints
    roles.py         role helpers and access decorators
    urls.py          URL routes
    migrations/      database migrations (0001 to 0006)
    templates/       HTML templates
    static/          CSS, JavaScript, images
    management/      create_roles and seed_data commands
docs/                ER diagram, database design, SQL queries, Git notes
```

## Database access from DB Browser for SQLite

1. Stop the Django server.
2. Make a copy of `db.sqlite3` as a backup.
3. Open `db.sqlite3` in DB Browser for SQLite and use the **Execute SQL** tab with `docs/sql_queries.sql`.
4. Do not change the structure of Django's tables there. Change models and run migrations instead.

## Deployment

See `docs/git_and_deployment.md` for the GitHub and PythonAnywhere steps.
