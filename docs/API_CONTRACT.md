# AGRONEX – API Contract (`/api/v1`)

> **Stability Rule**: All endpoint paths, HTTP methods, and error envelopes below are canonical contracts for AGRONEX. Do not rename documented endpoints silently.

## Base & Documentation URLs

- **API Base Prefix**: `/api/v1` (Local: `http://localhost:8000/api/v1`)
- **Swagger UI**: `http://localhost:8000/docs`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`

## Global Conventions

- **Content-Type**: `application/json`
- **Authentication**: Supabase Auth JWT passed via `Authorization: Bearer <access_token>`.
  - Protected endpoints derive `user_id` strictly from the verified JWT `sub` claim—client-supplied `user_id` fields are ignored or rejected.
  - All farmer-owned resources enforce ownership (`record.user_id == current_user.user_id`), returning `403` on cross-farmer access.
- **Identifiers & Dates**: UUIDv4/UUID strings; ISO-8601 UTC timestamps (`YYYY-MM-DDTHH:MM:SSZ`); ISO dates (`YYYY-MM-DD`).

## Consistent Error Response Format

Every error (`400`, `401`, `403`, `404`, `422`, `500`, `503`) uses the centralized envelope from `backend/app/core/exceptions.py`:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "details": [
      {
        "field": "body.area_acres",
        "message": "Input should be greater than 0",
        "type": "greater_than"
      }
    ],
    "request_id": "c7b83c92-5c41-4fd0-810e-0e12d42bf34a"
  }
}
```

Standard error codes:
- `401` `authentication_error` — Missing, expired, or invalid Supabase JWT
- `403` `forbidden` — Authenticated user does not own the requested resource
- `404` `not_found` — Target record does not exist
- `422` `validation_error` — Pydantic request/query validation failure
- `503` `service_unavailable` / `database_not_configured` / `auth_not_configured` — Dependency not configured or unreachable

---

## 1. Foundation & System Endpoints (Implemented)

### 1.1 `GET /health` and `GET /api/v1/health`
- **Auth**: Public
- **Query Params**: None
- **Response `200 OK`**:
```json
{
  "status": "ok",
  "service": "AGRONEX API",
  "version": "0.1.0",
  "environment": "development",
  "database": {
    "configured": true,
    "connected": true,
    "status": "connected",
    "dialect": "postgresql",
    "detail": "Database connection verified"
  },
  "auth_configured": true
}
```
- **Notes**: Returns `"status": "degraded"` and `"connected": false` when `DATABASE_URL` is unset or unreachable.

### 1.2 `GET /api/v1`
- **Auth**: Public
- **Response `200 OK`**:
```json
{
  "name": "AGRONEX API",
  "version": "0.1.0",
  "environment": "development",
  "api_prefix": "/api/v1",
  "docs_url": "/docs",
  "auth_provider": "Supabase Auth (JWT / JWKS)",
  "auth_configured": true,
  "database_configured": true,
  "endpoints": ["/health", "/api/v1", "/api/v1/health", "/api/v1/auth/me"]
}
```

---

## 2. Authentication & Profile Endpoints (Implemented — Supabase Auth Only)

### 2.1 `POST /api/v1/auth/register` *(Implemented)*
- **Auth**: Public (delegates account creation to Supabase Auth `sign_up` and initializes `user_profiles`)
- **Validation**: Valid email, password `>= 8` chars, `full_name` (`2..120` chars), `preferred_language` in `["en", "kn"]`.
- **Request JSON**:
```json
{
  "email": "ramesh.gowda@example.com",
  "password": "StrongPassword!123",
  "full_name": "Ramesh Gowda",
  "phone": "+919845012345",
  "preferred_language": "kn",
  "state": "Karnataka",
  "district": "Mandya",
  "village": "Kiragavalu"
}
```
- **Response `201 Created`**:
```json
{
  "user_id": "11111111-2222-3333-4444-555555555555",
  "email": "ramesh.gowda@example.com",
  "profile_initialized": true,
  "email_confirmation_required": false,
  "session": {
    "access_token": "<supabase-jwt>",
    "refresh_token": "<supabase-refresh-token>",
    "token_type": "bearer",
    "expires_in": 3600,
    "user": {
      "user_id": "11111111-2222-3333-4444-555555555555",
      "email": "ramesh.gowda@example.com",
      "role": "authenticated",
      "onboarding_completed": false
    }
  }
}
```
- **Errors**: `400` (Supabase Auth rejection), `409` (`email_already_registered` / `phone_already_registered` / `account_conflict`), `422` (validation / `invalid_email` / `weak_password`), `429` (`email_rate_limit_exceeded` / `confirmation_cooldown`), `503` (Supabase not configured / unavailable).

