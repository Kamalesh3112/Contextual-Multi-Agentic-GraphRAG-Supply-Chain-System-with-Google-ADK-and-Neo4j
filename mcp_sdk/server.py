"""
MCP Server Configurations

via: FastMCP SDK
Server + Context + OpenTelemetry + ((FastAPI + FastMCP))

 - Bootstrap Fast API
 - Register MCP Tool Registry
 - Registry API Routes
 - Configure lifespan
 - Configure logging
 - Configure observability
 - Concurrent initailization and shutdown of server and tools
 - Integrate Bootstrap class for MCP tools registeration under defined server class
 - Expose health endpoints
 - Start the MCP Server
 
Fast MCP implementation that will call bootstrap class for requesting for regitered and authenticated MCP tools
"""

from __future__ import annotations

import asyncio
import inspect
import logging
from contextlib import asynccontextmanager
from typing import Any

import uvicorn
from fastapi import FastAPI
from fastmcp import FastMCP
from win32.Demos.security.sspi.fetch_url import r

from config.redis_config import redis_client
from config.settings import settings
from graph.neo4j_client import Neo4jClient
from mcp_sdk.bootstrap import MCPBootstrapServer
from nams_memory import NAMSClient
from nams_memory.memory_manager import NAMSMemoryManager
from observability.langfuse_tracer import LangfuseTracer
from rag.semantic_context_store import SemanticContextStore

logger: logging.Logger = logging.getLogger(name=__name__)

neo4j_client = Neo4jClient()
redis_config = redis_client
langfuse_tracer = LangfuseTracer(app_settings=settings)

memory_manager = NAMSMemoryManager(
    app_settings=settings,
    nams_client=NAMSClient(app_settings=settings),
)
semantic_context_store = SemanticContextStore(
    vector_db="",
    host="",
    port=6333,
)


async def _initialize_if_supported(resource: Any) -> None:
    """Run a supported async initialization hook, if the resource has one."""
    initializer: Any | None = getattr(resource, "connect", None) or getattr(resource, "initialize", None)
    if callable(initializer):
        result: Any = initializer()
        if inspect.isawaitable(object=result):
            await result


async def _shutdown_if_supported(resource: Any) -> None:
    """Run the first supported async cleanup hook on a resource."""
    shutdown = next(
        (
            method
            for name in ("shutdown", "disconnect", "close")
            if callable(method := getattr(resource, name, None))
        ),
        None,
    )
    if shutdown is not None:
        result: Any = shutdown()
        if inspect.isawaitable(object=result):
            await result


@asynccontextmanager
async def lifespan(app: FastMCP):
    """Lifespan context manager for FastMCP application.
    """

    logger.info(msg="Starting and initializing the GraphRAG MCP Server")
    try:
        await asyncio.gather(
            _initialize_if_supported(resource=neo4j_client),
            _initialize_if_supported(resource=redis_config),
            _initialize_if_supported(resource=semantic_context_store),
            _initialize_if_supported(resource=langfuse_tracer),
        )
        logger.info(msg="Context Infrastructure initialized successfully.")
        yield

    finally:
        logger.info(msg="Stopping the GraphRAG MCP Server and cleaning up resources")

        await asyncio.gather(
            _shutdown_if_supported(resource=neo4j_client),
            _shutdown_if_supported(resource=redis_config),
            _shutdown_if_supported(resource=memory_manager),
            _shutdown_if_supported(resource=semantic_context_store),
            _shutdown_if_supported(resource=langfuse_tracer),
            return_exceptions=True,
        )

def create_server() -> FastMCP:
    """Creates and configures the FastMCP backend server"""
    logger.info(msg="Creating the GraphRAG FastMCP server instance...")

    app = FastAPI(title = "GraphRAG MCP Server", version = "1.0.0")
 
    server: FastMCP[Any] = FastMCP(
        app = app,
        name = settings.MCP_SERVER_NAME,
        version = settings.MCP_SERVER_VERSION,
        lifespan = lifespan
    )

    bootsrap_server = MCPBootstrapServer(server)
    bootsrap_server.initialize()

    logger.info(msg="GraphRAG FastMCP server instance created successfully.")

    return server

server: FastMCP[Any] = create_server()

if __name__ == "__main__":
    logger.info(msg="Launching GraphRAG MCP Server...Please wait while the server is starting up...")
    uvicorn.run(server.http_app(), host = "0.0.0.0", port = 8000)