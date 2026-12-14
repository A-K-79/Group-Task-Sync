import json
import logging
import os
import urllib.request
import urllib.error
from typing import Any, Dict, List

from django.contrib.auth.models import User
from .models import Project, ProjectMembership, Subtask, Task
from .serializers import ProjectSerializer, TaskSerializer, SubtaskSerializer

logger = logging.getLogger(__name__)

# Function declarations for Gemini Function Calling
GEMINI_FUNCTION_DECLARATIONS = [
    {
        "name": "get_my_workload",
        "description": "Get all projects, assigned tasks, and subtasks for the logged-in user.",
        "parameters": {
            "type": "OBJECT",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "create_task",
        "description": "Create a new main task in a project. ONLY allowed for Project Admin.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "project_id": {"type": "INTEGER", "description": "The ID of the project"},
                "title": {"type": "STRING", "description": "Title of the task"},
                "description": {"type": "STRING", "description": "Detailed description of the task"},
                "assigned_to_id": {"type": "INTEGER", "description": "User ID of the member assigned to this task (optional)"},
                "due_date": {"type": "STRING", "description": "Due date formatted as YYYY-MM-DD (optional)"}
            },
            "required": ["project_id", "title"]
        }
    },
    {
        "name": "create_subtask",
        "description": "Create a new subtask under an assigned task. ONLY allowed for regular members on tasks assigned to them.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "task_id": {"type": "INTEGER", "description": "The ID of the parent task"},
                "title": {"type": "STRING", "description": "Title of the subtask"}
            },
            "required": ["task_id", "title"]
        }
    },
    {
        "name": "toggle_subtask",
        "description": "Toggle subtask completion status (done/pending). Allowed for subtask creator.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "subtask_id": {"type": "INTEGER", "description": "The ID of the subtask"}
            },
            "required": ["subtask_id"]
        }
    },
    {
        "name": "list_project_members",
        "description": "List all members of a project with their User IDs and names.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "project_id": {"type": "INTEGER", "description": "The ID of the project"}
            },
            "required": ["project_id"]
        }
    }
]


