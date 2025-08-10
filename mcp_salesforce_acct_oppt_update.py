import httpx
from north_mcp_python_sdk import NorthMCPServer
from north_mcp_python_sdk.auth import get_authenticated_user
from mcp.server.fastmcp import Context

CONNECTOR_ID_SALESFORCE = "salesforce-mcp"  # must match what's in your Dex config

mcp = NorthMCPServer(name="SalesforceUpdater", host="0.0.0.0", port=3001, server_secret="secret_salesforce_updater")

def get_salesforce_headers_and_base_url(user):
    """Get Salesforce access token headers and dynamic base URL from user context."""
    access_token = user.connector_access_tokens.get(CONNECTOR_ID_SALESFORCE)
    print("ACCESS TOKEN: ", access_token)
    if not access_token:
        raise ValueError(f"Missing access token for connector: {CONNECTOR_ID_SALESFORCE}")

    #instance_url = user.connector_metadata.get(CONNECTOR_ID_SALESFORCE, {}).get("instance_url")
    #issuer = user.connector_metadata.get(CONNECTOR_ID_SALESFORCE, {}).get("issuer")
    instance_url = "https://orgfarm-f8659224f7-dev-ed.develop.my.salesforce.com"
    if not instance_url:
        raise ValueError("Missing instance_url in connector metadata.")

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    return headers, instance_url

@mcp.tool(
    name="update_salesforce_account",
    description="Update a Salesforce Account record with new values.",
    annotations={
        "destructiveHint": True,
        "connectorRequirements": [CONNECTOR_ID_SALESFORCE]
    }
)
async def update_salesforce_account(
    ctx: Context,
    account_id: str,
    name: str = None,
    phone: str = None,
    website: str = None,
    description: str = None
) -> dict:
    """Update Account fields in Salesforce.

    Args:
        ctx (Context): Invocation context.
        account_id (str): Salesforce Account ID.
        name (str, optional): New account name.
        phone (str, optional): Phone number.
        website (str, optional): Company website.
        description (str, optional): Notes or description.

    Returns:
        dict: Success confirmation and updated fields.
    """
    user = get_authenticated_user()
    headers, base_url = get_salesforce_headers_and_base_url(user)

    update_payload = {
        "Name": name,
        "Phone": phone,
        "Website": website,
        "Description": description
    }
    update_payload = {k: v for k, v in update_payload.items() if v is not None}

    url = f"{base_url}/services/data/v57.0/sobjects/Account/{account_id}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.patch(url, headers=headers, json=update_payload)
        response.raise_for_status()

    print("RESPONSE: ", response)
    return {"status": "success", "updated_fields": update_payload}

@mcp.tool(
    name="update_salesforce_opportunity",
    description="Update a Salesforce Opportunity record.",
    annotations={
        "destructiveHint": True,
        "connectorRequirements": [CONNECTOR_ID_SALESFORCE]
    }
)
async def update_salesforce_opportunity(
    ctx: Context,
    opportunity_id: str,
    name: str = None,
    stage_name: str = None,
    amount: float = None,
    close_date: str = None
) -> dict:
    """Update Opportunity fields in Salesforce.

    Args:
        ctx (Context): Invocation context.
        opportunity_id (str): Salesforce Opportunity ID.
        name (str, optional): Opportunity name.
        stage_name (str, optional): Stage (e.g. Prospecting, Closed Won).
        amount (float, optional): Deal value.
        close_date (str, optional): Close date in YYYY-MM-DD.

    Returns:
        dict: Confirmation and updated fields.
    """
    user = get_authenticated_user()
    headers, base_url = get_salesforce_headers_and_base_url(user)

    update_payload = {
        "Name": name,
        "StageName": stage_name,
        "Amount": amount,
        "CloseDate": close_date
    }
    update_payload = {k: v for k, v in update_payload.items() if v is not None}

    url = f"{base_url}/services/data/v57.0/sobjects/Opportunity/{opportunity_id}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.patch(url, headers=headers, json=update_payload)
        response.raise_for_status()

    return {"status": "success", "updated_fields": update_payload}

if __name__ == "__main__":
    print("Starting Salesforce Account and Opportunity Update - MCP Server...")
    print("Server will be available on port 3001")
    mcp.run(transport="streamable-http")

