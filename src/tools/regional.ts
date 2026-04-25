import { query } from "../api/graphql.js";
import { normalizeRegion } from "../types.js";
import { compactText, formatToolError } from "./utils.js";

type RegionalResponse = {
  regionalForecast?: {
    region?: string;
    issued?: string;
    today?: string;
    tonight?: string;
    tomorrow?: string;
    pollen?: string;
    solar_uv?: string;
  };
};

export async function getRegionalForecast(regionInput: string): Promise<string> {
  const region = normalizeRegion(regionInput);
  if (!region) {
    return "Invalid region. Use one of: CONNAUGHT, LEINSTER, MUNSTER, ULSTER, DUBLIN.";
  }

  try {
    const data = await query<RegionalResponse>(`{
      regionalForecast(region: ${region}) {
        region
        issued
        today
        tonight
        tomorrow
        pollen
        solar_uv
      }
    }`);

    const forecast = data.regionalForecast;
    if (!forecast) {
      return `Regional forecast is currently unavailable for ${region}.`;
    }

    return [
      `Region: ${forecast.region ?? region}`,
      `Issued: ${forecast.issued ?? "n/a"}`,
      `Today: ${compactText(forecast.today) || "n/a"}`,
      `Tonight: ${compactText(forecast.tonight) || "n/a"}`,
      `Tomorrow: ${compactText(forecast.tomorrow) || "n/a"}`,
      `Pollen: ${compactText(forecast.pollen) || "n/a"}`,
      `Solar UV: ${compactText(forecast.solar_uv) || "n/a"}`,
      "Also review get_warnings for active warnings."
    ].join("\n");
  } catch (error) {
    return formatToolError("get_regional_forecast", error);
  }
}

export const regionalDescription = compactText(
  "Get regional forecast for CONNAUGHT, LEINSTER, MUNSTER, ULSTER, or DUBLIN. " +
    "Review warnings via get_warnings alongside forecast content."
);
