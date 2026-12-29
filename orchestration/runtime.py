"""
Responsibilities: Shared runtime infrastructure for the Multi-Agent GraphRAG Platform. Provides execution state, shared context, task management and context
aggregation during agent execution.
----------------
• Runtime context management.
• Shared execution state.
• Task management.
• Context aggregation.
• Workflow synchronization.
"""

import logging
import queue
from typing import Any

logger: logging.Logger = logging.getLogger(name="ADK.Orchestration.Runtime")


class ExecutionContext:
    """
    Thread-safe container holding session records and cross-agent execution payloads.
    """
    def __init__(self, session_id: str, raw_query: str) -> None:
        self.session_id: str = session_id
        self.raw_query: str = raw_query
        self._shared_data: dict[str, Any] = {}

    def update_state(self, key: str, value: Any) -> None:
        self._shared_data[key] = value
        logger.debug(msg=f"[ExecutionContext] Context variable state update: key='{key}'")

    def get_data(self, key: str, default: Any = None) -> Any:
        return self._shared_data.get(key, default)


class StateManager:
    """
    Tracks and updates execution statuses to maintain clear pipeline observability, session management
    """
    def __init__(self, workflow_id: str) -> None:
        self.workflow_id: str = workflow_id
        self.current_state = "INITIALIZED"
        self.metrics: dict[str, Any] = {}

    def transition_to(self, next_state: str) -> None:
        logger.info(msg=f"[StateManager] Workflow cycle transition: '{self.current_state}' -> '{next_state}'")
        self.current_state: str = next_state


class TaskQueue:
    """
    Manages priority queuing for processing asynchronous worker task inputs.
    """
    def __init__(self) -> None:
        self._queue: queue.PriorityQueue = queue.PriorityQueue()

    def enqueue_task(self, priority: int, task_payload: dict[str, Any]) -> None:
        self._queue.put(item=(priority, task_payload))

    def dequeue_task(self) -> dict[str, Any]:
        try:
            return self._queue.get_nowait()[1]
        except queue.Empty:
            return self._queue.get()[1]


class ContextMerger:
    """
    Aggregates multi-agent graph segments, vectors, and memory maps into a unified context payload.
    """
    @staticmethod
    def compile_unified_payload(context: ExecutionContext) -> dict[str, Any]:
        logger.info(msg="[ContextMerger] Compiling multi-source metadata frames into a unified payload.")
        return {
            "query": context.raw_query,
            "session_id": context.session_id,
            "compiled_graph_subgraphs": context.get_data(key="graph_context", default={}),
            "compiled_historical_memory": context.get_data(key="history", default=[]),
            "compiled_security_risks": context.get_data(key="risk_context", default={})
        }