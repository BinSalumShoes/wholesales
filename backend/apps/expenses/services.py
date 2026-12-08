from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.expenses.models import Expense, ExpenseCategory

DEFAULT_EXPENSE_CATEGORIES = [
    ("Rent & Warehouse Lease", "Shop, office, and storage warehouse rent"),
    ("Salaries & Wages", "Staff salaries, allowances, and casual labor"),
    ("Transport & Logistics", "Delivery fuel, freight, haulage, and dispatch"),
    ("Utilities & Bills", "Electricity, water, internet, and phone bills"),
    ("Packaging & Supplies", "Cartons, bags, tapes, labels, and stationery"),
    ("Maintenance & Repairs", "Equipment, vehicle, building, and IT maintenance"),
    ("Marketing & Promotion", "Advertising, flyers, promotions, and customer outreach"),
    ("Licenses, Taxes & Fees", "Business permits, regulatory levies, and bank charges"),
    ("Insurance", "Stock, asset, vehicle, and liability insurance"),
    ("Security & Cleaning", "Guards, alarm monitoring, and sanitation"),
    ("Miscellaneous Expenses", "Other verified operational expenses"),
]


@transaction.atomic
def ensure_default_expense_categories(*, business) -> list[ExpenseCategory]:
    created_or_existing: list[ExpenseCategory] = []
    for name, description in DEFAULT_EXPENSE_CATEGORIES:
        obj, _ = ExpenseCategory.objects.get_or_create(
            business=business,
            name=name,
            defaults={"description": description, "is_active": True},
        )
        created_or_existing.append(obj)
    return created_or_existing


@transaction.atomic
def create_expense(*, business, validated_data: dict, user=None) -> Expense:
    ref = validated_data["reference_number"].strip()
    if Expense.objects.filter(business=business, reference_number=ref).exists():
        raise ValidationError(f"Expense reference '{ref}' already exists.")

    amount = Decimal(str(validated_data["amount"]))
    if amount <= Decimal("0.00"):
        raise ValidationError("Expense amount must be greater than zero.")

    status_val = validated_data.get("approval_status", Expense.ApprovalStatus.APPROVED)
    approved_by = user if status_val == Expense.ApprovalStatus.APPROVED else None
    approved_at = timezone.now() if status_val == Expense.ApprovalStatus.APPROVED else None

    return Expense.objects.create(
        business=business,
        branch=validated_data.get("branch") or getattr(user, "branch", None),
        category=validated_data["category"],
        reference_number=ref,
        expense_date=validated_data["expense_date"],
        payee_name=validated_data["payee_name"].strip(),
        amount=amount.quantize(Decimal("0.01")),
        payment_method=validated_data.get("payment_method", Expense.PaymentMethod.CASH),
        approval_status=status_val,
        description=(validated_data.get("description") or "").strip(),
        receipt=validated_data.get("receipt"),
        created_by=user,
        approved_by=approved_by,
        approved_at=approved_at,
    )


@transaction.atomic
def review_expense_approval(*, expense_id: int, business, decision: str, user=None) -> Expense:
    expense = Expense.objects.select_for_update().get(id=expense_id, business=business)
    if decision not in (Expense.ApprovalStatus.APPROVED, Expense.ApprovalStatus.REJECTED):
        raise ValidationError("Decision must be 'approved' or 'rejected'.")

    expense.approval_status = decision
    expense.approved_by = user
    expense.approved_at = timezone.now()
    expense.save(update_fields=["approval_status", "approved_by", "approved_at", "updated_at"])
    return expense
