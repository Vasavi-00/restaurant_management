from datetime import time
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw

from restaurants.models import Restaurant


User = get_user_model()


SAMPLE_RESTAURANTS = [
    {
        "slug": "saffron-and-hearth-indiranagar",
        "name": "Saffron & Hearth",
        "tagline": "Royal Dum Biryani & Charcoal Kebabs",
        "description": (
            "Slow-cooked Awadhi dum biryanis, smoky tandoori starters, and rich "
            "north Indian gravies prepared fresh to order."
        ),
        "cuisine_types": "North Indian, Biryani, Mughlai, Kebabs",
        "address": "100 Feet Road, HAL 2nd Stage",
        "area": "Indiranagar",
        "city": "Bengaluru",
        "state": "Karnataka",
        "postal_code": "560038",
        "contact_number": "+91 80 4123 7890",
        "email": "hello@saffronandhearth.local",
        "opening_time": time(11, 0),
        "closing_time": time(23, 30),
        "estimated_delivery_minutes": 28,
        "minimum_order_amount": Decimal("199.00"),
        "delivery_fee": Decimal("25.00"),
        "average_cost_for_two": 650,
        "rating": Decimal("4.60"),
        "total_ratings": 184,
        "is_open": True,
        "is_active": True,
        "is_delivery_available": True,
        "is_featured": True,
        "palette": ((230, 88, 22), (124, 34, 12)),
    },
    {
        "slug": "dakshina-tiffin-house-koramangala",
        "name": "Dakshina Tiffin House",
        "tagline": "Crisp Ghee Roasts & Filter Coffee",
        "description": (
            "Traditional Udupi & Madras tiffins, wood-stone ground chutneys, "
            "and aromatic brass-dabara filter coffee."
        ),
        "cuisine_types": "South Indian, Dosa, Idli, Beverages",
        "address": "80 Feet Road, 4th Block",
        "area": "Koramangala",
        "city": "Bengaluru",
        "state": "Karnataka",
        "postal_code": "560034",
        "contact_number": "+91 80 4567 1122",
        "email": "care@dakshinatiffin.local",
        "opening_time": time(7, 0),
        "closing_time": time(22, 30),
        "estimated_delivery_minutes": 22,
        "minimum_order_amount": Decimal("99.00"),
        "delivery_fee": Decimal("0.00"),
        "average_cost_for_two": 300,
        "rating": Decimal("4.70"),
        "total_ratings": 312,
        "is_open": True,
        "is_active": True,
        "is_delivery_available": True,
        "is_featured": True,
        "palette": ((29, 132, 74), (16, 78, 43)),
    },
    {
        "slug": "forno-fresco-bistro-hsr",
        "name": "Forno Fresco Bistro",
        "tagline": "Hand-Stretched Sourdough Pizzas & Pastas",
        "description": (
            "48-hour fermented Neapolitan-style crusts topped with San Marzano "
            "tomatoes, fresh mozzarella, and roasted seasonal vegetables."
        ),
        "cuisine_types": "Pizza, Italian, Pasta, Desserts",
        "address": "27th Main Road, Sector 1",
        "area": "HSR Layout",
        "city": "Bengaluru",
        "state": "Karnataka",
        "postal_code": "560102",
        "contact_number": "+91 80 4998 3344",
        "email": "orders@fornofresco.local",
        "opening_time": time(11, 30),
        "closing_time": time(23, 45),
        "estimated_delivery_minutes": 34,
        "minimum_order_amount": Decimal("249.00"),
        "delivery_fee": Decimal("35.00"),
        "average_cost_for_two": 800,
        "rating": Decimal("4.40"),
        "total_ratings": 95,
        "is_open": True,
        "is_active": True,
        "is_delivery_available": True,
        "is_featured": True,
        "palette": ((214, 58, 42), (105, 22, 18)),
    },
    {
        "slug": "wok-and-bamboo-bandra",
        "name": "Wok & Bamboo",
        "tagline": "Street-Style Noodles, Dim Sum & Bowls",
        "description": (
            "High-flame wok-tossed noodles, handmade steamed dumplings, and "
            "aromatic Thai curries packed hot in spill-proof bowls."
        ),
        "cuisine_types": "Chinese, Asian, Noodles, Rolls",
        "address": "16th Road, Pali Hill",
        "area": "Bandra West",
        "city": "Mumbai",
        "state": "Maharashtra",
        "postal_code": "400050",
        "contact_number": "+91 22 2600 8899",
        "email": "kitchen@wokandbamboo.local",
        "opening_time": time(12, 0),
        "closing_time": time(23, 59),
        "estimated_delivery_minutes": 30,
        "minimum_order_amount": Decimal("180.00"),
        "delivery_fee": Decimal("30.00"),
        "average_cost_for_two": 550,
        "rating": Decimal("4.30"),
        "total_ratings": 140,
        "is_open": True,
        "is_active": True,
        "is_delivery_available": True,
        "is_featured": False,
        "palette": ((18, 121, 145), (12, 62, 82)),
    },
    {
        "slug": "charminar-spice-co-jubilee-hills",
        "name": "Charminar Spice Co.",
        "tagline": "Authentic Hyderabadi Dum & Haleem",
        "description": (
            "Fragrant basmati rice layered with marinated spices, saffron milk, "
            "and crisp caramelized onions sealed in traditional handis."
        ),
        "cuisine_types": "Biryani, Hyderabadi, North Indian, Desserts",
        "address": "Road No. 36, Jubilee Hills",
        "area": "Jubilee Hills",
        "city": "Hyderabad",
        "state": "Telangana",
        "postal_code": "500033",
        "contact_number": "+91 40 2355 7711",
        "email": "orders@charminarspice.local",
        "opening_time": time(11, 30),
        "closing_time": time(23, 30),
        "estimated_delivery_minutes": 26,
        "minimum_order_amount": Decimal("199.00"),
        "delivery_fee": Decimal("20.00"),
        "average_cost_for_two": 600,
        "rating": Decimal("0.00"),
        "total_ratings": 0,
        "is_open": True,
        "is_active": True,
        "is_delivery_available": True,
        "is_featured": True,
        "palette": ((196, 118, 22), (96, 48, 8)),
    },
    {
        "slug": "sugar-and-crumb-bakery-cp",
        "name": "Sugar & Crumb Bakehouse",
        "tagline": "Artisanal Cakes, Brownies & Gelato",
        "description": (
            "Freshly baked celebration cakes, Belgian chocolate truffle pastries, "
            "and small-batch ice creams crafted daily."
        ),
        "cuisine_types": "Bakery, Cakes, Desserts, Ice Cream",
        "address": "Block B, Inner Circle",
        "area": "Connaught Place",
        "city": "New Delhi",
        "state": "Delhi",
        "postal_code": "110001",
        "contact_number": "+91 11 4321 5566",
        "email": "sweet@sugarandcrumb.local",
        "opening_time": time(9, 0),
        "closing_time": time(22, 0),
        "estimated_delivery_minutes": 25,
        "minimum_order_amount": Decimal("149.00"),
        "delivery_fee": Decimal("25.00"),
        "average_cost_for_two": 450,
        "rating": Decimal("0.00"),
        "total_ratings": 0,
        "is_open": True,
        "is_active": True,
        "is_delivery_available": True,
        "is_featured": False,
        "palette": ((156, 56, 118), (78, 20, 62)),
    },
]


