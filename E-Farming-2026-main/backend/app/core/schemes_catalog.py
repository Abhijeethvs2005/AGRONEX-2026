from datetime import datetime, timezone
from typing import Any, Dict, List

VERIFIED_TIMESTAMP = datetime(2026, 12, 5, 0, 0, tzinfo=timezone.utc)

KARNATAKA_TALUKS_BY_DISTRICT: Dict[str, List[str]] = {
    "Bagalkot": ["Bagalkot", "Badami", "Bilagi", "Hungund", "Jamkhandi", "Mudhol"],
    "Ballari": ["Ballari", "Kampli", "Kurugodu", "Sandur", "Siruguppa"],
    "Belagavi": ["Belagavi", "Athani", "Bailhongal", "Chikkodi", "Gokak", "Hukkeri", "Khanapur", "Ramdurg", "Raybag", "Saundatti"],
    "Bengaluru Rural": ["Devanahalli", "Doddaballapura", "Hosakote", "Nelamangala"],
    "Bengaluru Urban": ["Bengaluru North", "Bengaluru South", "Bengaluru East", "Anekal", "Yelahanka"],
    "Bidar": ["Bidar", "Aurad", "Basavakalyan", "Bhalki", "Humnabad"],
    "Chamarajanagar": ["Chamarajanagar", "Gundlupet", "Kollegal", "Yelandur", "Hanur"],
    "Chikkaballapur": ["Chikkaballapur", "Bagepalli", "Chintamani", "Gauribidanur", "Gudibanda", "Sidlaghatta"],
    "Chikkamagaluru": ["Chikkamagaluru", "Kadur", "Koppa", "Mudigere", "Narasimharajapura", "Sringeri", "Tarikere"],
    "Chitradurga": ["Chitradurga", "Challakere", "Hiriyur", "Holalkere", "Hosadurga", "Molakalmuru"],
    "Dakshina Kannada": ["Mangaluru", "Bantwal", "Belthangady", "Moodabidri", "Puttur", "Sullia", "Kadaba"],
    "Davanagere": ["Davanagere", "Channagiri", "Harihara", "Honnali", "Jagalur", "Nyamathi"],
    "Dharwad": ["Dharwad", "Hubballi", "Kalghatgi", "Kundgol", "Navalgund"],
    "Gadag": ["Gadag", "Gajendragad", "Lakshmeshwar", "Mundargi", "Nargund", "Ron", "Shirahatti"],
    "Hassan": ["Hassan", "Alur", "Arkalgud", "Arsikere", "Belur", "Channarayapatna", "Holenarasipura", "Sakleshpur"],
    "Haveri": ["Haveri", "Byadgi", "Hangal", "Hirekerur", "Ranebennur", "Savanur", "Shiggaon"],
    "Kalaburagi": ["Kalaburagi", "Afzalpur", "Aland", "Chincholi", "Chittapur", "Jevargi", "Sedam"],
    "Kodagu": ["Madikeri", "Somwarpet", "Virajpet", "Kushalnagar", "Ponnampet"],
    "Kolar": ["Kolar", "Bangarapet", "KGF", "Malur", "Mulbagal", "Srinivaspur"],
    "Koppal": ["Koppal", "Gangavathi", "Kanakagiri", "Karatagi", "Kushtagi", "Yelburga"],
    "Mandya": ["Mandya", "K.R. Pet", "Maddur", "Malavalli", "Nagamangala", "Pandavapura", "Srirangapatna"],
    "Mysuru": ["Mysuru", "Heggadadevanakote", "Hunsur", "Krishnarajanagara", "Nanjangud", "Periyapatna", "T. Narasipura"],
    "Raichur": ["Raichur", "Devadurga", "Lingsugur", "Manvi", "Maski", "Sindhanur", "Sirwar"],
    "Ramanagara": ["Ramanagara", "Channapatna", "Kanakapura", "Magadi"],
    "Shivamogga": ["Shivamogga", "Bhadravathi", "Hosanagara", "Sagara", "Shikaripura", "Soraba", "Thirthahalli"],
    "Tumakuru": ["Tumakuru", "Chikkanayakanahalli", "Gubbi", "Koratagere", "Kunigal", "Madhugiri", "Pavagada", "Sira", "Tiptur", "Turuvekere"],
    "Udupi": ["Udupi", "Brahmavara", "Byndoor", "Hebri", "Karkala", "Kaup", "Kundapura"],
    "Uttara Kannada": ["Karwar", "Ankola", "Bhatkal", "Haliyal", "Honnavar", "Kumta", "Mundgod", "Siddapur", "Sirsi", "Yellapur"],
    "Vijayanagara": ["Hosapete", "Hadagali", "Hagaribommanahalli", "Harapanahalli", "Kudligi", "Kotturu"],
    "Vijayapura": ["Vijayapura", "Basavana Bagewadi", "Indi", "Muddebihal", "Sindagi"],
    "Yadgir": ["Yadgir", "Gurmitkal", "Shahapur", "Shorapur", "Wadagera"],
}

RSK_REFERENCE_INFO: Dict[str, Any] = {
    "department_name": "Department of Agriculture, Government of Karnataka (KSAD)",
    "official_portal_url": "https://raitamitra.karnataka.gov.in",
    "fruits_portal_url": "https://fruits.karnataka.gov.in",
    "samrakshane_portal_url": "https://samrakshane.karnataka.gov.in",
    "raitha_call_center_helpline": "1800-425-3553",
    "directorate_address": "Commissionerate of Agriculture, Seshadri Road, Bengaluru - 560 001",
    "directorate_phones": ["080-22212804", "080-22242274"],
    "directorate_emails": ["agricommr.kar@nic.in", "agridir.kar@nic.in"],
    "standard_rsk_services": [
        "FRUITS ID (Farmer Registration and Unified Beneficiary Information System) enrollment and land record linking",
        "Guidance and application support for Karnataka & Central agricultural subsidy schemes",
        "Distribution of certified seeds, micronutrients, and plant protection inputs at subsidized rates (subject to seasonal availability)",
        "Soil sample collection assistance and Soil Health Card fertilizer recommendations",
        "Crop pest/disease advisories and referrals to Taluk Assistant Director of Agriculture (ADA) or KVK specialists",
    ],
    "verification_disclaimer": (
        "Hobli-level Raitha Samparka Kendra (RSK) street addresses and extension officer phone numbers vary by hobli "
        "and are not fabricated here. Confirm your exact hobli RSK office via the Raitamitra portal ('Contact Us' / 'Who's Who') "
        "or the toll-free Raitha Call Center (1800-425-3553)."
    ),
}

