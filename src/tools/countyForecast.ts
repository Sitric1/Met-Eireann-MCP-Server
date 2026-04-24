import { query } from "../api/graphql.js";
import { normalizeCounty } from "../types.js";
import { compactText, formatToolError } from "./utils.js";

type CountyForecastResponse = {
  countyForecast?: {
    counties?: Array<{
      name?: string;
      days?: Array<{
        date?: string;
        min_temp?: number | null;
        max_temp?: number | null;
      }>;
    }>;
  };
};

export function parseCountyInput(counties: string[]): { valid: string[]; invalid: string[] } {
  const valid: string[] = [];
  const invalid: string[] = [];

  for (const county of counties) {
    const normalized = normalizeCounty(county);
    if (normalized) valid.push(normalized);
    else invalid.push(county);
  }

  return { valid, invalid };
}

export async function getCountyForecast(counties: string[]): Promise<string> {
  const { valid, invalid } = parseCountyInput(counties);

  if (!valid.length) {
    return "No valid county names supplied. Example values: DUBLIN, CORK, GALWAY.";
  }

  try {
    const gqlCounties = valid.join(", ");
    const data = await query<CountyForecastResponse>(`{
      countyForecast(counties: [${gqlCounties}]) {
        counties {
          name
          days {
            date
            min_temp
            max_temp
          }
        }
      }
    }`);

    const countyRows = data.countyForecast?.counties ?? [];
    if (!countyRows.length) {
      return "County forecast data is currently unavailable.";
    }

    const lines: string[] = [];
    for (const county of countyRows) {
      lines.push(`\n${county.name ?? "UNKNOWN"}:`);
      for (const day of county.days ?? []) {
        lines.push(
          `- ${day.date ?? "unknown date"}: min ${day.min_temp ?? "n/a"}C, max ${day.max_temp ?? "n/a"}C`
        );
      }
    }

    const invalidLine = invalid.length
      ? `\nIgnored invalid counties: ${invalid.join(", ")}`
      : "";

    return compactText(
      `County forecasts (remember to also check warnings via get_warnings).${invalidLine}`
    ) + lines.join("\n");
  } catch (error) {
    return formatToolError("get_county_forecast", error);
  }
}

export const countyForecastDescription = compactText(
  "Get 4-day forecast for one or more Irish counties. " +
    "Validates county names and returns min/max temperatures. " +
    "Per Met Eireann licence, review warnings with get_warnings alongside forecasts."
);
