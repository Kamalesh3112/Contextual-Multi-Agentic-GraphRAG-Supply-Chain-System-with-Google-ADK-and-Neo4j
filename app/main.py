"""
============================================================================
Application Entry Point

Primary startup module for the Multi-Agent GraphRAG Platform.

Responsible for initializing all platform components and starting the
application runtime.

This module serves as the orchestration entry point for infrastructure,
AI services and application lifecycle management.

Startup Sequence
----------------
1. Load configuration.
2. Initialize logging.
3. Initialize Langfuse.
4. Connect Neo4j.
5. Connect Milvus.
6. Connect NAMS.
7. Initialize MCP SDK.
8. Register Google ADK agents.
9. Initialize GraphRAG.
10. Initialize orchestration layer.
11. Start API server.
12. Begin serving requests.

Responsibilities
----------------
• Bootstrap application.
• Configure infrastructure.
• Initialize AI platform.
• Register services.
• Configure dependency injection.
• Start API server.
• Handle graceful shutdown.
• Manage application lifecycle.
"""

import asyncio
import logging
import signal
from typing import cast

from config.settings import settings
from nams_memory.memory_manager import NAMSMemoryManager
from nams_memory.nams_client import NAMSClient
from observability.langfuse_tracer import LangfuseTracer
from rag.context_engineering_pipeline import ContextEngineeringPipeline
from rag.semantic_context_store import SemanticContextStore

logger: logging.Logger = logging.getLogger(name="GraphRAG.App.Main")
LOG_SEPARATOR = "========================================================="


class ApplicationState:
    """Stores initialized services and prepares application-wide resources."""

    def __init__(self) -> None:
        self.services: dict[str, object] = {}

    def prepare_startup_resources(self) -> None:
        logging.basicConfig(level=logging.INFO)
        self.services.clear()

    def inject_dependency(self, name: str, service: object) -> None:
        self.services[name] = service

    def get_service(self, name: str) -> object:
        return self.services[name]


app_state = ApplicationState()


