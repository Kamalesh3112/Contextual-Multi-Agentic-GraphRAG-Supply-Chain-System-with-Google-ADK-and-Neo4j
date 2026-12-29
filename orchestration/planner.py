"""
Responsibilities: Responsible for planning, decomposition and dependency analysis for the
multi-agent execution pipeline.
----------------
• Analyze execution requirements.
• Decompose complex tasks into smaller subtasks.
• Build execution plans.
• Create dependency graphs.
• Estimate execution complexity.
• Determine execution strategies.
• Provide execution metadata for scheduling.
"""
import json
import logging
from typing import Any

from google.adk.agents import Context

from orchestration.llm_provider import OpenRouterADKAdapter, OpenRouterClient

logger: logging.Logger = logging.getLogger(name="ADK.Orchestration.Planner")


class PlanningAgent(OpenRouterADKAdapter):
    """
    Decomposes user objectives into atomic tasks using high-parameter reasoning models.
    """
    def __init__(self) -> None:
        instruction = (
            "You are an expert Multi-Agent Task Decomposer. Break down user goals into distinct operational tasks. "
            "Identify required specialist capabilities: data_retrieval, risk_scoring, response_synthesis, context_retrieval. "
            "Output your analysis strictly in a JSON array of task objects."
        )
        super().__init__(name="PlanningAgent", instruction=instruction, runner=OpenRouterClient())

    async def decompose(
        self,
        query: str,
        intent_meta: dict[str, Any],
        ctx: Context | None = None,
    ) -> list[dict[str, Any]]:
        logger.info(msg="[PlanningAgent] Decomposing goal state into atomic tasks.")
        prompt = f"Decompose this user query: '{query}' with metadata parameters: {json.dumps(intent_meta)}"
        try:
            if ctx is None:
                raise ValueError("A Context is required to run the planning agent.")

            response_parts: list[str] = []
            async for event in self.run(
                ctx=ctx,
                node_input={
                    "content": intent_meta,
                    "prompt": prompt,
                    "max_tokens": 600,
                },
            ):
                content: Any | None = getattr(event, "content", None)
                for part in getattr(content, "parts", []) or []:
                    text: Any | None = getattr(part, "text", None)
                    if text:
                        response_parts.append(text)

            res: str = "".join(response_parts)
            cleaned: str = res.strip().removeprefix("```json").removesuffix("```").strip()
            return json.loads(s=cleaned)
        except Exception as e:
            logger.exception(msg=f"[PlanningAgent] Planning failure: {e}. Executing default baseline plan.")
            return [
                {"task_id": "t1", "agent": "MemoryAgent", "capability": "context_retrieval", "depends_on": []},
                {"task_id": "t2", "agent": "GraphAgent", "capability": "graph_retrieval", "depends_on": ["t1"]},
                {"task_id": "t3", "agent": "RiskAgent", "capability": "risk_scoring", "depends_on": ["t2"]},
                {"task_id": "t4", "agent": "SynthesisAgent", "capability": "response_synthesis", "depends_on": ["t3"]}
            ]


class DependencyGraph:
    """
    Constructs, validates, and sorts directed acyclic dependencies between system tasks.
    """
    def __init__(self) -> None:
        self.nodes: set[str] = set()
        self.adj: dict[str, list[str]] = {}
        self.in_degree: dict[str, int] = {}

    def build_graph(self, tasks: list[dict[str, Any]]) -> None:
        for t in tasks:
            tid: Any = t["task_id"]
            self.nodes.add(tid)
            if tid not in self.adj:
                self.adj[tid] = []
            if tid not in self.in_degree:
                self.in_degree[tid] = 0

            for dep in t.get("depends_on", []):
                self.nodes.add(dep)
                if dep not in self.adj:
                    self.adj[dep] = []
                self.adj[dep].append(tid)
                self.in_degree[tid] = self.in_degree.get(tid, 0) + 1

    def compute_topological_sort(self) -> list[str]:
        """
        Kahn's algorithm implementation to prevent circular loops and compute execution path vectors.
        """
        in_deg: dict[str, Any] = {n: self.in_degree.get(n, 0) for n in self.nodes}
        queue: list[str] = [n for n in self.nodes if in_deg[n] == 0]
        order: list[str] = []

        while queue:
            curr: str = queue.pop(0)
            order.append(curr)
            for neighbor in self.adj.get(curr, []):
                in_deg[neighbor] -= 1
                if in_deg[neighbor] == 0:
                    queue.append(neighbor)

        if len(order) != len(self.nodes):
            raise ValueError("Circular dependency detected within execution plan graph nodes.")
        return order


class ExecutionPlanner:
    """
    Transforms raw task breakdowns into validated execution DAGs ready for the scheduler.
    """
    def __init__(self) -> None:
        self.agent = PlanningAgent()

    async def generate_workflow_dag(self, raw_query: str, query_metadata: dict[str, Any]) -> dict[str, Any]:
        tasks: list[dict[str, Any]] = await self.agent.decompose(raw_query, intent_meta=query_metadata)
        graph = DependencyGraph()
        graph.build_graph(tasks)
        sorted_steps: list[str] = graph.compute_topological_sort()

        return {
            "workflow_id": f"wf_{hash(raw_query) & 0xffffffff}",
            "tasks": {t["task_id"]: t for t in tasks},
            "linear_execution_path": sorted_steps,
            "estimated_complexity": "HIGH" if len(tasks) > 4 else "MEDIUM"
        }