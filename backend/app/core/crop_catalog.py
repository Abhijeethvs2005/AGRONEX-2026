from typing import Dict, List, Optional

GENERAL_ADVISORY_LIMITATION = (
    "Verified varietal and lifecycle stage reference only. AGRONEX does not generate "
    "unverified fertilizer dosages or rigid crop calendars. Consult your local Karnataka "
    "Krishi Vigyan Kendra (KVK), Raitha Samparka Kendra (RSK), or Soil Health Card report "
    "for site-specific nutrient and irrigation schedules."
)

VERIFIED_CROP_CATALOG: List[Dict[str, object]] = [
    {
        "crop_name": "Arecanut",
        "scientific_name": "Areca catechu",
        "source_authority": "ICAR-CPCRI Regional Station, Vittal, Karnataka",
        "recommended_seasons": ["Perennial", "Kharif"],
        "recommended_varieties": [
            "Mangala",
            "Sumangala",
            "Sreemangala",
            "Mohitnagar",
            "Swarnamangala",
            "Madhuramangala",
            "Shatamangala",
            "VTLAH-1",
            "VTLAH-2",
        ],
        "lifecycle_stages": [
            "Nursery (0–1 Year)",
            "Pre-bearing / Juvenile (1–4 Years)",
            "Bearing / Productive (5th Year Onward)",
            "Senile (30+ Years)",
        ],
        "notes": "Commonly grown in Coastal, Malnad, and Maidan tracts of Karnataka; frequently intercropped with black pepper or banana.",
    },
    {
        "crop_name": "Coconut",
        "scientific_name": "Cocos nucifera",
        "source_authority": "ICAR-CPCRI & UAS Bengaluru",
        "recommended_seasons": ["Perennial", "Kharif"],
        "recommended_varieties": [
            "West Coast Tall (WCT)",
            "Chandra Sankara (TxD)",
            "Chandrakalpa",
            "Kera Chandra",
            "Kalpa Pratibha",
            "Kalpa Haritha",
            "Kalpa Samrudhi",
            "Kalpatharu",
        ],
        "lifecycle_stages": [
            "Nursery (0–1 Year)",
            "Juvenile / Non-bearing (3–7 Years)",
            "Bearing / Productive",
            "Economic Maturity & Senile",
        ],
        "notes": "Hybrids typically initiate bearing in 3–4 years while tall varieties start bearing in 5–7 years.",
    },
    {
        "crop_name": "Paddy",
        "scientific_name": "Oryza sativa",
        "source_authority": "UAS Bengaluru & UAS Raichur (Karnataka)",
        "recommended_seasons": ["Kharif", "Rabi", "Summer"],
        "recommended_varieties": [
            "GNV 10-89",
            "BPT-5204 (Samba Mahsuri)",
            "RNR-15048",
            "KRH-2",
            "Jyothi",
        ],
        "lifecycle_stages": [
            "Nursery / Sowing",
            "Transplanting & Establishment",
            "Active Tillering",
            "Panicle Initiation & Flowering",
            "Grain Filling & Maturity",
            "Harvest",
        ],
        "notes": "Kharif and Rabi/Summer irrigated paddy across Cauvery, Tungabhadra, Krishna, and Malnad zones.",
    },
    {
        "crop_name": "Banana",
        "scientific_name": "Musa spp.",
        "source_authority": "ICAR-NRCB & Karnataka Horticultural Universities",
        "recommended_seasons": ["Perennial", "Kharif", "Rabi"],
        "recommended_varieties": [
            "Grand Naine (G9)",
            "Elakki Bale",
            "Nanjangud Rasthali",
            "Robusta",
            "Karpuravalli",
            "Kaveri Nadan",
            "Kaveri Thangam",
            "Kaveri Kalki",
            "Udhayam",
        ],
        "lifecycle_stages": [
            "Planting & Establishment",
            "Vegetative Growth & Suckering",
            "Shooting / Bunch Emergence",
            "Bunch Development & Maturity",
            "Harvest",
        ],
        "notes": "Cultivated both as a sole crop and as an intercrop in young coconut/arecanut plantations.",
    },
    {
        "crop_name": "Cashew",
        "scientific_name": "Anacardium occidentale",
        "source_authority": "ICAR-DCR (Directorate of Cashew Research), Puttur, Karnataka",
        "recommended_seasons": ["Perennial", "Kharif"],
        "recommended_varieties": [
            "Bhaskara",
            "Ullal-3",
            "Vengurla-4 (V-4)",
            "Vengurla-7 (V-7)",
            "NRCC Selection-1",
            "NRCC Selection-2",
        ],
        "lifecycle_stages": [
            "Nursery / Softwood Grafting (0–1 Year)",
            "Establishment & Pre-bearing (1–2 Years)",
            "Early Bearing (3rd Year)",
            "Peak Productive (5th–15th Year)",
            "Senile (25+ Years)",
        ],
        "notes": "Recommended for coastal and hill/transition tracts of Karnataka using softwood grafts.",
    },
    {
        "crop_name": "Black pepper",
        "scientific_name": "Piper nigrum",
        "source_authority": "ICAR-IISR & ICAR-CPCRI",
        "recommended_seasons": ["Perennial", "Kharif"],
        "recommended_varieties": [
            "Panniyur-1",
            "IISR Sreekara",
            "IISR Subhakara",
            "Panchami",
            "Pournami",
            "IISR Chandra",
        ],
        "lifecycle_stages": [
            "Nursery / Rooted Cuttings",
            "Establishment & Training on Standards (1st Year)",
            "Early Bearing (2nd Year)",
            "Commercial Bearing (3rd Year Onward)",
        ],
        "notes": "Widely grown as a mixed crop trained on arecanut, coconut, or silver oak standards in Karnataka.",
    },
]

