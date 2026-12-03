from datetime import datetime, timedelta

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Role(models.TextChoices):
        PATIENT = "patient", "Patient"
        DOCTOR = "doctor", "Doctor"
        ADMIN = "admin", "Admin"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.PATIENT)
    phone = models.CharField(max_length=20, blank=True)

    @property
    def is_patient(self):
        return self.role == self.Role.PATIENT

    @property
    def is_doctor(self):
        return self.role == self.Role.DOCTOR

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def __str__(self):
        return self.get_full_name() or self.username


class Specialization(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="doctor")
    specialization = models.ForeignKey(Specialization, on_delete=models.SET_NULL, null=True, related_name="doctors")
    qualification = models.CharField(max_length=120, blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    fee = models.PositiveIntegerField(default=500, help_text="Consultation fee in ₹")
    bio = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["user__first_name"]

    def __str__(self):
        return f"Dr. {self.user.get_full_name() or self.user.username}"

    @property
    def initials(self):
        name = self.user.get_full_name() or self.user.username
        return "".join(p[0] for p in name.split()[:2]).upper()

    def slots_for(self, date):
        """Free time slots for a date, based on weekly availability minus bookings."""
        taken = set(
            self.appointments.filter(date=date)
            .exclude(status=Appointment.Status.CANCELLED)
            .values_list("time", flat=True)
        )
        now = timezone.localtime()
        slots = []
        for block in self.availability.filter(weekday=date.weekday()):
            t = datetime.combine(date, block.start_time)
            end = datetime.combine(date, block.end_time)
            while t + timedelta(minutes=block.slot_minutes) <= end:
                is_past = date == now.date() and t.time() <= now.time()
                if t.time() not in taken and not is_past:
                    slots.append(t.time())
                t += timedelta(minutes=block.slot_minutes)
        return sorted(slots)


class Availability(models.Model):
    WEEKDAYS = [(0, "Monday"), (1, "Tuesday"), (2, "Wednesday"), (3, "Thursday"),
                (4, "Friday"), (5, "Saturday"), (6, "Sunday")]

    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="availability")
    weekday = models.IntegerField(choices=WEEKDAYS)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_minutes = models.PositiveIntegerField(default=30)

    class Meta:
        ordering = ["weekday", "start_time"]
        verbose_name_plural = "availability"

    def __str__(self):
        return f"{self.doctor} · {self.get_weekday_display()} {self.start_time:%H:%M}-{self.end_time:%H:%M}"


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="appointments")
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="appointments")
    date = models.DateField()
    time = models.TimeField()
    reason = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "time"]
        constraints = [
            # A doctor can't have two active bookings in the same slot.
            models.UniqueConstraint(
                fields=["doctor", "date", "time"],
                condition=~models.Q(status="cancelled"),
                name="unique_active_slot",
            )
        ]

    def __str__(self):
        return f"{self.patient} with {self.doctor} on {self.date} {self.time:%H:%M}"

    @property
    def is_upcoming(self):
        return self.date >= timezone.localdate() and self.status in (self.Status.PENDING, self.Status.CONFIRMED)