### 2.1a `POST /api/v1/auth/resend-confirmation` *(Implemented)*
- **Auth**: Public (resends Supabase Auth signup confirmation email with a strict 60-second cooldown per email)
- **Request JSON**: `{ "email": "ramesh.gowda@example.com" }`
- **Response `200 OK`**: `{ "sent": true, "cooldown_seconds": 60, "message": "If an unconfirmed account exists for this email, a fresh verification link has been sent." }`
- **Errors**: `422` (`invalid_email`), `429` (`confirmation_cooldown` / `email_rate_limit_exceeded`), `503` (Supabase not configured).

### 2.2 `POST /api/v1/auth/login` *(Implemented)*
- **Auth**: Public (delegates credential verification to Supabase Auth `sign_in_with_password`)
- **Validation**: Valid `email` and non-empty `password`.
- **Request JSON**:
```json
{
  "email": "ramesh.gowda@example.com",
  "password": "StrongPassword!123"
}
```
- **Response `200 OK`**:
```json
{
  "access_token": "<supabase-jwt>",
  "refresh_token": "<supabase-refresh-token>",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "user_id": "11111111-2222-3333-4444-555555555555",
    "email": "ramesh.gowda@example.com",
    "role": "authenticated",
    "onboarding_completed": true
  }
}
```
- **Errors**: `401` (`authentication_error`), `422` (`validation_error`), `503`.

### 2.3 `POST /api/v1/auth/logout` *(Implemented)*
- **Auth**: Required (`Bearer JWT`)
- **Description**: Revokes the active Supabase Auth session via `/auth/v1/logout`.
- **Response `200 OK`**:
```json
{
  "logged_out": true
}
```
- **Errors**: `401`, `503`.

### 2.4 `GET /api/v1/auth/me` *(Implemented)*
- **Auth**: Required (`Bearer JWT`)
- **Response `200 OK`**:
```json
{
  "user_id": "11111111-2222-3333-4444-555555555555",
  "email": "ramesh.gowda@example.com",
  "phone": "+919845012345",
  "role": "authenticated",
  "aal": "aal1",
  "onboarding_completed": true,
  "profile": {
    "id": "11111111-2222-3333-4444-555555555555",
    "full_name": "Ramesh Gowda",
    "email": "ramesh.gowda@example.com",
    "phone": "+919845012345",
    "preferred_language": "kn",
    "state": "Karnataka",
    "district": "Mandya",
    "taluk": "Malavalli",
    "village": "Kiragavalu",
    "farming_experience_years": 12,
    "farmer_category": "small",
    "onboarding_completed": true
  }
}
```
- **Errors**: `401`, `503`.

### 2.5 `GET /api/v1/profile` & `PUT /api/v1/profile` *(Implemented)*
- **Auth**: Required (`Bearer JWT` — strictly scoped to `current_user.user_id`)
- **PUT Request JSON**:
```json
{
  "full_name": "Ramesh Gowda",
  "phone": "+919845012345",
  "preferred_language": "kn",
  "state": "Karnataka",
  "district": "Mandya",
  "taluk": "Malavalli",
  "village": "Kiragavalu",
  "farming_experience_years": 12,
  "farmer_category": "small"
}
```
- **Validation**: `full_name`, `state`, `district`, `village` (`>= 2` chars), `farming_experience_years` (`0..90`), `preferred_language` in `['en', 'kn']`, `farmer_category` in `['marginal', 'small', 'semi_medium', 'medium', 'large', null]`.
- **Errors**: `401`, `404` (`GET` if profile missing), `422`.

### 2.6 `POST /api/v1/profile/onboarding` *(Implemented)*
- **Auth**: Required (`Bearer JWT`)
- **Description**: Saves farmer onboarding profile (`onboarding_completed = true`) and creates the initial farm parcel atomically.
- **Request JSON**:
```json
{
  "profile": {
    "full_name": "Ramesh Gowda",
    "phone": "+919845012345",
    "preferred_language": "kn",
    "state": "Karnataka",
    "district": "Mandya",
    "taluk": "Malavalli",
    "village": "Kiragavalu",
    "farming_experience_years": 12,
    "farmer_category": "small"
  },
  "farm": {
    "name": "Cauvery Canal Plot",
    "land_area": 2.5,
    "area_unit": "acres",
    "location": "Kiragavalu, Malavalli",
    "soil_type": "Red Sandy Loam",
    "irrigation_type": "canal",
    "latitude": 12.4125,
    "longitude": 77.0512
  }
}
```
- **Response `201 Created`**: `{ "profile": { ... }, "farm": { ... } }`
- **Errors**: `401`, `422`.

