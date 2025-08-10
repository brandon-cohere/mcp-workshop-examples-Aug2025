import os
import httpx
from north_mcp_python_sdk import NorthMCPServer
from north_mcp_python_sdk.auth import get_authenticated_user

from mcp.server.fastmcp import Context

CALENDAR_API_BASE = "https://www.googleapis.com/calendar/v3"
CONNECTOR_ID_GOOGLE = "google-mcp"

mcp = NorthMCPServer(name="GoogleCalendarCreateEvent", host="0.0.0.0", port=3020, server_secret="secret_calendar")

@mcp.tool(annotations={"destructiveHint": True})
async def create_calendar_event(ctx: Context,
                                summary: str,
                                start_time: str,
                                end_time: str,
                                location: str = None,
                                description: str = None) -> dict:
    """Create a Google Calendar event for the authenticated user.

    Args:
        ctx (Context): Invocation context with user/session metadata.
        summary (str): Title of the calendar event.
        start_time (str): ISO 8601 start time (e.g., "2025-08-01T14:00:00Z").
        end_time (str): ISO 8601 end time (e.g., "2025-08-01T15:00:00Z").
        location (str, optional): Event location.
        description (str, optional): Additional notes about the event.

    Returns:
        dict: Details of the created event, including ID and link.

    Raises:
        Exception: If the user is unauthenticated or token is missing.
    """
    user = get_authenticated_user()
    if not user:
        raise ValueError("User not authenticated.")

    google_access_token = user.connector_access_tokens.get(CONNECTOR_ID_GOOGLE)
    print("google_access_token: ", google_access_token)
    if not google_access_token:
        raise ValueError(f"{CONNECTOR_ID_GOOGLE} access token missing for user.")

    headers = {
        "Authorization": f"Bearer {google_access_token}",
        "Content-Type": "application/json"
    }

    payload = {
        "summary": summary,
        "description": description,
        "location": location,
        "start": {"dateTime": start_time, "timeZone": "UTC"},
        "end": {"dateTime": end_time, "timeZone": "UTC"}
    }

    payload = {k: v for k, v in payload.items() if v is not None}

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            f"{CALENDAR_API_BASE}/calendars/primary/events",
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        event = response.json()

    return {
        "event_id": event.get("id"),
        "event_link": event.get("htmlLink"),
        "status": event.get("status")
    }

if __name__ == "__main__":
    print("Starting Google Calendar Create Event - MCP Server...")
    print("Server will be available on port 3020")
    mcp.run(transport="streamable-http")

