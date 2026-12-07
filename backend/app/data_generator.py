import json
from pathlib import Path
from typing import Dict, List, Tuple
import cv2
import numpy as np
import pandas as pd

from .config import (
    CURRENT_YEAR,
    DEALERSHIP_LOCATIONS,
    IMAGES_DIR,
    SYNTHETIC_HISTORICAL_CSV,
    SYNTHETIC_INVENTORY_CSV,
)
from .image_analyzer import analyze_image_file, summarize_vehicle_images

# Realistic automotive catalog (Make, Model, Trim, Category, Base Price 2024, Base Turn Days)
VEHICLE_CATALOG = [
    ("Toyota", "RAV4", "XLE AWD", "SUV", 31500, 21),
    ("Honda", "CR-V", "EX-L", "SUV", 32200, 22),
    ("Mazda", "CX-5", "Touring", "SUV", 27900, 25),
    ("Ford", "Explorer", "Limited", "SUV", 36400, 28),
    ("Jeep", "Grand Cherokee", "Laredo", "SUV", 35800, 31),
    ("Subaru", "Outback", "Onyx Edition", "SUV", 30800, 24),
    ("Toyota", "Camry", "SE", "Sedan", 26800, 20),
    ("Honda", "Accord", "Sport", "Sedan", 27600, 22),
    ("Hyundai", "Sonata", "SEL", "Sedan", 24200, 25),
    ("Nissan", "Altima", "SV", "Sedan", 22900, 27),
    ("Ford", "F-150", "XLT SuperCrew", "Truck", 41500, 26),
    ("Chevrolet", "Silverado 1500", "LT", "Truck", 40800, 27),
    ("Toyota", "Tacoma", "TRD Off-Road", "Truck", 39200, 22),
    ("RAM", "1500", "Big Horn", "Truck", 39900, 29),
    ("Honda", "Civic", "Touring", "Compact", 24800, 19),
    ("Toyota", "Corolla", "LE", "Compact", 21400, 18),
    ("Mazda", "Mazda3", "Preferred", "Compact", 23200, 23),
    ("BMW", "330i", "xDrive", "Luxury", 38900, 33),
    ("Audi", "Q5", "Premium Plus", "Luxury", 42600, 34),
    ("Lexus", "RX 350", "F Sport", "Luxury", 46500, 29),
    ("Mercedes-Benz", "C 300", "4MATIC", "Luxury", 41200, 35),
    ("Tesla", "Model 3", "Long Range", "Hybrid/EV", 32400, 24),
    ("Toyota", "Prius", "XLE", "Hybrid/EV", 28900, 19),
    ("Hyundai", "Ioniq 5", "SEL AWD", "Hybrid/EV", 35200, 26),
]

COLORS_BGR: Dict[str, Tuple[int, int, int]] = {
    "Pearl White": (235, 235, 232),
    "Midnight Black": (48, 50, 56),
    "Graphite Silver": (148, 154, 162),
    "Deep Blue": (145, 78, 42),
    "Crimson Red": (48, 52, 175),
    "Forest Green": (65, 102, 58),
    "Sandstone": (152, 178, 196),
}

SPEC_FIELDS = [
    "Fuel Economy (MPG)",
    "Drivetrain & Transmission",
    "Interior Trim & Upholstery",
    "Safety & Driver Assist Package",
    "Warranty Coverage Status",
    "Tire Tread & Brake Inspection",
    "Key Fob & Accessories Count",
]

PHOTO_ANGLES = [
    "Exterior Front 3/4",
    "Exterior Side Profile",
    "Exterior Rear 3/4",
    "Interior Front Cabin",
    "Dashboard & Infotainment",
    "Rear Seating & Cargo",
    "Wheel & Tire Detail",
    "Engine Bay",
    "Window Sticker / Trim",
    "Odometer Reading",
    "Headlight & Grille",
    "Trunk Cargo Space",
]


def _make_vin(rng: np.random.Generator, idx: int) -> str:
    chars = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"
    prefix = "".join(rng.choice(list(chars), size=11))
    return f"{prefix}{idx:06d}"


