from django.contrib import admin

from .models import Customer, CustomerOrder, EscalationHistory, Program, RMARecord


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "customer")
    list_filter = ("customer",)
    search_fields = ("code", "name")


class EscalationHistoryInline(admin.TabularInline):
    model = EscalationHistory
    extra = 0


class RMARecordInline(admin.TabularInline):
    model = RMARecord
    extra = 0


@admin.register(CustomerOrder)
class CustomerOrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "customer",
        "program",
        "account_manager",
        "current_escalation",
        "status",
        "requested_date",
        "promised_date",
        "risk_score",
    )
    list_filter = ("customer", "program", "account_manager", "current_escalation", "status")
    search_fields = ("order_number", "part_number")
    inlines = [EscalationHistoryInline, RMARecordInline]


@admin.register(RMARecord)
class RMARecordAdmin(admin.ModelAdmin):
    list_display = ("reference", "order", "status", "opened_at", "closed_at")
    list_filter = ("status",)
    search_fields = ("reference", "order__order_number")
