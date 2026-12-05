import { useCallback, useEffect, useState } from "react";
import { listCropActivities, listCrops } from "../services/cropService";
import { listFarms } from "../services/farmService";
import { fetchFinanceAnalytics, listExpenses } from "../services/financeService";
import { fetchMarketPrices } from "../services/marketService";
import { listNotifications } from "../services/notificationService";
import { fetchCurrentWeather } from "../services/weatherService";

export function useDashboardData() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const [farmsRes, cropsRes, actsRes, financeRes, expRes, notifRes] = await Promise.all([
        listFarms({ limit: 50 }),
        listCrops({ limit: 50 }),
        listCropActivities({ limit: 50 }),
        fetchFinanceAnalytics(),
        listExpenses({ limit: 5 }),
        listNotifications({ limit: 5 }),
      ]);

      const farms = farmsRes?.items || [];
      const crops = cropsRes?.items || [];
      const activities = actsRes?.items || [];
      const expenses = expRes?.items || [];
      const notifications = notifRes?.items || [];

      const [weatherSettled, marketSettled] = await Promise.allSettled([
        farms.length > 0
          ? fetchCurrentWeather({ farm_id: farms[0].id })
          : fetchCurrentWeather({}),
        fetchMarketPrices({
          state: "Karnataka",
          commodity: crops[0]?.crop_name || undefined,
          limit: 6,
        }),
      ]);

      const weather = weatherSettled.status === "fulfilled" ? weatherSettled.value : null;
      const weatherError =
        weatherSettled.status === "rejected"
          ? weatherSettled.reason?.message || "Live weather unavailable"
          : null;
      let market = marketSettled.status === "fulfilled" ? marketSettled.value : null;
      if (market?.data_mode === "live_official" && (!market.items || market.items.length === 0)) {
        try {
          market = await fetchMarketPrices({ limit: 6 });
        } catch {
          // Keep original empty live_official response if fallback check fails
        }
      }

      const totalLandAcres = farms.reduce(
        (acc, f) => acc + Number(f.area_acres || f.land_area || 0),
        0,
      );
      const activeCrops = crops.filter((c) => c.status === "active" || c.status === "planned");
      const upcomingActivities = activities
        .filter((a) => a.status === "scheduled" || a.status === "in_progress")
        .slice(0, 5);

      setData({
        farms,
        crops,
        activeCrops,
        summary: {
          totalLandAcres: Number(totalLandAcres.toFixed(2)),
          plotCount: farms.length,
          activeCropsCount: activeCrops.length,
          activeCropNames: activeCrops.map((c) => c.crop_name),
        },
        weather,
        weatherError,
        upcomingActivities,
        market,
        finance: financeRes,
        recentExpenses: expenses,
        notifications,
        unreadNotifications: notifRes?.unread_count || 0,
      });
    } catch (err) {
      setData(null);
      setError(err?.message || "Failed to load farm command dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  return {
    data,
    loading,
    error,
    retry: loadData,
  };
}
