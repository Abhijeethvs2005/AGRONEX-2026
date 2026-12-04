import { apiClient } from "./apiClient";

export async function fetchCurrentWeather(params = {}) {
  const response = await apiClient.get("/weather/current", { params });
  return response.data;
}

export async function fetchWeatherForecast(params = {}) {
  const response = await apiClient.get("/weather/forecast", { params });
  return response.data;
}
