from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from apps.core.models import Business, SystemSetting
from apps.expenses.models import Expense, ExpenseCategory
from apps.expenses.services import create_expense, ensure_default_expense_categories
from apps.inventory.models import Category, Product, StockMovement, Unit
from apps.inventory.services import record_stock_movement
from apps.purchases.models import Purchase
from apps.purchases.services import create_purchase_order, receive_purchase_goods
from apps.reports.services import build_profit_and_loss
from apps.sales.models import Sale
from apps.sales.services import create_sale_invoice, void_sale_invoice
from apps.security.models import AuditLog, RoleCode
from apps.security.services import ensure_role_permissions_seeded, write_audit_log

User = get_user_model()


class ErpAccountingAndStockTests(TestCase):
    def setUp(self):
        self.biz_a = Business.objects.create(name="BinSalum Wholesale Ltd", code="BSW-A")
        self.biz_b = Business.objects.create(name="Other Business Ltd", code="OTH-B")
        SystemSetting.objects.create(
            business=self.biz_a,
            currency="TZS",
            tax_enabled=False,
            allow_negative_stock=False,
        )
        self.user_a = User.objects.create_user(
            username="owner_a",
            email="owner_a@example.com",
            password="StrongPassword123!",
            full_name="Owner A",
            business=self.biz_a,
            role=RoleCode.BUSINESS_OWNER,
        )
        self.cat = Category.objects.create(business=self.biz_a, name="Grains")
        self.unit = Unit.objects.create(business=self.biz_a, name="Bag", short_name="bag")
        self.rice = Product.objects.create(
            business=self.biz_a,
            category=self.cat,
            unit=self.unit,
            product_code="PRD-RICE",
            name="Super Rice 25kg",
            sku="SKU-RICE-25",
            purchase_price=Decimal("40000.00"),
            wholesale_price=Decimal("48000.00"),
            retail_price=Decimal("52000.00"),
            weighted_avg_cost=Decimal("40000.0000"),
            current_stock=Decimal("0.00"),
            min_stock_level=Decimal("5.00"),
        )

    def test_purchase_receiving_updates_stock_and_wac(self):
        po = create_purchase_order(
            business=self.biz_a,
            user=self.user_a,
            validated_data={
                "reference_number": "PO-100",
                "supplier_name": "Kagera Mills",
                "purchase_date": timezone.localdate(),
                "payment_method": Purchase.PaymentMethod.CREDIT,
                "amount_paid": Decimal("200000.00"),
                "items": [
                    {
                        "product": self.rice,
                        "quantity_ordered": Decimal("10.00"),
                        "unit_cost": Decimal("40000.00"),
                    }
                ],
            },
        )
        self.rice.refresh_from_db()
        self.assertEqual(self.rice.current_stock, Decimal("0.00"))
        self.assertEqual(po.total_cost, Decimal("400000.00"))
        self.assertEqual(po.outstanding_balance, Decimal("200000.00"))

        receive_purchase_goods(
            purchase_id=po.id,
            business=self.biz_a,
            received_items=[],
            user=self.user_a,
        )
        self.rice.refresh_from_db()
        self.assertEqual(self.rice.current_stock, Decimal("10.00"))
        self.assertEqual(
            StockMovement.objects.filter(business=self.biz_a, product=self.rice).count(),
            1,
        )

    def test_sale_deducts_stock_and_void_restores_stock(self):
        record_stock_movement(
            business=self.biz_a,
            product_id=self.rice.id,
            movement_type=StockMovement.MovementType.OPENING_STOCK,
            quantity=Decimal("20.00"),
            reference_number="OPN-RICE",
            user=self.user_a,
            unit_cost=Decimal("40000.00"),
        )

        sale = create_sale_invoice(
            business=self.biz_a,
            user=self.user_a,
            validated_data={
                "invoice_number": "INV-200",
                "sale_date": timezone.localdate(),
                "customer_name": "Mtendeni Shop",
                "pricing_tier": Sale.PricingTier.WHOLESALE,
                "payment_method": Sale.PaymentMethod.CASH,
                "amount_paid": Decimal("150000.00"),
                "items": [
                    {
                        "product": self.rice,
                        "quantity": Decimal("5.00"),
                    }
                ],
            },
        )

        self.rice.refresh_from_db()
        self.assertEqual(self.rice.current_stock, Decimal("15.00"))
        self.assertEqual(sale.grand_total, Decimal("240000.00"))
        self.assertEqual(sale.outstanding_balance, Decimal("90000.00"))
        self.assertEqual(sale.status, Sale.Status.PARTIAL)

        void_sale_invoice(
            sale_id=sale.id,
            business=self.biz_a,
            reason="Customer cancelled order",
            user=self.user_a,
        )
        self.rice.refresh_from_db()
        self.assertEqual(self.rice.current_stock, Decimal("20.00"))

    def test_insufficient_stock_blocked_when_negative_stock_disabled(self):
        with self.assertRaises(ValidationError):
            create_sale_invoice(
                business=self.biz_a,
                user=self.user_a,
                validated_data={
                    "invoice_number": "INV-OVER",
                    "sale_date": timezone.localdate(),
                    "items": [{"product": self.rice, "quantity": Decimal("1.00")}],
                },
            )

    def test_pnl_calculation_and_audit_immutability(self):
        record_stock_movement(
            business=self.biz_a,
            product_id=self.rice.id,
            movement_type=StockMovement.MovementType.OPENING_STOCK,
            quantity=Decimal("10.00"),
            reference_number="OPN-PNL",
            user=self.user_a,
            unit_cost=Decimal("40000.00"),
        )
        create_sale_invoice(
            business=self.biz_a,
            user=self.user_a,
            validated_data={
                "invoice_number": "INV-PNL",
                "sale_date": timezone.localdate(),
                "pricing_tier": Sale.PricingTier.WHOLESALE,
                "amount_paid": Decimal("240000.00"),
                "items": [{"product": self.rice, "quantity": Decimal("5.00")}],
            },
        )
        ensure_default_expense_categories(business=self.biz_a)
        exp_cat = ExpenseCategory.objects.filter(business=self.biz_a).first()
        create_expense(
            business=self.biz_a,
            user=self.user_a,
            validated_data={
                "reference_number": "EXP-PNL",
                "category": exp_cat,
                "expense_date": timezone.localdate(),
                "payee_name": "Transport",
                "amount": Decimal("15000.00"),
                "approval_status": Expense.ApprovalStatus.APPROVED,
            },
        )

        today = timezone.localdate()
        pnl = build_profit_and_loss(business=self.biz_a, start_date=today, end_date=today)
        self.assertEqual(pnl["gross_revenue"], "240000.00")
        self.assertEqual(pnl["cost_of_goods_sold"], "200000.00")
        self.assertEqual(pnl["gross_profit"], "40000.00")
        self.assertEqual(pnl["operating_expenses"], "15000.00")
        self.assertEqual(pnl["net_profit"], "25000.00")

        ensure_role_permissions_seeded(business=self.biz_a)
        log = write_audit_log(
            business=self.biz_a,
            action="TEST_ACTION",
            resource_type="Sale",
            resource_id="INV-PNL",
            actor=self.user_a,
        )
        with self.assertRaises(PermissionError):
            log.delete()
        with self.assertRaises(PermissionError):
            log.action = "TAMPERED"
            log.save()
        self.assertEqual(AuditLog.objects.filter(business=self.biz_a).count(), 1)
