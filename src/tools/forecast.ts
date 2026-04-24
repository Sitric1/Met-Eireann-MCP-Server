import { query } from "../api/graphql.js";
import { compactText, formatToolError } from "./utils.js";

type ForecastResponse = {
  forecast?: {
    forecasts?: Array<{
      from?: string;
      to?: string;
      mainForecast?: {
        temperature?: { value?: number | null };
        windSpeed?: { value?: number | null };
        windDirection?: { name?: string | null };
      };
      precipitationForecast?: {
        precipitation?: { value?: number | null };
      };
    }>;
  };
};

export async function getForecast(lat: number, long: number): Promise<string> {
  try {
    const data = await query<ForecastResponse>(`{
      forecast(lat: "${lat}", long: "${long}") {
        forecasts {
          from
          to
          mainForecast {
            temperature { value }
            windSpeed { value }
            windDirection { name }
          }
          precipitationForecast {
            precipitation { value }
          }
        }
      }
    }`);

    const rows = data.forecast?.forecasts?.slice(0, 8) ?? [];

    if (!rows.length) {
      return "Forecast data unavailable for those coordinates right now.";
    }

    const lines = rows.map((row) => {
      const temp = row.mainForecast?.temperature?.value ?? "n/a";
      const wind = row.mainForecast?.windSpeed?.value ?? "n/a";
      const direction = row.mainForecast?.windDirection?.name ?? "n/a";
      const rain = row.precipitationForecast?.precipitation?.value ?? "n/a";
      return `- ${row.from ?? "unknown"} to ${row.to ?? "unknown"}: ${temp}C, wind ${wind} km/h ${direction}, precipitation ${rain} mm`;
    });

    return [
      "Point forecast (please also check active warnings with get_warnings):",
      ...lines
    ].join("\n");
  } catch (error) {
    return formatToolError("get_forecast", error);
  }
}

export function validateCoordinates(lat: number, long: number): string | null {
  if (!Number.isFinite(lat) || lat < -90 || lat > 90) {
    return "Latitude must be a number between -90 and 90.";
  }
  if (!Number.isFinite(long) || long < -180 || long > 180) {
    return "Longitude must be a number between -180 and 180.";
  }
  return null;
}

export const forecastDescription = compactText(
  "Get point forecast by latitude/longitude. Includes temperature, wind and precipitation. " +
    "Per Met Eireann licence, pair forecast interpretation with weather warnings from get_warnings."
);
