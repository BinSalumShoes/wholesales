from rest_framework import serializers
from apps.expenses.models import Expense, ExpenseCategory


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = [
            "id",
            "business",
            "name",
            "description",
            "monthly_budget",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["business", "created_at"]


class ExpenseSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)
    approved_by_name = serializers.CharField(source="approved_by.full_name", read_only=True, default=None)

    class Meta:
        model = Expense
        fields = [
            "id",
            "business",
            "branch",
            "branch_name",
            "category",
            "category_name",
            "reference_number",
            "expense_date",
            "payee_name",
            "amount",
            "payment_method",
            "approval_status",
            "description",
            "receipt",
            "created_by",
            "created_by_name",
            "approved_by",
            "approved_by_name",
            "approved_at",
            "created_at",
        ]
        read_only_fields = [
            "business",
            "created_by",
            "approved_by",
            "approved_at",
            "created_at",
        ]