---

## 3. Farms Endpoints *(Implemented)*

### 3.1 `GET /api/v1/farms`
- **Auth**: Required (`Bearer JWT`, scoped to `current_user.user_id`)
- **Query Params**: `district` (optional string), `is_active` (optional bool), `offset` (int `>= 0`, default `0`), `limit` (int `1..100`, default `20`)
- **Response `200 OK`**:
```json
{
  "items": [
    {
      "id": "22222222-3333-4444-5555-666666666666",
      "user_id": "11111111-2222-3333-4444-555555555555",
      "name": "Cauvery Canal Plot",
      "survey_number": "142/2A",
      "location": "Kiragavalu, Malavalli",
      "district": "Mandya",
      "taluk": "Mandya",
      "village": "Kiragavalu",
      "agro_climatic_zone": "Southern Dry Zone",
      "land_area": "2.50",
      "area_unit": "acres",
      "area_acres": "2.5000",
      "soil_type": "Red Sandy Loam",
      "irrigation_type": "canal",
      "latitude": "12.412500",
      "longitude": "77.051200",
      "is_active": true,
      "created_at": "2026-12-04T09:00:00Z",
      "updated_at": "2026-12-04T09:00:00Z"
    }
  ],
  "total": 1
}
```
- **Errors**: `401`, `422`, `503`.

### 3.2 `POST /api/v1/farms`
- **Auth**: Required (`Bearer JWT`)
- **Validation**: `name` (`2..120` chars), `location` (`2..200` chars), `land_area > 0`, `area_unit` in `['acres', 'hectares', 'guntas']`, `irrigation_type` in `['rainfed', 'canal', 'borewell', 'drip', 'sprinkler', 'mixed']`, optional `latitude`/`longitude` must be provided as a pair.
- **Request JSON**:
```json
{
  "name": "Cauvery Canal Plot",
  "survey_number": "142/2A",
  "location": "Kiragavalu, Malavalli",
  "district": "Mandya",
  "taluk": "Mandya",
  "village": "Kiragavalu",
  "agro_climatic_zone": "Southern Dry Zone",
  "land_area": 2.5,
  "area_unit": "acres",
  "soil_type": "Red Sandy Loam",
  "irrigation_type": "canal",
  "latitude": 12.4125,
  "longitude": 77.0512
}
```
- **Response `201 Created`**: Farm object (same shape as `items[0]` above).
- **Errors**: `401`, `422`, `503`.

### 3.3 `GET /api/v1/farms/{farm_id}`
- **Auth**: Required (`Bearer JWT` + ownership check `farm.user_id == current_user.user_id`)
- **Response `200 OK`**: Farm object.
- **Errors**: `401`, `403`, `404`, `422`.

### 3.4 `PUT /api/v1/farms/{farm_id}`
- **Auth**: Required (`Bearer JWT` + ownership check)
- **Request JSON**: Same fields as `POST /api/v1/farms` (plus optional `is_active`).
- **Response `200 OK`**: Updated Farm object.
- **Errors**: `401`, `403`, `404`, `422`.

### 3.5 `DELETE /api/v1/farms/{farm_id}`
- **Auth**: Required (`Bearer JWT` + ownership check)
- **Response `204 No Content`**: Empty body.
- **Errors**: `401`, `403`, `404`, `422`.

---

## 4. Crops & Crop Planner Endpoints *(Implemented)*

