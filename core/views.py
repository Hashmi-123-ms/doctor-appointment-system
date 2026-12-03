from datetime import date, datetime, timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (AvailabilityForm, DoctorCreateForm, DoctorProfileForm,
                    PatientSignUpForm, SpecializationForm)
from .models import Appointment, Availability, Doctor, Specialization, User

S = Appointment.Status


def role_required(check):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if not check(request.user):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


patient_required = role_required(lambda u: u.is_patient)
doctor_required = role_required(lambda u: u.is_doctor and hasattr(u, "doctor"))
admin_required = role_required(lambda u: u.is_admin_role)


# ---------- Public ----------

def home(request):
    return render(request, "core/home.html", {
        "specializations": Specialization.objects.annotate(n=Count("doctors")).filter(n__gt=0),
        "doctors": Doctor.objects.filter(is_active=True).select_related("user", "specialization")[:6],
        "stats": {
            "doctors": Doctor.objects.filter(is_active=True).count(),
            "specialities": Specialization.objects.count(),
            "appointments": Appointment.objects.count(),
        },
    })


def doctor_list(request):
    q = request.GET.get("q", "").strip()
    spec = request.GET.get("specialization", "")
    doctors = Doctor.objects.filter(is_active=True).select_related("user", "specialization")
    if q:
        doctors = doctors.filter(
            Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q)
            | Q(specialization__name__icontains=q)
        )
    if spec:
        doctors = doctors.filter(specialization_id=spec)
    return render(request, "core/doctor_list.html", {
        "doctors": doctors, "q": q, "spec": spec,
        "specializations": Specialization.objects.all(),
    })


def doctor_detail(request, pk):
    doctor = get_object_or_404(Doctor.objects.select_related("user", "specialization"), pk=pk, is_active=True)
    today = timezone.localdate()
    days = [today + timedelta(days=i) for i in range(14)]
    working = set(doctor.availability.values_list("weekday", flat=True))
    try:
        selected = date.fromisoformat(request.GET.get("date", ""))
    except ValueError:
        # open on the first day that still has free slots
        selected = next((d for d in days if d.weekday() in working and doctor.slots_for(d)), today)
    if not (today <= selected <= days[-1]):
        selected = today
    return render(request, "core/doctor_detail.html", {
        "doctor": doctor, "selected": selected, "slots": doctor.slots_for(selected),
        "days": [{"date": d, "works": d.weekday() in working} for d in days],
        "hours": weekly_hours(doctor),
    })


def weekly_hours(doctor):
    """[('Monday', '9:00 AM – 1:00 PM, 4:00 PM – 7:00 PM'), ...]"""
    fmt = lambda t: t.strftime("%I:%M %p").lstrip("0")
    rows = {}
    for b in doctor.availability.all():
        rows.setdefault(b.get_weekday_display(), []).append(f"{fmt(b.start_time)} – {fmt(b.end_time)}")
    return [(day, ", ".join(r)) for day, r in rows.items()]


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = PatientSignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome, {user.first_name}! Your account is ready.")
        return redirect(request.GET.get("next") or "doctor_list")
    return render(request, "core/signup.html", {"form": form})


@login_required
def dashboard(request):
    u = request.user
    if u.is_admin_role:
        return redirect("admin_dashboard")
    if u.is_doctor:
        return redirect("doctor_dashboard")
    return redirect("patient_dashboard")


# ---------- Patient ----------

@patient_required
@require_POST
def book(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk, is_active=True)
    try:
        d = date.fromisoformat(request.POST["date"])
        t = datetime.strptime(request.POST["time"], "%H:%M").time()
    except (KeyError, ValueError):
        messages.error(request, "Please choose a valid date and time.")
        return redirect("doctor_detail", pk=pk)

    try:
        with transaction.atomic():
            if t not in doctor.slots_for(d):
                raise IntegrityError
            Appointment.objects.create(
                patient=request.user, doctor=doctor, date=d, time=t,
                reason=request.POST.get("reason", "")[:255],
            )
    except IntegrityError:
        messages.error(request, "Sorry, that slot is no longer available. Please pick another.")
        return redirect(f"/doctors/{pk}/?date={d.isoformat()}")
    messages.success(request, f"Booked with {doctor} on {d:%d %b} at {t:%I:%M %p}. Awaiting confirmation.")
    return redirect("patient_dashboard")


@patient_required
def patient_dashboard(request):
    appts = request.user.appointments.select_related("doctor__user", "doctor__specialization")
    upcoming = [a for a in appts if a.is_upcoming]
    past = [a for a in appts.order_by("-date", "-time") if not a.is_upcoming]
    return render(request, "core/patient_dashboard.html", {"upcoming": upcoming, "past": past})


@patient_required
@require_POST
def cancel_appointment(request, pk):
    appt = get_object_or_404(Appointment, pk=pk, patient=request.user)
    if appt.is_upcoming:
        appt.status = S.CANCELLED
        appt.save()
        messages.info(request, "Appointment cancelled.")
    return redirect("patient_dashboard")


# ---------- Doctor ----------

