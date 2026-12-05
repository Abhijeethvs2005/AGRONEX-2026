import { apiClient } from "./apiClient";

export async function fetchCurrentWeather(params = {}) {
  const response = await apiClient.get("/weather/current", {
    params,
    timeout: 30000,
  });
  return response.data;
}

export async function fetchWeatherForecast(params = {}) {
  const response = await apiClient.get("/weather/forecast", {
    params,
    timeout: 30000,
  });
  return response.data;
}
