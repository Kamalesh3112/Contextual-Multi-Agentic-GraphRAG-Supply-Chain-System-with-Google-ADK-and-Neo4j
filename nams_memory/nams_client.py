"""
============================================================================
Neo4j Agent Memory Service Client

Low-level client responsible for communicating with Neo4j Agent Memory
Service (NAMS).

Provides an abstraction layer between memory modules and the underlying
Neo4j storage.

Responsibilities
----------------
• Establish Neo4j connections.
• Execute memory queries.
• Store memory objects.
• Retrieve memory objects.
• Update memory records.
• Delete obsolete memories.
• Manage transactions.
• Handle connection lifecycle.
"""
from authlib.integrations.httpx_client.oauth1_client import Response

"""Neo4j Agent Memory Service Client.

Low-level client responsible for communicating with Neo4j Agent Memory Service (NAMS).
Provides an abstraction layer between high-level cognitive memory modules and the 
underlying Neo4j graph storage and cloud REST endpoints.

Responsibilities:
    - Establish thread-safe Neo4j driver connection pools.
    - Execute transactional graph mutation and query scripts via Cypher.
    - Store memory objects dynamically into relational nodes.
    - Retrieve historical session memory entities.
    - Update transactional memory records via atomic patch sets.
    - Delete obsolete or expired contextual frames.
    - Manage native ACID database transactions with automatic retry blocks.
    - Handle client connection lifecycles and connection teardown.
"""

import logging
from typing import Any, LiteralString, cast

import httpx
from neo4j import AsyncDriver, AsyncGraphDatabase, AsyncResult

logger: logging.Logger = logging.getLogger(name="GraphRAG.NAMSMemory.NAMSClient")
HTTP_CLIENT_NOT_INITIALIZED = "HTTP client was not initialized"


