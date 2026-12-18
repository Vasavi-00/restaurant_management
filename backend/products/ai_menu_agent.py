import json
import os
import re
import urllib.error
import urllib.request
from decimal import Decimal, InvalidOperation
from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageDraw

from menu.models import Category
from products.models import Product
from restaurants.models import Restaurant


CATEGORY_COLOR_MAP = {
    "biryani": (218, 96, 24),
    "pizza": (204, 54, 42),
    "south indian": (34, 134, 72),
    "north indian": (194, 74, 24),
    "chinese": (24, 118, 146),
    "desserts": (168, 62, 116),
    "cakes": (132, 68, 166),
    "ice cream": (46, 136, 186),
    "beverages": (92, 112, 46),
    "rolls": (198, 122, 22),
    "burgers": (186, 86, 28),
    "snacks": (214, 132, 34),
}

NON_VEG_KEYWORDS = {
    "chicken",
    "mutton",
    "lamb",
    "fish",
    "prawn",
    "prawns",
    "shrimp",
    "keema",
    "meat",
    "pepperoni",
    "bacon",
    "ham",
    "beef",
    "crab",
    "kebab",
    "tikka",
    "haleem",
    "apollo",
    "tandoori chicken",
}

EGG_KEYWORDS = {"egg", "omelette", "omlette", "bhurji", "tiramisu", "eggetarian"}

VEG_OVERRIDE_KEYWORDS = {
    "veg",
    "paneer",
    "gobi",
    "aloo",
    "mushroom",
    "dal",
    "soya",
    "tofu",
    "palak",
    "chana",
    "margherita",
    "idli",
    "dosa",
    "vada",
    "pongal",
    "upma",
    "gulab jamun",
    "double ka meetha",
    "rasmalai",
    "halwa",
    "kheer",
    "chai",
    "coffee",
    "lassi",
    "mojito",
    "juice",
    "shake",
}

CATEGORY_KEYWORDS = {
    "Biryani": ["biryani", "pulao", "mandi", "kacchi", "dum", "haleem"],
    "Pizza": ["pizza", "margherita", "pepperoni", "calzone", "pasta", "garlic bread"],
    "Burgers": ["burger", "patty", "slider", "whopper"],
    "Chinese": ["noodle", "hakka", "manchurian", "fried rice", "dim sum", "momos", "chilli", "schezwan", "wok"],
    "South Indian": ["dosa", "idli", "vada", "uttapam", "appam", "pongal", "upma", "parotta", "sambar"],
    "North Indian": ["butter chicken", "paneer", "naan", "roti", "kulcha", "dal", "korma", "tikka", "curry", "kebab", "tandoor", "masala"],
    "Desserts": ["gulab jamun", "meetha", "rasmalai", "kheer", "halwa", "brownie", "tiramisu", "pudding", "dessert", "sweet"],
    "Cakes": ["cake", "pastry", "cheesecake", "muffin", "cupcake", "tart"],
    "Ice Cream": ["ice cream", "gelato", "sundae", "kulfi", "sorbet"],
    "Beverages": ["coffee", "chai", "tea", "lassi", "mojito", "shake", "juice", "soda", "cooler", "buttermilk"],
    "Rolls": ["roll", "kathi", "wrap", "shawarma", "frankie"],
    "Snacks": ["samosa", "chaat", "pakora", "fries", "nachos", "bhel", "puri", "cutlet", "65"],
}

