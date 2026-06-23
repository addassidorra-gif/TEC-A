from __future__ import annotations

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from pilotage.models import Customer, CustomerOrder, EscalationHistory, Program, RMARecord
from users.models import User


class Command(BaseCommand):
    help = "Seed demo data for customer-order pilotage"

    def handle(self, *args, **options):
        manager, _ = User.objects.get_or_create(
            email="charge.affaires@enib.tn",
            defaults={
                "full_name": "Chargé Affaires Demo",
                "role": User.Role.RESPONSABLE,
                "approval_status": User.ApprovalStatus.ACCEPTED,
            },
        )
        if not manager.has_usable_password():
            manager.set_password("resp123")
            manager.save(update_fields=["password"])

        customer_a, _ = Customer.objects.get_or_create(code="AIR001", defaults={"name": "AeroOne"})
        customer_b, _ = Customer.objects.get_or_create(code="AIR002", defaults={"name": "SkyMotion"})

        program_a, _ = Program.objects.get_or_create(code="A320", customer=customer_a, defaults={"name": "Programme A320"})
        program_b, _ = Program.objects.get_or_create(code="B787", customer=customer_b, defaults={"name": "Programme B787"})

        today = timezone.localdate()
        orders_data = [
            ("CMD-001", customer_a, program_a, CustomerOrder.EscalationLevel.P1, -6, -2, None, CustomerOrder.DelayCause.PRODUCTION),
            ("CMD-002", customer_a, program_a, CustomerOrder.EscalationLevel.P2, 1, 5, None, CustomerOrder.DelayCause.SUPPLIER),
            ("CMD-003", customer_b, program_b, CustomerOrder.EscalationLevel.P3, -2, 0, -1, CustomerOrder.DelayCause.QUALITY),
            ("CMD-004", customer_b, program_b, CustomerOrder.EscalationLevel.P2, 4, 12, None, CustomerOrder.DelayCause.NONE),
        ]

        created = 0
        for number, customer, program, level, requested_shift, promised_shift, shipped_shift, cause in orders_data:
            shipped_date = today + timedelta(days=shipped_shift) if shipped_shift is not None else None
            order, order_created = CustomerOrder.objects.update_or_create(
                order_number=number,
                defaults={
                    "customer": customer,
                    "program": program,
                    "account_manager": manager,
                    "part_number": f"PART-{number}",
                    "quantity": 20,
                    "requested_date": today + timedelta(days=requested_shift),
                    "promised_date": today + timedelta(days=promised_shift),
                    "shipped_date": shipped_date,
                    "current_escalation": level,
                    "status": CustomerOrder.Status.IN_PROGRESS if shipped_date is None else CustomerOrder.Status.SHIPPED,
                    "delay_cause": cause,
                },
            )
            created += int(order_created)

            EscalationHistory.objects.update_or_create(
                order=order,
                week_start=today - timedelta(days=14),
                defaults={"level": CustomerOrder.EscalationLevel.P3},
            )
            EscalationHistory.objects.update_or_create(
                order=order,
                week_start=today - timedelta(days=7),
                defaults={"level": CustomerOrder.EscalationLevel.P2 if level != CustomerOrder.EscalationLevel.P1 else CustomerOrder.EscalationLevel.P1},
            )

        p1_order = CustomerOrder.objects.get(order_number="CMD-001")
        RMARecord.objects.update_or_create(
            reference="RMA-001",
            defaults={
                "order": p1_order,
                "status": RMARecord.Status.OPEN,
                "reason": "Non-conformité dimensionnelle",
            },
        )

        self.stdout.write(self.style.SUCCESS(f"Pilotage demo data ready ({created} orders created)."))
