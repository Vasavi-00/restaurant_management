from decimal import Decimal
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw

from menu.models import Category
from products.models import Product
from restaurants.models import Restaurant


SAMPLE_CATEGORIES = [
    ("Biryani", "Slow-cooked aromatic rice layered with herbs & spices", 1, (224, 98, 25)),
    ("Pizza", "Hand-stretched crusts with artisanal cheeses & toppings", 2, (206, 52, 42)),
    ("South Indian", "Crisp dosas, fluffy idlis & filter coffee", 3, (34, 134, 72)),
    ("North Indian", "Rich tandoor curries, naans & charcoal kebabs", 4, (194, 74, 24)),
    ("Chinese", "High-flame wok noodles, dim sum & savoury bowls", 5, (24, 118, 146)),
    ("Desserts", "Handcrafted Indian sweets, brownies & puddings", 6, (168, 62, 116)),
    ("Cakes", "Celebration layer cakes & Belgian truffle pastries", 7, (132, 68, 166)),
    ("Ice Cream", "Small-batch gelato & creamy classic scoops", 8, (46, 136, 186)),
    ("Beverages", "Cold brews, lassi, shakes & traditional filter coffee", 9, (92, 112, 46)),
    ("Rolls", "Flaky paratha wraps & loaded street-style rolls", 10, (198, 122, 22)),
    ("Burgers", "Crisp patties, brioche buns & house sauces", 11, (186, 86, 28)),
    ("Snacks", "Evening chaats, samosas & crispy finger bites", 12, (214, 132, 34)),
]


