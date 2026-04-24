import { query } from "../api/graphql.js";
import { compactText, formatToolError } from "./utils.js";

type CoastalResponse = {
  coastal?: {
    title?: string;
    validTime?: string;
    reports?: Array<{ label?: string; text?: string }>;
  };
  seaCrossing?: {
    title?: string;
    crossingValid?: { validTime?: string };
    crossReports?: Array<{ label?: string; text?: string }>;
  };
};

export async function getCoastalForecast(): Promise<string> {
  try {
    const data = await query<CoastalResponse>(`{
      coastal {
        title
        validTime
        reports {
          label
          text
        }
      }
      seaCrossing {
        title
        crossingValid {
          validTime
        }
        crossReports {
          label
          text
        }
      }
    }`);

    const lines: string[] = [];

    if (data.coastal) {
      lines.push(`${data.coastal.title ?? "Coastal reports"} (valid: ${data.coastal.validTime ?? "n/a"})`);
      for (const report of data.coastal.reports?.slice(0, 8) ?? []) {
        lines.push(`- ${report.label ?? "Location"}: ${compactText(report.text) || "No details"}`);
      }
    }

    if (data.seaCrossing) {
      lines.push(`\n${data.seaCrossing.title ?? "Sea crossing forecasts"} (valid: ${data.seaCrossing.crossingValid?.validTime ?? "n/a"})`);
      for (const report of data.seaCrossing.crossReports?.slice(0, 8) ?? []) {
        lines.push(`- ${report.label ?? "Crossing"}: ${compactText(report.text) || "No details"}`);
      }
    }

    if (!lines.length) {
      return "Coastal and sea crossing forecast data is currently unavailable.";
    }

    return lines.join("\n");
  } catch (error) {
    return formatToolError("get_coastal_forecast", error);
  }
}

export const coastalDescription = "Get coastal reports and sea crossing forecasts around Ireland.";