### 4.1 `GET /api/v1/crops/catalog`
- **Auth**: Public
- **Description**: Returns ICAR/CPCRI/DCR/IISR/NRCB/UAS Karnataka verified varieties and lifecycle stages for priority crops (`Arecanut`, `Coconut`, `Paddy`, `Banana`, `Cashew`, `Black pepper`), plus explicit limitation notices.
- **Response `200 OK`**:
```json
{
  "items": [
    {
      "crop_name": "Arecanut",
      "scientific_name": "Areca catechu",
      "source_authority": "ICAR-CPCRI Regional Station, Vittal, Karnataka",
      "recommended_seasons": ["Perennial", "Kharif"],
      "recommended_varieties": ["Mangala", "Sumangala", "Sreemangala"],
      "lifecycle_stages": ["Nursery (0–1 Year)", "Pre-bearing / Juvenile (1–4 Years)", "Bearing / Productive (5th Year Onward)", "Senile (30+ Years)"],
      "notes": "..."
    }
  ],
  "limitation_notice": "Verified varietal and lifecycle stage reference only..."
}
```

### 4.2 `GET /api/v1/crops`
- **Auth**: Required (`Bearer JWT`, scoped to `current_user.user_id`)
- **Query Params**: `farm_id` (optional UUID), `season` (optional `Kharif|Rabi|Summer|Perennial`), `status` (optional `planned|active|harvested|failed`), `offset`, `limit`
- **Response `200 OK`**: `{ "items": [CropResponse], "total": 1 }` (each `CropResponse` includes `support_advisory` indicating `crop_supported`, `variety_verified`, `source_authority`, `lifecycle_stages`, and `limitation_notice`).

### 4.3 `POST /api/v1/crops`
- **Auth**: Required (`Bearer JWT`; verifies `farm_id` belongs to `current_user.user_id`)
- **Validation**: `planted_area_acres > 0` and `<= farm.area_acres`, `season` in `['Kharif', 'Rabi', 'Summer', 'Perennial']`, `expected_harvest_date >= sowing_date` when provided.
- **Response `201 Created`**: `CropResponse`
- **Errors**: `401`, `403`, `404`, `422`.

### 4.4 `GET /api/v1/crops/{crop_id}`, `PUT /api/v1/crops/{crop_id}`, `DELETE /api/v1/crops/{crop_id}`
- **Auth**: Required (`Bearer JWT` + ownership check)
- **Responses**: `200 OK` (`GET`/`PUT`), `204 No Content` (`DELETE`).
- **Errors**: `401`, `403`, `404`, `422`.

### 4.5 `GET /api/v1/crops/activities`, `POST /api/v1/crops/activities`, `PUT /api/v1/crops/activities/{activity_id}`, `DELETE /api/v1/crops/activities/{activity_id}`
- **Auth**: Required (`Bearer JWT` + crop/activity ownership check)
- **Query Params (`GET`)**: `crop_id`, `status` (`scheduled|in_progress|completed|skipped`), `date_from`, `date_to`, `offset`, `limit`
- **POST/PUT Request JSON**:
```json
{
  "crop_id": "33333333-4444-5555-6666-777777777777",
  "activity_type": "weeding",
  "title": "Basin cleaning & mulching",
  "description": "Clear weeds around palm basin",
  "scheduled_date": "2026-12-04",
  "status": "scheduled"
}
```
- **Notes**: Setting `status` to `"completed"` automatically populates UTC `completed_at`.
- **Errors**: `401`, `403`, `404`, `422`.

---

## 5. AI Farming Assistant Endpoints *(Implemented)*

### 5.1 `POST /api/v1/assistant/chat`
- **Auth**: Required (`Bearer JWT`)
- **Validation**: `message` (`2..2000` chars), `language` in `['en', 'kn']`, optional `conversation_id` & `farm_id` (both verified for ownership -> `403` on cross-farmer access).
- **Request JSON**:
```json
{
  "conversation_id": null,
  "farm_id": "22222222-3333-4444-5555-666666666666",
  "message": "What precautions should I take for arecanut during monsoon?",
  "language": "en"
}
```
- **Response `200 OK`**:
```json
{
  "conversation_id": "44444444-5555-6666-7777-888888888888",
  "title": "What precautions should I take for arecanut during monsoon?",
  "language": "en",
  "user_message_id": "55555555-6666-7777-8888-999999999991",
  "message": {
    "id": "55555555-6666-7777-8888-999999999999",
    "conversation_id": "44444444-5555-6666-7777-888888888888",
    "sender_role": "assistant",
    "content": "Ensure deep drainage in your arecanut plot...",
    "recommendations": ["Maintain drainage channels before heavy rains."],
    "warnings": ["Consult your nearest Karnataka KVK or RSK specialist before applying chemical fungicides."],
    "uncertainty": "Live weather forecast data is currently unavailable...",
    "educational_vs_specific_note": "General guidance is from ICAR-CPCRI; farm notes reflect your saved parcel.",
    "consult_expert_recommended": true,
    "sources": [
      {
        "source_document": "01_arecanut_cpcri.md",
        "source_title": "Arecanut Cultivation & Management Guidelines (Karnataka)",
        "authority": "ICAR-CPCRI Regional Station Vittal, Karnataka",
        "crop_topic": "Arecanut",
        "region": "Coastal, Malnad, and Maidan Karnataka",
        "topic": "Varieties & Crop Protection",
        "publication_date": "2023-01-01",
        "source_url": "https://cpcri.gov.in/",
        "score": 0.86,
        "retrieval_mode": "pgvector_semantic"
      }
    ],
    "model_name": "gemini-2.5-flash",
    "created_at": "2026-12-04T09:10:00Z"
  },
  "context_gaps": ["no_soil_records", "weather_unavailable", "market_prices_unavailable"]
}
```
- **Errors**: `401`, `403`, `404`, `422`, `503` (`ai_not_configured` if `LLM_API_KEY` is unset).