INITIAL_GOVERNMENT_SCHEMES: List[Dict[str, Any]] = [
    # ------------------------------------------------------------------
    # CENTRAL GOVERNMENT SCHEMES (8)
    # ------------------------------------------------------------------
    {
        "slug": "pm-kisan",
        "scheme_name": "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
        "scheme_code": "PM-KISAN",
        "scheme_type": "central",
        "category": "Income Support",
        "crop_categories": ["All Crops"],
        "farming_categories": ["all", "irrigated", "rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Direct income support of ₹6,000 per year to eligible landholding farmer families in three equal installments.",
        "description": (
            "PM-KISAN is a Central Sector scheme under the Ministry of Agriculture & Farmers Welfare providing "
            "direct income support of ₹6,000 annually in three four-monthly installments of ₹2,000 via Direct Benefit Transfer (DBT) "
            "to supplement financial needs for agricultural inputs and domestic needs."
        ),
        "objectives": [
            "Supplement financial needs of landholding farmer families in procuring agricultural inputs.",
            "Ensure transparent Direct Benefit Transfer (DBT) into Aadhaar-seeded bank accounts.",
        ],
        "benefits": "₹6,000 per year transferred in three equal installments of ₹2,000 every four months via DBT.",
        "benefit_highlights": [
            "₹6,000 annual income support (3 × ₹2,000 installments)",
            "Direct Benefit Transfer to Aadhaar-linked bank account",
        ],
        "eligibility_criteria": (
            "All cultivable landholding farmer families (husband, wife, and minor children) subject to exclusion criteria "
            "(institutional landholders, constitutional post holders, income tax payers, and specified pensioners/professionals are excluded). "
            "Mandatory e-KYC and land seeding required."
        ),
        "eligibility_rules": {
            "state_required": None,
            "requires_land_ownership": True,
            "allowed_tenancy": ["owner"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "landholding_acres", "ownership_status"],
            "note": "Final eligibility is subject to statutory exclusion checks and mandatory PM-KISAN e-KYC + land seeding.",
        },
        "required_documents": [
            "Aadhaar Card (with mandatory e-KYC completed)",
            "Land ownership records (RTC / Pahani in Karnataka)",
            "Aadhaar-seeded Bank Account details",
            "FRUITS ID (recommended in Karnataka for land verification)",
        ],
        "application_process": [
            "Visit pmkisan.gov.in and open 'Farmers Corner' -> 'New Farmer Registration' (or visit a CSC / local RSK in Karnataka).",
            "Enter Aadhaar number, state, and landholding details (survey/khata number).",
            "Complete mandatory Aadhaar e-KYC via OTP or CSC biometric authentication.",
            "Track application and installment status under 'Know Your Status' on pmkisan.gov.in.",
        ],
        "application_deadline": "Ongoing registration; e-KYC must be completed before installment release.",
        "official_url": "https://pmkisan.gov.in",
        "faqs": [
            {
                "question": "Is e-KYC mandatory for PM-KISAN installments?",
                "answer": "Yes. Registered farmers must complete Aadhaar e-KYC on pmkisan.gov.in or at a nearby CSC to receive installments.",
            },
            {
                "question": "Are tenant farmers without land title eligible?",
                "answer": "No. Under PM-KISAN guidelines, cultivable land ownership in the farmer family's name is required.",
            },
        ],
        "status": "active",
        "status_note": "Ongoing Central Sector scheme; verify e-KYC and land seeding status on pmkisan.gov.in.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "pmfby",
        "scheme_name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "scheme_code": "PMFBY",
        "scheme_type": "central",
        "category": "Crop Insurance",
        "crop_categories": ["Paddy", "Ragi", "Maize", "Pulses", "Oilseeds", "Cotton", "Sugarcane", "Horticulture"],
        "farming_categories": ["all", "rainfed", "irrigated", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Comprehensive crop insurance against natural calamities, pests, and post-harvest losses at subsidized farmer premiums.",
        "description": (
            "PMFBY provides affordable financial protection to farmers cultivating notified crops in notified areas against "
            "crop loss from sowing to post-harvest due to non-preventable natural risks. In Karnataka, implementation also connects "
            "with the state Samrakshane portal."
        ),
        "objectives": [
            "Stabilize farmer income after natural disasters, drought, flood, hailstorm, or pest outbreaks.",
            "Encourage adoption of modern agricultural inputs by lowering financial risk.",
        ],
        "benefits": (
            "Maximum farmer premium share capped at 2% of sum insured for Kharif crops, 1.5% for Rabi crops, "
            "and 5% for annual commercial/horticultural crops; remaining actuarial premium is subsidized by Central & State Governments."
        ),
        "benefit_highlights": [
            "Subsidized farmer premium: 2% Kharif, 1.5% Rabi, 5% Commercial/Horticulture",
            "Covers prevented sowing, standing crop loss, localized calamities, and post-harvest losses",
        ],
        "eligibility_criteria": (
            "All farmers growing notified crops in notified areas (including owner-cultivators, tenant farmers, and sharecroppers). "
            "Enrollment is voluntary for all farmers since Kharif 2020. Must enroll before the notified seasonal cut-off date."
        ),
        "eligibility_rules": {
            "state_required": None,
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant", "sharecropper"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "taluk", "crop_type", "ownership_status"],
            "note": "Exact crop and hobli notification must be verified for the active Kharif/Rabi season on pmfby.gov.in or samrakshane.karnataka.gov.in.",
        },
        "required_documents": [
            "Aadhaar Card",
            "Land RTC / Pahani (or registered lease/sharecropping agreement where applicable)",
            "Sowing Certificate / Crop declaration",
            "Bank Passbook copy",
        ],
        "application_process": [
            "Check notified crops and insurance deadlines for your Karnataka district/taluk on pmfby.gov.in or samrakshane.karnataka.gov.in.",
            "Apply online via pmfby.gov.in ('Farmer Corner'), through your loanee bank branch, or at a CSC / Karnataka One / Grama One center.",
            "Pay the applicable subsidized farmer premium share and retain the policy receipt.",
        ],
        "application_deadline": "Seasonal cut-off dates apply (typically ~July 31 for Kharif and ~December 31 for Rabi; confirm exact district cut-off on pmfby.gov.in).",
        "official_url": "https://pmfby.gov.in",
        "faqs": [
            {
                "question": "Can tenant farmers and sharecroppers apply for PMFBY?",
                "answer": "Yes, tenant farmers and sharecroppers cultivating notified crops in notified areas are eligible with valid tenancy/declaration records.",
            },
            {
                "question": "Is PMFBY compulsory for farmers with crop loans?",
                "answer": "No. Participation has been voluntary for all farmers (loanee and non-loanee) since Kharif 2020.",
            },
        ],
        "status": "active",
        "status_note": "Ongoing seasonal scheme; verify active Kharif/Rabi enrollment cut-off dates and notified crops for your taluk.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "kisan-credit-card",
        "scheme_name": "Kisan Credit Card (KCC)",
        "scheme_code": "KCC",
        "scheme_type": "central",
        "category": "Credit & Finance",
        "crop_categories": ["All Crops", "Animal Husbandry", "Fisheries"],
        "farming_categories": ["all", "irrigated", "rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Timely, flexible short-term agricultural credit with interest subvention for crop cultivation and allied activities.",
        "description": (
            "The Kisan Credit Card (KCC) scheme ensures adequate and timely institutional credit from banks for crop production, "
            "post-harvest expenses, farm maintenance, and working capital for allied activities such as dairy and fisheries."
        ),
        "objectives": [
            "Provide hassle-free short-term cultivation credit and reduce reliance on informal moneylenders.",
            "Support prompt repayment through the Modified Interest Subvention Scheme.",
        ],
        "benefits": (
            "Revolving cash credit facility with interest subvention (effective interest rate can drop to 4% per annum "
            "on timely repayment for eligible short-term crop loans up to ₹3 lakh, subject to prevailing RBI/GoI norms)."
        ),
        "benefit_highlights": [
            "Short-term crop and working capital credit through scheduled/cooperative banks",
            "Effective ~4% p.a. interest with prompt repayment subvention (subject to current bank/GoI rules)",
        ],
        "eligibility_criteria": (
            "Individual or joint owner-cultivators, tenant farmers, oral lessees, sharecroppers, and SHGs/Joint Liability Groups "
            "engaged in agriculture or allied activities."
        ),
        "eligibility_rules": {
            "state_required": None,
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant", "sharecropper"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "ownership_status", "landholding_acres"],
            "note": "Credit limit and interest subvention terms are determined by the issuing bank per RBI/NABARD norms.",
        },
        "required_documents": [
            "Filled KCC application form",
            "Identity & Address proof (Aadhaar Card / Voter ID / PAN)",
            "Landholding proof (RTC/Pahani) or valid tenancy/JLG documentation",
            "Passport-size photographs and bank KYC documents",
        ],
        "application_process": [
            "Apply via your nearest commercial, regional rural, or cooperative bank branch, or through PM-KISAN KCC saturation forms on pmkisan.gov.in.",
            "Submit KYC, land cultivation details, and cropping pattern.",
            "Bank evaluates scale of finance and issues the KCC RuPay debit card / credit limit.",
        ],
        "application_deadline": "Year-round through participating banks.",
        "official_url": "https://pmkisan.gov.in",
        "faqs": [
            {
                "question": "Can PM-KISAN beneficiaries apply easily for KCC?",
                "answer": "Yes, PM-KISAN registered farmers can apply through simplified KCC forms available via pmkisan.gov.in and participating bank branches.",
            },
        ],
        "status": "active",
        "status_note": "Ongoing through participating banks and PM-KISAN saturation drives; confirm current interest subvention terms with your bank.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "pmksy",
        "scheme_name": "Pradhan Mantri Krishi Sinchayee Yojana (PMKSY)",
        "scheme_code": "PMKSY",
        "scheme_type": "central",
        "category": "Irrigation & Water",
        "crop_categories": ["All Crops", "Horticulture", "Arecanut", "Coconut", "Sugarcane", "Vegetables"],
        "farming_categories": ["all", "irrigated", "dryland", "rainfed"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Financial assistance for drip and sprinkler micro-irrigation ('Per Drop More Crop') and farm water conservation.",
        "description": (
            "PMKSY aims to expand assured irrigation ('Har Khet Ko Pani') and maximize water-use efficiency at the farm level "
            "('Per Drop More Crop') through micro-irrigation (drip and sprinkler systems) and watershed interventions."
        ),
        "objectives": [
            "Improve on-farm water-use efficiency via drip and sprinkler micro-irrigation.",
            "Expand protective irrigation coverage for rainfed and water-scarce farms.",
        ],
        "benefits": (
            "Subsidy assistance for installing drip and sprinkler micro-irrigation systems, with higher financial assistance "
            "rates for small and marginal farmers (exact subsidy percentage and per-hectare caps depend on state/component norms)."
        ),
        "benefit_highlights": [
            "Subsidized drip and sprinkler micro-irrigation installation",
            "Priority / higher subsidy rates for small and marginal farmers",
        ],
        "eligibility_criteria": (
            "Farmers owning or cultivating agricultural land with an available water source (borewell, open well, canal, or farm pond) "
            "for micro-irrigation installation. Priority given to small and marginal farmers."
        ),
        "eligibility_rules": {
            "state_required": None,
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "requires_water_source": True,
            "required_fields": ["district", "landholding_acres", "irrigation_available"],
            "note": "Micro-irrigation subsidy caps depend on Karnataka Agriculture/Horticulture Department component allocations.",
        },
        "required_documents": [
            "Aadhaar Card & FRUITS ID (in Karnataka)",
            "Land RTC (Pahani) & proof of water source",
            "Bank Passbook copy",
            "Quotation / design layout from an empaneled micro-irrigation vendor",
        ],
        "application_process": [
            "Check micro-irrigation component guidelines on pmksy.gov.in and raitamitra.karnataka.gov.in.",
            "Apply through your local Raitha Samparka Kendra (RSK) or Karnataka Horticulture/Agriculture Department portal with FRUITS ID.",
            "Obtain work order approval before system installation and post-installation verification.",
        ],
        "application_deadline": "Subject to annual district/taluk physical and financial targets; confirm with RSK.",
        "official_url": "https://pmksy.gov.in",
        "faqs": [
            {
                "question": "Is a water source required to apply for drip/sprinkler subsidy under PMKSY?",
                "answer": "Yes, micro-irrigation components require a functional water source such as a well, borewell, farm pond, or canal connection.",
            },
        ],
        "status": "active",
        "status_note": "Ongoing Central-State scheme; confirm current Karnataka taluk budget targets at your RSK.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "soil-health-card",
        "scheme_name": "Soil Health Card (SHC) Scheme",
        "scheme_code": "SHC",
        "scheme_type": "central",
        "category": "Soil Health",
        "crop_categories": ["All Crops"],
        "farming_categories": ["all", "irrigated", "rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Crop-wise soil nutrient status testing and balanced fertilizer/amendment recommendations.",
        "description": (
            "The Soil Health Card scheme evaluates macro-nutrients (N, P, K), secondary nutrients, micronutrients, and pH/EC "
            "of agricultural soils and issues tailored nutrient management advisories to reduce excess chemical fertilizer use."
        ),
        "objectives": [
            "Diagnose soil nutrient deficiencies and pH/salinity constraints.",
            "Promote balanced, soil-test-based fertilizer and organic amendment application.",
        ],
        "benefits": (
            "Periodic soil testing and a printed/digital Soil Health Card with crop-specific nutrient dosage and soil amendment recommendations."
        ),
        "benefit_highlights": [
            "Testing of 12 key soil parameters (N, P, K, S, micronutrients, pH, EC, OC)",
            "Crop-wise balanced fertilizer and soil amendment recommendations",
        ],
        "eligibility_criteria": "All farmers across India cultivating agricultural or horticultural land.",
        "eligibility_rules": {
            "state_required": None,
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant", "sharecropper"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "taluk"],
            "note": "Check soil sample collection schedule at your nearest RSK or KVK soil testing laboratory.",
        },
        "required_documents": [
            "Aadhaar Card / Farmer details",
            "Survey number / land parcel location details",
            "Mobile number for SMS/portal card download",
        ],
        "application_process": [
            "Submit soil samples or request grid sampling through your local Raitha Samparka Kendra (RSK) or KVK.",
            "Samples are analyzed at authorized Soil Testing Laboratories.",
            "View or download your Soil Health Card at soilhealth.dac.gov.in and enter values into AGRONEX Soil Intelligence.",
        ],
        "application_deadline": "Continuous service through state soil testing cycles.",
        "official_url": "https://soilhealth.dac.gov.in",
        "faqs": [
            {
                "question": "Where can I download my Soil Health Card?",
                "answer": "You can search and download issued cards at soilhealth.dac.gov.in or collect a copy from your local RSK.",
            },
        ],
        "status": "active",
        "status_note": "Ongoing national program; check local RSK/KVK lab testing availability.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "rkvy",
        "scheme_name": "Rashtriya Krishi Vikas Yojana (RKVY)",
        "scheme_code": "RKVY",
        "scheme_type": "central",
        "category": "Infrastructure & Modernization",
        "crop_categories": ["All Crops", "Horticulture", "Agri-Allied"],
        "farming_categories": ["all", "irrigated", "rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "State-flexibility umbrella scheme supporting agri-infrastructure, value addition, and farmer entrepreneurship.",
        "description": (
            "RKVY empowers states to fund location-specific agricultural projects spanning farm infrastructure, "
            "pre- and post-harvest assets, soil/water conservation, and agri-startup/FPO initiatives."
        ),
        "objectives": [
            "Make farming remunerative by strengthening state-level agricultural infrastructure.",
            "Support farmer groups, FPOs, and agri-entrepreneurs with project-based grants.",
        ],
        "benefits": (
            "Project-based capital subsidies and infrastructure support delivered through State Annual Action Plans "
            "(component benefits vary by approved state project)."
        ),
        "benefit_highlights": [
            "Supports post-harvest, storage, and value-addition farm projects",
            "Includes agri-entrepreneurship and FPO project grants via State nodal agencies",
        ],
        "eligibility_criteria": (
            "Implemented through State Governments; eligible beneficiaries include individual farmers, FPOs, cooperatives, "
            "and agri-entrepreneurs depending on the specific state-approved project component."
        ),
        "eligibility_rules": {
            "state_required": None,
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant", "sharecropper"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "farming_category"],
            "note": "Exact project calls and subsidy norms depend on Karnataka's annual RKVY action plan.",
        },
        "required_documents": [
            "Aadhaar Card & FRUITS ID (or FPO/Startup registration documents)",
            "Project proposal / DPR (for infrastructure or entrepreneurship components)",
            "Land / site ownership or lease documents",
            "Bank Account details",
        ],
        "application_process": [
            "Review active RKVY components announced by the Karnataka Department of Agriculture / Raitamitra.",
            "Apply via the state nodal agency, local RSK, or rkvy.nic.in project guidelines.",
        ],
        "application_deadline": "Depends on annual state project call notifications (confirm at Raitamitra / RSK).",
        "official_url": "https://rkvy.nic.in",
        "faqs": [
            {
                "question": "Do individual farmers apply directly on rkvy.nic.in?",
                "answer": "Most farmer-level RKVY benefits are routed through State Agriculture Department schemes announced on raitamitra.karnataka.gov.in.",
            },
        ],
        "status": "active",
        "status_note": "Ongoing Central umbrella scheme; individual component intake depends on annual State notifications.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "aif",
        "scheme_name": "Agriculture Infrastructure Fund (AIF)",
        "scheme_code": "AIF",
        "scheme_type": "central",
        "category": "Infrastructure & Modernization",
        "crop_categories": ["All Crops", "Post-Harvest", "Horticulture"],
        "farming_categories": ["all", "irrigated", "rainfed"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Medium-to-long-term debt financing with 3% interest subvention for post-harvest storage, grading, and farm assets.",
        "description": (
            "The Agriculture Infrastructure Fund provides medium- to long-term debt financing for viable post-harvest management "
            "infrastructure (warehouses, cold storage, sorting/grading units, primary processing) and community farming assets."
        ),
        "objectives": [
            "Reduce post-harvest crop losses through modern storage and primary processing infrastructure.",
            "Lower borrowing costs via interest subvention and credit guarantee coverage.",
        ],
        "benefits": (
            "3% per annum interest subvention on loans up to ₹2 crore (for up to 7 years) along with credit guarantee coverage "
            "for eligible borrowers under CGTMSE."
        ),
        "benefit_highlights": [
            "3% p.a. interest subvention on term loans up to ₹2 crore",
            "Credit guarantee support for eligible post-harvest and community farming projects",
        ],
        "eligibility_criteria": (
            "Farmers, FPOs, Primary Agricultural Credit Societies (PACS), Marketing Cooperatives, SHGs, Joint Liability Groups, "
            "and Agri-entrepreneurs establishing eligible post-harvest or community farming infrastructure."
        ),
        "eligibility_rules": {
            "state_required": None,
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "farming_category"],
            "note": "Requires bank credit appraisal and a viable post-harvest/community infrastructure project DPR.",
        },
        "required_documents": [
            "Aadhaar / PAN and entity registration (if FPO/PACS/enterprise)",
            "Detailed Project Report (DPR) for post-harvest or community asset",
            "Land ownership or valid lease documentation for the project site",
            "Bank KYC and financial statements",
        ],
        "application_process": [
            "Register on the official AIF portal (agriinfra.dac.gov.in).",
            "Upload project details and DPR and select your preferred lending bank.",
            "Track sanction and interest subvention verification online.",
        ],
        "application_deadline": "Ongoing financing facility; verify current portal window on agriinfra.dac.gov.in.",
        "official_url": "https://agriinfra.dac.gov.in",
        "faqs": [
            {
                "question": "Can an individual farmer apply under AIF?",
                "answer": "Yes, individual farmers as well as FPOs, SHGs, PACS, and agri-entrepreneurs are eligible for viable post-harvest/community asset projects.",
            },
        ],
        "status": "active",
        "status_note": "Ongoing Central financing scheme; bank loan appraisal is required.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "nmsa",
        "scheme_name": "National Mission for Sustainable Agriculture (NMSA)",
        "scheme_code": "NMSA",
        "scheme_type": "central",
        "category": "Sustainable Farming",
        "crop_categories": ["All Crops", "Millets", "Pulses", "Horticulture", "Organic Crops"],
        "farming_categories": ["all", "rainfed", "dryland", "organic"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Promotes climate-resilient, rainfed, integrated, and organic/natural farming systems.",
        "description": (
            "NMSA strengthens climate resilience in Indian agriculture by supporting rainfed area development, integrated farming systems, "
            "soil health management, and organic/natural farming clusters through state agriculture departments."
        ),
        "objectives": [
            "Make agriculture productive, sustainable, and climate-resilient in rainfed areas.",
            "Promote integrated farming, resource conservation, and soil organic carbon improvement.",
        ],
        "benefits": (
            "Support for Rainfed Area Development (RAD) integrated farming models, organic/natural farming cluster assistance, "
            "and soil conservation training implemented via state nodal agencies."
        ),
        "benefit_highlights": [
            "Supports integrated farming systems in rainfed & dryland clusters",
            "Links with organic/natural farming and soil health initiatives",
        ],
        "eligibility_criteria": (
            "All farmers, with focus on small/marginal farmers in identified rainfed or organic cluster villages implemented "
            "through State Agriculture Departments."
        ),
        "eligibility_rules": {
            "state_required": None,
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant", "sharecropper"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "farming_category"],
            "note": "Cluster coverage and financial norms depend on state-level implementation guidelines.",
        },
        "required_documents": [
            "Aadhaar Card & FRUITS ID (in Karnataka)",
            "Land RTC / Pahani",
            "Bank Passbook copy",
        ],
        "application_process": [
            "Check cluster-level RAD or organic farming notifications at your local RSK or raitamitra.karnataka.gov.in.",
            "Enroll through village/hobli cluster groups facilitated by the Department of Agriculture.",
        ],
        "application_deadline": "Cluster-based annual selection; confirm availability at your local RSK.",
        "official_url": "https://nmsa.dac.gov.in",
        "faqs": [
            {
                "question": "Is NMSA open to every village automatically?",
                "answer": "Many NMSA components such as Rainfed Area Development and organic clusters operate in designated clusters; verify local availability with your RSK.",
            },
        ],
        "status": "active",
        "status_note": "Ongoing Central Mission; verify cluster/component availability in your Karnataka taluk.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },

    # ------------------------------------------------------------------
    # KARNATAKA GOVERNMENT SCHEMES (8)
    # ------------------------------------------------------------------
    {
        "slug": "raitha-siri",
        "scheme_name": "Raitha Siri Scheme (Karnataka Minor Millet Incentive)",
        "scheme_code": "RAITHA-SIRI",
        "scheme_type": "state",
        "category": "Crop Promotion & Input Support",
        "crop_categories": ["Minor Millets (Siridhanya)", "Foxtail Millet", "Little Millet", "Kodo Millet", "Browntop Millet"],
        "farming_categories": ["dryland", "rainfed", "all"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Karnataka DBT incentive of ₹10,000/hectare (up to 2 ha) for farmers cultivating eligible minor millets (Siridhanya).",
        "description": (
            "Raitha Siri is a flagship Government of Karnataka initiative to encourage farmers—especially in rainfed drylands—to cultivate "
            "nutritious minor millets (Siridhanya such as foxtail, little, kodo, browntop, and barnyard millets) and support millet processing units."
        ),
        "objectives": [
            "Promote drought-tolerant minor millet (Siridhanya) cultivation across Karnataka.",
            "Reduce dependence on water-intensive crops and boost farmer income via DBT and millet processing support.",
        ],
        "benefits": (
            "Input cash incentive of ₹10,000 per hectare (up to a maximum of 2 hectares / ₹20,000 per farmer) via DBT "
            "after crop verification, plus up to 50% subsidy support for eligible millet processing/grading units."
        ),
        "benefit_highlights": [
            "₹10,000 per hectare DBT incentive (capped at 2 hectares)",
            "Subsidy support for millet grading, packing, and processing units",
        ],
        "eligibility_criteria": (
            "Must be a farmer in Karnataka cultivating eligible minor millets verified through official crop survey, "
            "holding a valid FRUITS ID and Aadhaar-linked bank account. (Verify whether Ragi/Jowar are covered or excluded in current year's circular.)"
        ),
        "eligibility_rules": {
            "state_required": "Karnataka",
            "requires_land_ownership": True,
            "allowed_tenancy": ["owner"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "crop_keywords": ["millet", "siridhanya", "foxtail", "little", "kodo", "browntop", "navane", "saame", "haraka", "korale", "ragi"],
            "required_fields": ["district", "taluk", "crop_type", "landholding_acres", "ownership_status"],
            "note": "Requires Karnataka FRUITS ID and crop survey verification of eligible minor millets; confirm current-year eligible millet list at RSK.",
        },
        "required_documents": [
            "Karnataka FRUITS ID (FID)",
            "Land RTC / Pahani & Crop Survey entry",
            "Aadhaar Card",
            "Aadhaar-linked Bank Passbook",
        ],
        "application_process": [
            "Ensure your land and crop details are registered in FRUITS (fruits.karnataka.gov.in) and captured in the Karnataka Crop Survey (Bele Samikshe).",
            "Confirm seasonal circular and application submission with your local Raitha Samparka Kendra (RSK) or raitamitra.karnataka.gov.in.",
        ],
        "application_deadline": "Subject to seasonal Karnataka Department of Agriculture circulars; confirm with RSK.",
        "official_url": "https://raitamitra.karnataka.gov.in",
        "faqs": [
            {
                "question": "Is FRUITS ID required for Raitha Siri?",
                "answer": "Yes, Karnataka DBT schemes require registration on the FRUITS portal (fruits.karnataka.gov.in) along with crop survey verification.",
            },
        ],
        "status": "requires_confirmation",
        "status_note": "Confirm current financial year DBT allocation and eligible minor millet list on raitamitra.karnataka.gov.in or your local RSK.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "krishi-bhagya",
        "scheme_name": "Krishi Bhagya Scheme",
        "scheme_code": "KRISHI-BHAGYA",
        "scheme_type": "state",
        "category": "Irrigation & Water",
        "crop_categories": ["All Crops", "Ragi", "Pulses", "Oilseeds", "Millets"],
        "farming_categories": ["rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium"],
        "short_description": "Karnataka dryland package scheme subsidizing farm ponds (Krishi Honda), polythene lining, pump-sets, and micro-irrigation.",
        "description": (
            "Krishi Bhagya supports rainfed and dryland farmers in Karnataka by subsidizing rainwater harvesting farm ponds (Krishi Honda), "
            "polythene/anti-evaporation pond lining, diesel/solar pump-sets, and drip/sprinkler protective irrigation units."
        ),
        "objectives": [
            "Harvest rainwater run-off in dryland zones to protect crops during mid-season dry spells.",
            "Improve dryland farm productivity and resilience in drought-prone Karnataka taluks.",
        ],
        "benefits": (
            "Category-wise subsidy package for constructing a Farm Pond (Krishi Honda), pond lining sheet, "
            "lifting pump-set, and micro-irrigation (drip/sprinkler) equipment (subsidy caps vary by farmer category and taluk)."
        ),
        "benefit_highlights": [
            "Subsidy for Farm Pond (Krishi Honda) & polythene lining",
            "Support for pump-set and drip/sprinkler protective irrigation",
        ],
        "eligibility_criteria": (
            "Permanent resident farmer in Karnataka owning agricultural land in notified rainfed/dryland taluks, "
            "with priority for small and marginal farmers and SC/ST categories. Requires FRUITS ID."
        ),
        "eligibility_rules": {
            "state_required": "Karnataka",
            "requires_land_ownership": True,
            "allowed_tenancy": ["owner"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium"],
            "preferred_farming_categories": ["rainfed", "dryland"],
            "required_fields": ["district", "taluk", "landholding_acres", "ownership_status", "farming_category"],
            "note": "Operates in notified dryland/rainfed taluks subject to annual Karnataka budget allocation and RSK lottery/selection.",
        },
        "required_documents": [
            "Karnataka FRUITS ID (FID)",
            "Land RTC / Pahani",
            "Aadhaar Card & Aadhaar-linked Bank Passbook",
            "Caste Certificate (if applying under SC/ST enhanced subsidy)",
        ],
        "application_process": [
            "Verify whether your taluk is covered under the current year's Krishi Bhagya target at your local RSK or raitamitra.karnataka.gov.in.",
            "Submit application with FRUITS ID and land RTC at the hobli Raitha Samparka Kendra (RSK).",
            "Await technical site inspection and work order before excavation.",
        ],
        "application_deadline": "Depends on annual Karnataka taluk-wise target release; confirm with RSK.",
        "official_url": "https://raitamitra.karnataka.gov.in",
        "faqs": [
            {
                "question": "Can already-irrigated canal farms apply for Krishi Bhagya farm ponds?",
                "answer": "Krishi Bhagya primarily targets rainfed/dryland farms in notified taluks; check taluk eligibility at your local RSK.",
            },
        ],
        "status": "requires_confirmation",
        "status_note": "Confirm current year's taluk coverage, subsidy percentages, and application window at raitamitra.karnataka.gov.in or your local RSK.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "bhoochetana",
        "scheme_name": "Bhoochetana (Dryland Soil Fertility & Micronutrient Program)",
        "scheme_code": "BHOOCHETANA",
        "scheme_type": "state",
        "category": "Soil Health",
        "crop_categories": ["All Crops", "Ragi", "Groundnut", "Pulses", "Maize", "Sorghum"],
        "farming_categories": ["dryland", "rainfed", "all"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Karnataka science-led dryland soil fertility program providing subsidized micronutrients, gypsum, and bio-fertilizers.",
        "description": (
            "Bhoochetana is a Karnataka Department of Agriculture soil-health initiative designed to unlock dryland yield potential "
            "by addressing widespread secondary and micronutrient deficiencies (zinc, boron, sulfur/gypsum) based on taluk-level soil maps."
        ),
        "objectives": [
            "Correct multi-nutrient soil deficiencies in rainfed Karnataka farms.",
            "Provide subsidized micronutrients, gypsum, and bio-fertilizers along with farmer field advisories.",
        ],
        "benefits": (
            "Subsidized distribution of micronutrients (zinc sulfate, borax), gypsum, and bio-fertilizers at hobli RSKs, "
            "alongside localized soil fertility guidance."
        ),
        "benefit_highlights": [
            "Subsidized micronutrients, gypsum, and bio-fertilizers at RSKs",
            "Taluk-level soil fertility advisories to boost dryland crop yields",
        ],
        "eligibility_criteria": (
            "Farmers cultivating land in participating Karnataka districts/taluks, subject to seasonal stock and RSK distribution norms."
        ),
        "eligibility_rules": {
            "state_required": "Karnataka",
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant", "sharecropper"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "taluk"],
            "note": "Check current seasonal input subsidy rates and micronutrient stock at your hobli RSK.",
        },
        "required_documents": [
            "Karnataka FRUITS ID (FID)",
            "Land RTC / Pahani",
            "Aadhaar Card",
        ],
        "application_process": [
            "Visit your hobli Raitha Samparka Kendra (RSK) prior to Kharif/Rabi sowing.",
            "Verify FRUITS ID / RTC details and collect allocated subsidized micronutrients and bio-fertilizers as per seasonal norms.",
        ],
        "application_deadline": "Seasonal input distribution prior to sowing; confirm stock and active subsidy at local RSK.",
        "official_url": "https://raitamitra.karnataka.gov.in",
        "faqs": [
            {
                "question": "Where are Bhoochetana micronutrients distributed?",
                "answer": "They are typically distributed through hobli-level Raitha Samparka Kendras (RSKs) based on seasonal taluk allocations.",
            },
        ],
        "status": "requires_confirmation",
        "status_note": "Confirm current season's micronutrient/bio-fertilizer subsidy availability at your hobli RSK.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "karnataka-farm-mechanization",
        "scheme_name": "Karnataka Farm Mechanization Assistance (Krishi Yantrikarana / SMAM)",
        "scheme_code": "KRISHI-YANTRIKARANA",
        "scheme_type": "state",
        "category": "Farm Mechanization",
        "crop_categories": ["All Crops"],
        "farming_categories": ["all", "irrigated", "rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Up to 50% subsidy (General) and up to 90% (SC/ST) on approved farm machinery such as power tillers, weeders, and rotavators.",
        "description": (
            "Implemented jointly with the Sub-Mission on Agricultural Mechanization (SMAM), Karnataka provides capital subsidies "
            "to farmers for purchasing approved agricultural machinery and equipment to reduce drudgery and labor shortages."
        ),
        "objectives": [
            "Reduce manual labor dependency and speed up timely farm operations.",
            "Promote modern mechanization among small, marginal, and SC/ST farmers.",
        ],
        "benefits": (
            "Up to 50% subsidy for General category farmers and up to 90% subsidy for SC/ST farmers on eligible machinery "
            "(power tillers, rotavators, weeders, sprayers, threshers, etc.), subject to per-machine ceiling limits."
        ),
        "benefit_highlights": [
            "Up to 50% subsidy (General) and up to 90% (SC/ST) on eligible farm machinery",
            "Covers power tillers, rotavators, weeders, sprayers, and harvesting equipment",
        ],
        "eligibility_criteria": (
            "Karnataka farmer holding valid land records (RTC/Pahani), FRUITS ID, and Aadhaar-linked bank account. "
            "SC/ST enhanced subsidy requires a valid Caste Certificate. Machinery must be purchased from empaneled dealers after approval."
        ),
        "eligibility_rules": {
            "state_required": "Karnataka",
            "requires_land_ownership": True,
            "allowed_tenancy": ["owner"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "taluk", "landholding_acres", "ownership_status"],
            "note": "Exact eligible equipment list, ceiling limits, and online application window must be confirmed on raitamitra.karnataka.gov.in / local RSK.",
        },
        "required_documents": [
            "Karnataka FRUITS ID (FID)",
            "Land RTC / Pahani",
            "Aadhaar Card & Aadhaar-linked Bank Passbook",
            "Caste Certificate (for SC/ST category subsidy)",
            "Proforma invoice / quotation from authorized dealer",
        ],
        "application_process": [
            "Log in or register on fruits.karnataka.gov.in / raitamitra.karnataka.gov.in or apply through your hobli RSK.",
            "Select the approved machinery category and submit FRUITS ID, RTC, and dealer quotation.",
            "Purchase machinery only after receiving official departmental work order; subsidy is released post-inspection.",
        ],
        "application_deadline": "Subject to annual district/taluk quota; confirm window with RSK.",
        "official_url": "https://raitamitra.karnataka.gov.in",
        "faqs": [
            {
                "question": "Can I buy the tractor/tiller first and apply for subsidy later?",
                "answer": "No. Departmental approval/work order and purchase from an empaneled vendor as per guidelines are typically required before claiming subsidy.",
            },
        ],
        "status": "requires_confirmation",
        "status_note": "Confirm open intake window and taluk machinery allocation on raitamitra.karnataka.gov.in or your RSK.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "krishi-yantra-dhare",
        "scheme_name": "Karnataka Krishi Yantra Dhare (Custom Hiring Centers)",
        "scheme_code": "KRISHI-YANTRA-DHARE",
        "scheme_type": "state",
        "category": "Farm Mechanization",
        "crop_categories": ["All Crops"],
        "farming_categories": ["all", "irrigated", "rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium"],
        "short_description": "Hobli-level Custom Hiring Centers enabling small and marginal farmers to rent heavy farm machinery at subsidized rates.",
        "description": (
            "Krishi Yantra Dhare establishes Custom Hiring Centers (CHCs) across Karnataka hoblis so small and marginal farmers "
            "who cannot afford to buy tractors, harvesters, or rotavators can rent them at regulated, affordable rates."
        ),
        "objectives": [
            "Provide affordable mechanized equipment rental to small and marginal farmers.",
            "Enable timely sowing, inter-cultivation, and harvesting without heavy capital investment.",
        ],
        "benefits": "Subsidized hourly/acreage rental access to tractors, rotavators, seed drills, and harvesters at hobli CHCs.",
        "benefit_highlights": [
            "Low-cost machinery rentals without owning expensive equipment",
            "Available at hobli-level Custom Hiring Centers across Karnataka",
        ],
        "eligibility_criteria": "Farmers in Karnataka (especially small and marginal farmers) seeking machinery rental services in their hobli.",
        "eligibility_rules": {
            "state_required": "Karnataka",
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant", "sharecropper"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "taluk"],
            "note": "Check exact rental rates and machine availability at your hobli Krishi Yantra Dhare / RSK.",
        },
        "required_documents": [
            "Aadhaar Card or FRUITS ID",
            "Basic farm location / crop operation details for booking",
        ],
        "application_process": [
            "Locate your nearest hobli Krishi Yantra Dhare center via your RSK or raitamitra.karnataka.gov.in.",
            "Book the required implement/tractor in advance for your sowing or harvest schedule.",
        ],
        "application_deadline": "Ongoing rental service throughout agricultural seasons.",
        "official_url": "https://raitamitra.karnataka.gov.in",
        "faqs": [
            {
                "question": "Do I need to buy equipment under Krishi Yantra Dhare?",
                "answer": "No. Krishi Yantra Dhare provides machinery on rent through Custom Hiring Centers.",
            },
        ],
        "status": "active",
        "status_note": "Ongoing hobli Custom Hiring Center service; confirm machine availability with your local RSK.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "fruits-karnataka",
        "scheme_name": "FRUITS Karnataka (Farmer Registration & Unified Beneficiary System)",
        "scheme_code": "FRUITS-FID",
        "scheme_type": "state",
        "category": "Farmer Identity & Digital Access",
        "crop_categories": ["All Crops"],
        "farming_categories": ["all", "irrigated", "rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Mandatory single-window Karnataka Farmer ID (FID) linking Bhoomi land records and bank accounts for DBT schemes.",
        "description": (
            "FRUITS (Farmer Registration and Unified Beneficiary Information System) is Karnataka's unified e-governance portal "
            "that generates a unique Farmer ID (FID) linked with Bhoomi RTC land records and Aadhaar for seamless access to state and central schemes."
        ),
        "objectives": [
            "Eliminate repetitive document submissions across Agriculture, Horticulture, and Sericulture schemes.",
            "Enable verified DBT transfers, crop loans, MSP procurement, and disaster relief.",
        ],
        "benefits": (
            "Single permanent Farmer ID (FID) required to unlock Raitha Siri, Krishi Bhagya, Farm Mechanization, "
            "PM-KISAN land verification, MSP procurement, and crop insurance linkages in Karnataka."
        ),
        "benefit_highlights": [
            "Single Karnataka Farmer ID (FID) across state schemes",
            "Integrated with Bhoomi land records for faster DBT approvals",
        ],
        "eligibility_criteria": "All farmers owning or cultivating agricultural land in Karnataka.",
        "eligibility_rules": {
            "state_required": "Karnataka",
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant", "sharecropper"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "taluk"],
            "note": "FRUITS Citizen Login allows checking registration and land-seeding status online.",
        },
        "required_documents": [
            "Aadhaar Card (with linked mobile number)",
            "Bhoomi RTC / Pahani details",
            "Bank Passbook copy",
            "Caste Certificate (optional / if applicable)",
        ],
        "application_process": [
            "Visit fruits.karnataka.gov.in and select 'Citizen Login' / 'Citizen Registration' (or visit an RSK / Grama One center).",
            "Register using Aadhaar OTP and link your Bhoomi RTC land survey numbers.",
            "Note your generated FRUITS ID (FID) for all Karnataka scheme applications.",
        ],
        "application_deadline": "Year-round registration.",
        "official_url": "https://fruits.karnataka.gov.in",
        "faqs": [
            {
                "question": "Why is FRUITS ID important for Karnataka farmers?",
                "answer": "Most Karnataka agricultural subsidies, DBT programs, and MSP procurements require a valid FRUITS ID.",
            },
        ],
        "status": "active",
        "status_note": "Active official Karnataka farmer registration portal.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "raitha-vidya-nidhi",
        "scheme_name": "Raitha Vidya Nidhi (Farmer Children Scholarship)",
        "scheme_code": "RAITHA-VIDYA-NIDHI",
        "scheme_type": "state",
        "category": "Farmer Welfare & Education",
        "crop_categories": ["All Crops"],
        "farming_categories": ["all", "irrigated", "rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Karnataka scholarship assistance for children of farmers pursuing higher education (ITI, Polytechnic, Degree, PG).",
        "description": (
            "Raitha Vidya Nidhi supports higher education of farmers' children in Karnataka by transferring annual scholarships "
            "directly to students' Aadhaar-seeded bank accounts across PUC/ITI, diploma, undergraduate, and postgraduate courses."
        ),
        "objectives": [
            "Encourage higher education among children of farming families in Karnataka.",
            "Reduce financial barriers for rural students pursuing technical and professional courses.",
        ],
        "benefits": "Annual DBT scholarship to eligible students whose parents are registered Karnataka farmers (amounts vary by course and gender; verify current SSP notification).",
        "benefit_highlights": [
            "Covers PUC, ITI, Polytechnic, Degree, Professional, and PG courses",
            "Direct Benefit Transfer through Karnataka State Scholarship Portal (SSP)",
        ],
        "eligibility_criteria": (
            "Children of Karnataka farmers holding valid agricultural land / FRUITS ID who are enrolled in recognized post-matric "
            "or higher education institutions in Karnataka (verify current academic year eligibility on SSP / Raitamitra)."
        ),
        "eligibility_rules": {
            "state_required": "Karnataka",
            "requires_land_ownership": True,
            "allowed_tenancy": ["owner"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district", "ownership_status"],
            "note": "Confirm current academic year intake and scholarship slabs on Karnataka State Scholarship Portal (SSP) / raitamitra.karnataka.gov.in.",
        },
        "required_documents": [
            "Parent's Karnataka FRUITS ID (FID) & Land RTC",
            "Student Aadhaar Card & Bank Passbook",
            "College/Institution admission & marks details on SSP",
        ],
        "application_process": [
            "Ensure parent's FRUITS ID is active and linked to Aadhaar.",
            "Apply through the Karnataka State Scholarship Portal (SSP) during the academic intake window.",
        ],
        "application_deadline": "Academic-year scholarship window; confirm current status on SSP / Raitamitra.",
        "official_url": "https://raitamitra.karnataka.gov.in",
        "faqs": [
            {
                "question": "Does the parent need a FRUITS ID for Raitha Vidya Nidhi?",
                "answer": "Yes, the parent's Karnataka FRUITS ID is used to verify farmer status on the State Scholarship Portal.",
            },
        ],
        "status": "requires_confirmation",
        "status_note": "Verify current academic year SSP application window and revised scholarship rules on raitamitra.karnataka.gov.in.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
    {
        "slug": "yashaswini-farmer-health",
        "scheme_name": "Yashaswini Farmer Health Care Scheme",
        "scheme_code": "YASHASWINI",
        "scheme_type": "state",
        "category": "Farmer Welfare & Health",
        "crop_categories": ["All Crops"],
        "farming_categories": ["all", "irrigated", "rainfed", "dryland"],
        "landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
        "short_description": "Cooperative health insurance scheme providing cashless surgical and hospital coverage for member farmers in Karnataka.",
        "description": (
            "Yashaswini is a Karnataka cooperative healthcare scheme enabling member farmers of rural cooperative societies "
            "and their families to avail cashless medical/surgical treatment at empaneled network hospitals."
        ),
        "objectives": [
            "Protect farming families from catastrophic medical and surgical healthcare expenses.",
            "Provide accessible cashless treatment across empaneled Karnataka hospitals.",
        ],
        "benefits": "Cashless treatment coverage for listed surgical and medical procedures at empaneled hospitals (verify current annual coverage limit and contribution rates).",
        "benefit_highlights": [
            "Cashless surgical & medical coverage at empaneled network hospitals",
            "Covers rural cooperative society member farmers and eligible family members",
        ],
        "eligibility_criteria": (
            "Active members of rural agricultural cooperative societies in Karnataka (or eligible categories specified in current "
            "Department of Cooperation notifications)."
        ),
        "eligibility_rules": {
            "state_required": "Karnataka",
            "requires_land_ownership": False,
            "allowed_tenancy": ["owner", "tenant", "sharecropper"],
            "allowed_landholding_categories": ["marginal", "small", "semi_medium", "medium", "large"],
            "required_fields": ["district"],
            "note": "Requires cooperative society membership and enrollment during the notified annual registration drive.",
        },
        "required_documents": [
            "Cooperative Society Membership proof",
            "Aadhaar Card & Ration Card (family proof)",
            "Passport-size photographs & prescribed enrollment contribution",
        ],
        "application_process": [
            "Contact your local Primary Agricultural Credit Cooperative Society (PACS) or Taluk Cooperative office in Karnataka.",
            "Submit family Aadhaar/ration card details during the notified enrollment window to receive the Yashaswini health card.",
        ],
        "application_deadline": "Annual enrollment drive notified by Karnataka Cooperation Department; confirm locally.",
        "official_url": "https://www.karnataka.gov.in",
        "faqs": [
            {
                "question": "Where do farmers enroll for Yashaswini?",
                "answer": "Enrollment is handled through local cooperative societies (PACS / milk cooperative / credit societies) in Karnataka.",
            },
        ],
        "status": "requires_confirmation",
        "status_note": "Confirm current enrollment window, premium contribution, and hospital network with your local cooperative society or karnataka.gov.in.",
        "last_verified_at": VERIFIED_TIMESTAMP,
    },
]