CULINARY_TEMPLATES = {
    "biryani": [
        ("Hyderabadi Chicken Dum Biryani", "Biryani", "NON_VEG", Decimal("329.00"), Decimal("289.00"), "Aged basmati rice slow-cooked on dum with saffron, caramelized onions, and tender spiced chicken.", "Basmati rice, chicken, saffron, mint, fried onions, ghee", 25, True),
        ("Royal Mutton Fry Piece Biryani", "Biryani", "NON_VEG", Decimal("419.00"), Decimal("379.00"), "Fragrant dum rice topped with crispy pepper-roasted boneless mutton pieces and mirchi ka salan.", "Basmati rice, mutton, black pepper, curry leaves, saffron, ghee", 30, True),
        ("Subz Zafrani Paneer Biryani", "Biryani", "VEG", Decimal("279.00"), Decimal("249.00"), "Char-grilled paneer cubes and garden vegetables layered with saffron basmati and raita.", "Basmati rice, paneer, green peas, saffron, mint, curd", 22, False),
        ("Egg Masala Dum Biryani", "Biryani", "EGGETARIAN", Decimal("249.00"), None, "Spiced roasted farm eggs nestled in aromatic biryani rice served with cooling raita.", "Basmati rice, boiled eggs, fried onions, whole spices, mint", 20, False),
        ("Double Ka Meetha", "Desserts", "VEG", Decimal("139.00"), Decimal("119.00"), "Rich Hyderabadi bread pudding soaked in saffron-cardamom milk syrup and roasted cashews.", "Milk, bread, saffron, cardamom, ghee, cashews", 12, False),
        ("Zafrani Irani Chai", "Beverages", "VEG", Decimal("49.00"), None, "Slow-simmered creamy tea infused with cardamom and saffron strands.", "Assam tea, milk, cardamom, saffron", 8, False),
    ],
    "south indian": [
        ("Mysore Ghee Roast Masala Dosa", "South Indian", "VEG", Decimal("139.00"), Decimal("119.00"), "Golden crisp dosa brushed with spicy red garlic chutney and cow ghee, stuffed with potato palya.", "Rice-lentil batter, cow ghee, spiced potato, coconut chutney", 15, True),
        ("Soft Mallige Idli (3 pcs)", "South Indian", "VEG", Decimal("89.00"), None, "Steamed pillowy rice cakes served with piping hot tiffin sambar and three chutneys.", "Idli rice, urad dal, sambar, coconut & tomato chutneys", 10, True),
        ("Crispy Medu Vada (2 pcs)", "South Indian", "VEG", Decimal("95.00"), None, "Golden fried urad dal lentil doughnuts seasoned with black pepper and curry leaves.", "Urad dal, black pepper, curry leaves, ginger", 12, False),
        ("Ghee Podi Button Idli", "South Indian", "VEG", Decimal("129.00"), Decimal("109.00"), "Mini idlis tossed in aromatic roasted lentil gun-powder podi and pure melted ghee.", "Mini idli, gunpowder podi, cow ghee, curry leaves", 12, False),
        ("Onion Rava Masala Dosa", "South Indian", "VEG", Decimal("149.00"), None, "Lacy semolina crepe studded with caramelized onions, green chillies, and cumin.", "Semolina, rice flour, onion, cumin, potato masala", 16, False),
        ("Kumbakonam Filter Coffee", "Beverages", "VEG", Decimal("59.00"), None, "Traditional brass-dabara Arabica coffee decoction frothed with farm milk.", "Arabica coffee decoction, milk, cane sugar", 8, True),
    ],
    "pizza": [
        ("Classic Margherita Di Bufala", "Pizza", "VEG", Decimal("349.00"), Decimal("299.00"), "Hand-stretched crust with San Marzano tomato sauce, fresh mozzarella, and sweet basil.", "Pizza dough, San Marzano tomatoes, mozzarella, basil, olive oil", 20, True),
        ("Farmhouse Roasted Veggie Pizza", "Pizza", "VEG", Decimal("399.00"), None, "Loaded with charred bell peppers, mushrooms, red onions, black olives, and mozzarella.", "Bell peppers, mushrooms, olives, sweet corn, mozzarella", 22, False),
        ("Smoked Pepperoni & Hot Honey Pizza", "Pizza", "NON_VEG", Decimal("479.00"), Decimal("429.00"), "Wood-fired crust topped with crisp spiced pepperoni, provolone, and chilli-infused honey.", "Pepperoni, mozzarella, provolone, wildflower chilli honey", 24, True),
        ("Peri-Peri Chicken Supreme Pizza", "Pizza", "NON_VEG", Decimal("449.00"), None, "Fiery peri-peri marinated chicken chunks with jalapeños and roasted garlic.", "Peri-peri chicken, jalapeños, mozzarella, garlic sauce", 22, False),
        ("Cheesy Garlic Breadsticks", "Snacks", "VEG", Decimal("169.00"), Decimal("149.00"), "Warm oven-baked breadsticks brushed with herb garlic butter and melted mozzarella.", "Artisan dough, garlic butter, oregano, mozzarella", 12, False),
        ("Classic Choco Lava Cake", "Desserts", "VEG", Decimal("129.00"), None, "Warm dark chocolate cake with a molten fudgy center.", "Dark chocolate, butter, flour, cocoa", 12, True),
    ],
    "north indian": [
        ("Smoked Butter Chicken", "North Indian", "NON_VEG", Decimal("359.00"), Decimal("319.00"), "Charcoal-grilled chicken tikka simmered in silky tomato-cashew butter gravy.", "Chicken tikka, tomato puree, cashew, butter, cream, kasuri methi", 24, True),
        ("Paneer Tikka Lababdar", "North Indian", "VEG", Decimal("309.00"), Decimal("279.00"), "Tandoor-charred cottage cheese cubes folded into spiced onion-tomato masala.", "Paneer, tomato, onion, cashew, ginger, cream", 22, True),
        ("Dal Makhani (24-Hour Simmered)", "North Indian", "VEG", Decimal("269.00"), None, "Whole black lentils slow-cooked overnight with white butter and cream.", "Black urad dal, butter, cream, ginger, tomatoes", 18, False),
        ("Butter Garlic Naan (2 pcs)", "North Indian", "VEG", Decimal("99.00"), None, "Soft tandoor-baked flatbread brushed with roasted garlic and salted butter.", "Refined flour, curd, garlic, butter", 10, False),
        ("Crispy Tandoori Chicken Tikka", "North Indian", "NON_VEG", Decimal("329.00"), None, "Boneless chicken marinated in hung curd and Kashmiri chilli, roasted over charcoal.", "Chicken, hung curd, Kashmiri chilli, chaat masala, mint chutney", 20, False),
        ("Sweet Punjabi Lassi", "Beverages", "VEG", Decimal("89.00"), None, "Thick churned yogurt drink scented with cardamom and topped with malai.", "Fresh curd, sugar, cardamom, pistachios", 6, False),
    ],
    "chinese": [
        ("Chilli Garlic Hakka Noodles", "Chinese", "VEGAN", Decimal("229.00"), Decimal("199.00"), "High-flame wok-tossed noodles with bell peppers, roasted garlic, and soy.", "Wheat noodles, garlic, bell peppers, spring onion, soy sauce", 18, True),
        ("Veg Manchurian Gravy", "Chinese", "VEG", Decimal("219.00"), None, "Crispy vegetable dumplings simmered in tangy ginger-garlic soy glaze.", "Cabbage, carrot, ginger, garlic, soy sauce, spring onion", 18, False),
        ("Crispy Chilli Chicken", "Chinese", "NON_VEG", Decimal("279.00"), Decimal("249.00"), "Wok-tossed crispy chicken morsels with diced capsicum, green chillies, and soy.", "Chicken, capsicum, green chilli, garlic, soy", 20, True),
        ("Burnt Garlic Veg Fried Rice", "Chinese", "VEGAN", Decimal("219.00"), None, "Aromatic long-grain rice tossed with crispy golden garlic chips and seasonal greens.", "Rice, burnt garlic, carrots, beans, spring onion", 16, False),
        ("Steamed Chicken Momos (6 pcs)", "Snacks", "NON_VEG", Decimal("169.00"), None, "Delicate handmade dumplings filled with juicy minced chicken, served with fiery red chutney.", "Minced chicken, ginger, spring onion, red chilli chutney", 15, False),
    ],
    "desserts": [
        ("Belgian Dark Chocolate Brownie", "Desserts", "VEG", Decimal("149.00"), Decimal("129.00"), "Dense fudgy walnut brownie baked with 70% Belgian dark chocolate.", "Dark chocolate, butter, walnuts, cocoa", 12, True),
        ("Warm Gulab Jamun (2 pcs)", "Desserts", "VEG", Decimal("109.00"), None, "Golden khoya dumplings steeped in saffron-cardamom syrup.", "Khoya, saffron, cardamom, rose water", 10, True),
        ("Classic Tiramisu Jar", "Desserts", "EGGETARIAN", Decimal("219.00"), Decimal("189.00"), "Espresso-soaked sponge layered with whipped mascarpone and Dutch cocoa.", "Mascarpone, espresso, cocoa, sponge", 10, False),
        ("Salted Caramel Gelato Cup", "Ice Cream", "VEG", Decimal("169.00"), None, "Creamy small-batch gelato swirled with house-made sea-salt caramel.", "Cream, milk, caramelized sugar, sea salt", 8, False),
        ("Belgian Truffle Pastry", "Cakes", "VEG", Decimal("179.00"), None, "Moist chocolate sponge layered with silky ganache.", "Dark chocolate ganache, sponge, cocoa", 10, False),
        ("Cold Brew Iced Latte", "Beverages", "VEG", Decimal("149.00"), None, "18-hour cold-steeped Arabica over ice and chilled milk.", "Cold brew coffee, milk, ice", 6, False),
    ],
}


