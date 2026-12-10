# Implementation Plan - App-Wide AI Assistant Integration

We are integrating a private, app-wide AI Assistant powered by **Ollama (`llama3.2:3b`)** into **Group Task Sync**. The assistant runs on behalf of the logged-in user, respecting strict Role-Based Access Control (RBAC).

---

## 1. Core Architecture & Workflow

```
┌────────────────────────────────────────────────────────┐
│                   React Frontend                       │
│  Floating Assistant Widget (App-Wide, Private Chat)    │
└──────────────────────────┬─────────────────────────────┘
                           │ POST /api/assistant/chat/ (Token Header)
                           ▼
┌────────────────────────────────────────────────────────┐
│               Django Backend (API Tier)                │
│ 1. Identifies request.user & role (Admin vs Member)    │
│ 2. Extracts accessible project/task context             │
│ 3. Sends system prompt + tool definitions + history   │
│    to Ollama (http://127.0.0.1:11434/api/chat)         │
│ 4. Executes requested tools (RBAC enforced)            │
│ 5. Returns Assistant Response + Action Summaries      │
└────────────────────────────────────────────────────────┘
```

---

## 2. Capabilities per User Role

| Role | Assistant Capabilities | Enforced RBAC Rules |
|---|---|---|
| **Admin (`is_staff`)** | • Summarize project health<br>• Suggest task assignments<br>• Create project tasks<br>• List unassigned members | Cannot create subtasks |
| **Member** | • List my assigned tasks<br>• Create subtasks on my assigned tasks<br>• Toggle subtask completion<br>• Summarize my workload | Cannot see non-assigned tasks, cannot create projects or main tasks |

---

## 3. Tool Definitions (Functions provided to Assistant)

1. `get_my_workload`: Lists all projects and tasks assigned to the user along with subtasks.
2. `create_task` *(Admin only)*: Creates a main task in a project.
3. `create_subtask` *(Member only)*: Creates a subtask under an assigned task.
4. `toggle_subtask` *(Member creator only)*: Toggles a subtask's completion status.
5. `list_project_members` *(Admin only)*: Lists members of a project to assist with task assignment.

---

## 4. Proposed Changes

### Backend (`Backend/api/`)
- **`assistant.py` (New File)**: Service module to interact with Ollama API (`http://127.0.0.1:11434/api/chat`), format prompts, define tools, and safely execute tools using Django ORM with user permissions.
- **`views.py`**: Add `assistant_chat` endpoint `@api_view(['POST'])` with `@permission_classes([IsAuthenticated])`.
- **`urls.py`**: Route `re_path(r'^assistant/chat/?$', views.assistant_chat)`.

### Frontend (`Frontend/src/`)
- **`lib/api.ts`**: Add `sendAssistantMessage(messages: {role: string, content: string}[])` helper method.
- **`components/AIAssistantWidget.tsx` (New File)**: App-wide floating AI chat widget with markdown support, action status badges, loading states, and quick action suggestion pills.
- **`App.tsx`**: Mount `<AIAssistantWidget />` inside the authenticated layout view so it is accessible from every page.

---

## 5. Verification Plan

1. Verify Ollama API responsiveness via Django view tests.
2. Test Member Role via chat:
   - Ask "What are my assigned tasks?" -> Agent fetches assigned tasks.
   - Ask "Add subtask 'Write tests' to task 1" -> Agent calls `create_subtask` tool and updates UI data.
   - Ask "Create a new project" -> Agent refuses or fails safely due to RBAC rules.
3. Test Admin Role via chat:
   - Ask "Create a task named 'Documentation' in project X assigned to member Y" -> Task created.
4. Verify Vite build (`cmd /c "npm run build"`) and Django checks (`python manage.py check`).
