export function compactText(value: string | null | undefined): string {
  return (value ?? "").replace(/\s+/g, " ").trim();
}

export function formatToolError(toolName: string, error: unknown): string {
  const message = error instanceof Error ? error.message : "Unknown error";
  return `${toolName} is currently unavailable: ${message}`;
}
