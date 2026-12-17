import os
import argparse
from dotenv import load_dotenv
from graph import create_graph
from state import AgentState

def main():
    # Load environment variables (e.g., GOOGLE_API_KEY)
    load_dotenv()
    
    if not os.getenv("GOOGLE_API_KEY"):
        print("Error: GOOGLE_API_KEY environment variable not set.")
        print("Please set it in a .env file or export it directly.")
        return

    parser = argparse.ArgumentParser(description="AI Product Manager")
    parser.add_argument("--project", type=str, help="Description of the project you want to manage", required=False)
    
    args = parser.parse_args()
    
    project_description = args.project
    if not project_description:
        print("Please describe the project you want to build:")
        project_description = input("> ")

    print(f"\\nStarting AI Product Manager for project: '{project_description}'\\n")

    # Initialize the graph
    app = create_graph()

    # Initial state
    initial_state = AgentState(
        project_description=project_description,
        requirements=[],
        tasks=[],
        prioritized_tasks=[],
        timeline_estimates={},
        risks=[],
        documentation=""
    )

    # Run the graph
    print("Executing agentic workflow...")
    final_state = app.invoke(initial_state)

    print("\\n=== WORKFLOW COMPLETE ===\\n")
    
    # Save the documentation to a file
    output_filename = "project_plan.md"
    with open(output_filename, "w") as f:
        f.write(final_state.get("documentation", "Error: Documentation not generated."))
    
    print(f"Project plan has been successfully generated and saved to {output_filename}\\n")

if __name__ == "__main__":
    main()