@doctor_required
def doctor_dashboard(request):
    doctor = request.user.doctor
    today = timezone.localdate()
    tab = request.GET.get("tab", "upcoming")
    appts = doctor.appointments.select_related("patient")
    if tab == "today":
        appts = appts.filter(date=today).exclude(status=S.CANCELLED)
    elif tab == "past":
        appts = appts.filter(Q(date__lt=today) | Q(status__in=[S.COMPLETED, S.CANCELLED])).order_by("-date", "-time")
    else:
        appts = appts.filter(date__gte=today, status__in=[S.PENDING, S.CONFIRMED])
    base = doctor.appointments
    return render(request, "core/doctor_dashboard.html", {
        "doctor": doctor, "appointments": appts, "tab": tab,
        "stats": {
            "today": base.filter(date=today).exclude(status=S.CANCELLED).count(),
            "pending": base.filter(status=S.PENDING, date__gte=today).count(),
            "patients": base.values("patient").distinct().count(),
        },
    })


@doctor_required
@require_POST
def update_status(request, pk):
    appt = get_object_or_404(Appointment, pk=pk, doctor=request.user.doctor)
    new = request.POST.get("status")
    if new in S.values:
        appt.status = new
        appt.save()
        messages.success(request, f"Appointment marked {appt.get_status_display().lower()}.")
    return redirect(request.POST.get("next") or "doctor_dashboard")


@doctor_required
def doctor_schedule(request):
    doctor = request.user.doctor
    form = AvailabilityForm(request.POST or None)
    profile = DoctorProfileForm(request.POST or None, instance=doctor, prefix="p")
    if request.method == "POST":
        if "save_profile" in request.POST and profile.is_valid():
            profile.save()
            messages.success(request, "Profile updated.")
            return redirect("doctor_schedule")
        if "add_slot" in request.POST and form.is_valid():
            slot = form.save(commit=False)
            slot.doctor = doctor
            slot.save()
            messages.success(request, "Availability added.")
            return redirect("doctor_schedule")
    return render(request, "core/doctor_schedule.html", {
        "form": form, "profile": profile, "schedule": doctor.availability.all(),
    })


@doctor_required
@require_POST
def delete_slot(request, pk):
    get_object_or_404(Availability, pk=pk, doctor=request.user.doctor).delete()
    messages.info(request, "Availability removed.")
    return redirect("doctor_schedule")


# ---------- Admin ----------

@admin_required
def admin_dashboard(request):
    today = timezone.localdate()
    return render(request, "core/admin_dashboard.html", {
        "stats": {
            "doctors": Doctor.objects.count(),
            "patients": User.objects.filter(role=User.Role.PATIENT).count(),
            "appointments": Appointment.objects.count(),
            "today": Appointment.objects.filter(date=today).exclude(status=S.CANCELLED).count(),
        },
        "recent": Appointment.objects.select_related("patient", "doctor__user").order_by("-created_at")[:8],
    })


@admin_required
def admin_doctors(request):
    form = DoctorCreateForm(request.POST or None)
    spec_form = SpecializationForm(request.POST or None, prefix="s")
    if request.method == "POST":
        if "add_doctor" in request.POST and form.is_valid():
            doctor = form.save()
            messages.success(request, f"{doctor} added. They can log in as '{doctor.user.username}'.")
            return redirect("admin_doctors")
        if "add_spec" in request.POST and spec_form.is_valid():
            try:
                spec_form.save()
                messages.success(request, "Specialization added.")
            except IntegrityError:
                messages.error(request, "That specialization already exists.")
            return redirect("admin_doctors")
    return render(request, "core/admin_doctors.html", {
        "form": form, "spec_form": spec_form,
        "doctors": Doctor.objects.select_related("user", "specialization").annotate(n=Count("appointments")),
    })


@admin_required
@require_POST
def admin_toggle_doctor(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    doctor.is_active = not doctor.is_active
    doctor.save()
    messages.info(request, f"{doctor} is now {'active' if doctor.is_active else 'hidden'}.")
    return redirect("admin_doctors")


@admin_required
def admin_patients(request):
    q = request.GET.get("q", "").strip()
    patients = User.objects.filter(role=User.Role.PATIENT).annotate(n=Count("appointments"))
    if q:
        patients = patients.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q)
                                   | Q(username__icontains=q) | Q(email__icontains=q))
    return render(request, "core/admin_patients.html", {"patients": patients.order_by("-date_joined"), "q": q})


@admin_required
@require_POST
def admin_delete_patient(request, pk):
    get_object_or_404(User, pk=pk, role=User.Role.PATIENT).delete()
    messages.info(request, "Patient removed.")
    return redirect("admin_patients")


@admin_required
def admin_appointments(request):
    status = request.GET.get("status", "")
    appts = Appointment.objects.select_related("patient", "doctor__user").order_by("-date", "-time")
    if status in S.values:
        appts = appts.filter(status=status)
    return render(request, "core/admin_appointments.html", {
        "appointments": appts, "status": status, "statuses": S.choices,
    })


@admin_required
@require_POST
def admin_update_appointment(request, pk):
    appt = get_object_or_404(Appointment, pk=pk)
    new = request.POST.get("status")
    if new in S.values:
        appt.status = new
        appt.save()
        messages.success(request, "Booking updated.")
    return redirect(request.POST.get("next") or "admin_appointments")
