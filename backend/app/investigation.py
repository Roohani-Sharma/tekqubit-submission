import json
from datetime import datetime, timezone
from typing import Dict, List, Tuple
from sqlalchemy.orm import Session

from .config import CURRENT_YEAR, DAILY_HOLDING_COST_USD, SYNTHETIC_DATA_NOTICE
from .models import Vehicle


def compute_risk_level(days_in_inventory: int, predicted_days: float) -> Tuple[str, str]:
    """
    Transparent, deterministic rule-based anomaly detection and risk classification.
    Returns (risk_level, rule_explanation).
    """
    days_beyond = days_in_inventory - predicted_days
    ratio = days_in_inventory / max(predicted_days, 1.0)

    if days_beyond >= 20 or (days_beyond >= 14 and ratio >= 1.55):
        return (
            "Critical",
            f"Critical rule triggered: {days_beyond:.1f} days beyond predicted turn ({ratio:.2f}x expected selling time; threshold >= +20d or >= +14d at >= 1.55x).",
        )
    if days_beyond >= 10 or (days_beyond >= 7 and ratio >= 1.30):
        return (
            "High",
            f"High risk rule triggered: {days_beyond:.1f} days beyond predicted turn ({ratio:.2f}x expected selling time; threshold >= +10d or >= +7d at >= 1.30x).",
        )
    if days_beyond >= 3 or ratio >= 1.12:
        return (
            "Medium",
            f"Medium risk rule triggered: {days_beyond:.1f} days beyond predicted turn ({ratio:.2f}x expected selling time; threshold >= +3d or >= 1.12x).",
        )
    return (
        "Low",
        f"Low risk rule: inventory age ({days_in_inventory}d) is within or below predicted selling window ({predicted_days:.1f}d).",
    )


def vehicle_to_summary(v: Vehicle) -> Dict:
    price_diff_pct = round(
        ((v.listed_price - v.comparable_market_median) / max(v.comparable_market_median, 1.0)) * 100.0,
        2,
    )
    return {
        "id": v.id,
        "vin": v.vin,
        "make": v.make,
        "model": v.model,
        "trim": v.trim,
        "year": v.year,
        "mileage": v.mileage,
        "category": v.category,
        "color": v.color,
        "dealership_location": v.dealership_location,
        "listed_price": v.listed_price,
        "comparable_market_median": v.comparable_market_median,
        "price_diff_pct": price_diff_pct,
        "days_in_inventory": v.days_in_inventory,
        "predicted_days_to_sell": v.predicted_days_to_sell,
        "prediction_lower": v.prediction_lower,
        "prediction_upper": v.prediction_upper,
        "days_beyond_prediction": round(v.days_beyond_prediction, 1),
        "risk_level": v.risk_level,
        "investigation_status": v.investigation_status,
        "listing_completeness": v.listing_completeness,
        "photo_count": v.photo_count,
        "avg_brightness": v.avg_brightness,
        "avg_blur_score": v.avg_blur_score,
        "historical_days_to_sell": v.historical_days_to_sell,
    }


def vehicle_to_detail(v: Vehicle) -> Dict:
    base = vehicle_to_summary(v)
    try:
        missing_specs = json.loads(v.missing_specs_json or "[]")
    except json.JSONDecodeError:
        missing_specs = []

    base.update(
        {
            "missing_specs": missing_specs,
            "description_word_count": v.description_word_count,
            "has_service_history": v.has_service_history,
            "has_carfax_badge": v.has_carfax_badge,
            "blurry_photo_count": v.blurry_photo_count,
            "low_brightness_count": v.low_brightness_count,
            "estimated_holding_cost": round(v.days_in_inventory * DAILY_HOLDING_COST_USD, 2),
            "images": [
                {
                    "id": img.id,
                    "filename": img.filename,
                    "url_path": img.url_path,
                    "angle_label": img.angle_label,
                    "brightness": img.brightness,
                    "blur_score": img.blur_score,
                    "width": img.width,
                    "height": img.height,
                    "is_blurry": img.is_blurry,
                    "is_low_brightness": img.is_low_brightness,
                }
                for img in v.images
            ],
        }
    )
    return base


