from typing import Any, Dict, List, Optional

SHC_SOURCE_ATTRIBUTION = (
    "Soil Health Card (SHC) Scheme — Dept. of Agriculture & Farmers Welfare, Govt. of India / ICAR"
)
SHC_DOSAGE_DISCLAIMER = (
    "AGRONEX interprets soil test values using official Soil Health Card critical limits for educational awareness. "
    "It does not prescribe fertilizer dosages; follow your official Soil Health Card crop table or consult your "
    "local Karnataka KVK / Raitha Samparka Kendra (RSK) before applying nutrients or soil amendments."
)

SHC_REFERENCE_TABLE: List[Dict[str, str]] = [
    {"parameter": "pH (1:2.5)", "unit": "pH", "low_or_deficient": "< 6.0 (Acidic)", "medium_or_normal": "6.0 – 7.5 (Normal)", "high_or_excess": "> 7.5 (Alkaline)"},
    {"parameter": "Electrical Conductivity (EC)", "unit": "dS/m", "low_or_deficient": "-", "medium_or_normal": "< 1.0 (Normal)", "high_or_excess": "1.0 – 2.0 Critical / > 2.0 Saline"},
    {"parameter": "Organic Carbon (OC)", "unit": "%", "low_or_deficient": "< 0.50%", "medium_or_normal": "0.50 – 0.75%", "high_or_excess": "> 0.75%"},
    {"parameter": "Available Nitrogen (N)", "unit": "kg/ha", "low_or_deficient": "< 280", "medium_or_normal": "280 – 560", "high_or_excess": "> 560"},
    {"parameter": "Available Phosphorus (P)", "unit": "kg/ha", "low_or_deficient": "< 10", "medium_or_normal": "10 – 25", "high_or_excess": "> 25"},
    {"parameter": "Available Potassium (K)", "unit": "kg/ha", "low_or_deficient": "< 110", "medium_or_normal": "110 – 280", "high_or_excess": "> 280"},
    {"parameter": "Available Sulphur (S)", "unit": "ppm", "low_or_deficient": "< 10", "medium_or_normal": "10 – 20", "high_or_excess": "> 20"},
    {"parameter": "Zinc (Zn)", "unit": "ppm", "low_or_deficient": "< 0.6", "medium_or_normal": ">= 0.6 Sufficient", "high_or_excess": "-"},
    {"parameter": "Iron (Fe)", "unit": "ppm", "low_or_deficient": "< 4.5", "medium_or_normal": ">= 4.5 Sufficient", "high_or_excess": "-"},
    {"parameter": "Boron (B)", "unit": "ppm", "low_or_deficient": "< 0.5", "medium_or_normal": "0.5 – 1.0", "high_or_excess": "> 1.0"},
    {"parameter": "Copper (Cu)", "unit": "ppm", "low_or_deficient": "< 0.2", "medium_or_normal": ">= 0.2 Sufficient", "high_or_excess": "-"},
    {"parameter": "Manganese (Mn)", "unit": "ppm", "low_or_deficient": "< 1.0", "medium_or_normal": ">= 1.0 Sufficient", "high_or_excess": "-"},
]


