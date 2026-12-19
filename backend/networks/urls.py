from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("networks/create/", views.create_network, name="network-create"),
    path("networks/<int:network_id>/", views.network_detail, name="network-detail"),
    path("devices/<int:device_id>/simulate/", views.simulate, name="simulate"),
    path("alerts/<int:alert_id>/close/", views.close_alert, name="close-alert"),
]