_CROP_LOOKUP = {
    str(entry["crop_name"]).lower(): entry for entry in VERIFIED_CROP_CATALOG
}


def evaluate_crop_support(crop_name: str, variety: Optional[str]) -> Dict[str, object]:
    """Return ICAR/UAS verification status and clear limitation notice for a crop/variety."""
    entry = _CROP_LOOKUP.get(crop_name.strip().lower())
    if entry is None:
        return {
            "crop_supported": False,
            "variety_verified": False,
            "source_authority": None,
            "lifecycle_stages": [],
            "limitation_notice": (
                f"'{crop_name}' is not in AGRONEX's verified Karnataka ICAR/UAS priority catalog yet. "
                "You can still record and track your own activities, but no pre-verified lifecycle stages "
                "or variety metadata are available. Consult your local KVK for crop-specific guidance."
            ),
        }

    varieties = list(entry["recommended_varieties"])  # type: ignore[arg-type]
    cleaned_variety = variety.strip() if variety else None
    variety_verified = False
    if cleaned_variety:
        variety_verified = any(v.lower() == cleaned_variety.lower() for v in varieties)

    if cleaned_variety and not variety_verified:
        notice = (
            f"Variety '{cleaned_variety}' is not listed among AGRONEX's verified {entry['source_authority']} "
            f"selections for {entry['crop_name']}. Local performance data may be missing; verify suitability "
            "with your district KVK or Raitha Samparka Kendra. " + GENERAL_ADVISORY_LIMITATION
        )
    elif not cleaned_variety:
        notice = (
            f"No specific variety selected for {entry['crop_name']}. " + GENERAL_ADVISORY_LIMITATION
        )
    else:
        notice = GENERAL_ADVISORY_LIMITATION

    return {
        "crop_supported": True,
        "variety_verified": variety_verified,
        "source_authority": str(entry["source_authority"]),
        "lifecycle_stages": list(entry["lifecycle_stages"]),  # type: ignore[arg-type]
        "limitation_notice": notice,
    }
