from __future__ import annotations

from datetime import datetime

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from users.mixins import RoleRequiredMixin
from users.models import User

from .models import Customer, CustomerOrder, Program
from .services import build_orders_queryset, compute_dashboard_metrics, with_risk_scores


class PilotageRoleMixin(RoleRequiredMixin):
    allowed_roles = [User.Role.ADMIN, User.Role.RESPONSABLE]


class ExecutiveDashboardView(PilotageRoleMixin, LoginRequiredMixin, TemplateView):
    template_name = "pilotage/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        orders = with_risk_scores(list(build_orders_queryset()))
        metrics = compute_dashboard_metrics(orders)
        context.update(metrics)
        context["top_critical_orders"] = orders[:10]
        return context


class CriticalOrderCenterView(PilotageRoleMixin, LoginRequiredMixin, TemplateView):
    template_name = "pilotage/critical_orders.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        queryset = build_orders_queryset()

        customer_id = self.request.GET.get("customer", "").strip()
        program_id = self.request.GET.get("program", "").strip()
        manager_id = self.request.GET.get("manager", "").strip()
        period_start = self.request.GET.get("period_start", "").strip()
        period_end = self.request.GET.get("period_end", "").strip()

        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)
        if program_id:
            queryset = queryset.filter(program_id=program_id)
        if manager_id:
            queryset = queryset.filter(account_manager_id=manager_id)
        parsed_start = _parse_iso_date(period_start) if period_start else None
        parsed_end = _parse_iso_date(period_end) if period_end else None

        if parsed_start:
            queryset = queryset.filter(requested_date__gte=parsed_start)
        if parsed_end:
            queryset = queryset.filter(requested_date__lte=parsed_end)

        orders = with_risk_scores(list(queryset))

        context["orders"] = orders
        context["customers"] = Customer.objects.order_by("name")
        context["programs"] = Program.objects.order_by("name")
        context["managers"] = User.objects.filter(role=User.Role.RESPONSABLE).order_by("full_name")
        context["filters"] = {
            "customer": customer_id,
            "program": program_id,
            "manager": manager_id,
            "period_start": period_start,
            "period_end": period_end,
        }
        context["alert_orders"] = [
            order
            for order in orders
            if order.current_escalation == CustomerOrder.EscalationLevel.P1
            or order.is_late
            or order.is_at_risk
            or any(rma.is_open for rma in order.prefetched_rmas)
        ]
        return context


def _parse_iso_date(raw_value: str):
    try:
        return datetime.strptime(raw_value, "%Y-%m-%d").date()
    except ValueError:
        return None
