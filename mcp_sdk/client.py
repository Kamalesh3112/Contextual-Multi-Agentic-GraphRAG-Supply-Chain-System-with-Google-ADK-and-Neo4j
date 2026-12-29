"""Client + retry + exception utilities for the MCP SDK."""

import asyncio
import logging
import random
from collections.abc import AsyncIterator
from typing import Any

from fastmcp import Client
from mcp.shared.exceptions import MCPError

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


class MCPWrapperClient:
    """Async wrapper around a FastMCP client."""

    def __init__(
        self,
        client: type[Client] = Client,
        base_url: str = "http://localhost:8000/mcp",
        max_retries: int = 5,
        base_delay: float = 1,
        max_delay: float = 30,
    ):
        self.client = client(transport=base_url)
        self.logger: logging.Logger = logger
        self.logger.info("Initialized the MCP Wrapper Client with base URL: %s", base_url)
        self._connected = False
        self.max_retries: int = max_retries
        self.base_delay: float = base_delay
        self.max_delay: float = max_delay

    def wrapper_client_exception(
        self,
        exception: Exception | type[Exception],
        message: str = "",
    ) -> None:
        """Raise an exception class or exception instance."""
        if isinstance(exception, Exception):
            if message:
                raise type(exception)(message)
            raise exception

        if isinstance(exception, type) and issubclass(exception, Exception):
            raise exception(message)

        raise RuntimeError(message or "An unexpected error occurred")

    async def __aenter__(self):
        """Open a new MCP session."""
        self.logger.info(msg="Creating a new MCP context session")
        await self.client.__aenter__()
        self._connected = True
        return self

    async def __aexit__(self, exc_type, exc, tb):
        """Close the MCP session."""
        self.logger.info(msg="Terminating the current MCP session...")
        await self.client.__aexit__(exc_type, exc_val=exc, exc_tb=tb)
        self._connected = False

    async def connect_stdio(self) -> None:
        """Connect through stdio."""
        self.logger.info(msg="Connecting over standard input/output (stdio)")
        try:
            await self.client.__aenter__()
            self._connected = True
            self.logger.info(msg="Connected through stdio")
        except MCPError:
            self.logger.exception(msg="Failed stdio connection")
            raise

    async def connect_http(self) -> None:
        """Connect over HTTP with exponential backoff and jitter."""
        self.logger.info(msg="Connecting over streamable HTTP")
        if self._connected:
            return

        for attempt in range(1, self.max_retries + 1):
            try:
                await self.client.__aenter__()
                self._connected = True
                self.logger.info(msg="Connected through the configured HTTP endpoint")
                return
            except MCPError as exc:
                delay: Any | float = min(self.base_delay * (2 ** (attempt - 1)), self.max_delay)
                delay_with_jitter: Any | float = delay + random.uniform(0, 0.5)
                self.logger.warning(
                    "HTTP connection attempt %d/%d failed: %s. Retrying in %.2fs",
                    attempt,
                    self.max_retries,
                    exc,
                    delay_with_jitter,
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(delay_with_jitter)

        raise RuntimeError("Failed to connect to the MCP Server after retries")

    async def invoke_tool(self, tool_name: str, **kwargs: Any):
        """Invoke a registered MCP tool and return its result."""
        self.logger.info("Invoking MCP tool %s", tool_name)
        try:
            result = await self.client.call_tool(tool_name, **kwargs)
            self.logger.info("Invoked the registered tool %s successfully", tool_name)
            return result
        except MCPError:
            self.logger.exception("Tool invocation failed: %s", tool_name)
            raise

    async def read_resource(self, resource_id: str):
        """Read an MCP resource and return it."""
        self.logger.info("Reading MCP resource %s", resource_id)
        try:
            resource = await self.client.read_resource(resource_id)
            self.logger.info("Resource %s read successfully", resource_id)
            return resource
        except MCPError:
            self.logger.exception("Resource read failed: %s", resource_id)
            raise

    async def handle_notification(self) -> AsyncIterator[Any]:
        """Stream server notifications."""
        try:
            notifications: Any | None = getattr(self.client, "notifications", None)
            if not callable(notifications):
                raise RuntimeError("The configured MCP client does not expose a notification stream")

            async for notification in notifications():
                self.logger.info("Received notification: %s", notification)
                yield notification
        except MCPError:
            self.logger.exception("Notification stream failed")
            raise


async def main():
    async with MCPWrapperClient() as mcp_client:
        await mcp_client.connect_http()

        notification_task = asyncio.create_task(
            mcp_client.handle_notification().__anext__()
        )

        try:
            result = await mcp_client.invoke_tool(
                "echo",
                message="MCP client notification is active",
            )
            print("Tool result:", result)

            resource = await mcp_client.read_resource("resource:example")
            print("Resource:", resource)

            await asyncio.sleep(30)
        finally:
            notification_task.cancel()
            try:
                await notification_task
            except asyncio.CancelledError:
                logger.info("Notification task cancelled cleanly")
                raise


if __name__ == "__main__":
    asyncio.run(main())