import os
import httpx
from typing import Any
from north_mcp_python_sdk import NorthMCPServer

# Requires: export OPENCAGE_API_KEY=your_key
OPENCAGE_API_KEY = os.environ.get("OPENCAGE_API_KEY")

mcp = NorthMCPServer(name="WeatherLookupByLocation", host="0.0.0.0", port=3001, debug=False, server_secret="your_secret")

@mcp.tool(name="get_weather", description="Get current weather by city or location name")
async def get_weather(location: str) -> dict[str, Any]:
    """Get the current weather for a given city or location name.

    Args:
        location (str): Name of the city or location (e.g., 'New York', 'Paris').

    Returns:
        dict[str, Any]: Weather information including temperature, windspeed, and weather code.

    Raises:
        Exception: If geocoding or weather lookup fails.
    """
    if not OPENCAGE_API_KEY:
        raise Exception("Missing OpenCage API key. Set OPENCAGE_API_KEY env variable.")

    # Step 1: Geocode the location name to get coordinates
    geo_url = "https://api.opencagedata.com/geocode/v1/json"
    params = {"q": location, "key": OPENCAGE_API_KEY, "limit": 1}

    async with httpx.AsyncClient(timeout=10.0) as client:
        geo_resp = await client.get(geo_url, params=params)
        geo_resp.raise_for_status()
        geo_data = geo_resp.json()

    if not geo_data["results"]:
        raise Exception(f"Could not find coordinates for '{location}'.")

    coords = geo_data["results"][0]["geometry"]
    lat, lon = coords["lat"], coords["lng"]

    # Step 2: Fetch weather from Open-Meteo
    weather_url = f"https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": "true"
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        weather_resp = await client.get(weather_url, params=params)
        weather_resp.raise_for_status()
        weather_data = weather_resp.json()

    cw = weather_data.get("current_weather", {})
    return {
        "location": location,
        "latitude": lat,
        "longitude": lon,
        "temperature": cw.get("temperature"),
        "windspeed": cw.get("windspeed"),
        "weathercode": cw.get("weathercode")
    }

if __name__ == "__main__":
    print("Starting Weather Lookup by Location - MCP Server...")
    print("Server will be available on port 3001")
    mcp.run(transport="streamable-http")