def _tool_arguments(arguments: Any) -> Dict[str, Any]:
    """Normalize tool arguments, which may be an object or JSON text."""
    if isinstance(arguments, dict):
        return arguments
    if isinstance(arguments, str):
        try:
            parsed = json.loads(arguments)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def execute_tool(tool_name: str, args: Dict[str, Any], user: User, request_context) -> Dict[str, Any]:
    """Execute a function tool safely under the logged-in user's RBAC permissions."""
    try:
        if tool_name == "get_my_workload":
            projects = Project.objects.filter(members=user)
            serializer = ProjectSerializer(projects, many=True, context={'request': request_context})
            return {"status": "success", "workload": serializer.data}

        elif tool_name == "list_project_members":
            project_id = args.get("project_id")
            project = Project.objects.filter(id=project_id, members=user).first()
            if not project:
                return {"status": "error", "message": "Project not found or user is not a member."}
            if not (project.admin_id == user.id or user.is_staff or user.is_superuser):
                return {"status": "error", "message": "Permission Denied: Only Project Admins can list project members."}
            members = [{"id": m.id, "name": m.first_name, "email": m.email} for m in project.members.all()]
            return {"status": "success", "project_id": project_id, "project_name": project.name, "members": members}

        elif tool_name == "create_task":
            project_id = args.get("project_id")
            project = Project.objects.filter(id=project_id, members=user).first()
            if not project:
                return {"status": "error", "message": "Project not found."}

            is_admin = (project.admin_id == user.id) or user.is_staff or user.is_superuser
            if not is_admin:
                return {"status": "error", "message": "Permission Denied: Only Project Admins can create tasks."}

            assigned_user = None
            if args.get("assigned_to_id"):
                assigned_user = User.objects.filter(id=args.get("assigned_to_id")).first()

            task = Task.objects.create(
                project=project,
                title=args.get("title", ""),
                description=args.get("description", ""),
                assigned_to=assigned_user,
                due_date=args.get("due_date") or None,
                created_by=user
            )
            return {
                "status": "success",
                "message": f"Task '{task.title}' created successfully.",
                "task": {"id": task.id, "title": task.title, "assigned_to": assigned_user.first_name if assigned_user else "Unassigned"}
            }

        elif tool_name == "create_subtask":
            task_id = args.get("task_id")
            task = Task.objects.filter(id=task_id, project__members=user).first()
            if not task:
                return {"status": "error", "message": "Task not found."}

            is_project_admin = (task.project.admin_id == user.id) or user.is_staff or user.is_superuser
            if is_project_admin:
                return {"status": "error", "message": "Permission Denied: Project Admins cannot create subtasks."}

            if task.assigned_to_id != user.id:
                return {"status": "error", "message": "Permission Denied: You can only create subtasks for tasks assigned to you."}

            subtask = Subtask.objects.create(
                task=task,
                title=args.get("title", ""),
                created_by=user
            )
            return {
                "status": "success",
                "message": f"Subtask '{subtask.title}' added to task #{task.id}.",
                "subtask": {"id": subtask.id, "title": subtask.title, "completed": subtask.completed}
            }

        elif tool_name == "toggle_subtask":
            subtask_id = args.get("subtask_id")
            subtask = Subtask.objects.filter(id=subtask_id, task__project__members=user).first()
            if not subtask:
                return {"status": "error", "message": "Subtask not found."}

            if subtask.created_by_id != user.id:
                return {"status": "error", "message": "Permission Denied: Only subtask creator can toggle completion."}

            subtask.completed = not subtask.completed
            subtask.save()
            status_str = "completed" if subtask.completed else "pending"
            return {
                "status": "success",
                "message": f"Subtask '{subtask.title}' is now marked as {status_str}.",
                "subtask": {"id": subtask.id, "completed": subtask.completed}
            }

        else:
            return {"status": "error", "message": f"Unknown tool: {tool_name}"}

    except Exception as e:
        logger.exception("Error executing assistant tool")
        return {"status": "error", "message": str(e)}


