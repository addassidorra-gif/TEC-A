from django.urls import path

from .views import CriticalOrderCenterView, ExecutiveDashboardView


app_name = "pilotage"

urlpatterns = [
    path("pilotage/dashboard/", ExecutiveDashboardView.as_view(), name="dashboard"),
    path("pilotage/commandes-critiques/", CriticalOrderCenterView.as_view(), name="critical_orders"),
]
