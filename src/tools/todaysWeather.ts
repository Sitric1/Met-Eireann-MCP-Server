import { query } from "../api/graphql.js";
import { compactText, formatToolError } from "./utils.js";

type TodaysWeatherResponse = {
  todaysWeather?: {
    hourly?: Array<{
      reportTime?: string;
      temperature?: string;
      weatherDescription?: string;
      windSpeed?: string;
      cardinalWindDirection?: string;
      rainfall?: string;
    }>;
  };
};

export async function getTodaysWeather(station: string): Promise<string> {
  const stationToken = station.trim().toUpperCase().replace(/\s+/g, "_");
  if (!stationToken) {
    return "Station is required (e.g. DUBLIN_AIRPORT).";
  }

  try {
    const data = await query<TodaysWeatherResponse>(`{
      todaysWeather(station: ${stationToken}) {
        hourly {
          reportTime
          temperature
          weatherDescription
          windSpeed
          cardinalWindDirection
          rainfall
        }
      }
    }`);

    const hours = data.todaysWeather?.hourly ?? [];
    if (!hours.length) {
      return `No observation data currently available for station ${stationToken}.`;
    }

    const lines = hours.slice(0, 12).map((hour) => {
      const summary = compactText(hour.weatherDescription) || "No description";
      return `- ${hour.reportTime ?? "n/a"}: ${hour.temperature ?? "n/a"}C, ${summary}, wind ${hour.windSpeed ?? "n/a"} km/h ${hour.cardinalWindDirection ?? "n/a"}, rain ${hour.rainfall?.trim() ?? "n/a"} mm`;
    });

    return [`Today's observations for ${stationToken}:`, ...lines].join("\n");
  } catch (error) {
    return formatToolError("get_todays_weather", error);
  }
}

export async function getStationNames(): Promise<string[]> {
  try {
    const data = await query<{ stationNames?: string[] }>(`{ stationNames }`);
    return data.stationNames ?? [];
  } catch {
    return [];
  }
}

export const todaysWeatherDescription =
  "Get today's hourly weather observations for a named Met Eireann station (e.g. DUBLIN_AIRPORT).";
