from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.expenses.models import Expense, ExpenseCategory
from apps.expenses.serializers import ExpenseCategorySerializer, ExpenseSerializer
from apps.expenses.services import (
    create_expense,
    ensure_default_expense_categories,
    review_expense_approval,
)


class ExpenseCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseCategorySerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["name", "description"]
    filterset_fields = ["is_active"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return ExpenseCategory.objects.none()
        qs = ExpenseCategory.objects.filter(business=business)
        if not qs.exists():
            ensure_default_expense_categories(business=business)
            qs = ExpenseCategory.objects.filter(business=business)
        return qs

    def perform_create(self, serializer):
        serializer.save(business=getattr(self.request.user, "business", None))

    @action(detail=False, methods=["post"], url_path="seed-defaults")
    def seed_defaults(self, request):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "No business linked."}, status=status.HTTP_400_BAD_REQUEST)
        cats = ensure_default_expense_categories(business=business)
        return Response(ExpenseCategorySerializer(cats, many=True).data, status=status.HTTP_200_OK)


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["reference_number", "payee_name", "description", "category__name"]
    filterset_fields = ["branch", "category", "payment_method", "approval_status", "expense_date"]
    ordering_fields = ["expense_date", "amount", "created_at"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return Expense.objects.none()
        return Expense.objects.filter(business=business).select_related(
            "branch", "category", "created_by", "approved_by"
        )

    def create(self, request, *args, **kwargs):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "User is not linked to a business."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            expense = create_expense(
                business=business,
                validated_data=serializer.validated_data,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})

        return Response(self.get_serializer(expense).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="review")
    def review(self, request, pk=None):
        business = getattr(request.user, "business", None)
        expense = self.get_object()
        decision = (request.data.get("decision") or "").strip().lower()
        try:
            updated = review_expense_approval(
                expense_id=expense.id,
                business=business,
                decision=decision,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})
        return Response(self.get_serializer(updated).data, status=status.HTTP_200_OK)


class ExpenseSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "No business linked."}, status=status.HTTP_400_BAD_REQUEST)

        zero = Decimal("0.00")
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)

        approved_qs = Expense.objects.filter(
            business=business, approval_status=Expense.ApprovalStatus.APPROVED
        )
        today_total = approved_qs.filter(expense_date=today).aggregate(
            s=Coalesce(Sum("amount"), zero)
        )["s"]
        week_total = approved_qs.filter(expense_date__gte=week_start).aggregate(
            s=Coalesce(Sum("amount"), zero)
        )["s"]
        month_total = approved_qs.filter(expense_date__gte=month_start).aggregate(
            s=Coalesce(Sum("amount"), zero)
        )["s"]
        pending_count = Expense.objects.filter(
            business=business, approval_status=Expense.ApprovalStatus.PENDING
        ).count()

        return Response({
            "today_expenses": f"{today_total:.2f}",
            "week_expenses": f"{week_total:.2f}",
            "month_expenses": f"{month_total:.2f}",
            "pending_approvals": pending_count,
        })
