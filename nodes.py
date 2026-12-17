import os
from typing import List
from pydantic import BaseModel
from state import AgentState

# ---------------------------
# Models (same as before)
# ---------------------------

class RequirementsOutput(BaseModel):
    requirements: List[str]

class TaskItem(BaseModel):
    title: str
    description: str

class TasksOutput(BaseModel):
    tasks: List[TaskItem]

# ---------------------------
# SMART RULE-BASED ENGINE
# ---------------------------

def detect_domain(desc: str):
    desc = desc.lower()

    if "ride" in desc or "uber" in desc:
        return "ride"
    elif "learning" in desc or "course" in desc:
        return "education"
    elif "ecommerce" in desc or "shopping" in desc:
        return "ecommerce"
    elif "health" in desc or "hospital" in desc:
        return "health"
    else:
        return "general"

# ---------------------------
# ANALYZE REQUIREMENTS (NO AI)
# ---------------------------

def analyze_requirements(state: AgentState):
    print("--- ANALYZING REQUIREMENTS ---")

    desc = state["project_description"]
    domain = detect_domain(desc)

    if domain == "ride":
        requirements = [
            "User ride booking system",
            "Real-time GPS tracking",
            "Driver onboarding and management",
            "Secure payment integration",
            "Ride history and ratings"
        ]

    elif domain == "education":
        requirements = [
            "Course creation and management",
            "Video content delivery",
            "Student progress tracking",
            "Quiz and assessment system",
            "User authentication"
        ]

    elif domain == "ecommerce":
        requirements = [
            "Product catalog management",
            "Shopping cart system",
            "Order and checkout flow",
            "Payment gateway integration",
            "User account system"
        ]

    elif domain == "health":
        requirements = [
            "Appointment booking system",
            "Doctor management",
            "Patient records system",
            "Billing system",
            "Notification system"
        ]

    else:
        requirements = [
            "Core system functionality",
            "User interaction module",
            "Database management",
            "Performance optimization",
            "Security implementation"
        ]

    return {"requirements": requirements}

# ---------------------------
# TASK DECOMPOSITION (SMART)
# ---------------------------

def decompose_tasks(state: AgentState):
    print("--- DECOMPOSING TASKS ---")

    tasks = []

    for req in state["requirements"]:
        tasks.append({
            "title": req,
            "description": f"Implement {req.lower()}"
        })

    return {"tasks": tasks}

# ---------------------------
# PRIORITIZATION
# ---------------------------

def prioritize_features(state: AgentState):
    print("--- PRIORITIZING FEATURES ---")

    return {"prioritized_tasks": state["tasks"]}

# ---------------------------
# TIMELINE
# ---------------------------

def estimate_timelines(state: AgentState):
    print("--- ESTIMATING TIMELINES ---")

    timeline = {}
    week = 1

    for task in state["tasks"]:
        timeline[task["title"]] = f"Week {week}"
        week += 1

    return {"timeline_estimates": timeline}

# ---------------------------
# RISKS
# ---------------------------

def identify_risks(state: AgentState):
    print("--- IDENTIFYING RISKS ---")

    return {
        "risks": [
            "Technical complexity",
            "Scalability challenges",
            "Integration issues",
            "Time constraints"
        ]
    }

# ---------------------------
# DOCUMENTATION
# ---------------------------

def generate_documentation(state: AgentState):
    print("--- GENERATING DOCUMENTATION ---")

    doc = f"""
Project: {state["project_description"]}

Requirements:
{chr(10).join(state["requirements"])}

Tasks:
{chr(10).join([t["title"] for t in state["tasks"]])}
"""

    return {"documentation": doc}
