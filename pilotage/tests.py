from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from users.models import User

from .models import Customer, CustomerOrder, EscalationHistory
from .services import calculate_order_risk, escalation_is_compliant


class PilotageServiceTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user(
            email="manager@test.com",
            full_name="Manager",
            role=User.Role.RESPONSABLE,
        )
        self.customer = Customer.objects.create(code="C1", name="Client 1")

    def test_escalation_compliance_rejects_direct_p3_to_p1(self):
        self.assertFalse(escalation_is_compliant(["P3", "P1"]))

    def test_escalation_compliance_accepts_progressive_path(self):
        self.assertTrue(escalation_is_compliant(["P3", "P2", "P1"]))

    def test_risk_score_applies_requested_rules(self):
        order = CustomerOrder.objects.create(
            order_number="ORD-1",
            customer=self.customer,
            account_manager=self.manager,
            part_number="PART-001",
            quantity=10,
            requested_date=timezone.localdate() - timedelta(days=3),
            promised_date=timezone.localdate() + timedelta(days=9),
            current_escalation=CustomerOrder.EscalationLevel.P1,
            delay_cause=CustomerOrder.DelayCause.PRODUCTION,
        )

        # P1(5) + retard(3) + collab>7(2) = 10
        self.assertEqual(calculate_order_risk(order), 10)

    def test_collab_days_is_saved_from_dates(self):
        order = CustomerOrder.objects.create(
            order_number="ORD-2",
            customer=self.customer,
            account_manager=self.manager,
            part_number="PART-002",
            quantity=2,
            requested_date=timezone.localdate(),
            promised_date=timezone.localdate() + timedelta(days=5),
        )
        self.assertEqual(order.collab_days, 5)


class PilotageModelHistoryTests(TestCase):
    def setUp(self):
        manager = User.objects.create_user(
            email="manager2@test.com",
            full_name="Manager 2",
            role=User.Role.RESPONSABLE,
        )
        customer = Customer.objects.create(code="C2", name="Client 2")
        self.order = CustomerOrder.objects.create(
            order_number="ORD-3",
            customer=customer,
            account_manager=manager,
            part_number="PART-003",
            quantity=5,
            requested_date=timezone.localdate(),
            promised_date=timezone.localdate() + timedelta(days=2),
        )

    def test_escalation_history_ordering(self):
        EscalationHistory.objects.create(
            order=self.order,
            week_start=timezone.localdate(),
            level=CustomerOrder.EscalationLevel.P2,
        )
        EscalationHistory.objects.create(
            order=self.order,
            week_start=timezone.localdate() - timedelta(days=7),
            level=CustomerOrder.EscalationLevel.P3,
        )

        ordered_levels = list(self.order.escalation_history.values_list("level", flat=True))
        self.assertEqual(ordered_levels, [CustomerOrder.EscalationLevel.P3, CustomerOrder.EscalationLevel.P2])
