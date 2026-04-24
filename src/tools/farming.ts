import { query } from "../api/graphql.js";
import { compactText, formatToolError } from "./utils.js";

type FarmingResponse = {
  farmingForecast?: {
    issued?: string;
    rain?: { title?: string; text?: string };
    drying_conditions?: { title?: string; text?: string };
  };
};

export async function getFarmingForecast(): Promise<string> {
  try {
    const data = await query<FarmingResponse>(`{
      farmingForecast {
        issued
        rain {
          title
          text
        }
        drying_conditions {
          title
          text
        }
      }
    }`);

    const forecast = data.farmingForecast;
    if (!forecast) {
      return "Farming forecast data is currently unavailable.";
    }

    return [
      `Issued: ${forecast.issued ?? "n/a"}`,
      `${forecast.rain?.title ?? "Rain"}: ${compactText(forecast.rain?.text) || "No rain commentary available."}`,
      `${forecast.drying_conditions?.title ?? "Drying conditions"}: ${compactText(forecast.drying_conditions?.text) || "No drying conditions commentary available."}`
    ].join("\n");
  } catch (error) {
    return formatToolError("get_farming_forecast", error);
  }
}

export const farmingDescription = "Get farming commentary including rain outlook and drying conditions.";
