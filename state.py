from typing import TypedDict, List, Dict, Any

class AgentState(TypedDict):
    """
    Represents the state of our product management graph.
    """
    project_description: str
    requirements: List[str]
    tasks: List[Dict[str, Any]]
    prioritized_tasks: List[Dict[str, Any]]
    timeline_estimates: Dict[str, Any]
    risks: List[str]
    documentation: str
