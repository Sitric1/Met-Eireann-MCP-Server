import { query } from "../api/graphql.js";
import { compactText, formatToolError } from "./utils.js";

type WarningResponse = {
  warning?: {
    globalAwarenessLevel?: {
      text?: string;
      colourcode?: string;
    };
    warnType?: Array<{
      warningType?: Array<{
        issueTime?: string;
        validFromTime?: string;
        validToTime?: string;
        header?: string;
        warnText?: string;
      }>;
    }>;
  };
};

export async function getWarnings(): Promise<string> {
  try {
    const data = await query<WarningResponse>(`{
      warning {
        globalAwarenessLevel {
          text
          colourcode
        }
        warnType {
          warningType {
            issueTime
            validFromTime
            validToTime
            header
            warnText
          }
        }
      }
    }`);

    const awareness = data.warning?.globalAwarenessLevel;
    const warningRows = data.warning?.warnType?.flatMap((item) => item.warningType ?? []) ?? [];

    if (!warningRows.length) {
      return `No active warnings currently listed. Global awareness: ${awareness?.text ?? "Unknown"}.`;
    }

    const lines = warningRows.map((w) => {
      const header = compactText(w.header) || "Warning";
      const text = compactText(w.warnText) || "No details provided.";
      return `- ${header}\n  Issued: ${w.issueTime ?? "n/a"} | Valid: ${w.validFromTime ?? "n/a"} to ${w.validToTime ?? "n/a"}\n  ${text}`;
    });

    return [
      `Global awareness: ${awareness?.text ?? "Unknown"} (${awareness?.colourcode ?? "n/a"})`,
      ...lines
    ].join("\n");
  } catch (error) {
    return formatToolError("get_warnings", error);
  }
}

export const warningsDescription = "Get active weather warnings and awareness level for Ireland.";