def generate_dish_image_bytes(name: str, category_name: str | None = None) -> bytes:
    """Create a clean, original PNG dish graphic using Pillow."""
    key = (category_name or "").strip().lower()
    base_rgb = CATEGORY_COLOR_MAP.get(key)
    if base_rgb is None:
        # Deterministic warm hue from dish name
        palette = list(CATEGORY_COLOR_MAP.values())
        base_rgb = palette[sum(ord(c) for c in name) % len(palette)]

    r, g, b = base_rgb
    dark = (max(r - 58, 0), max(g - 58, 0), max(b - 58, 0))
    light = (min(r + 58, 255), min(g + 58, 255), min(b + 58, 255))

    width, height = 480, 360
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
    draw.ellipse([cx - 118, cy - 118, cx + 118, cy + 118], outline=(255, 255, 255), width=6)
    draw.ellipse([cx - 84, cy - 84, cx + 84, cy + 84], fill=light)
    draw.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=(255, 246, 234))

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _infer_category_name(text: str, fallback_cuisines: str = "") -> str | None:
    lowered = f"{text} {fallback_cuisines}".lower()
    for cat_name, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            return cat_name
    return None


def _infer_dietary_type(text: str) -> str:
    lowered = text.lower()
    if "vegan" in lowered:
        return Product.DietaryType.VEGAN
    if "non-veg" in lowered or "non veg" in lowered or "nonveg" in lowered:
        return Product.DietaryType.NON_VEG
    if any(re.search(rf"\b{re.escape(kw)}\b", lowered) for kw in NON_VEG_KEYWORDS):
        return Product.DietaryType.NON_VEG
    if any(re.search(rf"\b{re.escape(kw)}\b", lowered) for kw in EGG_KEYWORDS):
        return Product.DietaryType.EGGETARIAN
    if any(re.search(rf"\b{re.escape(kw)}\b", lowered) for kw in VEG_OVERRIDE_KEYWORDS):
        return Product.DietaryType.VEG
    return Product.DietaryType.VEG


