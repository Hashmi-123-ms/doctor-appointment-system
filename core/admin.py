from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Appointment, Availability, Doctor, Specialization, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "first_name", "last_name", "email", "role", "is_active")
    list_filter = ("role", "is_active")
    fieldsets = UserAdmin.fieldsets + (("Role", {"fields": ("role", "phone")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Role", {"fields": ("role", "phone")}),)


class AvailabilityInline(admin.TabularInline):
    model = Availability
    extra = 1


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("__str__", "specialization", "experience_years", "fee", "is_active")
    list_filter = ("specialization", "is_active")
    inlines = [AvailabilityInline]


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "date", "time", "status")
    list_filter = ("status", "doctor", "date")
    list_editable = ("status",)


admin.site.register(Specialization)
