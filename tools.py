import pandas as pd
import memory
from rag import search_handbook


def calculate_required_gpa(
    current_cgpa,
    completed_credits,
    target_cgpa,
    next_credits
):
    if next_credits <= 0:
        return {"error": "next_credits must be more than 0"}

    total = completed_credits + next_credits

    needed = (
        target_cgpa * total -
        current_cgpa * completed_credits
    ) / next_credits

    return {
        "required_gpa": round(needed, 2),
        "achievable": needed <= 4.0
    }


def recommend_courses(completed_courses, max_credits=18):

    df = pd.read_csv("Data/courses.csv").fillna("")

    done = [c.strip().upper() for c in completed_courses]

    picked = []
    total = 0

    for _, row in df.sort_values(
        "semester", kind="stable"
    ).iterrows():

        eligible = (
            row["code"] not in done and
            (
                row["prerequisite"] == "" or
                row["prerequisite"] in done
            )
        )

        if eligible and total + row["credits"] <= max_credits:

            picked.append({
                "code": row["code"],
                "name": row["name"],
                "credits": int(row["credits"]),
                "difficulty": row["difficulty"]
            })

            total += int(row["credits"])

    return {
        "courses": picked,
        "total_credits": total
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
            return recommend_courses(**args)

        if name == "search_handbook":
            return search_handbook(**args)

        return {"error": "Unknown tool"}

    except Exception as e:
        return {"error": str(e)}
