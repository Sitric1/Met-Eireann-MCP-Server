export const API_URL = "https://weather.apis.ie/weather/api";

export const COUNTIES = [
  "CARLOW",
  "CAVAN",
  "CLARE",
  "CORK",
  "DONEGAL",
  "DUBLIN",
  "GALWAY",
  "KERRY",
  "KILDARE",
  "KILKENNY",
  "LAOIS",
  "LEITRIM",
  "LIMERICK",
  "LONGFORD",
  "LOUTH",
  "MAYO",
  "MEATH",
  "MONAGHAN",
  "OFFALY",
  "ROSCOMMON",
  "SLIGO",
  "TIPPERARY",
  "WATERFORD",
  "WESTMEATH",
  "WEXFORD",
  "WICKLOW"
] as const;

export const REGIONS = ["CONNAUGHT", "LEINSTER", "MUNSTER", "ULSTER", "DUBLIN"] as const;

export type County = (typeof COUNTIES)[number];
export type Region = (typeof REGIONS)[number];

export function toEnumToken(input: string): string {
  return input.trim().toUpperCase().replace(/\s+/g, "_");
}

export function normalizeCounty(input: string): County | null {
  const normalized = toEnumToken(input);
  return COUNTIES.includes(normalized as County) ? (normalized as County) : null;
}

export function normalizeRegion(input: string): Region | null {
  const normalized = toEnumToken(input);
  return REGIONS.includes(normalized as Region) ? (normalized as Region) : null;
}
