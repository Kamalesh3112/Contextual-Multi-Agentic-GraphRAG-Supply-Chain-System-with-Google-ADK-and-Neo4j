"""
Package initialization
"""
import logging

from .registry import ADKAgentRegistry

logger = logging.getLogger("google.adk.agents.init")

try:
    from . import graph_agent, memory_agent, query_agent, risk_agent, root_agent
  
    __all__ = [
        "ADKAgentRegistry",
        "graph_agent",
        "memory_agent",
        "query_agent",
        "risk_agent",
        "root_agent",
    ]
    logger.info("Successfully initialized the ADK Multi-Agent GraphRAG Package.")

except ImportError:
    logger.exception("Failed to bootstrap ADK package components")
    raise