### 5.2 `GET /api/v1/assistant/conversations`
- **Auth**: Required (`Bearer JWT`, scoped to `current_user.user_id`)
- **Query Params**: `include_archived` (bool, default `false`), `offset`, `limit`
- **Response `200 OK`**: `{ "items": [AssistantConversationSummary], "total": 1 }`

### 5.3 `GET /api/v1/assistant/conversations/{conversation_id}` & `DELETE /api/v1/assistant/conversations/{conversation_id}`
- **Auth**: Required (`Bearer JWT` + conversation ownership check)
- **Responses**: `200 OK` (`GET` returns `{ "conversation": {...}, "messages": [...] }`), `204 No Content` (`DELETE`).
- **Errors**: `401`, `403`, `404`.

### 5.4 `GET /api/v1/assistant/knowledge`
- **Auth**: Optional / Public knowledge base search endpoint
- **Query Params**: `q` (optional text query), `crop` (optional, alias-normalized), `region`, `topic`, `source`, `publication_date` (`YYYY-MM-DD`), `limit` (`1..50`)
- **Response `200 OK`**: `{ "items": [SourceCitation], "passages": ["..."], "total": 1 }`

---

## 6. Weather Intelligence Endpoints *(Implemented)*

### 6.1 `GET /api/v1/weather/current`
- **Auth**: Required (`Bearer JWT`)
- **Query Params**:
  - `farm_id` (optional UUID, ownership-checked -> `403` on cross-farmer access)
  - OR `location` (string, e.g., `"Mandya, Karnataka"`)
  - OR `district` & optional `taluk` (strings)
  - OR `lat` (`-90..90`) & `lon` (`-180..180`)
  - `refresh` (bool, default `false` — bypasses 15-minute TTL cache)
  - If omitted, falls back to the authenticated farmer's primary farm or profile district.
- **Response `200 OK`**:
```json
{
  "data_type": "observation_or_nowcast",
  "provider": "Open-Meteo (ECMWF / GFS / ICON Blend)",
  "provider_url": "https://open-meteo.com/",
  "location": {
    "label": "Mandya, Karnataka, India",
    "district": "Mandya",
    "taluk": "Mandya",
    "latitude": 12.5218,
    "longitude": 76.8951,
    "timezone": "Asia/Kolkata",
    "farm_id": null
  },
  "observed_at": "2026-12-04T15:30:00+05:30",
  "fetched_at": "2026-12-04T10:15:00Z",
  "cached": false,
  "temperature_c": 27.4,
  "apparent_temperature_c": 28.1,
  "humidity_pct": 72.0,
  "rainfall_mm": 0.0,
  "wind_speed_kph": 11.2,
  "wind_direction_deg": 115,
  "weather_code": 2,
  "condition": "Partly Cloudy",
  "observation_note": "Current conditions reflect near-real-time model/station estimates from Open-Meteo..."
}
```
- **Errors**: `401`, `403`, `404` (`location` not found), `422` (`lat` without `lon` or no location available), `503` (provider unavailable or incomplete data).

