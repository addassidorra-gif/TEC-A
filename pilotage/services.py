from __future__ import annotations

from collections import Counter
from statistics import mean

from django.db.models import Prefetch

from .models import CustomerOrder, EscalationHistory, RMARecord


ESCALATION_POINTS = {
    CustomerOrder.EscalationLevel.P1: 5,
    CustomerOrder.EscalationLevel.P2: 3,
    CustomerOrder.EscalationLevel.P3: 1,
    CustomerOrder.EscalationLevel.NONE: 0,
}


def escalation_is_compliant(history: list[str]) -> bool:
    return all(not (previous == CustomerOrder.EscalationLevel.P3 and current == CustomerOrder.EscalationLevel.P1) for previous, current in zip(history, history[1:]))


def calculate_order_risk(order: CustomerOrder) -> int:
    score = ESCALATION_POINTS.get(order.current_escalation, 0)
    if order.delay_days > 0:
        score += 3
    if any(rma.is_open for rma in getattr(order, "prefetched_rmas", order.rmas.all())):
        score += 2
    if order.collab_days > 7:
        score += 2
    return score


def build_orders_queryset(base_queryset=None):
    queryset = base_queryset if base_queryset is not None else CustomerOrder.objects.all()
    return queryset.select_related("customer", "program", "account_manager").prefetch_related(
        Prefetch("rmas", queryset=RMARecord.objects.all(), to_attr="prefetched_rmas"),
        Prefetch("escalation_history", queryset=EscalationHistory.objects.order_by("week_start"), to_attr="prefetched_escalations"),
    )


def compute_dashboard_metrics(orders: list[CustomerOrder]) -> dict[str, object]:
    shipped = [order for order in orders if order.shipped_date]
    shipped_on_time = [order for order in shipped if order.shipped_date and order.shipped_date <= order.requested_date]
    delay_values = [order.delay_days for order in orders]
    collab_values = [order.collab_days for order in orders]

    escalation_levels = Counter(order.current_escalation for order in orders)
    open_rmas = sum(1 for order in orders for rma in order.prefetched_rmas if rma.is_open)

    compliance_results: list[bool] = []
    for order in orders:
        levels = [item.level for item in order.prefetched_escalations]
        if len(levels) >= 2:
            compliance_results.append(escalation_is_compliant(levels))

    delayed_orders = [order for order in orders if order.delay_days > 0]
    cause_counts = Counter(order.delay_cause for order in delayed_orders if order.delay_cause != CustomerOrder.DelayCause.NONE)

    return {
        "otd": round((len(shipped_on_time) / len(shipped) * 100) if shipped else 0, 1),
        "irm": round(mean(delay_values), 1) if delay_values else 0,
        "collab": round(mean(collab_values), 1) if collab_values else 0,
        "open_rma_count": open_rmas,
        "escal_counts": {
            "P1": escalation_levels.get(CustomerOrder.EscalationLevel.P1, 0),
            "P2": escalation_levels.get(CustomerOrder.EscalationLevel.P2, 0),
            "P3": escalation_levels.get(CustomerOrder.EscalationLevel.P3, 0),
        },
        "escal_compliance": round((sum(compliance_results) / len(compliance_results) * 100), 1) if compliance_results else 100.0,
        "late_orders": len(delayed_orders),
        "risk_orders": sum(1 for order in orders if order.is_at_risk),
        "delay_causes": {
            "production": cause_counts.get(CustomerOrder.DelayCause.PRODUCTION, 0),
            "qualite": cause_counts.get(CustomerOrder.DelayCause.QUALITY, 0),
            "fournisseur": cause_counts.get(CustomerOrder.DelayCause.SUPPLIER, 0),
            "transport": cause_counts.get(CustomerOrder.DelayCause.TRANSPORT, 0),
            "client": cause_counts.get(CustomerOrder.DelayCause.CUSTOMER, 0),
        },
    }


def with_risk_scores(orders: list[CustomerOrder]) -> list[CustomerOrder]:
    for order in orders:
        order.risk_score = calculate_order_risk(order)
    return sorted(orders, key=lambda item: (-item.risk_score, item.requested_date, item.order_number))
