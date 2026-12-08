from rest_framework import serializers
from apps.core.models import Branch, SystemSetting, Warehouse


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = [
            "id",
            "business",
            "name",
            "code",
            "phone",
            "email",
            "address",
            "region",
            "is_main",
            "is_active",
        ]
        read_only_fields = ["business"]


class WarehouseSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)

    class Meta:
        model = Warehouse
        fields = [
            "id",
            "business",
            "branch",
            "branch_name",
            "name",
            "code",
            "location",
            "is_active",
        ]
        read_only_fields = ["business"]


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = [
            "currency_code",
            "currency_symbol",
            "timezone",
            "tax_enabled",
            "tax_name",
            "default_tax_rate",
            "invoice_prefix",
            "purchase_prefix",
            "invoice_footer_note",
            "low_stock_alert_enabled",
            "expiry_alert_days",
            "allow_negative_stock",
        ]