def _match_category(category_name: str | None, categories_by_lower: dict[str, Category]) -> Category | None:
    if not category_name:
        return None
    direct = categories_by_lower.get(category_name.strip().lower())
    if direct:
        return direct
    for key, cat in categories_by_lower.items():
        if category_name.strip().lower() in key or key in category_name.strip().lower():
            return cat
    return None


def _split_explicit_items(prompt: str) -> list[str]:
    cleaned = prompt.strip()
    # Strip conversational prefix if followed by a colon, e.g. "Add these dishes: ..."
    if ":" in cleaned:
        prefix, rest = cleaned.split(":", 1)
        if len(prefix.split()) <= 10 and any(
            w in prefix.lower() for w in ("add", "create", "menu", "dishes", "items", "generate", "include")
        ):
            cleaned = rest.strip()

    raw_parts = re.split(r"[\n;]+|,(?=\s*[-•*]?\s*[A-Za-z])", cleaned)
    parts = []
    for part in raw_parts:
        p = re.sub(r"^[\s\-•*\d.)]+", "", part).strip()
        if p:
            parts.append(p)
    return parts


def _parse_single_explicit_line(segment: str, restaurant: Restaurant, categories_by_lower: dict[str, Category]) -> dict | None:
    # Look for offer/discounted price first (e.g. "offer 279", "discount 250")
    offer_match = re.search(
        r"(?:offer|discount(?:ed)?|deal|sale)\s*(?:at|price)?\s*(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d{1,2})?)",
        segment,
        re.IGNORECASE,
    )
    discounted_price = None
    working = segment
    if offer_match:
        discounted_price = Decimal(offer_match.group(1))
        working = (working[: offer_match.start()] + " " + working[offer_match.end() :]).strip()

    # Look for regular price (e.g. "₹320", "Rs. 320", "320/-", or trailing number)
    price_matches = list(
        re.finditer(
            r"(?:(?:₹|rs\.?|inr|price|at)\s*(\d+(?:\.\d{1,2})?)|(\d+(?:\.\d{1,2})?)\s*(?:/-|inr|rs\.?)|(?<=\s)(\d+(?:\.\d{1,2})?)(?=\s*(?:\(|$|\bveg\b|\bnon-?veg\b|\begg\b|\bvegan\b|\bbestseller\b)))",
            working,
            re.IGNORECASE,
        )
    )
    if not price_matches:
        return None

    last_match = price_matches[-1]
    raw_price = last_match.group(1) or last_match.group(2) or last_match.group(3)
    try:
        price = Decimal(raw_price)
    except (InvalidOperation, TypeError):
        return None

    if price <= Decimal("0"):
        return None

    if discounted_price is not None and discounted_price >= price:
        discounted_price = None

    name_raw = (working[: last_match.start()] + " " + working[last_match.end() :]).strip()
    is_bestseller = bool(re.search(r"\b(bestseller|popular|signature|special)\b", segment, re.IGNORECASE))
    dietary_type = _infer_dietary_type(segment)

    # Clean noise tokens from dish name
    name_clean = re.sub(
        r"\b(add|with|price|rs\.?|inr|non-veg|non veg|nonveg|veg|vegetarian|vegan|eggetarian|bestseller|dish|item)\b",
        " ",
        name_raw,
        flags=re.IGNORECASE,
    )
    name_clean = re.sub(r"[()\-–—]+", " ", name_clean)
    name_clean = re.sub(r"\s+", " ", name_clean).strip(" ,.-")
    if len(name_clean) < 2:
        return None

    name_title = " ".join(
        w if w.isupper() and len(w) <= 3 else w.capitalize() for w in name_clean.split()
    )

    cat_name = _infer_category_name(segment, restaurant.cuisine_types)
    category_obj = _match_category(cat_name, categories_by_lower)

    return {
        "name": name_title[:150],
        "category": category_obj.id if category_obj else None,
        "category_name": category_obj.name if category_obj else (cat_name or "Chef Special"),
        "description": f"Freshly prepared {name_title} crafted in {restaurant.name}'s kitchen.",
        "ingredients": "",
        "price": f"{price:.2f}",
        "discounted_price": f"{discounted_price:.2f}" if discounted_price is not None else None,
        "dietary_type": dietary_type,
        "preparation_time_minutes": 20,
        "is_bestseller": is_bestseller,
        "is_available": True,
    }


