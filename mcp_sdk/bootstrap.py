"""Bootstrap layer for MCP server.

Purpose:
   1. Registers all valid MCP tools with the server.
   2. Registers all valid MCP resources
   3. Validates the bootstrap configuration for the server.
   4. Centralizes the server and startup configuration for the MCP server
"""

from __future__ import annotations

import logging
from asyncio.log import logger
from collections.abc import Callable, Iterable

from config.settings import settings
from mcp_sdk.resources.graph_resources import RESOURCES
from mcp_sdk.tools.base_tool import BaseTool
from mcp_sdk.tools.memory_tool import MemoryTool
from mcp_sdk.tools.neo4j_tool import Neo4jTool
from mcp_sdk.tools.risk_tool import RiskTool
from mcp_sdk.tools.sparql_tool import SparqlTool
from mcp_sdk.tools.traversal_tool import TraversalTool

noot_logger: logging.Logger = logging.getLogger(name=__name__)

class BootstrapError(RuntimeError):
    """Exception Handling for Bootstrap errors..."""

class MCPBootstrapServer:
    """Bootstrap class for MCP server. """
    def __init__(self, server) -> None:
        self.server = server

    def initialize(self) -> None:
        """Initiates the bootstrap logic for registeration of tools and resources. """
        noot_logger.info(msg="Initializing the bootstrap process for MCP tools...")
        self._validate_configuration()
        self._register_tools()
        self._register_resources()
        noot_logger.info(msg="MCP Bootstrap process authorized and initialized successfully.")

    def _validate_configuration(self) -> None:
        """Validates mandatory configuration required before server startup"""
        required: dict[str, str | None] = {
            "OPENROUTER_API_KEY": settings.OPENROUTER_API_KEY,
            "Neo4j_URI": settings.NEO4J_URI,
            "NEO4J_USERNAME": settings.NEO4J_USER,
            "Neo4j_PASSWORD": settings.NEO4J_PASSWORD,
            "LANGFUSE_SECRET_KEY": settings.LANGFUSE_SECRET_KEY,
            "LANGFUSE_PUBLIC_KEY": settings.LANGFUSE_PUBLIC_KEY,
            "OPENROUTER_BASE_URL": settings.OPENROUTER_BASE_URL,
            "REDIS_HOST": settings.REDIS_HOST,
        }

        missing: list[str] = [key for key,value in required.items() if not value]

        if missing:
            raise BootstrapError(f"Missing required configuration: {', '.join(missing)}")

        noot_logger.info(msg="Configuration validation check for MCP tools has passed")

    def _register_tools(self) -> None:
        """
        Registers every tools of MCP defined in the bootstrap configuration after passed validation checks."""

        noot_logger.info(msg="Proceeding to register MCP tools since validation checks has passed")

        neo4j_tool = Neo4jTool(
            uri=settings.NEO4J_URI,
            user=settings.NEO4J_USER,
            password=settings.NEO4J_PASSWORD,
        )
        memory_tool = MemoryTool(ams_client=self.server)
        sparql_tool = SparqlTool(
            endpoint_url=getattr(settings, "SPARQL_ENDPOINT_URL", "")
        )

        registrars: Iterable[Callable[[], object]] = (
            lambda: BaseTool(neo4j_client=self.server),
            lambda: memory_tool,
            lambda: neo4j_tool,
            RiskTool,
            lambda: sparql_tool,
            lambda: TraversalTool(
                neo4j_tool=neo4j_tool,
                memory_tool=memory_tool,
            ),
        )

        for register in registrars:
            register()

        logger.info(
            "Registered %s tools with the MCP server successfully.", len(registrars)
        )

    def _register_resources(self) -> None:
        logger.info(msg="Proceeding to register MCP resources since validation checks has passed")
        self.server.register_resources(RESOURCES)
        logger.info(msg="Resources for GraphRAG-MCP server registered successfully.")


    def bootstrap(self: MCPBootstrapServer) -> None:
        """Bootstraps the MCP server with tools and resources."""
        self.initialize()
        return self.server