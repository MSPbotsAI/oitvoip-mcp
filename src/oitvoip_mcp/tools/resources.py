import json
from collections.abc import Callable

from mcp.server.fastmcp import FastMCP

from ..api_client import OitvoipClient, OitvoipError
from ._common import NO_TOKEN


def register(mcp: FastMCP, client_factory: Callable[[], OitvoipClient | None]) -> None:

    @mcp.tool()
    async def oitvoip_get_domains() -> str:
        """List all domains (tenants) provisioned under this reseller
        account.

        API: GET ns-api/?object=domain&action=read

        No required parameters.
        """
        client = client_factory()
        if client is None:
            return NO_TOKEN
        try:
            result = await client.call("GET", "domain", "read", query={"format": "json"})
            return json.dumps(result, indent=2)
        except OitvoipError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def oitvoip_get_resellers(domain: str) -> str:
        """Get reseller-level details for a domain.

        API: POST ns-api/?object=reseller&action=read&domain={domain}

        Args:
            domain: Required. The domain to look up (get one from
                oitvoip_get_domains).
        """
        client = client_factory()
        if client is None:
            return NO_TOKEN
        try:
            result = await client.call(
                "POST", "reseller", "read", query={"format": "json", "domain": domain}
            )
            return json.dumps(result, indent=2)
        except OitvoipError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def oitvoip_get_devices(domain: str) -> str:
        """List registered SIP devices/endpoints for a domain.

        API: POST ns-api/?object=device&action=read&domain={domain}

        Args:
            domain: Required. The domain to look up (get one from
                oitvoip_get_domains).
        """
        client = client_factory()
        if client is None:
            return NO_TOKEN
        try:
            result = await client.call("POST", "device", "read", query={"domain": domain})
            return json.dumps(result, indent=2)
        except OitvoipError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def oitvoip_get_subscribers(domain: str) -> str:
        """List subscribers (users/extensions) for a domain.

        API: POST ns-api/?object=subscriber&action=read&domain={domain}

        Args:
            domain: Required. The domain to look up (get one from
                oitvoip_get_domains).
        """
        client = client_factory()
        if client is None:
            return NO_TOKEN
        try:
            result = await client.call("POST", "subscriber", "read", query={"domain": domain})
            return json.dumps(result, indent=2)
        except OitvoipError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def oitvoip_get_cdr2(domain: str, start_date: str, end_date: str) -> str:
        """Get call detail records (CDRs) for a domain within a date range.

        API: POST ns-api/?object=cdr2&action=read&domain={domain}

        Args:
            domain: Required. The domain to look up (get one from
                oitvoip_get_domains).
            start_date: Required. Range start, "YYYY-MM-DD HH:MM:SS".
            end_date: Required. Range end, "YYYY-MM-DD HH:MM:SS".
        """
        client = client_factory()
        if client is None:
            return NO_TOKEN
        try:
            result = await client.call(
                "POST",
                "cdr2",
                "read",
                query={"domain": domain},
                body={"start_date": start_date, "end_date": end_date},
            )
            return json.dumps(result, indent=2)
        except OitvoipError as e:
            return f"Error: {e}"
