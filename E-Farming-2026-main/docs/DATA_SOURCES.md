# AGRONEX – Agricultural Data Sources & Data Engineering Documentation

Catalog of external agricultural datasets, weather/market APIs, and research publications investigated, organized, or integrated into **AGRONEX** (Karnataka focus).

> **Data Honesty & Provenance Policy**
> - **No restricted scraping**: AGRONEX never scrapes login-gated portals or bypasses access controls.
> - **No unverified download claims**: Large image/geospatial datasets listed below (such as PlantVillage, PlantDoc, and Karnataka LRI maps) have **not** been downloaded locally into this repository; only verified metadata references, preprocessing/ML pipelines, and curated markdown guidelines exist here.
> - **No demonstration-as-real mixing**: Demonstration market samples (`is_demo_data: true`) are strictly rejected by `ingest_market_records_to_db` and are never stored in `market_price_records` as real agricultural observations.
> - **Missing values stay `null`**: Missing metrics (`""`, `"NA"`, `"N/A"`, `"-"`, `"NR"`, `-999`, `NaN`) are strictly parsed as `None` (`null`), never coerced to `0`.

---

## Summary Inventory (10 Investigated Sources)

| # | Source | Domain | API Availability | AGRONEX Integration Status |
|---|---|---|---|---|
| 1 | **PlantVillage** | Crop Leaf Disease Images (Lab) | No REST API (Static Repo / HF Dataset) | Metadata, taxonomy & preprocessing pipeline (`backend/ml/`); **dataset files not downloaded** |
| 2 | **PlantDoc** | Crop Leaf Disease Images (Field) | No REST API (Static GitHub Repo) | Metadata, field-domain limitation notes & pipeline (`backend/ml/`); **dataset files not downloaded** |
| 3 | **Agmarknet** | Daily APMC Mandi Prices & Arrivals | No open direct REST API on portal; mirrored via `data.gov.in` OGD API | Integrated via `data.gov.in` client + normalization/dedup pipeline (demo mode separated) |
| 4 | **Karnataka Land Resource Inventory (LRI / SUJALA-III)** | Parcel Soil & Land Suitability Maps | Restricted / GIS portal (no public unauthenticated REST API) | Curated Karnataka LRI zone guidelines in RAG KB (`05_karnataka_lri_soil_crop_zones.md`); **LRI shapefiles not downloaded** |
| 5 | **Soil Health Card (SHC)** | Soil Chemistry & Nutrient Status | Restricted G2G/B2G Institutional API (`SHC API Integration Guidelines`); no anonymous public API | ICAR SHC 12-parameter reference ranges implemented (`soil_reference.py`) + user-entered SHC records |
| 6 | **India Meteorological Department (IMD)** | Indian Weather Forecasts & Warnings | Authenticated API Gateway (`api.imd.gov.in`; requires registration, JWT + IP binding) | Referenced in UI & advisories; direct IMD API pending institutional credentials |
| 7 | **Open-Meteo** | Weather Forecasts & Historical Reanalysis | Public REST API (no API key for non-commercial tier) | **Live-integrated** (`weather_provider.py`) with 15-min TTL cache & transparent timestamps |
| 8 | **NASA POWER** | Historical Daily Agroclimatology | Public REST API (`power.larc.nasa.gov`; no API key required) | Normalization & `-999` sentinel parser implemented (`parse_nasa_power_daily`) |
| 9 | **data.gov.in (OGD India)** | Indian Government Open Datasets & Agmarknet Mirror | Public REST API (free registered `api-key` required; ~1,000 req/hr limit) | **Live-integrated** via backend-only `MANDI_API_KEY` + validation/dedup pipeline |
| 10 | **ICAR & Agricultural Universities (CPCRI, UAS, KVK)** | Verified Crop & Agronomic Guidelines | No unified REST API (HTML/PDF Package of Practices portals) | Curated, cited Markdown KB (`backend/knowledge_base/*.md`) ingested into RAG vector/lexical store |

---

## Detailed Source Profiles

