export const KARNATAKA_DISTRICTS = [
  "Bagalkot",
  "Ballari",
  "Belagavi",
  "Bengaluru Rural",
  "Bengaluru Urban",
  "Bidar",
  "Chamarajanagar",
  "Chikkaballapur",
  "Chikkamagaluru",
  "Chitradurga",
  "Dakshina Kannada",
  "Davanagere",
  "Dharwad",
  "Gadag",
  "Hassan",
  "Haveri",
  "Kalaburagi",
  "Kodagu",
  "Kolar",
  "Koppal",
  "Mandya",
  "Mysuru",
  "Raichur",
  "Ramanagara",
  "Shivamogga",
  "Tumakuru",
  "Udupi",
  "Uttara Kannada",
  "Vijayanagara",
  "Vijayapura",
  "Yadgir",
];

export const SUPPORTED_LANGUAGES = [
  { value: "en", label: "English", nativeName: "English", englishName: "English", bcp47: "en-IN" },
  { value: "hi", label: "हिन्दी (Hindi)", nativeName: "हिन्दी", englishName: "Hindi", bcp47: "hi-IN" },
  { value: "kn", label: "ಕನ್ನಡ (Kannada)", nativeName: "ಕನ್ನಡ", englishName: "Kannada", bcp47: "kn-IN" },
  { value: "te", label: "తెలుగు (Telugu)", nativeName: "తెలుగు", englishName: "Telugu", bcp47: "te-IN" },
  { value: "ta", label: "தமிழ் (Tamil)", nativeName: "தமிழ்", englishName: "Tamil", bcp47: "ta-IN" },
  { value: "ml", label: "മലയാളം (Malayalam)", nativeName: "മലയാളം", englishName: "Malayalam", bcp47: "ml-IN" },
  { value: "mr", label: "मराठी (Marathi)", nativeName: "मराठी", englishName: "Marathi", bcp47: "mr-IN" },
  { value: "gu", label: "ગુજરાતી (Gujarati)", nativeName: "ગુજરાતી", englishName: "Gujarati", bcp47: "gu-IN" },
  { value: "bn", label: "বাংলা (Bengali)", nativeName: "বাংলা", englishName: "Bengali", bcp47: "bn-IN" },
  { value: "pa", label: "ਪੰਜਾਬੀ (Punjabi)", nativeName: "ਪੰਜਾਬੀ", englishName: "Punjabi", bcp47: "pa-IN" },
  { value: "or", label: "ଓଡ଼ିଆ (Odia)", nativeName: "ଓଡ଼ିଆ", englishName: "Odia", bcp47: "or-IN" },
  { value: "as", label: "অসমীয়া (Assamese)", nativeName: "অসমীয়া", englishName: "Assamese", bcp47: "as-IN" },
];

export const LANGUAGE_OPTIONS = SUPPORTED_LANGUAGES;

export const FARMER_CATEGORIES = [
  { value: "", label: "Prefer not to specify (Optional)" },
  { value: "marginal", label: "Marginal (< 1 Hectare / < 2.5 Acres)" },
  { value: "small", label: "Small (1 – 2 Hectares / 2.5 – 5 Acres)" },
  { value: "semi_medium", label: "Semi-Medium (2 – 4 Hectares)" },
  { value: "medium", label: "Medium (4 – 10 Hectares)" },
  { value: "large", label: "Large (> 10 Hectares)" },
];

export const AREA_UNITS = [
  { value: "acres", label: "Acres" },
  { value: "guntas", label: "Guntas (40 Guntas = 1 Acre)" },
  { value: "hectares", label: "Hectares" },
];

export const SOIL_TYPES = [
  "",
  "Red Sandy Loam",
  "Red Loamy Soil",
  "Black Cotton Soil (Vertisol)",
  "Laterite Soil",
  "Alluvial Soil",
  "Coastal Sandy Loam",
];

export const IRRIGATION_TYPES = [
  { value: "rainfed", label: "Rainfed" },
  { value: "canal", label: "Canal Irrigation" },
  { value: "borewell", label: "Borewell / Open Well" },
  { value: "drip", label: "Drip Irrigation" },
  { value: "sprinkler", label: "Sprinkler" },
  { value: "mixed", label: "Mixed" },
];
