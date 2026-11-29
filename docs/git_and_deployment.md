# Git, GitHub and deployment

## 1. Put the project on GitHub

1. Create an empty repository on github.com (no README, no .gitignore), for example `pawpoint`.
2. In the project folder (the one with `manage.py`):

```bash
git init
git branch -M main
git add .gitignore requirements.txt manage.py pawpoint
git commit -m "Create Django project and settings"

git add clinic/models.py clinic/admin.py clinic/migrations clinic/data.py
git commit -m "Add database models: pet, vet, service, vetservice, appointment, document"

git add clinic/forms.py clinic/views.py clinic/urls.py clinic/roles.py clinic/context_processors.py
git commit -m "Add forms, views and URLs for CRUD"

git add clinic/templates
git commit -m "Add templates for pages, forms and dashboards"

git add clinic/static
git commit -m "Add CSS theme, JavaScript validation and Fetch API call"

git add clinic/management
git commit -m "Add create_roles and seed_data commands"

git add docs README.md
git commit -m "Add ER diagram, schema, SQL queries and README"

git remote add origin https://github.com/<your-username>/pawpoint.git
git push -u origin main
```

If `git add` complains that a path does not exist, skip that line. Keep committing small changes with clear messages as you work (for example "Fix booking form validation").

`db.sqlite3` is listed in `.gitignore`. Remove that line if your teachers want your database file in the repository.

## 2. Deploy on PythonAnywhere (free account)

1. Create an account at pythonanywhere.com. Open a **Bash console**.
2. Get the code and set up Python:

```bash
git clone https://github.com/<your-username>/pawpoint.git
cd pawpoint
python3.13 -m venv ~/venv-pawpoint        # use the newest Python 3 version offered on the site (Django 6 needs 3.12 or newer)
source ~/venv-pawpoint/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py create_roles
python manage.py seed_data
python manage.py createsuperuser
python manage.py collectstatic --noinput
```

3. On the **Web** tab: **Add a new web app**, choose **Manual configuration**, and pick the same Python version.
4. Set the **Virtualenv** path to `/home/<username>/venv-pawpoint`.
5. Set the **Source code** path to `/home/<username>/pawpoint`.
6. In the **Static files** section add: URL `/static/`, directory `/home/<username>/pawpoint/staticfiles`.
7. Open the **WSGI configuration file** and replace its contents with:

```python
import os
import sys

path = '/home/<username>/pawpoint'
if path not in sys.path:
    sys.path.append(path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'pawpoint.settings'
os.environ['DJANGO_DEBUG'] = '0'
os.environ['DJANGO_SECRET_KEY'] = 'put-a-long-random-text-here'
os.environ['DJANGO_ALLOWED_HOSTS'] = '<username>.pythonanywhere.com'
os.environ['DJANGO_CSRF_TRUSTED_ORIGINS'] = 'https://<username>.pythonanywhere.com'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

8. Click **Reload** on the Web tab and open `https://<username>.pythonanywhere.com`.

Uploaded documents are saved in the `media` folder on the server and are served only through the site's own download page (which checks the user's role), so no media mapping is needed.

## 3. Evidence for the report
- A screenshot of the GitHub repository page showing the README and the commit list.
- A screenshot of the deployed site in the browser address bar, or a note that deployment was not feasible and the reason.