def _render_vehicle_photo(
    output_path: Path,
    vehicle_id: str,
    title: str,
    angle_label: str,
    category: str,
    color_name: str,
    low_brightness: bool,
    blurry: bool,
    seed: int,
) -> None:
    """Generate a synthetic dealership vehicle photograph that OpenCV can measure reliably."""
    w, h = 560, 340
    img = np.zeros((h, w, 3), dtype=np.uint8)

    # Studio/lot sky-to-pavement gradient with fine detail so sharp photos have high Laplacian variance
    for y in range(h):
        if y < 215:
            ratio = y / 215.0
            c = int(238 - ratio * 38)
            img[y, :] = (c + 10, c + 3, c - 4)
        else:
            ratio = (y - 215) / (h - 215)
            c = int(165 - ratio * 45)
            img[y, :] = (c + 6, c + 4, c)

    # Dealership showroom grid / horizon texture (creates crisp edges when not blurred)
    for gx in range(20, w, 40):
        cv2.line(img, (gx, 40), (gx, 214), (210, 216, 224), 1)
    for gy in range(60, 215, 35):
        cv2.line(img, (15, gy), (w - 15, gy), (208, 214, 222), 1)
    cv2.line(img, (0, 215), (w, 215), (120, 130, 140), 2)

    body_bgr = COLORS_BGR.get(color_name, (150, 155, 162))
    # Shadow under vehicle
    cv2.ellipse(img, (280, 250), (175, 22), 0, 0, 360, (75, 80, 88), -1)

    if "Interior" in angle_label or "Dashboard" in angle_label or "Odometer" in angle_label:
        # Render stylized cabin / dashboard view
        cv2.rectangle(img, (40, 50), (w - 40, h - 45), (58, 64, 74), -1)
        cv2.rectangle(img, (55, 65), (w - 55, 195), (185, 200, 215), -1)
        cv2.rectangle(img, (45, 195), (w - 45, 285), (38, 42, 48), -1)
        # Steering wheel & infotainment screen
        cv2.circle(img, (175, 218), 46, (22, 24, 28), 8)
        cv2.circle(img, (175, 218), 16, (85, 92, 102), -1)
        cv2.rectangle(img, (265, 172), (370, 232), (24, 34, 48), -1)
        cv2.rectangle(img, (271, 178), (364, 226), (45, 160, 155), 2)
        cv2.putText(img, "INFOTAINMENT", (278, 206), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (225, 245, 245), 1, cv2.LINE_AA)
    else:
        # Render vehicle silhouette based on category
        if category == "Truck":
            pts_body = np.array([[105, 225], [105, 165], [225, 165], [245, 115], [375, 115], [415, 165], [460, 175], [460, 225]], np.int32)
            pts_glass = np.array([[248, 124], [368, 124], [398, 162], [248, 162]], np.int32)
        elif category == "SUV":
            pts_body = np.array([[108, 228], [112, 168], [150, 118], [355, 118], [412, 165], [456, 178], [456, 228]], np.int32)
            pts_glass = np.array([[160, 126], [346, 126], [396, 162], [148, 162]], np.int32)
        else:
            pts_body = np.array([[102, 230], [110, 176], [180, 134], [345, 134], [410, 172], [462, 184], [462, 230]], np.int32)
            pts_glass = np.array([[188, 141], [336, 141], [392, 170], [164, 170]], np.int32)

        cv2.fillPoly(img, [pts_body], body_bgr)
        cv2.polylines(img, [pts_body], True, (35, 40, 48), 2)
        cv2.fillPoly(img, [pts_glass], (68, 86, 108))
        cv2.polylines(img, [pts_glass], True, (40, 48, 58), 2)

        # Headlight & taillight accents
        cv2.rectangle(img, (442, 186), (459, 200), (240, 248, 255), -1)
        cv2.rectangle(img, (104, 180), (118, 198), (50, 50, 215), -1)

        # Wheels
        for wx in (180, 388):
            cv2.circle(img, (wx, 230), 32, (28, 30, 34), -1)
            cv2.circle(img, (wx, 230), 19, (195, 202, 210), -1)
            cv2.circle(img, (wx, 230), 7, (70, 75, 82), -1)

    # Subtle deterministic texture variations per photo
    rng_local = np.random.default_rng(seed)
    noise = rng_local.integers(-4, 5, size=img.shape, dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    # Crisp badge overlay
    cv2.rectangle(img, (14, 14), (245, 58), (15, 23, 42), -1)
    cv2.putText(img, f"{vehicle_id} | {angle_label}", (22, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (240, 253, 250), 1, cv2.LINE_AA)
    cv2.putText(img, title[:32], (22, 51), cv2.FONT_HERSHEY_SIMPLEX, 0.37, (94, 234, 212), 1, cv2.LINE_AA)

    if low_brightness:
        # Simulate poorly lit evening lot / garage shot
        img = np.clip(img.astype(np.float32) * 0.34, 0, 255).astype(np.uint8)

    if blurry:
        # Simulate camera shake / out-of-focus shot
        img = cv2.GaussianBlur(img, (17, 17), 5.2)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), img, [int(cv2.IMWRITE_JPEG_QUALITY), 88])


