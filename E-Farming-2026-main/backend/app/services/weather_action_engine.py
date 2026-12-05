from typing import List, Optional, Sequence

from app.schemas.weather import (
    CurrentWeatherResponse,
    DailyForecastItem,
    FarmingActionItem,
    WeatherAlertItem,
    WeatherLocationInfo,
)

DRAINAGE_SENSITIVE_CROPS = {"arecanut", "black pepper", "banana", "cashew", "coconut"}


def derive_weather_alerts(
    current: Optional[CurrentWeatherResponse],
    days: Sequence[DailyForecastItem],
) -> List[WeatherAlertItem]:
    """Derive transparent threshold alerts from forecast and current metrics."""
    alerts: List[WeatherAlertItem] = []

    for day in days:
        rain = day.precipitation_mm or 0.0
        tmax = day.temp_max_c
        wind = day.wind_speed_max_kph or 0.0
        rh = day.humidity_mean_pct or 0.0

        if rain >= 50.0:
            alerts.append(
                WeatherAlertItem(
                    code="heavy_rainfall_severe",
                    severity="severe",
                    title="Heavy Rainfall Expected",
                    description=f"Forecast indicates {rain:.1f} mm rainfall on {day.forecast_date}. Inspect field bunds and drainage.",
                    effective_date=day.forecast_date,
                )
            )
        elif rain >= 20.0:
            alerts.append(
                WeatherAlertItem(
                    code="moderate_heavy_rainfall",
                    severity="warning",
                    title="Significant Rainfall Forecast",
                    description=f"Forecast indicates {rain:.1f} mm rainfall on {day.forecast_date}.",
                    effective_date=day.forecast_date,
                )
            )

        if tmax is not None and tmax >= 38.0:
            alerts.append(
                WeatherAlertItem(
                    code="extreme_heat_severe",
                    severity="severe",
                    title="Extreme Heat Stress Risk",
                    description=f"Daytime high may reach {tmax:.1f}°C on {day.forecast_date}.",
                    effective_date=day.forecast_date,
                )
            )
        elif tmax is not None and tmax >= 35.0:
            alerts.append(
                WeatherAlertItem(
                    code="high_temperature_warning",
                    severity="warning",
                    title="High Temperature Advisory",
                    description=f"Daytime temperature forecast at {tmax:.1f}°C on {day.forecast_date}.",
                    effective_date=day.forecast_date,
                )
            )

        if wind >= 35.0:
            alerts.append(
                WeatherAlertItem(
                    code="high_wind_warning",
                    severity="warning",
                    title="Strong Wind Advisory",
                    description=f"Wind speeds up to {wind:.1f} km/h forecast on {day.forecast_date}. Check banana propping and tall palms.",
                    effective_date=day.forecast_date,
                )
            )

        if rh >= 85.0 and rain >= 5.0:
            alerts.append(
                WeatherAlertItem(
                    code="high_humidity_disease_window",
                    severity="info",
                    title="Prolonged High Humidity & Rain",
                    description=f"Mean humidity ({rh:.0f}%) with rain ({rain:.1f} mm) on {day.forecast_date} may increase fungal disease pressure.",
                    effective_date=day.forecast_date,
                )
            )

    if current and (current.rainfall_mm or 0.0) >= 15.0:
        alerts.insert(
            0,
            WeatherAlertItem(
                code="active_rainfall_observation",
                severity="info",
                title="Active Rainfall Reported",
                description=f"Current reading shows {current.rainfall_mm:.1f} mm rainfall at {current.location.label}.",
            ),
        )

    # Deduplicate by (code, effective_date) and cap to keep UI focused
    seen = set()
    unique_alerts: List[WeatherAlertItem] = []
    for alert in alerts:
        key = (alert.code, alert.effective_date)
        if key not in seen:
            seen.add(key)
            unique_alerts.append(alert)
    return unique_alerts[:8]


