from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "MediBook Admin"
admin.site.site_title = "MediBook"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
]