### 6.2 `GET /api/v1/weather/forecast`
- **Auth**: Required (`Bearer JWT`)
- **Query Params**: Same location params + `days` (`1..7`, default `7`) + `refresh` (`bool`, default `false`)
- **Response `200 OK`**:
```json
{
  "data_type": "forecast",
  "provider": "Open-Meteo (ECMWF / GFS / ICON Blend)",
  "provider_url": "https://open-meteo.com/",
  "location": { "label": "Mandya, Karnataka, India", "latitude": 12.5218, "longitude": 76.8951, "timezone": "Asia/Kolkata" },
  "fetched_at": "2026-12-04T10:15:00Z",
  "cached": false,
  "days": [
    {
      "forecast_date": "2026-12-04",
      "temp_min_c": 19.5,
      "temp_max_c": 28.8,
      "humidity_mean_pct": 70.0,
      "precipitation_mm": 4.2,
      "precipitation_probability_pct": 35.0,
      "wind_speed_max_kph": 14.5,
      "weather_code": 80,
      "condition": "Slight Rain Showers"
    }
  ],
  "alerts": [
    {
      "code": "moderate_heavy_rainfall",
      "severity": "warning",
      "title": "Significant Rainfall Forecast",
      "description": "Forecast indicates 24.0 mm rainfall on 2026-12-06.",
      "effective_date": "2026-12-06"
    }
  ],
  "alert_source_note": "Threshold alerts are derived from Open-Meteo forecast metrics. Verify IMD bulletins for severe storms.",
  "farming_actions": [
    {
      "title": "Review Planned Irrigation Schedule",
      "category": "irrigation",
      "priority": "medium",
      "rationale": "Forecast shows 14.0 mm rainfall over the next 48 hours...",
      "affected_crops": ["Paddy"],
      "guideline_reference": "ICAR / Karnataka Water Management Advisory"
    }
  ],
  "uncertainty_notice": "Weather forecasts are probabilistic model estimates and are not guaranteed..."
}
```
- **Errors**: `401`, `403`, `404`, `422`, `503`.

---

## 7. Market Intelligence Endpoints *(Implemented)*

### 7.1 `GET /api/v1/market/prices`
- **Auth**: Required (`Bearer JWT`)
- **Query Params**: `commodity` (optional), `state` (optional), `district` (optional), `market` (optional APMC search), `date_from`, `date_to`, `allow_demo` (`bool`, default `false`), `refresh` (`bool`, default `false`), `offset`, `limit`
- **Behavior**:
  - When `MANDI_API_KEY` is configured, fetches official Agmarknet daily prices from `data.gov.in` (`data_mode: "live_official"`).
  - When `MANDI_API_KEY` is unset, checks stored `market_price_records` (`data_mode: "stored_historical"`), or returns clearly-labelled demonstration records (`data_mode: "demonstration"`, `is_demo_data: true`) only if `allow_demo=true`, or returns `data_mode: "unavailable"` with `items: []` (never fabricating live prices).
- **Response `200 OK`**:
```json
{
  "data_mode": "live_official",
  "is_demo_data": false,
  "provider": "Agmarknet (data.gov.in)",
  "provider_url": "https://data.gov.in/",
  "fetched_at": "2026-12-04T10:20:00Z",
  "cached": false,
  "notice": "Official daily mandi prices from Agmarknet via data.gov.in...",
  "items": [
    {
      "state": "Karnataka",
      "district": "Shivamogga",
      "mandi_name": "Shivamogga APMC",
      "commodity": "Arecanut",
      "variety": "Red Variety (Rashi)",
      "grade": "FAQ",
      "unit": "Quintal",
      "min_price_inr": "38500.00",
      "max_price_inr": "46200.00",
      "modal_price_inr": "43100.00",
      "arrival_tonnes": null,
      "price_date": "2026-12-04",
      "source": "Agmarknet (data.gov.in)",
      "is_historical": false,
      "is_demo_data": false
    }
  ],
  "total": 1
}
```
- **Errors**: `401`, `422`, `503` (if `MANDI_API_KEY` is set and `data.gov.in` is unreachable).

### 7.2 `GET /api/v1/market/history`
- **Auth**: Required (`Bearer JWT`)
- **Query Params**: `commodity` (required), `state`, `district`, `mandi_name`, `days` (`7..180`, default `30`), `allow_demo` (`bool`, default `false`)
- **Response `200 OK`**: Always includes `"is_historical": true` alongside `data_mode`, `is_demo_data`, `notice`, and `series` array.

