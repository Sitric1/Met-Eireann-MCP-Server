import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { countyForecastDescription, getCountyForecast } from "./tools/countyForecast.js";
import { coastalDescription, getCoastalForecast } from "./tools/coastal.js";
import { farmingDescription, getFarmingForecast } from "./tools/farming.js";
import { forecastDescription, getForecast, validateCoordinates } from "./tools/forecast.js";
import { getNationalForecast, nationalDescription } from "./tools/national.js";
import { getRegionalForecast, regionalDescription } from "./tools/regional.js";
import { getStationNames, getTodaysWeather, todaysWeatherDescription } from "./tools/todaysWeather.js";
import { getWarnings, warningsDescription } from "./tools/warnings.js";

const server = new McpServer({
  name: "met-eireann",
  version: "0.1.0"
});

server.registerTool(
  "get_forecast",
  {
    title: "Point Forecast",
    description: forecastDescription,
    inputSchema: {
      lat: z.number(),
      long: z.number()
    }
  },
  async ({ lat, long }) => {
    const validationError = validateCoordinates(lat, long);
    const text = validationError ?? (await getForecast(lat, long));
    return { content: [{ type: "text", text }] };
  }
);

server.registerTool(
  "get_county_forecast",
  {
    title: "County Forecast",
    description: countyForecastDescription,
    inputSchema: {
      counties: z.array(z.string()).min(1)
    }
  },
  async ({ counties }) => ({ content: [{ type: "text", text: await getCountyForecast(counties) }] })
);

server.registerTool(
  "get_warnings",
  {
    title: "Active Warnings",
    description: warningsDescription,
    inputSchema: {}
  },
  async () => ({ content: [{ type: "text", text: await getWarnings() }] })
);

server.registerTool(
  "get_national_forecast",
  {
    title: "National Forecast",
    description: nationalDescription,
    inputSchema: {}
  },
  async () => ({ content: [{ type: "text", text: await getNationalForecast() }] })
);

server.registerTool(
  "get_regional_forecast",
  {
    title: "Regional Forecast",
    description: regionalDescription,
    inputSchema: {
      region: z.string()
    }
  },
  async ({ region }) => ({ content: [{ type: "text", text: await getRegionalForecast(region) }] })
);

server.registerTool(
  "get_todays_weather",
  {
    title: "Today's Weather",
    description: todaysWeatherDescription,
    inputSchema: {
      station: z.string()
    }
  },
  async ({ station }) => ({ content: [{ type: "text", text: await getTodaysWeather(station) }] })
);

server.registerTool(
  "get_coastal_forecast",
  {
    title: "Coastal Forecast",
    description: coastalDescription,
    inputSchema: {}
  },
  async () => ({ content: [{ type: "text", text: await getCoastalForecast() }] })
);

server.registerTool(
  "get_farming_forecast",
  {
    title: "Farming Forecast",
    description: farmingDescription,
    inputSchema: {}
  },
  async () => ({ content: [{ type: "text", text: await getFarmingForecast() }] })
);

server.registerTool(
  "get_station_details",
  {
    title: "Station Names",
    description: "List available Met Eireann station enum values for get_todays_weather.",
    inputSchema: {}
  },
  async () => {
    const names = await getStationNames();
    const text = names.length ? names.join(", ") : "Station list is currently unavailable.";
    return { content: [{ type: "text", text }] };
  }
);

const transport = new StdioServerTransport();
await server.connect(transport);