def _render_banner_image(width: int, height: int, colors: tuple[tuple[int, int, int], tuple[int, int, int]], accent_shape: str) -> bytes:
    """Create a clean, original PNG artwork for seeded restaurant covers and logos."""
    c1, c2 = colors
    img = Image.new("RGB", (width, height), c1)
    draw = ImageDraw.Draw(img)

    for y in range(height):
        ratio = y / max(height - 1, 1)
        r = int(c1[0] * (1 - ratio) + c2[0] * ratio)
        g = int(c1[1] * (1 - ratio) + c2[1] * ratio)
        b = int(c1[2] * (1 - ratio) + c2[2] * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Subtle geometric food-plate motif
    highlight = (
        min(c1[0] + 45, 255),
        min(c1[1] + 45, 255),
        min(c1[2] + 45, 255),
    )
    if accent_shape == "cover":
        draw.ellipse(
            [width * 0.62, -height * 0.25, width * 1.05, height * 0.85],
            outline=highlight,
            width=8,
        )
        draw.ellipse(
            [-width * 0.12, height * 0.45, width * 0.28, height * 1.25],
            outline=highlight,
            width=6,
        )
    else:
        pad = int(width * 0.16)
        draw.ellipse([pad, pad, width - pad, height - pad], outline=(255, 255, 255), width=8)
        inner_pad = int(width * 0.30)
        draw.ellipse([inner_pad, inner_pad, width - inner_pad, height - inner_pad], fill=(255, 255, 255))

    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


class Command(BaseCommand):
    help = "Seed sample restaurants into PostgreSQL without removing existing records."

    def handle(self, *args, **options):
        owner = (
            User.objects.filter(role=User.Role.ADMIN).first()
            or User.objects.filter(is_superuser=True).first()
        )

        created_count = 0
        updated_count = 0

        for entry in SAMPLE_RESTAURANTS:
            data = dict(entry)
            palette = data.pop("palette")
            slug = data["slug"]

            restaurant, created = Restaurant.objects.get_or_create(
                slug=slug,
                defaults={**data, "owner": owner},
            )

            if not created:
                updated_count += 1
            else:
                created_count += 1

            if not restaurant.cover_image:
                cover_bytes = _render_banner_image(960, 480, palette, "cover")
                restaurant.cover_image.save(
                    f"{slug}-cover.png",
                    ContentFile(cover_bytes),
                    save=False,
                )

            if not restaurant.logo:
                logo_bytes = _render_banner_image(256, 256, palette, "logo")
                restaurant.logo.save(
                    f"{slug}-logo.png",
                    ContentFile(logo_bytes),
                    save=False,
                )

            restaurant.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Sample restaurants ready: {created_count} created, {updated_count} already existed "
                f"(Total active: {Restaurant.objects.filter(is_active=True).count()})."
            )
        )