class NAMSClient:
    def __init__(self, app_settings: Any):
        """Initializes endpoints, keys, and driver structures for both local drivers and AMS cloud APIs."""
        self.settings:Any = app_settings
        self.uri:Any = self.settings.NEO4J_URI
        self.user:Any = self.settings.NEO4J_USER
        self.password:Any = self.settings.NEO4J_PASSWORD
        self.ams_url:Any = self.settings.NEO4J_AMS_URL.rstrip("/")
        
        # Internal client session placeholders
        self._driver: AsyncDriver | None = None
        self._http_client: httpx.AsyncClient | None = None

    async def initialize_client(self) -> None:
        """Establishes persistent, high-performance connection pools for Graph drivers and HTTP channels."""
        if not self._driver:
            try:
                logger.info(msg=f"Connecting to underlying Neo4j Database cluster at: {self.uri}")
                # Leverage internal driver configuration mechanics for robust connection lifecycles
                auth_token: tuple[str, str] | None = (self.user, self.password) if self.password else None
                self._driver: AsyncDriver = AsyncGraphDatabase.driver(
                    self.uri, 
                    auth=auth_token,
                    max_connection_lifetime=3600,
                    max_connection_pool_size=100
                )
                # Verify backend connection integrity
                await self._driver.verify_connectivity()
            except Exception as conn_err:
                logger.critical(msg=f"Fatal connection exception while mounting Neo4j driver pools: {conn_err}")
                raise

        if not self._http_client:
            # Mount a persistent connection-reusing client pool targeting AMS API gateways
            headers:dict = {"Content-Type": "application/json"}
            if hasattr(self.settings, "NAMS_MEMORY_API") and self.settings.NAMS_MEMORY_API:
                headers["Authorization"] = f"Bearer {self.settings.NAMS_MEMORY_API}"
            self._http_client: httpx.AsyncClient = httpx.AsyncClient(timeout=15.0, headers=headers)

    async def execute_graph_query(self, cypher: str, parameters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Executes an isolated, read-only Cypher query transaction against the graph cluster database."""
        await self.initialize_client()
        params: dict[str, Any] = parameters or {}
        driver: AsyncDriver | None = self._driver
        if driver is None:
            raise RuntimeError("Neo4j driver was not initialized")
        
        try:
            # Run queries inside managed transaction blocks for thread safety
            async with driver.session() as session:
                result: AsyncResult = await session.run(query=cast(LiteralString, cypher), parameters_=params)
                records: list[dict[str, Any]] = await result.data()
                return records
        except Exception as query_err:
            logger.exception(msg=f"Cypher execution read pathway failure: {query_err} | Target Query: {cypher}")
            return []

    async def execute_graph_mutation(self, cypher: str, parameters: dict[str, Any] | None = None) -> None:
        """Executes a database write transaction to modify, create, update, or clear graph data layers."""
        await self.initialize_client()
        params: dict[str, Any] = parameters or {}
        driver: AsyncDriver | None = self._driver
        if driver is None:
            raise RuntimeError("Neo4j driver was not initialized")
        
        try:
            async with driver.session() as session:
                # Execute mutation atomically as a write transaction block
                await session.execute_write(
                    transaction_function=lambda tx: tx.run(query=cast(LiteralString, val=cypher), parameters_=params)
                )
        except Exception as mutation_err:
            logger.exception(msg=f"ACID Graph modification mutation transaction rejected by cluster: {mutation_err}")
            raise

    async def store_memory_object(self, session_id: str, payload_type: str, memory_body: dict[str, Any]) -> bool:
        """Invokes the remote Neo4j AMS cloud REST endpoint to store a structured memory object."""
        await self.initialize_client()
        http_client: httpx.AsyncClient | None = self._http_client
        if http_client is None:
            raise RuntimeError(HTTP_CLIENT_NOT_INITIALIZED)
        url = f"{self.ams_url}/v1/memory/store"
        
        payload: dict[str, Any] = {
            "session_id": session_id,
            "type": payload_type.lower(),
            "content": memory_body,
            "auto_embed": True  # Instructs AMS to automatically run BAAI/bge-large-en-v1.5 embedding workflows
        }
        
        try:
            response: Response = await http_client.post(url, json=payload)
            if response.status_code in (200, 201):
                return True
            logger.exception(msg=f"AMS memory storage request rejected by server ({response.status_code}): {response.text}")
        except Exception as net_err:
            logger.exception(msg=f"Network transport infrastructure failure on remote AMS storage path: {net_err}")
        return False

    async def retrieve_memory_objects(self, session_id: str, search_query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Queries the Neo4j AMS service layer using semantic vector similarity filters over stored elements."""
        await self.initialize_client()
        http_client: httpx.AsyncClient | None = self._http_client
        if http_client is None:
            raise RuntimeError(HTTP_CLIENT_NOT_INITIALIZED)
        url = f"{self.ams_url}/v1/memory/search"
        
        payload: dict[str, Any] = {
            "session_id": session_id,
            "text": search_query,
            "limit": limit
        }
        
        try:
            response: Response = await http_client.post(url, json=payload)
            if response.status_code == 200:
                return response.json().get("memories", [])
            logger.exception(msg=f"AMS cloud vector search lookup error ({response.status_code}): {response.text}")
        except Exception as search_err:
            logger.exception(msg=f"AMS query gateway exception encountered: {search_err}")
        return []

    async def update_memory_record(self, memory_id: str, updated_fields: dict[str, Any]) -> bool:
        """Updates specific fields of an existing memory object via the AMS cloud interface patch workflow."""
        await self.initialize_client()
        http_client: httpx.AsyncClient | None = self._http_client
        if http_client is None:
            raise RuntimeError(HTTP_CLIENT_NOT_INITIALIZED)
        url = f"{self.ams_url}/v1/memory/update/{memory_id}"
        
        try:
            response: Response = await http_client.put(url, json={"updates": updated_fields})
            return response.status_code == 200
        except Exception as update_err:
            logger.exception(msg=f"Failed to transmit transaction patch set adjustments to target memory item: {update_err}")
            return False

    async def delete_obsolete_memory(self, memory_id: str) -> bool:
        """Purges obsolete or expired memory items permanently from the AMS cloud storage layers."""
        await self.initialize_client()
        http_client: httpx.AsyncClient | None = self._http_client
        if http_client is None:
            raise RuntimeError(HTTP_CLIENT_NOT_INITIALIZED)
        url = f"{self.ams_url}/v1/memory/delete/{memory_id}"

        try:
            response: httpx.Response = await http_client.delete(url)
            return response.status_code == 200
        except Exception as delete_err:
            logger.exception(msg=f"Failed to securely execute deletion lifecycle payload: {delete_err}")
            return False

    async def close_connections(self) -> None:
        """Gracefully tears down persistent transport pools and flushes open drivers."""
        if self._driver:
            logger.info(msg="Closing active Neo4j driver connection pools.")
            await self._driver.close()
            self._driver = None
            
        if self._http_client:
            logger.info(msg="Terminating open httpx transport clients.")
            await self._http_client.aclose()
            self._http_client = None