SAMPLE_PRODUCTS_BY_RESTAURANT = {
    "saffron-and-hearth-indiranagar": [
        {
            "category": "Biryani",
            "name": "Awadhi Chicken Dum Biryani",
            "description": "Long-grain basmati rice slow-cooked on dum with saffron, caramelized onions, and tender spiced chicken.",
            "ingredients": "Aged basmati rice, chicken, saffron, mint, coriander, ghee, whole spices",
            "price": Decimal("349.00"),
            "discounted_price": Decimal("299.00"),
            "dietary_type": "NON_VEG",
            "is_bestseller": True,
            "is_featured": True,
            "preparation_time_minutes": 25,
            "color": (212, 92, 24),
        },
        {
            "category": "Biryani",
            "name": "Subz Zafrani Paneer Biryani",
            "description": "Char-grilled paneer cubes and seasonal vegetables layered with fragrant saffron rice and burhani raita.",
            "ingredients": "Basmati rice, malai paneer, saffron, green peas, mint, curd",
            "price": Decimal("319.00"),
            "discounted_price": Decimal("279.00"),
            "dietary_type": "VEG",
            "is_bestseller": True,
            "is_featured": False,
            "preparation_time_minutes": 22,
            "color": (232, 124, 34),
        },
        {
            "category": "North Indian",
            "name": "Smoked Butter Chicken & Garlic Naan",
            "description": "Velvety tomato-cashew makhani gravy with charcoal-roasted chicken tikka and two crisp butter garlic naans.",
            "ingredients": "Chicken tikka, San Marzano tomato puree, butter, cream, fenugreek",
            "price": Decimal("389.00"),
            "discounted_price": None,
            "dietary_type": "NON_VEG",
            "is_bestseller": False,
            "is_featured": True,
            "preparation_time_minutes": 24,
            "color": (196, 68, 22),
        },
        {
            "category": "Desserts",
            "name": "Warm Shahi Gulab Jamun (2 pcs)",
            "description": "Khoya dumplings soaked in cardamom-rose sugar syrup, garnished with toasted pistachios.",
            "ingredients": "Khoya, saffron, cardamom, rose water, pistachios",
            "price": Decimal("129.00"),
            "discounted_price": Decimal("99.00"),
            "dietary_type": "VEG",
            "is_bestseller": False,
            "is_featured": False,
            "preparation_time_minutes": 10,
            "color": (176, 84, 32),
        },
    ],
    "dakshina-tiffin-house-koramangala": [
        {
            "category": "South Indian",
            "name": "Mysore Ghee Roast Masala Dosa",
            "description": "Golden crisp dosa brushed with spiced red garlic chutney and pure cow ghee, stuffed with potato palya.",
            "ingredients": "Fermented rice-lentil batter, cow ghee, spiced potato filling, coconut chutney",
            "price": Decimal("149.00"),
            "discounted_price": Decimal("125.00"),
            "dietary_type": "VEG",
            "is_bestseller": True,
            "is_featured": True,
            "preparation_time_minutes": 15,
            "color": (42, 138, 76),
        },
        {
            "category": "South Indian",
            "name": "Thatte Idli & Crispy Medu Vada Combo",
            "description": "Two pillowy plate idlis dusted with gun-powder podi and one crisp urad dal vada with sambar.",
            "ingredients": "Idli rice, urad dal, curry leaves, hing, sambar, three chutneys",
            "price": Decimal("119.00"),
            "discounted_price": None,
            "dietary_type": "VEG",
            "is_bestseller": True,
            "is_featured": False,
            "preparation_time_minutes": 12,
            "color": (32, 118, 66),
        },
        {
            "category": "Beverages",
            "name": "Kumbakonam Brass Filter Coffee",
            "description": "Freshly brewed Chikmagalur Arabica decoction frothed with farm milk in traditional style.",
            "ingredients": "80:20 Arabica-chicory decoction, frothed milk, raw cane sugar",
            "price": Decimal("69.00"),
            "discounted_price": None,
            "dietary_type": "VEG",
            "is_bestseller": False,
            "is_featured": True,
            "preparation_time_minutes": 8,
            "color": (108, 72, 42),
        },
    ],
    "forno-fresco-bistro-hsr": [
        {
            "category": "Pizza",
            "name": "Classic Margherita Di Bufala",
            "description": "48-hour fermented sourdough base topped with crushed San Marzano tomatoes, fresh mozzarella, and basil.",
            "ingredients": "Sourdough crust, San Marzano tomato sauce, fresh mozzarella, extra virgin olive oil, basil",
            "price": Decimal("399.00"),
            "discounted_price": Decimal("339.00"),
            "dietary_type": "VEG",
            "is_bestseller": True,
            "is_featured": True,
            "preparation_time_minutes": 22,
            "color": (208, 56, 38),
        },
        {
            "category": "Pizza",
            "name": "Pepperoni & Hot Honey Sourdough Pizza",
            "description": "Wood-fired sourdough crust layered with crisp spiced pepperoni, aged provolone, and chili-infused honey.",
            "ingredients": "Sourdough, mozzarella, spiced pepperoni, wildflower chili honey",
            "price": Decimal("499.00"),
            "discounted_price": None,
            "dietary_type": "NON_VEG",
            "is_bestseller": True,
            "is_featured": True,
            "preparation_time_minutes": 24,
            "color": (182, 42, 32),
        },
        {
            "category": "Desserts",
            "name": "Classic Espresso Tiramisu",
            "description": "Savoiardi biscuits soaked in dark roast espresso, layered with whipped mascarpone and cocoa.",
            "ingredients": "Mascarpone, espresso, ladyfingers, Dutch cocoa",
            "price": Decimal("229.00"),
            "discounted_price": Decimal("199.00"),
            "dietary_type": "EGGETARIAN",
            "is_bestseller": False,
            "is_featured": False,
            "preparation_time_minutes": 10,
            "color": (122, 74, 48),
        },
    ],
    "wok-and-bamboo-bandra": [
        {
            "category": "Chinese",
            "name": "Chilli Garlic Hakka Noodles",
            "description": "High-flame wok-tossed noodles with crisp bell peppers, spring onions, roasted garlic, and soy.",
            "ingredients": "Wheat noodles, roasted garlic, red chilli, bok choy, spring onion",
            "price": Decimal("249.00"),
            "discounted_price": Decimal("219.00"),
            "dietary_type": "VEGAN",
            "is_bestseller": True,
            "is_featured": True,
            "preparation_time_minutes": 18,
            "color": (24, 122, 146),
        },
        {
            "category": "Rolls",
            "name": "Crispy Chilli Chicken Spring Rolls",
            "description": "Golden crunchy rolls filled with shredded wok-tossed chicken, glass noodles, and hot plum dip.",
            "ingredients": "Chicken, cabbage, carrot, glass noodles, sweet chilli dip",
            "price": Decimal("229.00"),
            "discounted_price": None,
            "dietary_type": "NON_VEG",
            "is_bestseller": False,
            "is_featured": False,
            "preparation_time_minutes": 16,
            "color": (196, 114, 28),
        },
    ],
    "charminar-spice-co-jubilee-hills": [
        {
            "category": "Biryani",
            "name": "Hyderabadi Kacchi Chicken Dum Biryani",
            "description": "Authentic charcoal-sealed kacchi biryani served with mirchi ka salan and cool onion raita.",
            "ingredients": "Basmati rice, chicken, fried onions, saffron, mint, green chillies",
            "price": Decimal("359.00"),
            "discounted_price": Decimal("309.00"),
            "dietary_type": "NON_VEG",
            "is_bestseller": True,
            "is_featured": True,
            "preparation_time_minutes": 26,
            "color": (194, 108, 22),
        },
        {
            "category": "Snacks",
            "name": "Crisp Irani Osmania & Keema Samosa",
            "description": "Flaky golden pastry triangles stuffed with spiced minced lamb and fresh herbs.",
            "ingredients": "Pastry dough, minced lamb, cumin, coriander, mint chutney",
            "price": Decimal("179.00"),
            "discounted_price": None,
            "dietary_type": "NON_VEG",
            "is_bestseller": False,
            "is_featured": False,
            "preparation_time_minutes": 14,
            "color": (178, 92, 24),
        },
    ],
    "sugar-and-crumb-bakery-cp": [
        {
            "category": "Cakes",
            "name": "Belgian 70% Dark Chocolate Truffle Pastry",
            "description": "Moist chocolate sponge layered with silky dark couverture ganache.",
            "ingredients": "Belgian dark chocolate, cocoa, butter, cream",
            "price": Decimal("189.00"),
            "discounted_price": Decimal("159.00"),
            "dietary_type": "VEG",
            "is_bestseller": True,
            "is_featured": True,
            "preparation_time_minutes": 10,
            "color": (118, 52, 92),
        },
        {
            "category": "Ice Cream",
            "name": "Madagascar Vanilla & Salted Caramel Gelato Tub",
            "description": "Small-batch churned gelato swirled with house-made sea-salt caramel.",
            "ingredients": "Cream, Madagascar vanilla bean, caramelized sugar, sea salt",
            "price": Decimal("249.00"),
            "discounted_price": None,
            "dietary_type": "VEG",
            "is_bestseller": True,
            "is_featured": False,
            "preparation_time_minutes": 8,
            "color": (68, 128, 176),
        },
    ],
}