def _generate_from_templates(prompt: str, restaurant: Restaurant, categories_by_lower: dict[str, Category]) -> list[dict]:
    lowered = f"{prompt} {restaurant.cuisine_types}".lower()

    count_match = re.search(r"\b(\d{1,2})\s*(?:dishes|items|foods|recipes|options|menu)?\b", prompt, re.IGNORECASE)
    requested_count = int(count_match.group(1)) if count_match else 5
    requested_count = max(1, min(requested_count, 12))

    veg_only = bool(re.search(r"\b(veg only|pure veg|vegetarian)\b", prompt, re.IGNORECASE)) and not bool(
        re.search(r"\bnon[-\s]?veg\b", prompt, re.IGNORECASE)
    )

    # Pick matching template buckets
    matched_buckets: list[str] = []
    for key in CULINARY_TEMPLATES:
        if key in lowered:
            matched_buckets.append(key)
    if not matched_buckets:
        if "hyderabadi" in lowered or "dum" in lowered:
            matched_buckets.append("biryani")
        elif "tiffin" in lowered or "dosa" in lowered or "idli" in lowered or "breakfast" in lowered:
            matched_buckets.append("south indian")
        elif "italian" in lowered or "pasta" in lowered:
            matched_buckets.append("pizza")
        elif "tandoor" in lowered or "curry" in lowered or "kebab" in lowered or "mughlai" in lowered:
            matched_buckets.append("north indian")
        elif "noodle" in lowered or "asian" in lowered or "momo" in lowered:
            matched_buckets.append("chinese")
        elif "cake" in lowered or "sweet" in lowered or "bakery" in lowered or "ice cream" in lowered:
            matched_buckets.append("desserts")
        else:
            matched_buckets = ["biryani", "north indian", "desserts"]

    existing_names = {
        n.strip().lower()
        for n in Product.objects.filter(restaurant=restaurant).values_list("name", flat=True)
    }

    candidates = []
    for bucket in matched_buckets:
        candidates.extend(CULINARY_TEMPLATES[bucket])

    # Add remaining buckets as fallback pool if needed to satisfy requested_count
    for bucket, rows in CULINARY_TEMPLATES.items():
        if bucket not in matched_buckets:
            candidates.extend(rows)

    selected = []
    seen = set(existing_names)
    for row in candidates:
        name, cat_name, diet, price, discount, desc, ingredients, prep, bestseller = row
        if veg_only and diet == "NON_VEG":
            continue
        if name.lower() in seen:
            continue
        seen.add(name.lower())

        category_obj = _match_category(cat_name, categories_by_lower)
        selected.append(
            {
                "name": name,
                "category": category_obj.id if category_obj else None,
                "category_name": category_obj.name if category_obj else cat_name,
                "description": desc,
                "ingredients": ingredients,
                "price": f"{price:.2f}",
                "discounted_price": f"{discount:.2f}" if discount is not None else None,
                "dietary_type": diet,
                "preparation_time_minutes": prep,
                "is_bestseller": bestseller,
                "is_available": True,
            }
        )
        if len(selected) >= requested_count:
            break

    return selected


