"""
Responsibilities: Responsible for understanding user intent and preparing structured
execution requirements.
• Analyze user intent.
• Extract entities and relationships.
• Classify query type.
• Determine required capabilities.
• Estimate query complexity.
• Produce structured query metadata.
• Provide execution hints to the Planning Agent.

"""

# agents/query_agent.py
import json
import logging
from typing import Any, cast

from google.adk.tools import GoogleSearch

from agents.registry import global_registry
from orchestration.llm_provider import OpenRouterClient

logger = logging.getLogger("ADK.QueryAgent")

class QueryAgent:
    AGENT_NAME = "QueryAgent"
    AGENT_VERSION = "1.0.0"
    AGENT_TYPE = "reasoning"
    AGENT_DOMAIN = "query_understanding"

    def __init__(
        self,
        name: str = "query_agent",
        Runner: Any | None = None,
        app: Any | None = None,
        session_service: Any | None = None,
    ) -> None:
        self.name = name
        self.app = app
        self.session_service = session_service

        runner = None
        if Runner is not None:
            if app is None:
                raise ValueError("app is required when Runner is provided")
            if session_service is None:
                raise ValueError("session_service is required when Runner is provided")
            runner = Runner(app=app, session_service=session_service)

        self._adk_agent = OpenRouterClient(
            runner=runner,
            name=self.AGENT_NAME, 
            instruction="""
                You are a highly analytical Retrieval and Query Agent.
                Your primary role is to extract factual data from GraphRAG, provided inputs, data stores, or files.
                You have access to Google Search     for grounding. You must prioritize verifiable information.
                If text, images, or documents are passed to you, analyze them thoroughly using your multimodal eyes.
                Output your findings in structured JSON format contained within clear codeblocks.
            """,
            tools=[GoogleSearch()],
            temperature=0.1
        )
        self.runner = runner

    def register_agent(
        self,
        name: str = "query_agent",
        capabilities: set | None = None,
        factory_or_instance: Any = None,
        version: str = "1.0.0",
        metadata: dict[str, Any] | None = None,
    ) -> None:
        if capabilities is None:
            capabilities = {"data_retrieval", "web_grounding", "multimodal_analysis", "document_extraction"}
        if factory_or_instance is None:
            factory_or_instance = cast(Any, self._adk_agent)
        if metadata is None:
            metadata = {"tier": "data_layer"}

        global_registry.register_agent(
            name,
            capabilities,
            factory_or_instance,
            True,
            json.dumps({"version": version, **metadata}),
        )

    async def analyze(self, text_query: str, media_files: list[Any] | None = None, context: Any = None) -> dict[str, Any]:
        logger.info(f"[{self.AGENT_NAME}] Performing intent mapping analysis.")
        response_text = ""
        try:
            async for event in self._adk_agent.run_async(
                ctx=context(request_id="query_analysis", session_id="session_001"),
                node_input={
                    "query": f"Input query parameter target: {text_query}",
                    "files": media_files,
                },
            ):
                content = getattr(event, "content", None)
                for part in getattr(content, "parts", []) or []:
                    response_text += getattr(part, "text", "") or ""
            return json.loads(response_text)
        except Exception:
            logger.exception(f"[{self.AGENT_NAME}] Error occurred while parsing response")
            return {"entities": ["DefaultAsset"], "requires_graph": True, "requires_risk_check": True}

query_agent = QueryAgent()
global_registry.register_agent(
    QueryAgent.AGENT_NAME,
    {"intent_classification", "multimodal_extraction"},
    cast(Any, query_agent._adk_agent),
    True,
    json.dumps({"type": QueryAgent.AGENT_TYPE, "domain": QueryAgent.AGENT_DOMAIN}),
)