"""Load demo data. Safe to run many times: `python manage.py seed`"""
import os
from datetime import time

from django.core.management.base import BaseCommand

from core.models import Availability, Doctor, Specialization, User

DOCTORS = [
    ("anita", "Anita", "Menon", "Cardiology", "MBBS, MD, DM (Cardio)", 14, 800,
     "Interventional cardiologist focused on preventive heart care."),
    ("rahul", "Rahul", "Nair", "Dermatology", "MBBS, MD (Derm)", 8, 600,
     "Treats acne, eczema, hair loss and cosmetic skin concerns."),
    ("fatima", "Fatima", "Rasheed", "Paediatrics", "MBBS, DCH", 11, 500,
     "Gentle care for newborns, children and teens."),
    ("arjun", "Arjun", "Pillai", "Orthopaedics", "MBBS, MS (Ortho)", 16, 900,
     "Sports injuries, joint pain and spine care."),
    ("meera", "Meera", "Thomas", "General Medicine", "MBBS, MD", 6, 400,
     "Your first stop for fever, infections and routine check-ups."),
    ("sameer", "Sameer", "Khan", "ENT", "MBBS, MS (ENT)", 9, 550,
     "Ear, nose and throat specialist; sinus and hearing care."),
]


class Command(BaseCommand):
    help = "Create demo specialities, doctors (password: doctor123) and an admin account."

    def handle(self, *args, **opts):
        admin_user = os.environ.get("ADMIN_USERNAME", "admin")
        admin_pass = os.environ.get("ADMIN_PASSWORD", "admin123")
        if not User.objects.filter(username=admin_user).exists():
            User.objects.create_superuser(admin_user, "", admin_pass, role=User.Role.ADMIN, first_name="Admin")
            self.stdout.write(f"Admin created: {admin_user}")

        for username, first, last, spec, qual, exp, fee, bio in DOCTORS:
            if User.objects.filter(username=username).exists():
                continue
            s, _ = Specialization.objects.get_or_create(name=spec)
            u = User.objects.create_user(username, f"{username}@medibook.test", "doctor123",
                                         first_name=first, last_name=last, role=User.Role.DOCTOR)
            d = Doctor.objects.create(user=u, specialization=s, qualification=qual,
                                      experience_years=exp, fee=fee, bio=bio)
            for day in range(6):  # Mon–Sat
                Availability.objects.create(doctor=d, weekday=day, start_time=time(9), end_time=time(13))
                if day < 5:
                    Availability.objects.create(doctor=d, weekday=day, start_time=time(16), end_time=time(19))
        self.stdout.write(self.style.SUCCESS("Demo data ready."))
