# Course Participant Manager

A Django application to manage course participants and faculty, track attendance, collect information via customizable forms, handle hotel bookings, and send automated email reminders.

## Features

- **Multi-course support**: Manage multiple courses simultaneously
- **Participant & Faculty management**: Upload via CSV, add manually, track separately
- **Attendance confirmation**: Email-based confirmation with unique token links
- **Customizable questions**: Create forms with various field types (text, dropdown, radio, checkbox)
- **Hotel room booking**: Configurable dates, automatic reminders, cutoff notifications
- **Email templates**: Editable templates stored in the application
- **Excel exports**: Export participants, faculty, and hotel summaries
- **Automated reminders**: Weekly reminders via background tasks
- **Google OAuth**: Secure admin authentication

## Tech Stack

- Python 3.12+
- Django 5.x
- PostgreSQL
- Google OAuth (django-allauth)
- Django-Q2 for background tasks
- Bootstrap 5 for UI
- Gmail SMTP for emails

## Local Setup

### 1. Clone and create virtual environment

```bash
cd course-manager-Claude
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Set up PostgreSQL

Create a database:
```sql
CREATE DATABASE course_manager;
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and fill in your values:
```bash
cp .env.example .env
```

Required variables:
- `SECRET_KEY`: Django secret key
- `DATABASE_URL`: PostgreSQL connection string
- `GOOGLE_CLIENT_ID` & `GOOGLE_CLIENT_SECRET`: From Google Cloud Console
- `GMAIL_USER` & `GMAIL_APP_PASSWORD`: Gmail credentials (use App Password)
- `ADMIN_EMAIL`: Where file uploads are sent

### 4. Set up Google OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Google+ API
4. Create OAuth 2.0 credentials (Web application)
5. Add authorized redirect URIs:
   - `http://localhost:8000/accounts/google/login/callback/`
   - `https://your-domain.com/accounts/google/login/callback/`
6. Copy Client ID and Secret to `.env`

### 5. Set up Gmail App Password

1. Enable 2-Factor Authentication on your Gmail account
2. Go to Google Account > Security > App passwords
3. Generate a new app password for "Mail"
4. Use this 16-character password as `GMAIL_APP_PASSWORD`

### 6. Run migrations

```bash
python manage.py migrate
```

### 7. Create Django sites entry

```bash
python manage.py shell
>>> from django.contrib.sites.models import Site
>>> Site.objects.update_or_create(id=1, defaults={'domain': 'localhost:8000', 'name': 'Course Manager'})
>>> exit()
```

### 8. Create social app entry

```bash
python manage.py shell
>>> from allauth.socialaccount.models import SocialApp
>>> from django.contrib.sites.models import Site
>>> app = SocialApp.objects.create(provider='google', name='Google', client_id='YOUR_CLIENT_ID', secret='YOUR_SECRET')
>>> app.sites.add(Site.objects.get(id=1))
>>> exit()
```

### 9. Run the development server

```bash
python manage.py runserver
```

Visit `http://localhost:8000` and sign in with Google.

### 10. Start background worker (for reminders)

In a separate terminal:
```bash
python manage.py qcluster
```

To set up the weekly reminder schedule:
```bash
python manage.py setup_reminders
```

## Render Deployment

### Automatic Deployment

1. Push code to GitHub
2. Create a new project on Render
3. Select "Blueprint" and connect your repository
4. The `render.yaml` will automatically configure:
   - Web service
   - Background worker
   - PostgreSQL database

### Configure Environment Variables

In Render dashboard, add:
- `ALLOWED_HOSTS`: your-app.onrender.com
- `GOOGLE_CLIENT_ID`: Your Google OAuth client ID
- `GOOGLE_CLIENT_SECRET`: Your Google OAuth secret
- `GMAIL_USER`: Your Gmail address
- `GMAIL_APP_PASSWORD`: Your Gmail app password
- `ADMIN_EMAIL`: Admin email for file uploads

### Update Google OAuth

Add your Render URL to authorized redirect URIs in Google Cloud Console:
- `https://your-app.onrender.com/accounts/google/login/callback/`

### Set up Site and Social App

After deployment, run these commands via Render shell:
```bash
python manage.py shell
>>> from django.contrib.sites.models import Site
>>> Site.objects.update_or_create(id=1, defaults={'domain': 'your-app.onrender.com', 'name': 'Course Manager'})
>>> from allauth.socialaccount.models import SocialApp
>>> app, _ = SocialApp.objects.get_or_create(provider='google', defaults={'name': 'Google', 'client_id': 'YOUR_ID', 'secret': 'YOUR_SECRET'})
>>> app.sites.add(Site.objects.get(id=1))
>>> exit()
```

## Usage

### Dashboard

1. **Create a course**: Add name, description, start date, and hotel nights
2. **Upload participants/faculty**: Use CSV with columns: `email,first_name,last_name`
3. **Add questions**: Create form fields for information collection
4. **Configure email templates**: Customize all email content
5. **Send attendance emails**: Trigger emails to selected recipients
6. **Monitor responses**: Track who confirmed, declined, or is pending
7. **Export data**: Download Excel reports

### Participant Flow

1. Receive attendance confirmation email
2. Click link to confirm or decline
3. If confirmed, complete the information form
4. Select hotel nights if needed
5. Upload any required files

### Automated Reminders

The system automatically sends:
- **Info reminders**: Weekly, up to 4 times for incomplete forms
- **Hotel reminders**: Weekly, up to 4 times for pending hotel status
- **Hotel cutoff**: After 4 hotel reminders, notifies no room will be booked

## File Structure

```
course-manager-Claude/
├── config/              # Django settings
├── courses/             # Main app (models, views, admin)
│   ├── management/      # Custom commands
│   └── utils/           # Email & export utilities
├── participants/        # Participant-facing views
├── templates/           # HTML templates
│   ├── dashboard/       # Admin templates
│   └── participant/     # Form templates
├── email_templates/     # Email HTML templates
├── static/              # CSS/JS files
├── requirements.txt
├── render.yaml          # Render deployment config
└── .env.example         # Environment template
```

## Management Commands

```bash
# Set up weekly reminder schedule
python manage.py setup_reminders

# Manually trigger reminder processing
python manage.py send_reminders
```

## License

Private - All rights reserved.
