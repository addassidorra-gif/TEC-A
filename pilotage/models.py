from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone


class Customer(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=255)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Program(models.Model):
    code = models.CharField(max_length=30)
    name = models.CharField(max_length=255)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="programs")

    class Meta:
        ordering = ["name"]
        unique_together = [("code", "customer")]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class CustomerOrder(models.Model):
    class EscalationLevel(models.TextChoices):
        P1 = "P1", "P1 - Urgence critique"
        P2 = "P2", "P2 - Priorité élevée"
        P3 = "P3", "P3 - Surveillance"
        NONE = "NONE", "Aucune"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Ouverte"
        IN_PROGRESS = "IN_PROGRESS", "En cours"
        SHIPPED = "SHIPPED", "Expédiée"
        CLOSED = "CLOSED", "Clôturée"

    class DelayCause(models.TextChoices):
        NONE = "NONE", "Aucune"
        PRODUCTION = "PRODUCTION", "Retard production"
        QUALITY = "QUALITY", "Retard qualité"
        SUPPLIER = "SUPPLIER", "Retard fournisseur"
        TRANSPORT = "TRANSPORT", "Retard transport"
        CUSTOMER = "CUSTOMER", "Retard lié au client"

    order_number = models.CharField(max_length=50, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="orders")
    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="orders", null=True, blank=True)
    account_manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="managed_orders",
    )
    part_number = models.CharField(max_length=120)
    quantity = models.PositiveIntegerField(default=1)
    requested_date = models.DateField()
    promised_date = models.DateField()
    shipped_date = models.DateField(null=True, blank=True)
    current_escalation = models.CharField(
        max_length=10,
        choices=EscalationLevel.choices,
        default=EscalationLevel.P3,
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    delay_cause = models.CharField(max_length=20, choices=DelayCause.choices, default=DelayCause.NONE)
    collab_days = models.IntegerField(default=0)
    risk_score = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-risk_score", "requested_date", "order_number"]
        indexes = [
            models.Index(fields=["customer"], name="pilot_order_customer_idx"),
            models.Index(fields=["program"], name="pilot_order_program_idx"),
            models.Index(fields=["account_manager"], name="pilot_order_manager_idx"),
            models.Index(fields=["current_escalation"], name="pilot_order_escal_idx"),
            models.Index(fields=["requested_date"], name="pilot_order_req_idx"),
        ]

    def __str__(self) -> str:
        return self.order_number

    @property
    def delay_days(self) -> int:
        if self.shipped_date:
            delta = (self.shipped_date - self.requested_date).days
            return max(delta, 0)
        if self.requested_date < timezone.localdate() and self.status != self.Status.CLOSED:
            return (timezone.localdate() - self.requested_date).days
        return 0

    @property
    def is_late(self) -> bool:
        return self.delay_days > 0

    @property
    def is_at_risk(self) -> bool:
        if self.current_escalation == self.EscalationLevel.P1:
            return True
        remaining_days = (self.requested_date - timezone.localdate()).days
        return self.status in {self.Status.OPEN, self.Status.IN_PROGRESS} and remaining_days <= 3

    def save(self, *args, **kwargs):
        self.collab_days = (self.promised_date - self.requested_date).days
        super().save(*args, **kwargs)


class EscalationHistory(models.Model):
    order = models.ForeignKey(CustomerOrder, on_delete=models.CASCADE, related_name="escalation_history")
    week_start = models.DateField()
    level = models.CharField(max_length=10, choices=CustomerOrder.EscalationLevel.choices)

    class Meta:
        ordering = ["week_start"]
        unique_together = [("order", "week_start")]

    def __str__(self) -> str:
        return f"{self.order.order_number} - {self.week_start} - {self.level}"


class RMARecord(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Ouverte"
        CLOSED = "CLOSED", "Clôturée"

    order = models.ForeignKey(CustomerOrder, on_delete=models.CASCADE, related_name="rmas")
    reference = models.CharField(max_length=50, unique=True)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    opened_at = models.DateField(default=timezone.localdate)
    closed_at = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-opened_at", "reference"]
        indexes = [models.Index(fields=["status"], name="pilot_rma_status_idx")]

    def __str__(self) -> str:
        return self.reference

    @property
    def is_open(self) -> bool:
        return self.status == self.Status.OPEN and self.closed_at is None
