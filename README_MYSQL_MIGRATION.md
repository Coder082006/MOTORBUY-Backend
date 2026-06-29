# MySQL Migration Guide - Motorbuy CRM

## Prerequisites
- MySQL Server installed and running (version 8.0+ recommended)
- Python package `mysqlclient` installed

## Steps

### 1. Create the MySQL database
Log in to MySQL and run:

```sql
CREATE DATABASE motorbuy_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. Set up your `.env` file
Copy `.env.example` to `.env` and fill in your MySQL credentials. Leave `DB_PASSWORD` empty if your local MySQL root user has no password:

```bash
cp .env.example .env
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run migrations

```bash
python manage.py migrate
```

### 5. Create a superuser (admin)

```bash
python manage.py createsuperuser
```

### 6. Start the development server

```bash
python manage.py runserver
```

## Notes
- The M-Pesa STK push/callback (`/api/financing/mpesa/`) and all other existing
  endpoints remain unchanged - only the database engine is switching.
- utf8mb4 charset is required to support emoji and special characters in
  customer records and SMS campaign content.
- If you see `django.db.utils.OperationalError`, verify your DB_HOST, DB_PORT,
  and that the MySQL service is running.
