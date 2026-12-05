from typing import Dict, List

DATASET_METADATA: List[Dict[str, str]] = [
    {
        "name": "PlantVillage",
        "license": "CC0 1.0 Universal (Public Domain Dedication)",
        "attribution": "Hughes & Salathé (2015), Penn State / PlantVillage Open Access Repository",
        "coverage": "14 crop species, 38 disease/healthy classes (~54,306 lab-background images)",
        "limitations": (
            "Captured against uniform laboratory backgrounds; models trained solely on PlantVillage "
            "suffer significant accuracy drops under field lighting, occlusion, and multi-symptom conditions."
        ),
    },
    {
        "name": "PlantDoc",
        "license": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
        "attribution": "Singh et al. (2020), IIT Gandhinagar — PlantDoc: A Dataset for Visual Plant Disease Detection",
        "coverage": "13 plant species, 27 classes (~2,598 web-scraped real-world field images)",
        "limitations": (
            "Web-scraped images introduce label noise and small sample counts in some classes; "
            "does not cover regional South Indian / Karnataka plantation or millet cultivars."
        ),
    },
]

# Crops present in PlantVillage / PlantDoc open datasets
DATASET_COVERED_CROPS: List[str] = [
    "Tomato",
    "Potato",
    "Bell Pepper",
    "Corn",
    "Maize",
    "Grape",
    "Apple",
    "Peach",
    "Cherry",
    "Orange",
    "Soybean",
    "Squash",
    "Strawberry",
    "Blueberry",
    "Raspberry",
]

# Priority Karnataka crops NOT covered by standard PlantVillage / PlantDoc
UNSUPPORTED_KARNATAKA_CROPS: List[str] = [
    "Arecanut",
    "Coconut",
    "Paddy",
    "Banana",
    "Cashew",
    "Black pepper",
    "Ragi",
    "Tur",
]

DIAGNOSIS_DISCLAIMER = (
    "AI Crop Doctor is an educational screening aid ONLY and NEVER provides a confirmed plant disease "
    "diagnosis. Nutrient deficiencies, soil acidity, moisture stress, and overlapping field infections "
    "can resemble leaf diseases. Consult your local Karnataka KVK, Raitha Samparka Kendra (RSK), or "
    "plant pathologist before applying pesticides or fungicides."
)


def is_crop_supported_by_datasets(crop_name: str) -> bool:
    """Check whether the crop is represented in PlantVillage or PlantDoc."""
    cleaned = crop_name.strip().lower()
    return any(c.lower() == cleaned for c in DATASET_COVERED_CROPS)


def get_educational_scouting_guidance(crop_name: str) -> str:
    """Return safe, non-prescriptive educational field scouting notes."""
    lower = crop_name.strip().lower()
    if lower in {"arecanut", "coconut", "black pepper", "cashew", "banana", "paddy"}:
        return (
            f"{crop_name} is not covered by PlantVillage or PlantDoc open datasets. "
            "Inspect both upper and lower leaf surfaces, stem/collar base, and field drainage, and share "
            "clear photos or physical samples with your nearest Karnataka KVK / CPCRI / UAS specialist."
        )
    return (
        "Inspect multiple leaves (young vs. older foliage), stem lesions, and root moisture before drawing "
        "conclusions. Confirm suspected fungal or bacterial symptoms with a KVK specialist."
    )
