from decimal import Decimal
from django.core.management.base import BaseCommand

from coupons.models import Coupon


SAMPLE_COUPONS = [
    {
        "code": "WELCOME50",
        "title": "50% Off Up to ₹100",
        "description": "Valid on orders above ₹199 across all Zestora partner restaurants.",
        "discount_type": Coupon.DiscountType.PERCENTAGE,
        "discount_value": Decimal("50.00"),
        "max_discount_amount": Decimal("100.00"),
        "min_order_amount": Decimal("199.00"),
    },
    {
        "code": "ZESTORA75",
        "title": "Flat ₹75 Off",
        "description": "Flat ₹75 instant savings on orders of ₹349 or more.",
        "discount_type": Coupon.DiscountType.FIXED,
        "discount_value": Decimal("75.00"),
        "max_discount_amount": None,
        "min_order_amount": Decimal("349.00"),
    },
    {
        "code": "FEAST20",
        "title": "20% Off Party Orders",
        "description": "Save 20% up to ₹150 on orders above ₹499.",
        "discount_type": Coupon.DiscountType.PERCENTAGE,
        "discount_value": Decimal("20.00"),
        "max_discount_amount": Decimal("150.00"),
        "min_order_amount": Decimal("499.00"),
    },
]


class Command(BaseCommand):
    help = "Seed active sample coupons into PostgreSQL idempotently."

    def handle(self, *args, **options):
        created_count = 0
        for item in SAMPLE_COUPONS:
            _, created = Coupon.objects.get_or_create(
                code=item["code"],
                defaults={**item, "is_active": True},
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Coupons ready: {created_count} created (Total active: {Coupon.objects.filter(is_active=True).count()})."
            )
        )