def generate_weather_actions(
    location: WeatherLocationInfo,
    crop_names: Sequence[str],
    days: Sequence[DailyForecastItem],
) -> List[FarmingActionItem]:
    """Generate practical, non-prescriptive farming actions from weather + registered crops."""
    actions: List[FarmingActionItem] = []
    crops_list = list(dict.fromkeys(c for c in crop_names if c))
    next_48h = list(days[:2])
    next_72h = list(days[:3])

    rain_48h = sum((d.precipitation_mm or 0.0) for d in next_48h)
    max_prob_48h = max(((d.precipitation_probability_pct or 0.0) for d in next_48h), default=0.0)
    rain_72h = sum((d.precipitation_mm or 0.0) for d in next_72h)
    max_daily_rain = max(((d.precipitation_mm or 0.0) for d in days), default=0.0)
    max_temp = max((d.temp_max_c for d in days if d.temp_max_c is not None), default=None)
    max_wind_48h = max(((d.wind_speed_max_kph or 0.0) for d in next_48h), default=0.0)

    # 1. Irrigation review
    if rain_48h >= 10.0 or max_prob_48h >= 60.0:
        actions.append(
            FarmingActionItem(
                title="Review Planned Irrigation Schedule",
                category="irrigation",
                priority="high" if rain_48h >= 20.0 else "medium",
                rationale=(
                    f"Forecast shows {rain_48h:.1f} mm rainfall (up to {max_prob_48h:.0f}% probability) "
                    f"over the next 48 hours near {location.label}. Consider pausing or reducing supplemental irrigation "
                    "to save water and prevent root-zone saturation."
                ),
                affected_crops=crops_list,
                guideline_reference="ICAR / Karnataka Water Management Advisory",
            )
        )

    # 2. Drainage check for heavy rainfall
    if max_daily_rain >= 25.0 or rain_72h >= 50.0:
        sensitive = [c for c in crops_list if c.lower() in DRAINAGE_SENSITIVE_CROPS]
        actions.append(
            FarmingActionItem(
                title="Inspect Field & Basin Drainage Channels",
                category="drainage",
                priority="high",
                rationale=(
                    f"Heavy rainfall (peak {max_daily_rain:.1f} mm/day, {rain_72h:.1f} mm over 3 days) is forecast. "
                    "Clear surface drainage channels so standing water does not accumulate around palm basins or root zones."
                ),
                affected_crops=sensitive or crops_list,
                guideline_reference="ICAR-CPCRI & ICAR-IISR Monsoon Drainage Practice",
            )
        )

    # 3. Heat management
    if max_temp is not None and max_temp >= 35.0:
        actions.append(
            FarmingActionItem(
                title="Review Heat-Stress & Moisture Conservation Measures",
                category="heat_management",
                priority="high" if max_temp >= 38.0 else "medium",
                rationale=(
                    f"Maximum temperatures up to {max_temp:.1f}°C are forecast this week. "
                    "Schedule irrigation during cooler early morning or evening hours and maintain organic mulch "
                    "around crop basins to reduce soil evaporation."
                ),
                affected_crops=crops_list,
                guideline_reference="ICAR / UAS Karnataka Agromet Heat Guidance",
            )
        )

    # 4. Spraying / top-dressing precaution
    if max_wind_48h >= 20.0 or max_prob_48h >= 50.0 or rain_48h >= 5.0:
        actions.append(
            FarmingActionItem(
                title="Check Wind & Rain Window Before Spraying",
                category="spraying",
                priority="medium",
                rationale=(
                    f"Wind speeds up to {max_wind_48h:.1f} km/h or rain probability up to {max_prob_48h:.0f}% "
                    "are forecast in the next 48 hours. Postpone foliar sprays if rain or strong winds are imminent, "
                    "and consult your KVK before applying any plant protection product."
                ),
                affected_crops=crops_list,
                guideline_reference="ICAR Integrated Pest Management & RSK Precaution",
            )
        )

    # 5. Favorable dry window or general inspection fallback
    if not actions:
        actions.append(
            FarmingActionItem(
                title="Favorable Window for Routine Field Inspection",
                category="field_work",
                priority="low",
                rationale=(
                    f"No severe rainfall, heat, or wind thresholds are triggered for {location.label} in the 7-day outlook. "
                    "Good conditions for routine crop scouting, weeding, and basin maintenance."
                ),
                affected_crops=crops_list,
                guideline_reference="Standard Karnataka Field Scouting Practice",
            )
        )

    if not crops_list:
        actions.append(
            FarmingActionItem(
                title="Register Crops for Crop-Specific Weather Actions",
                category="general",
                priority="low",
                rationale="Add your active crops under My Farms or Crop Planner to tailor weather alerts to specific crops.",
                affected_crops=[],
                guideline_reference="AGRONEX Farm Context",
            )
        )

    return actions