def _find_comparables(db: Session, vehicle: Vehicle, limit: int = 6) -> List[Vehicle]:
    """Find comparable vehicles in inventory: prefer same make+model, fall back to same category."""
    same_model = (
        db.query(Vehicle)
        .filter(Vehicle.id != vehicle.id, Vehicle.make == vehicle.make, Vehicle.model == vehicle.model)
        .all()
    )
    if len(same_model) >= 3:
        same_model.sort(key=lambda x: abs(x.year - vehicle.year) * 10000 + abs(x.mileage - vehicle.mileage))
        return same_model[:limit]

    same_cat = (
        db.query(Vehicle)
        .filter(Vehicle.id != vehicle.id, Vehicle.category == vehicle.category)
        .all()
    )
    same_cat.sort(
        key=lambda x: (
            0 if x.make == vehicle.make else 1,
            abs(x.year - vehicle.year) * 10000 + abs(x.mileage - vehicle.mileage),
        )
    )
    return same_cat[:limit]


def investigate_vehicle(db: Session, vehicle: Vehicle, model_mae: float) -> Dict:
    """Run the 4-signal investigation workflow and synthesize comparable benchmarks."""
    detail = vehicle_to_detail(vehicle)
    comparables = _find_comparables(db, vehicle, limit=6)
    comp_summaries = [vehicle_to_summary(c) for c in comparables]

    price_delta = vehicle.listed_price - vehicle.comparable_market_median
    price_diff_pct = detail["price_diff_pct"]
    missing_specs: List[str] = detail["missing_specs"]

    # 1. PRICE POSITION SIGNAL
    if price_diff_pct > 8.0:
        price_severity = "Critical"
        price_detected = f"Listed at {price_diff_pct:+.1f}% (${price_delta:+,.0f}) above comparable market median."
    elif price_diff_pct > 3.5:
        price_severity = "Elevated"
        price_detected = f"Listed at {price_diff_pct:+.1f}% (${price_delta:+,.0f}) above comparable market median."
    elif price_diff_pct < -3.0:
        price_severity = "Normal"
        price_detected = f"Value-positioned at {price_diff_pct:+.1f}% (${price_delta:+,.0f}) below comparable market median."
    else:
        price_severity = "Normal"
        price_detected = f"Competitively priced within market band ({price_diff_pct:+.1f}%, ${price_delta:+,.0f} vs median)."

    comp_prices = [c.listed_price for c in comparables]
    comp_avg_price = round(sum(comp_prices) / len(comp_prices), 0) if comp_prices else vehicle.comparable_market_median
    price_cov = min(95, 65 + len(comparables) * 5)

    price_signal = {
        "signal_key": "price_position",
        "title": "Price Position",
        "severity": price_severity,
        "detected": price_detected,
        "supporting_evidence": [
            f"Current listed price: ${vehicle.listed_price:,.0f}",
            f"Comparable market median benchmark: ${vehicle.comparable_market_median:,.0f}",
            f"Peer average listed price ({len(comparables)} comparable lot units): ${comp_avg_price:,.0f}",
        ],
        "impact_reasoning": (
            "Listings priced noticeably above comparable market medians may filter out price-sensitive online shoppers "
            "and delay initial inquiries, though trim scarcity or reconditioning upgrades can partially offset price sensitivity."
        ),
        "confidence_label": "High" if len(comparables) >= 3 else "Medium",
        "evidence_coverage_pct": price_cov,
        "metrics": {
            "listed_price": vehicle.listed_price,
            "market_median": vehicle.comparable_market_median,
            "price_diff_pct": price_diff_pct,
            "price_delta_usd": round(price_delta, 0),
        },
    }

    # 2. LISTING QUALITY SIGNAL
    missing_cnt = len(missing_specs)
    completeness = vehicle.listing_completeness
    word_count = vehicle.description_word_count
    missing_badges = []
    if not vehicle.has_service_history:
        missing_badges.append("Service History Record")
    if not vehicle.has_carfax_badge:
        missing_badges.append("Vehicle History Badge")

    if completeness < 65.0 or missing_cnt >= 3:
        listing_severity = "Critical"
        listing_detected = f"Incomplete listing ({completeness:.0f}% complete): {missing_cnt} specification fields missing and {word_count}-word description."
    elif completeness < 85.0 or missing_cnt >= 1 or word_count < 70 or missing_badges:
        listing_severity = "Elevated"
        listing_detected = f"Moderate listing gaps ({completeness:.0f}% complete): {missing_cnt} specification field(s) missing; description is {word_count} words."
    else:
        listing_severity = "Normal"
        listing_detected = f"Strong listing quality ({completeness:.0f}% complete) with {word_count}-word description and verified badges."

    listing_evidence = [
        f"Listing completeness score: {completeness:.1f}%",
        f"Missing specification fields ({missing_cnt}): {', '.join(missing_specs) if missing_specs else 'None'}",
        f"Description length: {word_count} words (dealership target: 95+ words)",
        f"Trust badges: Service History={'Present' if vehicle.has_service_history else 'Missing'}, Vehicle History Report={'Present' if vehicle.has_carfax_badge else 'Missing'}",
    ]

    listing_signal = {
        "signal_key": "listing_quality",
        "title": "Listing Quality",
        "severity": listing_severity,
        "detected": listing_detected,
        "supporting_evidence": listing_evidence,
        "impact_reasoning": (
            "Missing structured specifications and brief descriptions may exclude the vehicle from buyer attribute filters "
            "and leave shoppers uncertain about trim features or maintenance history."
        ),
        "confidence_label": "High",
        "evidence_coverage_pct": 96,
        "metrics": {
            "completeness": completeness,
            "missing_count": missing_cnt,
            "word_count": word_count,
            "missing_specs": missing_specs,
        },
    }

    # 3. PHOTO QUALITY SIGNAL (OpenCV)
    photo_issues = []
    if vehicle.photo_count < 6:
        photo_issues.append(f"low photo count ({vehicle.photo_count} vs 8+ recommended)")
    if vehicle.avg_brightness < 85.0 or vehicle.low_brightness_count > 0:
        photo_issues.append(
            f"low brightness (avg {vehicle.avg_brightness:.1f}/255; {vehicle.low_brightness_count}/{vehicle.photo_count} dark frames)"
        )
    if vehicle.avg_blur_score < 95.0 or vehicle.blurry_photo_count > 0:
        photo_issues.append(
            f"image blur detected (Laplacian variance {vehicle.avg_blur_score:.1f}; {vehicle.blurry_photo_count}/{vehicle.photo_count} blurry frames)"
        )

    if len(photo_issues) >= 2 or vehicle.photo_count < 4:
        photo_severity = "Critical"
        photo_detected = f"Multiple presentation issues detected via OpenCV: {'; '.join(photo_issues)}."
    elif len(photo_issues) == 1:
        photo_severity = "Elevated"
        photo_detected = f"Photo presentation issue detected via OpenCV: {photo_issues[0]}."
    else:
        photo_severity = "Normal"
        photo_detected = f"Healthy photo set ({vehicle.photo_count} sharp, well-lit images; brightness {vehicle.avg_brightness:.0f}/255, blur score {vehicle.avg_blur_score:.0f})."

    photo_signal = {
        "signal_key": "photo_quality",
        "title": "Photo Quality",
        "severity": photo_severity,
        "detected": photo_detected,
        "supporting_evidence": [
            f"Available photographs: {vehicle.photo_count} frames",
            f"OpenCV mean grayscale brightness: {vehicle.avg_brightness:.1f} / 255 (threshold >= 85.0)",
            f"OpenCV Laplacian blur variance: {vehicle.avg_blur_score:.1f} (threshold >= 95.0; higher is sharper)",
            f"Flagged frames: {vehicle.low_brightness_count} underexposed, {vehicle.blurry_photo_count} blurry",
        ],
        "impact_reasoning": (
            "Vehicles with fewer photographs, dark exposure, or soft focus often experience lower thumbnail click-through rates, "
            "which may delay showroom test-drive bookings even when mechanical condition is solid."
        ),
        "confidence_label": "High" if vehicle.photo_count > 0 else "Medium",
        "evidence_coverage_pct": 94 if vehicle.photo_count > 0 else 60,
        "metrics": {
            "photo_count": vehicle.photo_count,
            "avg_brightness": vehicle.avg_brightness,
            "avg_blur_score": vehicle.avg_blur_score,
            "low_brightness_count": vehicle.low_brightness_count,
            "blurry_photo_count": vehicle.blurry_photo_count,
        },
    }

    # 4. MARKET SIGNALS
    peer_mileages = [c.mileage for c in comparables]
    peer_days = [c.days_in_inventory for c in comparables]
    peer_avg_mileage = round(sum(peer_mileages) / len(peer_mileages), 0) if peer_mileages else vehicle.mileage
    peer_avg_days = round(sum(peer_days) / len(peer_days), 1) if peer_days else vehicle.days_in_inventory
    mileage_diff_pct = (
        round((vehicle.mileage - peer_avg_mileage) / max(peer_avg_mileage, 1.0) * 100.0, 1)
        if comparables
        else 0.0
    )

    same_cat_location_count = (
        db.query(Vehicle)
        .filter(
            Vehicle.category == vehicle.category,
            Vehicle.dealership_location == vehicle.dealership_location,
        )
        .count()
    )
    vehicle_age = CURRENT_YEAR - vehicle.year

    market_flags = []
    if mileage_diff_pct > 15.0:
        market_flags.append(f"mileage is {mileage_diff_pct:+.1f}% higher than comparable lot peers")
    if same_cat_location_count >= 12:
        market_flags.append(f"high local supply ({same_cat_location_count} {vehicle.category} units at {vehicle.dealership_location})")
    if vehicle_age >= 6:
        market_flags.append(f"{vehicle_age}-year-old model typically faces slower financing demand")

    if len(market_flags) >= 2:
        market_severity = "Elevated"
        market_detected = f"Market headwinds observed: {'; '.join(market_flags)}."
    elif len(market_flags) == 1:
        market_severity = "Watch"
        market_detected = f"Moderate market context factor: {market_flags[0]}."
    else:
        market_severity = "Normal"
        market_detected = f"Favorable peer positioning: mileage ({vehicle.mileage:,} mi) and age ({vehicle_age} yrs) align with comparable {vehicle.category} demand."

    market_cov = min(90, 52 + len(comparables) * 6)
    market_signal = {
        "signal_key": "market_signals",
        "title": "Market Signals",
        "severity": market_severity,
        "detected": market_detected,
        "supporting_evidence": [
            f"Compared against {len(comparables)} similar {vehicle.category} / {vehicle.make} vehicles in active dataset",
            f"Vehicle mileage: {vehicle.mileage:,} mi vs peer average {peer_avg_mileage:,.0f} mi ({mileage_diff_pct:+.1f}%)",
            f"Comparable peer average lot age: {peer_avg_days:.1f} days",
            f"Local lot supply at {vehicle.dealership_location}: {same_cat_location_count} {vehicle.category} units",
        ],
        "impact_reasoning": (
            "Higher mileage relative to nearby alternatives or concentrated local category supply is associated with "
            "longer buyer comparison cycles; market correlation does not imply a single defect."
        ),
        "confidence_label": "Medium" if len(comparables) < 4 else "High",
        "evidence_coverage_pct": market_cov,
        "metrics": {
            "peer_count": len(comparables),
            "peer_avg_mileage": peer_avg_mileage,
            "peer_avg_days": peer_avg_days,
            "mileage_diff_pct": mileage_diff_pct,
            "local_category_supply": same_cat_location_count,
        },
    }

    signals = [price_signal, listing_signal, photo_signal, market_signal]

    # Risk rule summary & anomaly flag
    risk_level, risk_rule = compute_risk_level(vehicle.days_in_inventory, vehicle.predicted_days_to_sell)
    is_anomaly = vehicle.days_beyond_prediction >= 3.0

    if is_anomaly:
        anomaly_summary = (
            f"Aging anomaly detected: {vehicle.days_in_inventory} days on lot exceeds the ML predicted turn window "
            f"of {vehicle.predicted_days_to_sell:.1f} days (estimate range {vehicle.prediction_lower:.0f}–{vehicle.prediction_upper:.0f} days) "
            f"by +{vehicle.days_beyond_prediction:.1f} days."
        )
    else:
        anomaly_summary = (
            f"Within normal turn pace: {vehicle.days_in_inventory} days on lot vs predicted "
            f"{vehicle.predicted_days_to_sell:.1f} days (estimate range {vehicle.prediction_lower:.0f}–{vehicle.prediction_upper:.0f} days)."
        )

    # Suggested human-review actions mapped from detected signals
    suggested_actions = []
    if price_severity in ("Elevated", "Critical"):
        suggested_actions.append(
            {
                "action_type": "Review vehicle pricing",
                "priority": "Critical" if price_severity == "Critical" else "High",
                "reason": f"Listed {price_diff_pct:+.1f}% (${price_delta:+,.0f}) above comparable market median of ${vehicle.comparable_market_median:,.0f}.",
            }
        )
    if missing_cnt > 0 or not vehicle.has_service_history or not vehicle.has_carfax_badge:
        suggested_actions.append(
            {
                "action_type": "Verify vehicle specifications",
                "priority": "High" if missing_cnt >= 2 else "Medium",
                "reason": f"Missing {missing_cnt} spec field(s): {', '.join(missing_specs) if missing_specs else 'Trust badge verification needed'}.",
            }
        )
    if word_count < 85:
        suggested_actions.append(
            {
                "action_type": "Improve listing description",
                "priority": "Medium",
                "reason": f"Current description is only {word_count} words; expanding trim and condition details may improve shopper engagement.",
            }
        )
    if photo_severity in ("Elevated", "Critical"):
        suggested_actions.append(
            {
                "action_type": "Upload additional vehicle photographs",
                "priority": "High" if photo_severity == "Critical" else "Medium",
                "reason": photo_detected,
            }
        )
    if market_severity in ("Watch", "Elevated") or not suggested_actions:
        suggested_actions.append(
            {
                "action_type": "Review comparable inventory",
                "priority": "Medium" if market_severity != "Normal" else "Low",
                "reason": f"Benchmark against {len(comparables)} peer units averaging {peer_avg_days:.1f} days on lot.",
            }
        )

    return {
        "vehicle": detail,
        "is_aging_anomaly": is_anomaly,
        "anomaly_summary": anomaly_summary,
        "risk_rule_applied": risk_rule,
        "signals": signals,
        "comparable_vehicles": comp_summaries,
        "suggested_actions": suggested_actions,
        "model_mae": model_mae,
        "synthetic_notice": SYNTHETIC_DATA_NOTICE,
    }