def _call_gemini_api(api_key: str, model: str, payload: dict) -> dict:
    """Call Google Gemini generateContent REST endpoint."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    body = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=body,
        headers={'Content-Type': 'application/json'}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode('utf-8'))


def process_assistant_chat(user: User, chat_messages: List[Dict[str, str]], request_context) -> Dict[str, Any]:
    """
    Sends chat prompt to Google Gemini API (v1beta), processes tool calls if requested,
    and returns AI response + updated project state flag.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return {
            "reply": "Gemini API key is not configured. Please add `GEMINI_API_KEY=your_key` to your Backend/.env file.",
            "actions": [],
            "data_changed": False,
            "error": "Missing GEMINI_API_KEY"
        }

    # Model default: gemini-2.5-flash (or user-specified via GEMINI_MODEL)
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()

    is_admin = (
        user.is_staff
        or user.is_superuser
        or Project.objects.filter(admin=user).exists()
    )

    allowed_tool_names = (
        {"get_my_workload", "list_project_members", "create_task"}
        if is_admin
        else {"get_my_workload", "create_subtask", "toggle_subtask"}
    )
    allowed_declarations = [
        decl for decl in GEMINI_FUNCTION_DECLARATIONS
        if decl["name"] in allowed_tool_names
    ]

    system_instruction_text = (
        f"You are Group Task Sync AI Assistant for user '{user.first_name}'.\n"
        f"User Role: {'Project Admin' if is_admin else 'Regular Member'}.\n\n"
        f"Strict Role Rules:\n"
        f"- Project Admin can create main tasks (`create_task`), but CANNOT create subtasks.\n"
        f"- Regular Member can create subtasks (`create_subtask`) for assigned tasks, but CANNOT create main tasks or projects.\n"
        f"- Regular Member can only view and manage tasks assigned to them.\n"
        f"- Subtasks can only be edited/toggled by the member who created them (`toggle_subtask`).\n\n"
        f"Be concise, helpful, and friendly. When asked to perform actions or look up tasks, use the provided tools. "
        f"Always inform the user clearly about what actions were executed or if permission was denied."
    )

    # Format history into Gemini's contents format
    # In Gemini, roles are 'user' and 'model'
    contents: List[Dict[str, Any]] = []
    for msg in chat_messages:
        role = msg.get("role", "user")
        gemini_role = "model" if role == "assistant" else "user"
        content_text = msg.get("content", "")
        if content_text:
            contents.append({
                "role": gemini_role,
                "parts": [{"text": content_text}]
            })

    if not contents:
        contents.append({
            "role": "user",
            "parts": [{"text": "Hello"}]
        })

    payload = {
        "contents": contents,
        "systemInstruction": {
            "parts": [{"text": system_instruction_text}]
        },
        "tools": [
            {
                "functionDeclarations": allowed_declarations
            }
        ]
    }

    try:
        data = _call_gemini_api(api_key, model_name, payload)

        candidates = data.get("candidates", [])
        if not candidates:
            return {
                "reply": "No response returned by Gemini model.",
                "actions": [],
                "data_changed": False
            }

        candidate = candidates[0]
        content_obj = candidate.get("content", {})
        parts = content_obj.get("parts", [])

        # Check for function calls
        function_calls = [p.get("functionCall") for p in parts if "functionCall" in p]

        action_results = []
        data_changed = False

        if function_calls:
            # Model requested one or more tool calls. Append model's response parts to contents
            contents.append(content_obj)

            tool_response_parts = []
            for fc in function_calls:
                tool_name = fc.get("name")
                args = _tool_arguments(fc.get("args", {}))

                # Execute tool
                res = execute_tool(tool_name, args, user, request_context)
                action_results.append({"tool": tool_name, "args": args, "result": res})
                if res.get("status") == "success" and tool_name in ("create_task", "create_subtask", "toggle_subtask"):
                    data_changed = True

                tool_response_parts.append({
                    "functionResponse": {
                        "name": tool_name,
                        "response": res
                    }
                })

            # Send tool execution results back as a 'user' turn in Gemini
            contents.append({
                "role": "user",
                "parts": tool_response_parts
            })

            followup_payload = {
                "contents": contents,
                "systemInstruction": {
                    "parts": [{"text": system_instruction_text}]
                }
            }

            f_data = _call_gemini_api(api_key, model_name, followup_payload)
            f_candidates = f_data.get("candidates", [])
            if f_candidates:
                f_parts = f_candidates[0].get("content", {}).get("parts", [])
                text_segments = [p.get("text", "") for p in f_parts if "text" in p]
                final_content = "\n".join(text_segments).strip()
            else:
                final_content = "Action completed."
        else:
            text_segments = [p.get("text", "") for p in parts if "text" in p]
            final_content = "\n".join(text_segments).strip()

        if not final_content and action_results:
            final_content = "I have processed your request."

        return {
            "reply": final_content or "No response text received.",
            "actions": action_results,
            "data_changed": data_changed
        }

    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8', errors='replace')
        logger.error("Gemini API HTTP %s: %s", e.code, error_body)
        error_msg = f"Gemini API error (HTTP {e.code})"
        try:
            err_json = json.loads(error_body)
            if "error" in err_json and "message" in err_json["error"]:
                error_msg = err_json["error"]["message"]
        except Exception:
            pass

        return {
            "reply": f"Gemini API returned an error: {error_msg}. Please check your API key and model settings in Backend/.env.",
            "actions": [],
            "data_changed": False,
            "error": error_msg
        }
    except urllib.error.URLError as e:
        logger.error("Network error connecting to Gemini API: %s", e)
        return {
            "reply": "Network error connecting to Google Gemini API. Please check your internet connection.",
            "actions": [],
            "data_changed": False,
            "error": str(e)
        }
    except Exception as e:
        logger.exception("Unexpected error in process_assistant_chat")
        return {
            "reply": f"An error occurred while processing your request: {str(e)}",
            "actions": [],
            "data_changed": False,
            "error": str(e)
        }
