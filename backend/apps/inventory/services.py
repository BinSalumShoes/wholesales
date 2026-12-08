from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from apps.core.models import SystemSetting
from apps.inventory.models import Product, StockAdjustment, StockMovement, StockTransfer


def _allow_negative_stock(business) -> bool:
    setting = SystemSetting.objects.filter(business=business).first()
    return bool(setting and setting.allow_negative_stock)


@transaction.atomic
def record_stock_movement(
    *,
    business,
    product_id: int,
    movement_type: str,
    quantity: Decimal,
    reference_number: str,
    user=None,
    warehouse=None,
    unit_cost: Decimal | None = None,
    reason: str = "",
) -> StockMovement:
    """
    Atomically locks the product row, updates stock balance & weighted average cost (for inbound stock),
    and inserts an immutable StockMovement ledger entry.
    """
    qty = Decimal(str(quantity))
    if qty <= Decimal("0.00"):
        raise ValidationError("Movement quantity must be greater than zero.")

    product = Product.objects.select_for_update().get(id=product_id, business=business)
    prev_balance = product.current_stock
    prev_cost = product.weighted_avg_cost

    inbound_types = {
        StockMovement.MovementType.OPENING_STOCK,
        StockMovement.MovementType.PURCHASE_IN,
        StockMovement.MovementType.SALE_RETURN_IN,
        StockMovement.MovementType.ADJUSTMENT_IN,
        StockMovement.MovementType.TRANSFER_IN,
    }

    is_in = movement_type in inbound_types
    qty_in = qty if is_in else Decimal("0.00")
    qty_out = Decimal("0.00") if is_in else qty

    new_balance = prev_balance + qty_in - qty_out
    if new_balance < Decimal("0.00") and not _allow_negative_stock(business):
        raise ValidationError(
            f"Insufficient stock for {product.name} ({product.sku}). Available: {prev_balance}, requested: {qty_out}."
        )

    applied_cost = Decimal(str(unit_cost)) if unit_cost is not None else (
        product.purchase_price if product.purchase_price > Decimal("0.00") else prev_cost
    )

    if is_in and applied_cost > Decimal("0.00"):
        prev_qty_positive = max(prev_balance, Decimal("0.00"))
        total_val = (prev_qty_positive * prev_cost) + (qty_in * applied_cost)
        denom = prev_qty_positive + qty_in
        if denom > Decimal("0.00"):
            product.weighted_avg_cost = (total_val / denom).quantize(Decimal("0.0001"))

    product.current_stock = new_balance
    product.save(update_fields=["current_stock", "weighted_avg_cost", "updated_at"])

    return StockMovement.objects.create(
        business=business,
        product=product,
        warehouse=warehouse,
        movement_type=movement_type,
        quantity_in=qty_in,
        quantity_out=qty_out,
        previous_balance=prev_balance,
        new_balance=new_balance,
        unit_cost=applied_cost,
        reference_number=reference_number,
        reason=reason,
        created_by=user,
    )


@transaction.atomic
def create_stock_adjustment(*, business, validated_data: dict, user=None) -> StockAdjustment:
    adj_type = validated_data["adjustment_type"]
    qty = validated_data["quantity"]
    product = validated_data["product"]
    warehouse = validated_data.get("warehouse")
    ref = validated_data["reference_number"].strip()
    reason = validated_data["reason"].strip()

    movement_type = (
        StockMovement.MovementType.ADJUSTMENT_IN
        if adj_type == StockAdjustment.AdjustmentType.INCREASE
        else StockMovement.MovementType.ADJUSTMENT_OUT
    )

    record_stock_movement(
        business=business,
        product_id=product.id,
        movement_type=movement_type,
        quantity=qty,
        reference_number=ref,
        user=user,
        warehouse=warehouse,
        unit_cost=product.weighted_avg_cost,
        reason=f"[{adj_type.upper()}] {reason}",
    )

    return StockAdjustment.objects.create(
        business=business,
        product=product,
        warehouse=warehouse,
        adjustment_type=adj_type,
        quantity=qty,
        reference_number=ref,
        reason=reason,
        created_by=user,
    )


@transaction.atomic
def create_stock_transfer(*, business, validated_data: dict, user=None) -> StockTransfer:
    src_wh = validated_data["source_warehouse"]
    dst_wh = validated_data["destination_warehouse"]
    if src_wh.id == dst_wh.id:
        raise ValidationError("Source warehouse and destination warehouse must be different.")

    product = validated_data["product"]
    qty = validated_data["quantity"]
    ref = validated_data["reference_number"].strip()
    notes = validated_data.get("notes", "").strip()

    # Deduct from source warehouse & record TRANSFER_OUT
    record_stock_movement(
        business=business,
        product_id=product.id,
        movement_type=StockMovement.MovementType.TRANSFER_OUT,
        quantity=qty,
        reference_number=ref,
        user=user,
        warehouse=src_wh,
        unit_cost=product.weighted_avg_cost,
        reason=notes or f"Transfer out from {src_wh.name} to {dst_wh.name}",
    )

    # Restore balance & record TRANSFER_IN at destination warehouse
    record_stock_movement(
        business=business,
        product_id=product.id,
        movement_type=StockMovement.MovementType.TRANSFER_IN,
        quantity=qty,
        reference_number=ref,
        user=user,
        warehouse=dst_wh,
        unit_cost=product.weighted_avg_cost,
        reason=notes or f"Transfer in to {dst_wh.name} from {src_wh.name}",
    )

    return StockTransfer.objects.create(
        business=business,
        product=product,
        source_branch=validated_data.get("source_branch") or src_wh.branch,
        destination_branch=validated_data.get("destination_branch") or dst_wh.branch,
        source_warehouse=src_wh,
        destination_warehouse=dst_wh,
        quantity=qty,
        reference_number=ref,
        notes=notes,
        created_by=user,
    )