def _expected_days_formula(
    base_turn: float,
    age: int,
    mileage: int,
    price_diff_pct: float,
    completeness: float,
    photo_count: int,
    low_brightness_ratio: float,
    blur_ratio: float,
) -> float:
    days = base_turn
    days += max(0, age - 2) * 0.9
    days += (mileage / 15000.0) * 1.4
    days += max(-6.0, price_diff_pct) * 1.55
    days += max(0.0, (88.0 - completeness) * 0.22)
    days += max(0, 8 - photo_count) * 1.15
    days += low_brightness_ratio * 5.0
    days += blur_ratio * 5.5
    return float(max(7.0, days))


def generate_synthetic_datasets(force_regen: bool = False) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, List[Dict]]]:
    """
    Generate:
      1. 240 historical sold vehicles (for leakage-free ML training & holdout evaluation).
      2. 160 active dealership inventory vehicles + real synthetic JPEG photos analyzed by OpenCV.
    """
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2026)

    # 1. Historical sold dataset (240 records)
    hist_rows = []
    for i in range(1, 241):
        make, model, trim, category, base_price, base_turn = VEHICLE_CATALOG[
            int(rng.integers(0, len(VEHICLE_CATALOG)))
        ]
        year = int(rng.integers(2017, 2026))
        age = CURRENT_YEAR - year
        mileage = int(np.clip(age * rng.integers(8500, 14500) + rng.integers(1500, 9000), 3200, 138000))
        median_price = round(base_price * (0.91 ** max(0, age - 1)) * (1.0 - min(mileage, 120000) / 480000), -2)
        price_diff_pct = float(np.round(rng.normal(1.2, 5.2), 2))
        listed_price = round(median_price * (1.0 + price_diff_pct / 100.0), -1)

        completeness = float(np.round(np.clip(rng.normal(86, 13), 42, 100), 1))
        photo_count = int(np.clip(rng.normal(10, 3.2), 2, 16))
        avg_brightness = float(np.round(np.clip(rng.normal(136, 28), 48, 205), 2))
        avg_blur = float(np.round(np.clip(rng.normal(230, 85), 32, 480), 2))
        low_b_ratio = 1.0 if avg_brightness < 85 else 0.0
        blur_ratio = 1.0 if avg_blur < 95 else 0.0

        true_days = _expected_days_formula(
            base_turn, age, mileage, price_diff_pct, completeness, photo_count, low_b_ratio, blur_ratio
        )
        observed_sold_days = int(np.clip(round(true_days + rng.normal(0, 3.4)), 6, 95))

        hist_rows.append(
            {
                "vehicle_id": f"HIST-{2000 + i}",
                "make": make,
                "model": model,
                "trim": trim,
                "year": year,
                "vehicle_age": age,
                "mileage": mileage,
                "category": category,
                "dealership_location": str(rng.choice(DEALERSHIP_LOCATIONS)),
                "listed_price": listed_price,
                "comparable_market_median": median_price,
                "price_diff_pct": price_diff_pct,
                "listing_completeness": completeness,
                "photo_count": photo_count,
                "avg_brightness": avg_brightness,
                "avg_blur_score": avg_blur,
                "historical_days_to_sell": observed_sold_days,
            }
        )

    hist_df = pd.DataFrame(hist_rows)
    hist_df.to_csv(SYNTHETIC_HISTORICAL_CSV, index=False)

    # 2. Active inventory dataset (160 vehicles: INV-1001 .. INV-1160)
    # Pre-assign curated scenarios on a few specific IDs so demo scenarios are rich and realistic
    curated_overrides = {
        24: {  # INV-1024 flagship scenario
            "catalog_idx": 0,  # Toyota RAV4
            "year": 2022,
            "mileage": 31400,
            "price_diff_pct": 8.0,
            "days_in_inventory": 43,
            "missing_count": 2,
            "desc_words": 58,
            "photo_count": 5,
            "low_brightness": True,
            "blurry": False,
            "location": "Metro North",
        },
        7: {  # INV-1007 critical overpriced + blurry luxury sedan
            "catalog_idx": 17,  # BMW 330i
            "year": 2021,
            "mileage": 42800,
            "price_diff_pct": 11.5,
            "days_in_inventory": 64,
            "missing_count": 3,
            "desc_words": 34,
            "photo_count": 4,
            "low_brightness": True,
            "blurry": True,
            "location": "Westside Auto Mall",
        },
        42: {  # INV-1042 competitively priced truck held back by thin listing + few blurry photos
            "catalog_idx": 10,  # Ford F-150
            "year": 2022,
            "mileage": 36900,
            "price_diff_pct": -1.2,
            "days_in_inventory": 46,
            "missing_count": 4,
            "desc_words": 26,
            "photo_count": 3,
            "low_brightness": False,
            "blurry": True,
            "location": "Southpoint Motors",
        },
        88: {  # INV-1088 healthy fast-moving hybrid
            "catalog_idx": 22,  # Toyota Prius
            "year": 2024,
            "mileage": 11800,
            "price_diff_pct": -2.5,
            "days_in_inventory": 11,
            "missing_count": 0,
            "desc_words": 145,
            "photo_count": 10,
            "low_brightness": False,
            "blurry": False,
            "location": "Eastgate Pre-Owned",
        },
    }

    inv_rows = []
    images_by_vehicle: Dict[str, List[Dict]] = {}

    for i in range(1, 161):
        vid = f"INV-{1000 + i}"
        override = curated_overrides.get(i)

        if override:
            make, model, trim, category, base_price, base_turn = VEHICLE_CATALOG[override["catalog_idx"]]
            year = override["year"]
            mileage = override["mileage"]
            price_diff_pct = override["price_diff_pct"]
            location = override["location"]
            missing_count = override["missing_count"]
            desc_words = override["desc_words"]
            photo_count = override["photo_count"]
            is_low_b = override["low_brightness"]
            is_blur = override["blurry"]
            days_in_inv = override["days_in_inventory"]
        else:
            make, model, trim, category, base_price, base_turn = VEHICLE_CATALOG[
                int(rng.integers(0, len(VEHICLE_CATALOG)))
            ]
            year = int(rng.integers(2017, 2026))
            age_tmp = CURRENT_YEAR - year
            mileage = int(np.clip(age_tmp * rng.integers(8500, 14500) + rng.integers(1800, 9500), 3500, 136000))
            location = str(rng.choice(DEALERSHIP_LOCATIONS))

            # Create realistic mix: ~62% healthy, ~23% moderate/high aging, ~15% critical aging
            bucket_roll = float(rng.random())
            if bucket_roll < 0.60:
                price_diff_pct = float(np.round(rng.uniform(-5.0, 3.2), 2))
                missing_count = int(rng.choice([0, 0, 0, 1]))
                desc_words = int(rng.integers(95, 175))
                photo_count = int(rng.integers(7, 12))
                is_low_b = False
                is_blur = False
                est_days = base_turn + max(0, age_tmp - 2) * 0.8 + max(0, price_diff_pct) * 1.4
                days_in_inv = int(np.clip(round(est_days * rng.uniform(0.35, 0.92)), 3, 35))
            elif bucket_roll < 0.85:
                price_diff_pct = float(np.round(rng.uniform(2.5, 8.8), 2))
                missing_count = int(rng.choice([1, 2, 2, 3]))
                desc_words = int(rng.integers(42, 90))
                photo_count = int(rng.integers(4, 8))
                is_low_b = bool(rng.random() < 0.45)
                is_blur = bool(rng.random() < 0.35)
                est_days = base_turn + max(0, age_tmp - 2) * 0.9 + price_diff_pct * 1.3
                days_in_inv = int(np.clip(round(est_days + rng.integers(7, 19)), 24, 62))
            else:
                price_diff_pct = float(np.round(rng.uniform(6.0, 14.5), 2))
                missing_count = int(rng.choice([2, 3, 4]))
                desc_words = int(rng.integers(18, 58))
                photo_count = int(rng.integers(2, 6))
                is_low_b = bool(rng.random() < 0.72)
                is_blur = bool(rng.random() < 0.65)
                est_days = base_turn + max(0, age_tmp - 2) * 1.0 + price_diff_pct * 1.4
                days_in_inv = int(np.clip(round(est_days + rng.integers(20, 42)), 42, 96))

        age = CURRENT_YEAR - year
        median_price = round(base_price * (0.91 ** max(0, age - 1)) * (1.0 - min(mileage, 120000) / 480000), -2)
        listed_price = round(median_price * (1.0 + price_diff_pct / 100.0), -1)
        color_name = str(rng.choice(list(COLORS_BGR.keys())))
        vin = _make_vin(rng, 1000 + i)

        missing_specs = list(rng.choice(SPEC_FIELDS, size=missing_count, replace=False)) if missing_count > 0 else []
        has_service_history = bool(missing_count <= 2 and rng.random() > 0.18)
        has_carfax_badge = bool(missing_count <= 3 and rng.random() > 0.14)

        spec_score = (len(SPEC_FIELDS) - missing_count) / len(SPEC_FIELDS) * 70.0
        desc_score = min(1.0, desc_words / 110.0) * 20.0
        badge_score = (5.0 if has_service_history else 0.0) + (5.0 if has_carfax_badge else 0.0)
        completeness = round(min(100.0, spec_score + desc_score + badge_score), 1)

        # Generate and OpenCV-analyze actual JPEG photos for this vehicle
        per_vehicle_imgs = []
        title = f"{year} {make} {model} {trim}"
        for p_idx in range(photo_count):
            angle = PHOTO_ANGLES[p_idx % len(PHOTO_ANGLES)]
            fname = f"{vid}_{p_idx + 1}.jpg"
            fpath = IMAGES_DIR / fname

            # Apply defects realistically across most or all photos when flagged
            photo_dark = is_low_b and (p_idx < max(1, int(photo_count * 0.8)))
            photo_blur = is_blur and (p_idx < max(1, int(photo_count * 0.75)))

            if force_regen or not fpath.exists():
                _render_vehicle_photo(
                    output_path=fpath,
                    vehicle_id=vid,
                    title=title,
                    angle_label=angle,
                    category=category,
                    color_name=color_name,
                    low_brightness=photo_dark,
                    blurry=photo_blur,
                    seed=10000 + i * 31 + p_idx,
                )

            cv_metrics = analyze_image_file(fpath)
            per_vehicle_imgs.append(
                {
                    "filename": fname,
                    "url_path": f"/static/images/{fname}",
                    "angle_label": angle,
                    **cv_metrics,
                }
            )

        photo_summary = summarize_vehicle_images(per_vehicle_imgs)
        images_by_vehicle[vid] = per_vehicle_imgs

        # Historical days to sell available for ~40% of vehicles (prior turn benchmark)
        hist_days = None
        if rng.random() < 0.42:
            hist_days = int(np.clip(round(base_turn + rng.normal(1.5, 4.0)), 10, 55))

        inv_rows.append(
            {
                "id": vid,
                "vin": vin,
                "make": make,
                "model": model,
                "trim": trim,
                "year": year,
                "vehicle_age": age,
                "mileage": mileage,
                "category": category,
                "color": color_name,
                "dealership_location": location,
                "listed_price": listed_price,
                "comparable_market_median": median_price,
                "price_diff_pct": round((listed_price - median_price) / median_price * 100.0, 2),
                "days_in_inventory": days_in_inv,
                "listing_completeness": completeness,
                "missing_specs_json": json.dumps(missing_specs),
                "description_word_count": desc_words,
                "has_service_history": has_service_history,
                "has_carfax_badge": has_carfax_badge,
                "photo_count": photo_summary["photo_count"],
                "avg_brightness": photo_summary["avg_brightness"],
                "avg_blur_score": photo_summary["avg_blur_score"],
                "blurry_photo_count": photo_summary["blurry_photo_count"],
                "low_brightness_count": photo_summary["low_brightness_count"],
                "historical_days_to_sell": hist_days,
            }
        )

    inv_df = pd.DataFrame(inv_rows)
    inv_df.to_csv(SYNTHETIC_INVENTORY_CSV, index=False)
    return inv_df, hist_df, images_by_vehicle
