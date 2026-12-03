from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("doctors/", views.doctor_list, name="doctor_list"),
    path("doctors/<int:pk>/", views.doctor_detail, name="doctor_detail"),
    path("doctors/<int:pk>/book/", views.book, name="book"),

    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(template_name="core/login.html",
                                                redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),

    path("my/appointments/", views.patient_dashboard, name="patient_dashboard"),
    path("my/appointments/<int:pk>/cancel/", views.cancel_appointment, name="cancel_appointment"),

    path("doctor/", views.doctor_dashboard, name="doctor_dashboard"),
    path("doctor/schedule/", views.doctor_schedule, name="doctor_schedule"),
    path("doctor/schedule/<int:pk>/delete/", views.delete_slot, name="delete_slot"),
    path("doctor/appointments/<int:pk>/status/", views.update_status, name="update_status"),

    path("manage/", views.admin_dashboard, name="admin_dashboard"),
    path("manage/doctors/", views.admin_doctors, name="admin_doctors"),
    path("manage/doctors/<int:pk>/toggle/", views.admin_toggle_doctor, name="admin_toggle_doctor"),
    path("manage/patients/", views.admin_patients, name="admin_patients"),
    path("manage/patients/<int:pk>/delete/", views.admin_delete_patient, name="admin_delete_patient"),
    path("manage/appointments/", views.admin_appointments, name="admin_appointments"),
    path("manage/appointments/<int:pk>/", views.admin_update_appointment, name="admin_update_appointment"),
]
