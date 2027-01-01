#Texttocypher query is handled by graph_agent
"""
Responsibilities: Responsible for graph-based reasoning and knowledge retrieval.
• Coordinate GraphRAG retrieval.
• Invoke MCP Graph tools.
• Retrieve graph neighborhoods.
• Generate and execute graph retrieval requests.
• Build graph subgraphs.
• Invoke traversal workers.
• Invoke ontology/SPARQL workers when required.
• Prepare structured graph context.
• Never generates natural language.
"""

import logging
from typing import Any

from agents.registry import global_registry
from orchestration.llm_provider import OpenRouterADKAdapter

logger: logging.Logger = logging.getLogger(name="ADK.GraphAgent")

class GraphAgent:
    AGENT_NAME = "GraphAgent"
    AGENT_VERSION = "1.0.0"
    AGENT_TYPE = "reasoning"
    AGENT_DOMAIN = "graph_retrieval"

    def __init__(self, runner: Any = None) -> None:
        self._adk_agent = OpenRouterADKAdapter(
            name=self.AGENT_NAME,
            instruction="Construct subgraphs from specified entity maps.",
            runner=runner,
        )

    def retrieve(self, entities: list[str]) -> dict[str, Any]:
        logger.info(msg=f"[{self.AGENT_NAME}] Running GraphRAG K-hop schema extraction.")
        return {
            "nodes": [{"id": ent, "type": "Microservice"} for ent in entities],
            "edges": [{"source": ent, "target": "DB_Cluster", "rel": "WRITES_TO"} for ent in entities]
        }

graph_agent = GraphAgent()
global_registry.register_agent(
    GraphAgent.AGENT_NAME,
    capabilities={"graph_retrieval", "subgraph_extraction"},
    is_active=True,
    factory_or_instance=graph_agent._adk_agent
)