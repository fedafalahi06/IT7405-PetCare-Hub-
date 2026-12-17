# PetCare Hub — Veterinary · Grooming · Pet Shop

IT7405 Web Development with Non-Relational Databases — Individual Project.
Django 5.2 + MongoDB (django-mongodb-backend) + Bootstrap 5.3.

## Quick start
```bash
python -m venv venv
venv\Scripts\activate            # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```
Open http://127.0.0.1:8000 — staff: `admin / Admin@12345`, customer: `sara / Sara@12345`.

MongoDB must be running on `mongodb://localhost:27017/`, or set `MONGODB_URI` to an Atlas connection string.

Task 2 demo (CRUD, indexes, explain): `python mongodb_scripts/task2_mongodb_demo.py`

Full instructions: **README.docx**.