def _call_external_llm(prompt: str, restaurant: Restaurant, categories_by_lower: dict[str, Category]) -> tuple[str, list[dict]] | None:
    """Optionally use Gemini or OpenAI if API keys are configured in environment."""
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not gemini_key and not openai_key:
        return None

    available_cats = [cat.name for cat in categories_by_lower.values()]
    system_instruction = (
        "You are an expert restaurant menu curator for a food delivery platform. "
        f"Restaurant: {restaurant.name} ({restaurant.cuisine_types}, {restaurant.area}, {restaurant.city}). "
        f"Available categories: {', '.join(available_cats)}. "
        "Return ONLY valid JSON: {\"dishes\": [{\"name\": str, \"category_name\": str, "
        "\"description\": str, \"ingredients\": str, \"price\": number, "
        "\"discounted_price\": number|null, \"dietary_type\": \"VEG\"|\"NON_VEG\"|\"EGGETARIAN\"|\"VEGAN\", "
        "\"preparation_time_minutes\": int, \"is_bestseller\": bool}]}. "
        "Ensure discounted_price is strictly less than price or null, and keep 1-12 dishes."
    )

    try:
        if gemini_key:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.5-flash:generateContent?key={gemini_key}"
            )
            payload = {
                "contents": [
                    {"parts": [{"text": f"{system_instruction}\n\nPartner prompt: {prompt}"}]}
                ],
                "generationConfig": {"responseMimeType": "application/json"},
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(raw_text)
            engine_name = "gemini"
        else:
            url = "https://api.openai.com/v1/chat/completions"
            payload = {
                "model": "gpt-4o-mini",
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {openai_key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            raw_text = body["choices"][0]["message"]["content"]
            parsed = json.loads(raw_text)
            engine_name = "openai"

        dishes_out = []
        for item in parsed.get("dishes", [])[:12]:
            price = Decimal(str(item.get("price", 0)))
            if price <= 0:
                continue
            raw_disc = item.get("discounted_price")
            disc = Decimal(str(raw_disc)) if raw_disc is not None else None
            if disc is not None and (disc <= 0 or disc >= price):
                disc = None

            cat_name = item.get("category_name")
            cat_obj = _match_category(cat_name, categories_by_lower)
            diet = str(item.get("dietary_type", "VEG")).upper()
            if diet not in Product.DietaryType.values:
                diet = _infer_dietary_type(f"{item.get('name', '')} {item.get('ingredients', '')}")

            dishes_out.append(
                {
                    "name": str(item.get("name", "")).strip()[:150],
                    "category": cat_obj.id if cat_obj else None,
                    "category_name": cat_obj.name if cat_obj else (cat_name or "Chef Special"),
                    "description": str(item.get("description", "")).strip(),
                    "ingredients": str(item.get("ingredients", "")).strip(),
                    "price": f"{price:.2f}",
                    "discounted_price": f"{disc:.2f}" if disc is not None else None,
                    "dietary_type": diet,
                    "preparation_time_minutes": max(5, min(int(item.get("preparation_time_minutes", 20)), 120)),
                    "is_bestseller": bool(item.get("is_bestseller", False)),
                    "is_available": True,
                }
            )
        if dishes_out:
            return engine_name, dishes_out
    except (urllib.error.URLError, KeyError, ValueError, TypeError, json.JSONDecodeError):
        return None

    return None


def generate_menu_from_prompt(prompt: str, restaurant: Restaurant) -> dict:
    """
    Generate structured menu items for a specific restaurant from a partner prompt.
    Uses Gemini/OpenAI if configured, otherwise uses Zestora's built-in culinary agent.
    """
    categories = Category.objects.filter(is_active=True).order_by("display_order", "name")
    categories_by_lower = {cat.name.strip().lower(): cat for cat in categories}

    llm_result = _call_external_llm(prompt, restaurant, categories_by_lower)
    if llm_result is not None:
        engine, dishes = llm_result
        return {
            "engine": engine,
            "summary": f"Prepared {len(dishes)} menu dishes for {restaurant.name} using {engine.title()}.",
            "dishes": dishes,
        }

    # Try parsing explicit dishes with prices from the prompt first
    explicit_segments = _split_explicit_items(prompt)
    parsed_explicit = []
    for seg in explicit_segments:
        item = _parse_single_explicit_line(seg, restaurant, categories_by_lower)
        if item is not None:
            parsed_explicit.append(item)

    if parsed_explicit:
        return {
            "engine": "zestora-culinary-agent",
            "summary": (
                f"Extracted {len(parsed_explicit)} dishes with pricing and dietary tags "
                f"for {restaurant.name}."
            ),
            "dishes": parsed_explicit[:12],
        }

    # Otherwise generate a curated menu matching the prompt's cuisine, count, & dietary preference
    generated = _generate_from_templates(prompt, restaurant, categories_by_lower)
    return {
        "engine": "zestora-culinary-agent",
        "summary": (
            f"Generated {len(generated)} curated dishes tailored to {restaurant.name} "
            f"based on your prompt."
        ),
        "dishes": generated,
    }


def attach_generated_image(product: Product) -> None:
    """Attach a generated PNG dish image if the product does not already have one."""
    if product.image:
        return
    cat_name = product.category.name if product.category else None
    art_bytes = generate_dish_image_bytes(product.name, cat_name)
    filename = f"ai-{product.restaurant_id}-{product.slug}.png"
    product.image.save(filename, ContentFile(art_bytes), save=True)
