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

from agents.registry import global_registry
from orchestration.llm_provider import OpenRouterClient

logger: logging.Logger = logging.getLogger(name="ADK.QueryAgent")

class QueryAgent:
    AGENT_NAME = "QueryAgent"
    AGENT_VERSION = "1.0.0"
    AGENT_TYPE = "reasoning"
    AGENT_DOMAIN = "query_understanding"

    def __init__(
        self,
        name: str = "query_agent",
        runner: Any | None = None,
        app: Any | None = None,
        session_service: Any | None = None,
    ) -> None:
        self.name: str = name
        self.app: Any | None = app
        self.session_service: Any | None = session_service
        self.instruction = """
            You are a highly analytical Retrieval and Query Agent.
            Your primary role is to extract factual data from GraphRAG, provided inputs, data stores, or files.
            You have access to Google Search for grounding. You must prioritize verifiable information.
            If text, images, or documents are passed to you, analyze them thoroughly using your multimodal capabilities.
            Output your findings in structured JSON format.
        """

        if runner is not None:
            if app is None:
                raise ValueError("app is required when Runner is provided")
            if session_service is None:
                raise ValueError("session_service is required when Runner is provided")
            runner: Any = runner(app=app, session_service=session_service)

        self._adk_agent = OpenRouterClient()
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
            factory_or_instance:Any = cast(Any, self._adk_agent)
        if metadata is None:
            metadata: dict[str, Any] = {"tier": "data_layer"}

        global_registry.register_agent(
            name,
            capabilities,
            factory_or_instance,
            is_singleton=True,
            version=json.dumps(obj={"version": version, **metadata}),
        )

    async def analyze(self, text_query: str, media_files: list[Any] | None = None, context: Any = None) -> dict[str, Any]:
        logger.info(msg=f"[{self.AGENT_NAME}] Performing intent mapping analysis.")
        response_text = ""
        try:
            prompt = (
                f"{self.instruction}\n"
                "Analyze the following query and return structured JSON only.\n"
                f"Query: {text_query}\n"
                f"Files: {media_files or []}"
            )
            # OpenRouterClient is not an ADK Agent, so invoke its client API
            # rather than assuming it implements the ADK run_async method.
            completion: Any | None = next(
                (
                    getattr(self._adk_agent, method)
                    for method in ("ainvoke", "generate_response", "complete", "generate", "invoke")
                    if callable(getattr(self._adk_agent, method, None))
                ),
                None,
            )
            if completion is None:
                raise TypeError("OpenRouterClient has no supported completion method")

            result: Any = completion(prompt)
            if hasattr(result, "__await__"):
                result: Any = await result
            response_text = (
                result if isinstance(result, str)
                else getattr(result, "content", None) or getattr(result, "text", None) or str(object=result)
            )
            return json.loads(s=response_text)
        except Exception:
            logger.exception(msg=f"[{self.AGENT_NAME}] Error occurred while parsing response")
            return {"entities": ["DefaultAsset"], "requires_graph": True, "requires_risk_check": True}

query_agent = QueryAgent()
global_registry.register_agent(
    QueryAgent.AGENT_NAME,
    capabilities={"intent_classification", "multimodal_extraction"},
    factory_or_instance=cast(Any, query_agent._adk_agent),
    is_singleton=True,
    version=json.dumps(obj={"type": QueryAgent.AGENT_TYPE, "domain": QueryAgent.AGENT_DOMAIN}),
)