### 1. PlantVillage – Plant Disease Image Classification
- **Source name**: PlantVillage Dataset (`spMohanty/PlantVillage-Dataset`)
- **Official URL**: [https://github.com/spMohanty/PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset) | Mirror: [https://huggingface.co/datasets/mohanty/PlantVillage](https://huggingface.co/datasets/mohanty/PlantVillage)
- **Data type**: Labeled RGB leaf images (~54,300 images across 38 crop–disease/healthy classes, 14 crop species).
- **Available fields**: Image file (`JPG`/`PNG`), crop species label, disease/healthy condition label, leaf variant (color / grayscale / segmented).
- **Access method**: Bulk archive / GitHub repository / Hugging Face Datasets download.
- **API availability**: None (static dataset; no live classification API).
- **Update frequency**: Static archival release (2015–2016 baseline corpus).
- **License and usage restrictions**: Creative Commons Attribution-ShareAlike 3.0 Unported (**CC BY-SA 3.0**). Requires attribution and ShareAlike terms for derivative datasets/weights.
- **Limitations**: Controlled laboratory backgrounds (leaves detached on uniform paper), limited coverage of key Karnataka plantation crops (excludes Arecanut, Coconut, Cashew, Black pepper), and known domain drop when applied directly to complex field photos. **Files have not been downloaded into this workspace.**

### 2. PlantDoc – Field-Image Crop Disease Identification
- **Source name**: PlantDoc (`pratikkayal/PlantDoc-Dataset`)
- **Official URL**: [https://github.com/pratikkayal/PlantDoc-Dataset](https://github.com/pratikkayal/PlantDoc-Dataset) | Object Detection: [https://github.com/pratikkayal/PlantDoc-Object-Detection-Dataset](https://github.com/pratikkayal/PlantDoc-Object-Detection-Dataset)
- **Data type**: Uncontrolled natural-background field crop leaf images (~2,598 images across 13 plant species and up to 17 disease classes, with bounding boxes in the detection release).
- **Available fields**: Field RGB image, crop/disease class label, train/test split folder, Pascal VOC XML / CSV bounding box coordinates (object-detection variant).
- **Access method**: GitHub archive download.
- **API availability**: None (static research dataset).
- **Update frequency**: Static publication release (CODS-COMAD 2020).
- **License and usage restrictions**: Creative Commons Attribution 4.0 International (**CC BY 4.0**). Requires proper citation of Singh et al. (2020).
- **Limitations**: Small class sample counts (noisy web-sourced labels, varying lighting/clutter) and excludes major Karnataka plantation crops (Arecanut, Coconut, Cashew, Black pepper, Banana). Used only as taxonomy/training pipeline target; **files have not been downloaded into this workspace.**

### 3. Agmarknet – Indian Agricultural Market Prices and Arrivals
- **Source name**: Agricultural Marketing Information Network (Agmarknet), Directorate of Marketing & Inspection (DMI)
- **Official URL**: [https://agmarknet.gov.in/](https://agmarknet.gov.in/) (Programmatic mirror via [https://data.gov.in/](https://data.gov.in/))
- **Data type**: Tabular daily APMC wholesale market price and arrival records across Indian states and mandis.
- **Available fields**: `state`, `district`, `market` (APMC mandi), `commodity`, `variety`, `grade`, `arrival_date` (`DD/MM/YYYY`), `min_price`, `max_price`, `modal_price` (INR/Quintal), and optional `arrivals_in_tonnes`.
- **Access method**: Interactive web portal queries/CSV exports on Agmarknet, or authenticated REST API via `data.gov.in` resource `9ef84268-d588-465a-a308-a864a43d0070`.
- **API availability**: Official portal does not offer an open unauthenticated REST API; programmatic access is supported via `data.gov.in` API using a registered free `api-key`.
- **Update frequency**: Daily (depends on state APMC / mandi operator upload timing; weekends/holidays often have no new bulletins).
- **License and usage restrictions**: Government Open Data License – India (**GODL-India**) when accessed through `data.gov.in`. Attribution required; commercial use allowed under GODL-India without misrepresenting government endorsement. Portal scraping is not used.
- **Limitations**: Frequently omits `arrival_tonnes` on certain resource feeds, exhibits heterogeneous commodity naming (e.g., `"Paddy(Dhan)(Common)"`, `"Supari"`), and reports delayed/sparse entries for smaller mandis. AGRONEX normalizes commodity names & units, keeps missing arrivals as `null`, and flags older records (`price_date < today`) as `is_historical: true`.

### 4. Karnataka Land Resource Inventory (LRI / SUJALA-III)
- **Source name**: Karnataka Land Resource Inventory Portal (Watershed Development Department, Govt. of Karnataka & ICAR-NBSS&LUP)
- **Official URL**: [https://www.sujala3lri.karnataka.gov.in/](https://www.sujala3lri.karnataka.gov.in/)
- **Data type**: Parcel/cadastral-scale (1:10,000) soil resource maps, land capability classifications, agro-climatic soil suitability, and watershed hydrology reports across Karnataka districts.
- **Available fields**: Survey/parcel soil series, soil depth, surface texture, slope, erosion class, drainage class, gravelliness, pH/EC/OC ranges, and crop suitability ratings.
- **Access method**: Interactive GIS Web Portal & institutional watershed reports (download/view via Karnataka LRI portal).
- **API availability**: **No public open REST API** for unauthenticated third-party apps.
- **Update frequency**: Periodic watershed/micro-watershed survey phases (multi-year baseline surveys).
- **License and usage restrictions**: Government of Karnataka / ICAR-NBSS&LUP institutional data governance; unauthorized scraping or bulk redistribution of cadastral layers is avoided.
- **Limitations**: Coverage varies by watershed phase/district, and survey maps are inaccessible via automated open REST endpoints. AGRONEX curates high-level agro-climatic soil conservation principles from Karnataka LRI publications in `backend/knowledge_base/05_karnataka_lri_soil_crop_zones.md` without fabricating parcel LRI scores.

### 5. Soil Health Card (SHC) – Soil Parameters & Agricultural Guidance
- **Source name**: Soil Health Card Portal, Department of Agriculture & Farmers Welfare (DA&FW), Govt. of India & NIC
- **Official URL**: [https://soilhealth.dac.gov.in/](https://soilhealth.dac.gov.in/)
- **Data type**: Soil laboratory test records, 12 standardized physical/chemical/micronutrient ratings, and Soil Test Crop Response (STCR) guidelines.
- **Available fields**: Sample metadata (farmer/parcel/lat-long/village/district), **pH**, **EC** (dS/m), **Organic Carbon** (%), **Available N**, **P**, **K** (kg/ha), **Sulphur (S)** (ppm), and micronutrients **Zn, Fe, Cu, Mn, B** (ppm).
- **Access method**: Authenticated citizen/department web portal and Mobile App; B2G/G2G integration governed by *SHC API Integration Guidelines*.
- **API availability**: **Restricted** (B2G/G2G institutional API access only for registered Soil Testing Labs, state departments, and approved partners; no public anonymous developer API).
- **Update frequency**: Per soil sampling cycle (typically 2–3 year crop cycle per parcel).
- **License and usage restrictions**: Governed by DA&FW / NIC terms; protected farmer PII and lab records require authorized institutional onboarding.
- **Limitations**: Public apps cannot pull individual farmers' lab cards directly via open API. AGRONEX therefore stores farmer-entered SHC parameters (`soil_records`) and applies verified ICAR/SHC reference thresholds (`backend/app/core/soil_reference.py`) while explicitly refraining from prescribing unverified fertilizer dosages.

### 6. India Meteorological Department (IMD) – Indian Weather Information
- **Source name**: India Meteorological Department (Ministry of Earth Sciences, Govt. of India)
- **Official URL**: [https://mausam.imd.gov.in/](https://mausam.imd.gov.in/) | API Gateway: [https://api.imd.gov.in/](https://api.imd.gov.in/)
- **Data type**: Official synoptic station observations, district rainfall bulletins, 5-day district/city forecasts, agromet advisories (GKMS), and severe cyclone/heatwave/heavy-rain warnings.
- **Available fields**: Station temperature max/min, 24-hr rainfall, relative humidity, wind speed/direction, sub-division/district warning color codes (Green/Yellow/Orange/Red), weather remarks, and valid timestamps.
- **Access method**: Public Mausam web bulletins / RSS feeds or registered **IMD API Management Platform** (`api.imd.gov.in`) using API Key + JWT Bearer Token + static public IP binding.
- **API availability**: **Gated / Institutional** (free for approved non-commercial/academic/government users upon registration and static IP approval; commercial use requires MoU/fee).
- **Update frequency**: Sub-daily (every 3–6 hours for synoptic stations; daily district agromet/warning updates).
- **License and usage restrictions**: IMD Data Supply Policy — free for non-commercial use when authorized, mandatory attribution to IMD, static IP/key secrecy required, and bulk raw data redistribution prohibited without written permission.
- **Limitations**: Requires institutional/static-IP approval; AGRONEX does **not** scrape `mausam.imd.gov.in` and currently relies on Open-Meteo for live forecasts while prompting farmers to cross-check official IMD severe weather warnings.

### 7. Open-Meteo – Weather Forecasts & Historical Weather
- **Source name**: Open-Meteo Weather & Geocoding APIs
- **Official URL**: [https://open-meteo.com/](https://open-meteo.com/) (`https://api.open-meteo.com/v1/forecast`, `https://archive-api.open-meteo.com/v1/archive`, `https://geocoding-api.open-meteo.com/v1/search`)
- **Data type**: Gridded NWP weather nowcasts, 7-to-16-day forecasts, ERA5 historical weather reanalysis, and global location geocoding JSON.
- **Available fields**: Latitude/longitude, elevation, timezone (`Asia/Kolkata`), current & hourly/daily `temperature_2m`, `relative_humidity_2m`, `apparent_temperature`, `precipitation_sum`, `precipitation_probability_max`, `rain`, `weather_code` (WMO), `wind_speed_10m_max`, `wind_direction_10m`.
- **Access method**: Direct HTTP GET REST API returning JSON (`httpx` in `weather_provider.py`).
- **API availability**: **Yes – Public REST API** (no API key required for non-commercial access).
- **Update frequency**: Hourly/multi-daily global model runs (ECMWF, NOAA GFS, DWD ICON, etc.).
- **License and usage restrictions**: Weather data licensed under **CC BY 4.0** (attribution required); API software under **AGPLv3**. Free API tier is strictly **non-commercial only** (10,000 calls/day limit); commercial production deployment requires a commercial Open-Meteo license or self-hosting.
- **Limitations**: Gridded NWP model estimates (`~9–25 km` resolution) can diverge from localized convective showers or microclimates in Western Ghats/Malnad terrain; forecast data is probabilistic and clearly distinguished from observed station telemetry in AGRONEX.

### 8. NASA POWER – Historical Weather & Environmental Data
- **Source name**: NASA Prediction Of Worldwide Energy Resources (POWER) – Agroclimatology Community (`community=ag`)
- **Official URL**: [https://power.larc.nasa.gov/](https://power.larc.nasa.gov/) (`https://power.larc.nasa.gov/api/temporal/daily/point`)
- **Data type**: Global satellite-derived and MERRA-2 reanalysis historical daily/monthly meteorological and solar irradiance time series.
- **Available fields**: `T2M` (°C), `T2M_MAX` (°C), `T2M_MIN` (°C), `PRECTOTCORR` (mm/day), `RH2M` (%), `WS2M` (m/s), `ALLSKY_SFC_SW_DWN` ($\text{kWh/m}^2$/day), plus missing-data sentinel `-999`.
- **Access method**: Public HTTP REST API returning JSON, CSV, NetCDF, GeoJSON, or ICASA formats.
- **API availability**: **Yes – Public Open REST API** (no API key required).
- **Update frequency**: Near-real-time reanalysis updates (typically 2–7 days lag for corrected daily MERRA-2 series).
- **License and usage restrictions**: US Government / NASA Public Domain (**CC0 1.0 aligned Open Access**); free for academic, public, and commercial use with standard acknowledgment to NASA Langley Research Center POWER project.
- **Limitations**: Coarse global grid resolution (~0.5° × 0.625° latitude/longitude) unsuitable for plot-level hail/cloudburst alerts; recent days may contain `-999` fill values (which AGRONEX `parse_nasa_power_daily` maps strictly to `None`, never `0`, while converting `WS2M` from m/s to km/h).

### 9. data.gov.in – Indian Agricultural Statistics
- **Source name**: Open Government Data (OGD) Platform India (`data.gov.in`)
- **Official URL**: [https://data.gov.in/](https://data.gov.in/) (`https://api.data.gov.in/resource/<resource_id>`)
- **Data type**: Official Indian ministerial open datasets covering daily wholesale mandi prices (Agmarknet), state/district crop production & yield statistics, cold storage, and irrigation statistics.
- **Available fields**: Vary per resource UUID (structured JSON/CSV tabular records with ministerial metadata and `updated_date`).
- **Access method**: REST API (`format=json|xml|csv`, `limit`, `offset`, `filters[...]`) authenticated with a registered `api-key`, plus manual portal CSV/JSON downloads.
- **API availability**: **Yes – Public Authenticated REST API** (free account registration required; standard default cap ~1,000 requests/hour per key).
- **Update frequency**: Varies by dataset (daily for Agmarknet resource `9ef84268`; annual/seasonal for Ministry crop production statistics).
- **License and usage restrictions**: Government Open Data License – India (**GODL-India**). Free commercial and non-commercial reuse permitted with mandatory source attribution; no implied government endorsement.
- **Limitations**: Inconsistent field naming across datasets, occasional rate limits (`HTTP 429`), and unstandardized units or commodity suffixes across states—requiring schema validation and unit normalization before storage.

### 10. ICAR & Agricultural Universities – Verified Crop Guidelines
- **Source name**: Indian Council of Agricultural Research (ICAR), ICAR-CPCRI (Vittal), ICAR-DCR (Puttur), ICAR-IISR (Kozhikode), ICAR-NRCB (Tiruchirappalli), ICAR-NBSS&LUP, UAS Bengaluru, UAS Raichur, and Karnataka KVKs
- **Official URL**: [https://icar.org.in/](https://icar.org.in/) | [https://cpcri.gov.in/](https://cpcri.gov.in/) | [https://uasbangalore.edu.in/](https://uasbangalore.edu.in/) | [https://uasraichur.edu.in/](https://uasraichur.edu.in/)
- **Data type**: Peer-reviewed Package of Practices (PoP) manuals, varietal release bulletins, nursery/drainage guidance, and integrated pest precautions (textual agricultural guidelines).
- **Available fields**: Crop species, recommended regional varieties, agro-climatic zone suitability, lifecycle stages, soil/drainage management, and pest/disease scouting precautions.
- **Access method**: Official institutional portals and extension PDF/HTML manuals curated into structured Markdown documents inside `backend/knowledge_base/`.
- **API availability**: **No unified public REST API**.
- **Update frequency**: Annual / periodic Package of Practices revisions by state universities and ICAR institutes.
- **License and usage restrictions**: Institutional extension copyright / public farmer education rights; AGRONEX retains attribution (`Source`, `Source URL`, `Publication Date`), never invents unverified chemical dosages, and directs farmers to local KVK/RSK officers for prescriptive treatments.
- **Limitations**: Regional variety suitability varies by soil depth, elevation, and irrigation availability across Karnataka zones; manual updates are needed when new PoP editions are released.

---

## Data Engineering Pipeline (`backend/app/data_engineering/`)

AGRONEX implements centralized validation, normalization, unit standardization, provenance tracking, deduplication, and missing-value protection in [`normalizers.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/data_engineering/normalizers.py) and [`pipeline.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/data_engineering/pipeline.py), wired directly into [`market_provider.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/services/market_provider.py):

1. **Commodity & Crop Name Normalization**: Maps Agmarknet and regional aliases (e.g., `"Areca Nut (Supari)"`, `"Adike"` -> `"Arecanut"`; `"Paddy(Dhan)(Common)"`, `"Bhatta"`, `"Oryza sativa"` -> `"Paddy"`; `"Ball Copra"` -> `"Coconut"`; `"Kali Mirch"` -> `"Black pepper"`) while preserving `raw_commodity` for auditability.
2. **Unit Standardization**:
   - Market prices converted from `Kg` (`* 100`), `Quintal` (`* 1`), or `Tonne / MT` (`* 0.1`) to standardized **INR / Quintal**.
   - Arrivals converted from `Kg` (`* 0.001`), `Quintal` (`* 0.1`), or `Tonne / MT` (`* 1`) to **Tonnes**.
   - Parcel areas converted from `hectares` (`* 2.47105`), `guntas` (`* 0.025`), or `cents` (`* 0.01`) to **Acres**.
   - Wind speeds (e.g., NASA POWER `WS2M` in `m/s`) converted (`* 3.6`) to **km/h**.
3. **Missing Value & Sentinel Safety**: Strings `""`, `"NA"`, `"N/A"`, `"null"`, `"-"`, `"NR"`, `"Unavailable"` and numeric fill sentinels `-999`, `-999.0`, `NaN` are parsed strictly to `None` (`null`) — never replaced by `0`.
4. **Validation & Deduplication**: Rejects records missing core identifiers (`state`, `district`, `mandi`, `commodity`, `price_date`), negative prices, or inverted spreads (`max_price < min_price`). Deduplicates within each batch by `(state, district, mandi_name, commodity, variety, price_date)`, preferring higher-completeness records (non-null `arrival_tonnes` / `grade`).
5. **Provenance & Demo Isolation**: Attaches `source`, `source_url`, `fetched_at` (UTC timestamp), `raw_commodity`, and `raw_price_unit`. `ingest_market_records_to_db` blocks any `is_demo_data=True` record from entering `market_price_records`.

---

## RAG Knowledge Base Taxonomy (`backend/app/rag/`)

Curated agricultural guidelines in `backend/knowledge_base/*.md` are structured with explicit metadata headers and parsed by [`ingestion.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/rag/ingestion.py) into `knowledge_chunks`:
- **Crop** (`crop_topic`, normalized via `normalize_crop_name`)
- **Region** (`region`, e.g., `Coastal, Malnad, and Maidan Karnataka`)
- **Topic** (`metadata_json.topic`, e.g., `Varieties & Crop Protection`, `Land Resource Inventory & Soil Conservation`)
- **Source & URL** (`authority`, `metadata_json.source_url`)
- **Publication Date** (`metadata_json.publication_date`)

[`retriever.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/rag/retriever.py) supports filtered retrieval by `crop`, `region`, `topic`, `source`, and `publication_date` (also exposed via `GET /api/v1/assistant/knowledge`) and populates full `SourceCitation` metadata in AI-generated answers ([`assistant_service.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/services/assistant_service.py), [`llm.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/rag/llm.py)).

---

## Ingestion & Pipeline Verification Results

Verified via automated pytest execution (`backend/.venv/bin/pytest -v`): **38 passed, 0 failed** in `2.04s` (including all existing module suites plus `backend/tests/test_data_engineering.py`):

- **`test_commodity_crop_unit_normalization_and_missing_value_safety`**: Verified normalization of regional/Agmarknet commodity aliases (`"Areca Nut (Supari)"`, `"Paddy(Dhan)(Common)"`, `"Ball Copra / Dry"`, `"Elakki Bale"`, `"Raw Cashewnut"`, `"Kali Mirch"`), Kannada/botanical crop aliases (`"Oryza sativa"`, `"adike"`, `"Thengu"`, `"Kari Menasu"`), INR/Quintal, Tonnes, Acres, and km/h unit standardization, and strict `None` (`null`) handling for missing/sentinel strings (`""`, `"NA"`, `"N/A"`, `"-"`, `"--"`, `"NR"`, `"Unavailable"`, `"-999"`, `-999.0`, `NaN`) without coercing to `0`.
- **`test_market_batch_validation_dedup_provenance_and_demo_blocking`**: Verified Agmarknet batch validation (rejected inverted `max < min` spreads), duplicate removal favoring higher-completeness rows, `fetched_at` provenance timestamps, `is_demo_data=True` rejection from real `market_price_records` persistence, and idempotent DB updates.
- **`test_nasa_power_daily_parser_missing_sentinel_and_wind_conversion`**: Verified NASA POWER `WS2M` (`m/s` to `km/h`) unit conversion and `-999` sentinel mapping to `None`.
- **`test_rag_kb_organization_by_metadata_filters_and_citations`**: Verified idempotent ingestion of 5 curated Karnataka Markdown knowledge base documents into `KnowledgeChunk`, metadata-filtered retrieval by `crop`, `region`, `topic`, `source`, and `publication_date` via `retrieve_relevant_chunks` and `GET /api/v1/assistant/knowledge`, and structured `SourceCitation` propagation on `POST /api/v1/assistant/chat`.
