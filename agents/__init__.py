"""
Package initialization
"""
import logging

from .registry import ADKAgentRegistry

logger: logging.Logger = logging.getLogger(name="google.adk.agents.init")

try:
    from . import graph_agent, memory_agent, query_agent, risk_agent, root_agent
  
    __all__: list[str] = [
        "ADKAgentRegistry",
        "graph_agent",
        "memory_agent",
        "query_agent",
        "risk_agent",
        "root_agent",
    ]
    logger.info(msg="Successfully initialized the ADK Multi-Agent GraphRAG Package.")

except ImportError:
    logger.exception(msg="Failed to bootstrap ADK package components")
    raise