def interpret_soil_record(
    ph_level: Optional[float],
    ec_ds_m: Optional[float],
    organic_carbon_pct: Optional[float],
    nitrogen_kg_ha: Optional[float],
    phosphorus_kg_ha: Optional[float],
    potassium_kg_ha: Optional[float],
    micronutrients: Optional[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Evaluate soil metrics against ICAR / Soil Health Card critical limits."""
    results: List[Dict[str, Any]] = []

    if ph_level is not None:
        if ph_level < 5.0:
            rating, tone, desc = "Strongly Acidic", "error", "Strongly acidic soil can restrict nutrient availability and root growth."
        elif ph_level < 6.0:
            rating, tone, desc = "Moderately Acidic", "warning", "Moderately acidic; typical in parts of coastal/Malnad Karnataka. Verify amendment need with KVK."
        elif ph_level <= 7.5:
            rating, tone, desc = "Normal / Neutral", "success", "Ideal pH range (6.0–7.5) for nutrient uptake across most crops."
        elif ph_level <= 8.5:
            rating, tone, desc = "Moderately Alkaline", "warning", "Moderately alkaline; phosphorus and micronutrient availability may decline."
        else:
            rating, tone, desc = "Strongly Alkaline / Sodic", "error", "Strongly alkaline soil; seek KVK reclamation guidance."
        results.append({
            "parameter": "ph_level",
            "label": "Soil Reaction (pH)",
            "value": ph_level,
            "unit": "pH",
            "rating": rating,
            "tone": tone,
            "reference_range": "6.0 – 7.5 Normal (SHC)",
            "explanation": desc,
        })

    if ec_ds_m is not None:
        if ec_ds_m < 1.0:
            rating, tone, desc = "Normal (Non-Saline)", "success", "Safe soluble salt level for most crops."
        elif ec_ds_m <= 2.0:
            rating, tone, desc = "Critical for Salt-Sensitive Crops", "warning", "Moderate soluble salts; monitor sensitive horticultural crops and drainage."
        else:
            rating, tone, desc = "Saline / Injurious", "error", "Elevated salinity (> 2.0 dS/m) can impair germination and yield."
        results.append({
            "parameter": "ec_ds_m",
            "label": "Electrical Conductivity (EC)",
            "value": ec_ds_m,
            "unit": "dS/m",
            "rating": rating,
            "tone": tone,
            "reference_range": "< 1.0 dS/m Normal (SHC)",
            "explanation": desc,
        })

    if organic_carbon_pct is not None:
        if organic_carbon_pct < 0.5:
            rating, tone, desc = "Low", "warning", "Low organic carbon (< 0.50%); organic manures, compost, and mulching help build soil health."
        elif organic_carbon_pct <= 0.75:
            rating, tone, desc = "Medium", "neutral", "Moderate organic carbon; maintain regular organic matter recycling."
        else:
            rating, tone, desc = "High", "success", "Sufficient organic carbon (> 0.75%) supporting soil structure and microbes."
        results.append({
            "parameter": "organic_carbon_pct",
            "label": "Organic Carbon (OC)",
            "value": organic_carbon_pct,
            "unit": "%",
            "rating": rating,
            "tone": tone,
            "reference_range": "0.50 – 0.75% Medium (SHC)",
            "explanation": desc,
        })

    def _npk_band(val: float, low_cut: float, high_cut: float) -> tuple:
        if val < low_cut:
            return "Low", "warning", f"Below SHC medium threshold ({low_cut} kg/ha)."
        if val <= high_cut:
            return "Medium", "success", f"Within standard SHC medium range ({low_cut}–{high_cut} kg/ha)."
        return "High", "neutral", f"Above SHC medium threshold (> {high_cut} kg/ha); avoid excess application."

    if nitrogen_kg_ha is not None:
        r, t, d = _npk_band(nitrogen_kg_ha, 280.0, 560.0)
        results.append({
            "parameter": "nitrogen_kg_ha",
            "label": "Available Nitrogen (N)",
            "value": nitrogen_kg_ha,
            "unit": "kg/ha",
            "rating": r,
            "tone": t,
            "reference_range": "280 – 560 kg/ha Medium (SHC)",
            "explanation": d,
        })

    if phosphorus_kg_ha is not None:
        r, t, d = _npk_band(phosphorus_kg_ha, 10.0, 25.0)
        results.append({
            "parameter": "phosphorus_kg_ha",
            "label": "Available Phosphorus (P)",
            "value": phosphorus_kg_ha,
            "unit": "kg/ha",
            "rating": r,
            "tone": t,
            "reference_range": "10 – 25 kg/ha Medium (SHC)",
            "explanation": d,
        })

    if potassium_kg_ha is not None:
        r, t, d = _npk_band(potassium_kg_ha, 110.0, 280.0)
        results.append({
            "parameter": "potassium_kg_ha",
            "label": "Available Potassium (K)",
            "value": potassium_kg_ha,
            "unit": "kg/ha",
            "rating": r,
            "tone": t,
            "reference_range": "110 – 280 kg/ha Medium (SHC)",
            "explanation": d,
        })

    micro = micronutrients or {}
    micro_rules = [
        ("sulphur_ppm", "Available Sulphur (S)", 10.0, 20.0, "10 – 20 ppm Medium (SHC)"),
        ("zinc_ppm", "Zinc (Zn)", 0.6, None, ">= 0.6 ppm Sufficient (SHC; some ICAR updates 0.9 ppm)"),
        ("iron_ppm", "Iron (Fe)", 4.5, None, ">= 4.5 ppm Sufficient (SHC)"),
        ("boron_ppm", "Boron (B)", 0.5, 1.0, "0.5 – 1.0 ppm Medium (SHC)"),
        ("copper_ppm", "Copper (Cu)", 0.2, None, ">= 0.2 ppm Sufficient (SHC)"),
        ("manganese_ppm", "Manganese (Mn)", 1.0, None, ">= 1.0 ppm Sufficient (SHC)"),
    ]
    for key, label, low_limit, high_limit, ref in micro_rules:
        raw_val = micro.get(key)
        if raw_val is None:
            continue
        val = float(raw_val)
        if val < low_limit:
            rating, tone, desc = "Deficient", "warning", f"Below critical SHC threshold ({low_limit} ppm)."
        elif high_limit is not None and val <= high_limit:
            rating, tone, desc = "Medium", "success", f"Within SHC medium range ({low_limit}–{high_limit} ppm)."
        else:
            rating, tone, desc = "Sufficient", "success", f"Meets or exceeds critical threshold ({low_limit} ppm)."
        results.append({
            "parameter": key,
            "label": label,
            "value": val,
            "unit": "ppm",
            "rating": rating,
            "tone": tone,
            "reference_range": ref,
            "explanation": desc,
        })

    return results