### 7.3 `POST /api/v1/market/compare`
- **Auth**: Required (`Bearer JWT`)
- **Description**: Smart Market Comparator evaluating modal prices, distance, entered transport cost, and estimated net return without blindly recommending a market solely by highest gross price.
- **Request JSON**:
```json
{
  "commodity": "Arecanut",
  "quantity_quintals": 5,
  "allow_demo": false,
  "entries": [
    {
      "mandi_name": "Shivamogga APMC",
      "district": "Shivamogga",
      "state": "Karnataka",
      "distance_km": 95,
      "transport_cost_inr": 4500,
      "handling_cost_inr": 500
    },
    {
      "mandi_name": "Sirsi APMC",
      "district": "Uttara Kannada",
      "state": "Karnataka",
      "distance_km": 40,
      "transport_cost_inr": 1800,
      "handling_cost_inr": 400
    }
  ]
}
```
- **Response `200 OK`**: `{ "commodity": "Arecanut", "quantity_quintals": "5", "data_mode": "...", "is_demo_data": false, "rows": [...], "comparison_guidance": "..." }`
- **Errors**: `401`, `422`, `503`.

---

## 8. Soil Intelligence Endpoints *(Implemented)*

### 8.1 `GET /api/v1/soil/reference`
- **Auth**: Public
- **Response `200 OK`**: Official ICAR / Soil Health Card critical limits table (`pH`, `EC`, `OC`, `N`, `P`, `K`, `S`, `Zn`, `Fe`, `B`, `Cu`, `Mn`) and non-dosage educational disclaimer.

### 8.2 `GET /api/v1/soil`, `POST /api/v1/soil`, `DELETE /api/v1/soil/{record_id}`
- **Auth**: Required (`Bearer JWT`; `farm_id` and `record_id` strictly ownership-checked)
- **POST Request JSON**:
```json
{
  "farm_id": "22222222-3333-4444-5555-666666666666",
  "sample_date": "2026-12-01",
  "soil_health_card_number": "KA-MDY-2026-0142",
  "ph_level": 5.6,
  "ec_ds_m": 0.42,
  "organic_carbon_pct": 0.45,
  "nitrogen_kg_ha": 245.0,
  "phosphorus_kg_ha": 18.5,
  "potassium_kg_ha": 185.0,
  "moisture_pct": 32.0,
  "micronutrients": {
    "sulphur_ppm": 9.2,
    "zinc_ppm": 0.48,
    "iron_ppm": 5.2,
    "boron_ppm": 0.6,
    "copper_ppm": 0.35,
    "manganese_ppm": 1.8
  },
  "lab_source": "Mandya KVK Soil Lab"
}
```
- **Response `201 Created`**: Includes persisted soil metrics, SHC parameter-by-parameter `interpretations`, `source_attribution`, and `dosage_disclaimer`.

---

## 9. AI Crop Doctor Endpoints *(Implemented)*

### 9.1 `GET /api/v1/crop-doctor/model-info`
- **Auth**: Public
- **Response `200 OK`**: Reports honest `model_trained` boolean, evaluation metrics (only when a trained & evaluated artifact exists), PlantVillage (CC0 1.0) & PlantDoc (CC BY 4.0) attributions, covered vs. unsupported Karnataka crops, and `diagnosis_disclaimer`.

### 9.2 `POST /api/v1/crop-doctor/analyze`
- **Auth**: Required (`Bearer JWT`, `multipart/form-data`)
- **Form Fields**: `crop_name` (required), `file` (JPEG/PNG/WEBP `<= 5 MB`), `farm_id` (optional UUID), `crop_id` (optional UUID).
- **Behavior**: Validates image magic bytes & size via Pillow, preprocesses to `224x224 RGB`, checks dataset coverage (`unsupported_crop` if outside PlantVillage/PlantDoc), runs inference only if a trained model/endpoint exists (`model_not_trained` otherwise), and saves `crop_health_records`.

### 9.3 `GET /api/v1/crop-doctor/records` & `DELETE /api/v1/crop-doctor/records/{record_id}`
- **Auth**: Required (`Bearer JWT`, strictly scoped to `current_user.user_id`).

---

## 10. Finance Endpoints *(Implemented)*

### 10.1 `GET /api/v1/finance/expenses`
- **Auth**: Required (`Bearer JWT`, scoped to `current_user.user_id`)
- **Query Params**: `farm_id` (optional UUID), `crop_id` (optional UUID), `category` (optional), `from_date` / `to_date` (`YYYY-MM-DD`), `offset`, `limit`
- **Response `200 OK`**: Returns `{ items, total, total_amount_inr }` where each item includes `id`, `user_id`, `farm_id`, `farm_name`, `crop_id`, `crop_name`, `category`, `description`, `amount_inr`, `expense_date`, `payment_mode`, `created_at`, `updated_at`.
- **Errors**: `401`, `403`, `422`.

