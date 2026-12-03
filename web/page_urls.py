from django.urls import path

from . import views

app_name = "web"

urlpatterns = [
    path("", views.page_dashboard, name="index"),
    path("radio/", views.page_radio, name="radio"),
    path("hardware/", views.page_hardware, name="hardware"),
    path("logs/", views.page_logs, name="logs"),
    path("system/", views.page_system, name="system"),
    # Old links stay alive: they now render as sub-tabs of the tab that owns them.
    path("devices/", views.page_devices, name="devices"),
    path("simulation/", views.page_simulation, name="simulation"),
    path("tests/", views.page_tests, name="tests"),
]