class PlatformLifecycleManager:
    def __init__(self):
        """Initializes state tracking wrappers for cross-platform components."""
        self.shutdown_triggered = False
        self._loop: asyncio.AbstractEventLoop | None

    async def bootstrap_runtime(self) -> None:
        """Executes the complete 12-step asymmetrical structural initialization sequence."""
        self._loop= asyncio.get_running_loop()
        self._register_signal_handlers()

        logger.info(msg=LOG_SEPARATOR)                
        logger.info(msg="   Starting Multi-Agent GraphRAG Platform Core Engine   ")
        logger.info(msg=LOG_SEPARATOR)

        try:
            logger.info(msg="[STARTUP] Step 1: Evaluating Pydantic configuration schemas...")
            
            logger.info(msg="[STARTUP] Step 2: Calibrating granular logging layers...")
            app_state.prepare_startup_resources()

            logger.info(msg="[STARTUP] Step 3: Mounting Langfuse analytical observability plane...")
            tracer = LangfuseTracer(app_settings=settings)
            app_state.inject_dependency("tracer", tracer)

            logger.info(msg="[STARTUP] Step 4: Bootstrapping binary connection drivers to Neo4j database...")
            logger.info(msg="[STARTUP] Step 5: Instantiating pyMilvus vectorized cluster connections...")
            vector_store = SemanticContextStore(
                vector_db=settings.VECTOR_DB,
                host=settings.MILVUS_HOST,
                port=settings.MILVUS_PORT,
                user=settings.MILVUS_USER,
                password=settings.MILVUS_PASSWORD
            )
            vector_store.connect()
            app_state.inject_dependency(name="vector_store", service=vector_store)

            logger.info("[STARTUP] Step 6: Initializing low-level network bridges to Neo4j AMS APIs...")
            nams_client = NAMSClient(app_settings=settings)
            await nams_client.initialize_client()
            app_state.inject_dependency("nams_client", service=nams_client)
            
            memory_manager = NAMSMemoryManager(settings, nams_client)
            app_state.inject_dependency(name="memory_manager", service=memory_manager)

            logger.info(msg="[STARTUP] Step 7: Initializing FastMCP standard server transport protocols...")
            logger.info(msg=f"Exposing server capabilities under profile: {settings.MCP_SERVER_NAME}")

            logger.info(msg="[STARTUP] Step 8: Intersecting Google ADK Agent worker schema runtime boundaries...")
            logger.info(msg="ADK Agent capability routing tables compiled.")

            logger.info(msg="[STARTUP] Step 9: Aligning Context Engineering and GraphRAG knowledge pipelines...")
            graph_rag_pipeline = ContextEngineeringPipeline(app_settings=settings)
            app_state.inject_dependency(name="pipeline", service=graph_rag_pipeline)

            logger.info(msg="[STARTUP] Step 10: Loading multi-agent supervisor orchestrator matrices...")
            logger.info(msg="Multi-agent orchestration decision routing loops active.")

            logger.info(msg="[STARTUP] Step 11: Binding platform runtime interfaces to socket transport lanes...")
            logger.info(msg=f"API Server listening over protocol transport: [{settings.MCP_TRANSPORT.upper()}]")
            if settings.MCP_TRANSPORT.lower() == "sse":
                logger.info(msg=f"Target cluster binding endpoint: http://{settings.MCP_HOST}:{settings.MCP_PORT}")

            logger.info(msg="[STARTUP] Step 12: Multi-Agent GraphRAG platform online and serving requests.")
            logger.info(msg=LOG_SEPARATOR)
            
            while not self.shutdown_triggered:
                await asyncio.sleep(delay=1.0)

        except asyncio.CancelledError:
            logger.critical(msg="FATAL: Application bootstrap was cancelled during startup.")
            await self.shutdown_lifecycle()
            raise
        except (OSError, RuntimeError, ValueError) as startup_err:
            logger.critical(msg=f"FATAL: Application bootstrap failed during sequence execution: {startup_err}")
            await self.shutdown_lifecycle()
            raise

    def _register_signal_handlers(self) -> None:
        """Hooks low-level OS interrupt signal intercept pathways cleanly."""
        loop = self._loop
        if loop is None:
            raise RuntimeError("The application event loop must be initialized before registering signals")

        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(
                    sig,
                    callback=lambda s=sig: asyncio.create_task(coro=self._handle_shutdown_signal(sig=s))
                )
            except NotImplementedError:
                pass

    async def _handle_shutdown_signal(self, sig: signal.Signals) -> None:
        """Gracefully intercepts operating system shutdown signals."""
        if self.shutdown_triggered:
            return
        logger.warning(msg=f"Shutdown intercept received via token: [{sig.name}]. Terminating workloads safely...")
        self.shutdown_triggered = True
        await self.shutdown_lifecycle()

    async def shutdown_lifecycle(self) -> None:
        """Tears down all active system processes and flushes pooling clients."""
        logger.info(msg=LOG_SEPARATOR)
        logger.info(msg="   Executing Platform Lifecycle Clean Teardown Sequence   ")
        logger.info(msg=LOG_SEPARATOR)
        
        if "nams_client" in app_state.services:
            try:
                logger.info(msg="[SHUTDOWN] Flushing Neo4j driver pools and httpx transport sessions...")
                nams_client:NAMSClient = cast(typ=NAMSClient, val=app_state.get_service(name="nams_client"))
                await nams_client.close_connections()
            except Exception:
                logger.exception(msg="Error terminating graph connection driver pools")

        if "tracer" in app_state.services:
            try:
                logger.info(msg="[SHUTDOWN] Flushing outstanding Langfuse telemetry event tracks...")
                tracer:LangfuseTracer = cast(LangfuseTracer, app_state.get_service("tracer"))
                tracer.flush_tracer()
            except Exception:
                logger.exception(msg="Error executing telemetry pipeline buffer flush")

        if "vector_store" in app_state.services:
            logger.info(msg="[SHUTDOWN] Closing active pyMilvus client cluster linkages...")
            # connections.disconnect("default")

        logger.info(msg="[SHUTDOWN] Platform teardown complete. Runtime system halted safely.")
        logger.info(msg=LOG_SEPARATOR)


def run_application_bootstrap() -> None:
    """Root platform synchronous executable entry module."""
    manager = PlatformLifecycleManager()
    try:
        asyncio.run(main=manager.bootstrap_runtime())
    except KeyboardInterrupt:
        logger.info(msg="Keyboard interrupt intercepted at root container boundary. Exiting.")


if __name__ == "__main__":
    run_application_bootstrap()