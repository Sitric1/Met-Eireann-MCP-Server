import { query } from "../api/graphql.js";
import { compactText, formatToolError } from "./utils.js";

type NationalResponse = {
  nationalForecast?: {
    region?: string;
    issued?: string;
    today?: string;
    tonight?: string;
    tomorrow?: string;
    outlook?: string;
  };
};

export async function getNationalForecast(): Promise<string> {
  try {
    const data = await query<NationalResponse>(`{
      nationalForecast {
        region
        issued
        today
        tonight
        tomorrow
        outlook
      }
    }`);

    const forecast = data.nationalForecast;
    if (!forecast) {
      return "National forecast is currently unavailable.";
    }

    return [
      `Region: ${forecast.region ?? "National"}`,
      `Issued: ${forecast.issued ?? "n/a"}`,
      `Today: ${compactText(forecast.today) || "No summary available."}`,
      `Tonight: ${compactText(forecast.tonight) || "n/a"}`,
      `Tomorrow: ${compactText(forecast.tomorrow) || "n/a"}`,
      `Outlook: ${compactText(forecast.outlook) || "No outlook available."}`,
      "Also check get_warnings for active weather warnings."
    ].join("\n");
  } catch (error) {
    return formatToolError("get_national_forecast", error);
  }
}

export const nationalDescription = compactText(
  "Get today's national forecast and short outlook for Ireland. Check get_warnings alongside this forecast."
);