### 10.2 `POST /api/v1/finance/expenses`
- **Auth**: Required (`Bearer JWT`; verifies optional `farm_id`/`crop_id` ownership)
- **Validation**: `amount_inr > 0`, `category` in `['seeds', 'fertilizer', 'pesticide', 'labor', 'machinery', 'irrigation', 'transport', 'other']`, `payment_mode` in `['cash', 'upi', 'bank_transfer', 'credit']`.
- **Response `201 Created`**: `ExpenseResponse`.
- **Errors**: `401`, `403`, `404`, `422`.

### 10.3 `PUT /api/v1/finance/expenses/{expense_id}` & `DELETE /api/v1/finance/expenses/{expense_id}`
- **Auth**: Required (`Bearer JWT`, strictly owned by `current_user.user_id`).
- **Response**: `200 OK` (`ExpenseResponse`) on `PUT`; `204 No Content` on `DELETE`.
- **Errors**: `401`, `403`, `404`, `422`.

### 10.4 `GET /api/v1/finance/income`
- **Auth**: Required (`Bearer JWT`, scoped to `current_user.user_id`)
- **Query Params**: `farm_id`, `crop_id`, `source_type`, `from_date`, `to_date`, `offset`, `limit`
- **Response `200 OK`**: Returns `{ items, total, total_amount_inr }` strictly reflecting actual realized income records.
- **Errors**: `401`, `403`, `422`.

### 10.5 `POST /api/v1/finance/income`
- **Auth**: Required (`Bearer JWT`; verifies optional `farm_id`/`crop_id` ownership)
- **Validation**: `amount_inr > 0`, `source_type` in `['crop_sale', 'subsidy', 'fpo_dividend', 'byproduct', 'other']`.
- **Response `201 Created`**: `IncomeResponse`.
- **Errors**: `401`, `403`, `404`, `422`.

### 10.6 `PUT /api/v1/finance/income/{income_id}` & `DELETE /api/v1/finance/income/{income_id}`
- **Auth**: Required (`Bearer JWT`, strictly owned by `current_user.user_id`).
- **Response**: `200 OK` (`IncomeResponse`) on `PUT`; `204 No Content` on `DELETE`.
- **Errors**: `401`, `403`, `404`, `422`.

### 10.7 `GET /api/v1/finance/analytics`
- **Auth**: Required (`Bearer JWT`, scoped to `current_user.user_id`)
- **Query Params**: `farm_id`, `crop_id`, `from_date`, `to_date`
- **Response `200 OK`**:
  - `currency`: `"INR"`
  - `total_expenses_inr`, `total_income_inr`, `net_profit_loss_inr`, `profit_status` (`profit|loss|breakeven`)
  - `expenses_by_category`, `crop_wise_expenses`, `farm_wise_expenses`: `[{ key, label, amount_inr, share_pct }]`
  - `monthly_trends`: `[{ month, expenses_inr, income_inr, net_inr }]`
  - `transparency_note`: Explicitly confirms only recorded actual income and actual expenses are included (estimated harvest value is excluded).
- **Errors**: `401`, `403`, `422`.

---

## 11. Notifications Endpoints *(Implemented)*

### 11.1 `GET /api/v1/notifications`
- **Auth**: Required (`Bearer JWT`, scoped to `current_user.user_id`)
- **Query Params**: `category` (`weather|pest|market|activity|scheme|system`), `is_read` (`bool`), `include_dynamic` (`bool`, default `true`), `offset`, `limit`
- **Response `200 OK`**: Returns `{ items, unread_count, total }` combining persisted `notifications` rows with live-derived reminders from upcoming/overdue `crop_activities`, cached `weather_cache` alerts, recent `market_price_records` updates for farmer crops, and account onboarding status.
- **Errors**: `401`, `422`.

### 11.2 `PATCH /api/v1/notifications/{notification_id}/read` & `POST /api/v1/notifications/mark-all-read`
- **Auth**: Required (`Bearer JWT`, persisted farmer notifications only; `403` on cross-farmer access).
- **Response `200 OK`**: `NotificationItem` on single read; `{ "updated_count": <int> }` on mark-all-read.
- **Errors**: `401`, `403`, `404`.