def _render_plate_art(width: int, height: int, base_rgb: tuple[int, int, int]) -> bytes:
    """Render an original warm food-plate graphic PNG."""
    r, g, b = base_rgb
    dark = (max(r - 60, 0), max(g - 60, 0), max(b - 60, 0))
    light = (min(r + 55, 255), min(g + 55, 255), min(b + 55, 255))

    img = Image.new("RGB", (width, height), base_rgb)
    draw = ImageDraw.Draw(img)

    for y in range(height):
        t = y / max(height - 1, 1)
        row_color = (
            int(r * (1 - t) + dark[0] * t),
            int(g * (1 - t) + dark[1] * t),
            int(b * (1 - t) + dark[2] * t),
        )
        draw.line([(0, y), (width, y)], fill=row_color)

    cx, cy = width // 2, height // 2
    outer = int(min(width, height) * 0.34)
    inner = int(min(width, height) * 0.24)
    core = int(min(width, height) * 0.12)

    draw.ellipse([cx - outer, cy - outer, cx + outer, cy + outer], outline=(255, 255, 255), width=6)
    draw.ellipse([cx - inner, cy - inner, cx + inner, cy + inner], fill=light)
    draw.ellipse([cx - core, cy - core, cx + core, cy + core], fill=(255, 246, 234))

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class Command(BaseCommand):
    help = "Seed sample food categories and restaurant menu products idempotently."

    def handle(self, *args, **options):
        cat_map = {}
        cats_created = 0

        for name, description, order, color in SAMPLE_CATEGORIES:
            category, created = Category.objects.get_or_create(
                name=name,
                defaults={
                    "description": description,
                    "display_order": order,
                    "is_active": True,
                },
            )
            if created:
                cats_created += 1
            if not category.image:
                art = _render_plate_art(240, 240, color)
                category.image.save(f"{category.slug}.png", ContentFile(art), save=True)
            cat_map[name] = category

        products_created = 0
        for rest_slug, dishes in SAMPLE_PRODUCTS_BY_RESTAURANT.items():
            restaurant = Restaurant.objects.filter(slug=rest_slug).first()
            if restaurant is None:
                continue

            for dish in dishes:
                data = dict(dish)
                cat_name = data.pop("category")
                color = data.pop("color")
                category = cat_map.get(cat_name)

                product, created = Product.objects.get_or_create(
                    restaurant=restaurant,
                    name=data["name"],
                    defaults={**data, "category": category},
                )
                if created:
                    products_created += 1
                if not product.image:
                    art = _render_plate_art(480, 360, color)
                    product.image.save(
                        f"{restaurant.slug}-{product.slug}.png",
                        ContentFile(art),
                        save=True,
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Menu seeded: {cats_created} new categories, {products_created} new products "
                f"(Total categories: {Category.objects.count()}, products: {Product.objects.count()})."
            )
        )
