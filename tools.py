import math
from pathlib import Path

import pandas as pd
import memory
from rag import search_handbook

COURSES = Path(__file__).parent / "Data" / "courses.csv"


def calculate_required_gpa(
    current_cgpa,
    completed_credits,
    target_cgpa,
    next_credits
):
    if next_credits <= 0:
        return {"error": "next_credits must be more than 0"}

    if not (0 <= current_cgpa <= 4 and 0 <= target_cgpa <= 4):
        return {"error": "CGPA values must be between 0 and 4"}

    total = completed_credits + next_credits
    needed = (
        target_cgpa * total - current_cgpa * completed_credits
    ) / next_credits
    best = (current_cgpa * completed_credits + 4 * next_credits) / total

    return {
        "required_gpa": round(max(needed, 0), 2),
        "achievable": needed <= 4.0,
        "best_possible_cgpa": round(best, 2)
    }


def to_codes(completed_courses):
    df = pd.read_csv(COURSES)
    names = {n.upper(): c for n, c in zip(df["name"], df["code"])}
    done = [str(c).strip().upper() for c in completed_courses]
    return [names.get(c, c) for c in done]


def recommend_courses(completed_courses, max_credits=18, current_cgpa=None):
    # Limits come from Data/handbook.txt
    limit = 18
    if current_cgpa is not None and current_cgpa < 2.0:
        limit = 12
    elif current_cgpa is not None and current_cgpa >= 3.5:
        limit = 21
    max_credits = min(max_credits, limit)

    df = pd.read_csv(COURSES).fillna("")
    done = to_codes(completed_courses)
    picked = []
    total = 0

    for _, row in df.sort_values("semester", kind="stable").iterrows():
        eligible = row["code"] not in done and (
            row["prerequisite"] == "" or row["prerequisite"] in done
        )
        if eligible and total + row["credits"] <= max_credits:
            picked.append({
                "code": row["code"],
                "name": row["name"],
                "credits": int(row["credits"]),
                "difficulty": row["difficulty"]
            })
            total += int(row["credits"])

    return {"courses": picked, "total_credits": total, "credit_limit": max_credits}


def degree_progress(completed_credits):
    remaining = max(130 - completed_credits, 0)
    return {
        "required_credits": 130,
        "remaining_credits": remaining,
        "semesters_left_at_18": math.ceil(remaining / 18)
    }


def _tool(name, description, properties, required):

    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required
            }
        }
    }


NUM = {"type": "number"}
TEXT = {"type": "string"}
LIST = {
    "type": "array",
    "items": {"type": "string"}
}


TOOL_SCHEMAS = [

    _tool(
        "get_profile",
        "Read the saved profile of the student.",
        {},
        []
    ),

   
        _tool(
        "save_profile",
        "Save student details. Only include fields whose values are known. Never send null. Omit unknown fields.",
        {
            "current_cgpa": NUM,
            "completed_credits": NUM,
            "target_cgpa": NUM,
            "completed_courses": LIST,
            "career_goal": TEXT
        },
        []
    ),


    _tool(
        "calculate_required_gpa",
        "Find the GPA needed next semester to reach a target CGPA.",
        {
            "current_cgpa": NUM,
            "completed_credits": NUM,
            "target_cgpa": NUM,
            "next_credits": NUM
        },
        [
            "current_cgpa",
            "completed_credits",
            "target_cgpa",
            "next_credits"
        ]
    ),

    _tool(
        "recommend_courses",
        "List courses the student can take next.",
        {
            "completed_courses": LIST,
            "max_credits": NUM
        },
        ["completed_courses"]
    ),

    _tool(
        "degree_progress",
        "Find remaining credit hours and semesters needed for the BS degree.",
        {"completed_credits": NUM},
        ["completed_credits"]
    ),

    _tool(
        "search_handbook",
        "Search university rules such as credit limits, probation and attendance.",
        {"query": TEXT},
        ["query"]
    )

]



def run_tool(name, args, student_id):

    try:

        if name == "get_profile":
            return memory.load_profile(student_id) or {
                "message": "No saved profile yet."
            }

        if name == "save_profile":

            clean_args = {
                key: value
                for key, value in args.items()
                if value is not None
            }

            return memory.save_profile(student_id, clean_args)

        if name == "calculate_required_gpa":
            return calculate_required_gpa(**args)

        if name == "recommend_courses":
            cgpa = memory.load_profile(student_id).get("current_cgpa")
            return recommend_courses(**args, current_cgpa=cgpa)

        if name == "search_handbook":
            return search_handbook(**args)

        if name == "degree_progress":
            return degree_progress(**args)

        return {"error": "Unknown tool"}

    except Exception as e:
        return {"error": str(e)}