def generate_explanation(db: Session, vehicle: Vehicle, model_mae: float) -> Dict:
    """
    Dynamically synthesize an evidence-backed, transparent explanation from computed signals.
    Distinguishes direct telemetry from statistical estimates and avoids causal overclaims.
    Works 100% locally without external API keys.
    """
    inv = investigate_vehicle(db, vehicle, model_mae)
    signals = inv["signals"]
    detail = inv["vehicle"]

    severity_rank = {"Critical": 0, "Elevated": 1, "Watch": 2, "Normal": 3}
    ranked_signals = sorted(signals, key=lambda s: severity_rank.get(s["severity"], 4))

    flagged = [s for s in ranked_signals if s["severity"] != "Normal"]
    days_beyond = vehicle.days_beyond_prediction

    if days_beyond >= 3.0:
        headline = (
            f"Vehicle {vehicle.id} ({vehicle.year} {vehicle.make} {vehicle.model}) has remained in inventory for "
            f"{vehicle.days_in_inventory} days, compared with its predicted selling period of "
            f"{vehicle.predicted_days_to_sell:.0f} days ({days_beyond:+.0f} days beyond estimate)."
        )
    else:
        headline = (
            f"Vehicle {vehicle.id} ({vehicle.year} {vehicle.make} {vehicle.model}) has been in inventory for "
            f"{vehicle.days_in_inventory} days, tracking within its predicted selling period of "
            f"{vehicle.predicted_days_to_sell:.0f} days."
        )

    evidence_type_map = {
        "price_position": "Comparable Benchmark",
        "listing_quality": "Observed Telemetry",
        "photo_quality": "Observed Telemetry",
        "market_signals": "Comparable Benchmark",
    }

    contributing = []
    for s in (flagged if flagged else ranked_signals[:2]):
        contributing.append(
            {
                "signal_title": s["title"],
                "severity": s["severity"],
                "observation": s["detected"],
                "evidence_type": evidence_type_map.get(s["signal_key"], "Observed Telemetry"),
            }
        )

    if flagged:
        top_titles = ", ".join(s["title"].lower() for s in flagged[:2])
        narrative = (
            f"Automated screening flagged {len(flagged)} potential contributing signal(s), led by {top_titles}. "
            f"These observations reflect correlations seen across similar synthetic inventory records rather than guaranteed causes; "
            f"human review of pricing context and vehicle condition is recommended before making listing adjustments."
        )
    else:
        narrative = (
            f"No major friction signals were detected across pricing, listing completeness, OpenCV photo telemetry, or local peer positioning. "
            f"Continue routine monitoring within the expected {vehicle.prediction_lower:.0f}–{vehicle.prediction_upper:.0f} day turn window."
        )

    evidence_vs_assumptions = [
        f"Directly observed: Listed price (${vehicle.listed_price:,.0f}), {vehicle.days_in_inventory} days on lot, {vehicle.listing_completeness:.0f}% spec completeness, and OpenCV photo metrics ({vehicle.photo_count} photos, brightness {vehicle.avg_brightness:.1f}/255, blur score {vehicle.avg_blur_score:.1f}).",
        f"Comparable benchmark: Market median (${vehicle.comparable_market_median:,.0f}) and {inv['signals'][3]['metrics']['peer_count']} peer unit(s) in the active dataset.",
        f"Statistical estimate (with uncertainty): Predicted turn time of {vehicle.predicted_days_to_sell:.1f} days (interval {vehicle.prediction_lower:.0f}–{vehicle.prediction_upper:.0f} days based on holdout MAE ±{model_mae:.2f} days). Signal correlations do not prove single-factor causation.",
    ]

    prioritized_steps = [
        f"{idx + 1}. {act['action_type']} ({act['priority']} priority): {act['reason']}"
        for idx, act in enumerate(inv["suggested_actions"])
    ]

    return {
        "vehicle_id": vehicle.id,
        "headline": headline,
        "narrative_summary": narrative,
        "contributing_signals": contributing,
        "evidence_vs_assumptions": evidence_vs_assumptions,
        "prioritized_next_steps": prioritized_steps,
        "prediction_uncertainty_note": (
            f"Expected days-to-sell is a Scikit-learn regression estimate trained on synthetic historical turn data "
            f"(validation MAE: ±{model_mae:.2f} days). LotLens never modifies prices or publishes listings automatically."
        ),
        "generation_mode": "Deterministic Evidence-Backed Engine (Offline-Ready)",
        "generated_at": datetime.now(timezone.utc),
    }
