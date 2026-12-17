from langgraph.graph import StateGraph, START, END
from state import AgentState
from nodes import (
    analyze_requirements,
    decompose_tasks,
    prioritize_features,
    estimate_timelines,
    identify_risks,
    generate_documentation
)

def create_graph() -> StateGraph:
    # Define a new graph
    workflow = StateGraph(AgentState)

    # Add the nodes
    workflow.add_node("analyze_requirements", analyze_requirements)
    workflow.add_node("decompose_tasks", decompose_tasks)
    workflow.add_node("prioritize_features", prioritize_features)
    workflow.add_node("estimate_timelines", estimate_timelines)
    workflow.add_node("identify_risks", identify_risks)
    workflow.add_node("generate_documentation", generate_documentation)

    # Define the edges
    workflow.add_edge(START, "analyze_requirements")
    workflow.add_edge("analyze_requirements", "decompose_tasks")
    workflow.add_edge("decompose_tasks", "prioritize_features")
    workflow.add_edge("prioritize_features", "estimate_timelines")
    workflow.add_edge("estimate_timelines", "identify_risks")
    workflow.add_edge("identify_risks", "generate_documentation")
    workflow.add_edge("generate_documentation", END)

    # Compile the graph
    app = workflow.compile()
    
    return app
