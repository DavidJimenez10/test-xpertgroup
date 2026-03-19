# Technical Proposal Generator System

A multi-agent system powered by LangGraph and Streamlit that transforms ambiguous business needs into structured technical proposals using a Human-in-the-Loop (HITL) approach.

## 1. EXECUTIVE SUMMARY

**What Problem Does It Solve?**

This system acts as a senior consultant that translates ambiguous business requirements into structured technical proposals. It eliminates uncertainty in early project stages through intelligent iterations with the user, generating professional documents that include:

- Structured Markdown documents
- Architecture diagrams in Mermaid format
- Risk analysis (pre-mortem) with mitigation strategies
- Multi-stakeholder analysis of system actors

**How Does the AI Work?**

The system uses a multi-agent approach with LangGraph where three specialized agents collaborate:

1. **Problem Definer Agent**: Analyzes requirements, identifies stakeholders, and generates clarification questions (HITL)
2. **Technical Solver Agent**: Designs architecture, identifies risks, and generates Mermaid diagrams (HITL)
3. **Formatter Agent**: Assembles the final proposal in professional Markdown format

**Key Benefits:**

- ✅ **Controlled Iterations**: Maximum 3 feedback rounds per phase (configurable)
- ✅ **Continuous Validation**: Explicit assumptions validated with the user
- ✅ **Visual Architecture**: Automatically generated Mermaid diagrams
- ✅ **Risk Analysis**: Proactive identification with severity levels (high/medium/low)
- ✅ **Professional Output**: Ready-to-share Markdown documents

**Target Audience:**

- Business analysts who need technical specifications
- Consultants who generate proposals rapidly
- Technical teams who require requirements clarity

**The System in 5 Minutes:**

```bash
# 1. Install dependencies
uv sync

# 2. Configure API key
echo "OPENAI_API_KEY=sk-your-key" > .env

# 3. Start application
uv run streamlit run frontend/app.py

# 4. Open http://localhost:8501 and describe your problem
```

---

## 2. SYSTEM ARCHITECTURE

The system is designed as a unified "End-to-End" flow where Streamlit (UI) communicates with LangGraph (Orchestrator) through a shared State. The architecture follows a **Passive Interface** pattern: the UI executes no business logic, only displays state and captures user input.

### End-to-End Flow

```mermaid
sequenceDiagram
    participant U as User 👤
    participant UI as Streamlit UI
    participant G as LangGraph State
    participant A1 as Agent 1<br/>(Problem Definer)
    participant A2 as Agent 2<br/>(Technical Solver)
    participant A3 as Agent 3<br/>(Formatter)

    Note over U,A3: PHASE 1: Problem Definition
    U->>UI: Describes ambiguous problem
    UI->>G: create_initial_state(user_input)
    G->>A1: invoke(problem_definer)
    A1->>G: mutate state (actors, questions, assumptions)
    G-->>UI: return state
    UI->>U: Shows clarification questions

    loop HITL: Feedback Iterations (max 3)
        U->>UI: Answers questions
        UI->>G: add_user_feedback() + invoke()
        G->>A1: invoke(problem_definer)
        A1->>G: mutate state (refines analysis)
        G-->>UI: return state
        UI->>U: Shows new questions or confirmation
    end

    Note over U,A3: PHASE 2: Technical Solution (auto-transition)
    G->>G: ready_for_next_phase=True
    G->>A2: invoke(technical_solver)
    A2->>G: mutate state (technical_solution, diagram, risks)
    G-->>UI: return state
    UI->>U: Shows architecture and risks

    loop HITL: Feedback Iterations (max 3)
        U->>UI: Feedback on solution
        UI->>G: add_solution_feedback() + invoke()
        G->>A2: invoke(technical_solver)
        A2->>G: mutate state (refines solution)
        G-->>UI: return state
        UI->>U: Shows updated solution
    end

    Note over U,A3: PHASE 3: Formatting (auto-transition)
    G->>G: ready_for_next_phase=True
    G->>A3: invoke(formatter)
    A3->>G: mutate state (final_proposal markdown)
    G-->>UI: return state
    UI->>U: Shows downloadable final proposal
```

### System Components

**Backend (LangGraph)**
- **Orchestrator**: Builds the state graph, registers agents, and defines conditional edges
- **Agents**: 3 isolated nodes that execute specific logic
- **State**: TypedDict object that flows through the graph (single source of truth)

**Frontend (Streamlit)**
- **Session State**: Mirror of LangGraph State for UI persistence
- **Components**: Passive renderers for displaying state data
- **Handlers**: Capture user input and trigger workflow executions

**Prompts (Externalized)**
- Versioned templates in `prompts/v1/`
- Dynamic injection via environment variables
- Mandatory changelog for changes

### The Passive Interface Pattern

The UI **never** executes business logic. Its responsibilities are limited to:

1. **Read State**: Display data from `st.session_state.current_state`
2. **Capture Input**: Get user feedback
3. **Trigger Workflow**: Call `workflow.invoke()` or `workflow.stream()`

All intelligence (analysis, decisions, validations) resides in the backend agents.

---

## 3. THE AGENT HEART (LANGGRAPH)

LangGraph is the central orchestrator that manages flow between agents through a **State Graph**. The state mutates as it passes through each node, and conditional edges determine the next step based on state flags (`ready_for_next_phase`, `current_phase`).

### Graph Nodes

```mermaid
graph LR
    START([Start]) --> PD[problem_definer<br/>Agent 1]

    PD -->|ready_for_next_phase=True| TS[technical_solver<br/>Agent 2]
    PD -->|ready_for_next_phase=False| END1([Wait for UI Feedback])

    TS -->|ready_for_next_phase=True| FMT[formatter<br/>Agent 3]
    TS -->|ready_for_next_phase=False| END2([Wait for UI Feedback])

    FMT --> END([Final Proposal])

    style PD fill:#e1f5ff
    style TS fill:#fff4e1
    style FMT fill:#e8f5e9
    style END1 fill:#ffebee
    style END2 fill:#ffebee
```

**Implemented Nodes:**

1. **problem_definer** (Agent 1)
   - **Input**: `user_input` + `feedback_history`
   - **Output**: `actors`, `system_inputs`, `system_outputs`, `clarification_questions`, `assumptions`, `problem_context`
   - **Logic**: Analyzes requirements, identifies stakeholders, generates 3-5 questions if information is missing
   - **Exit condition**: `ready_for_next_phase=True` when sufficient information gathered

2. **technical_solver** (Agent 2)
   - **Input**: `actors`, `system_inputs`, `system_outputs`, `solution_feedback_history`
   - **Output**: `technical_solution` (architecture_summary, technical_risks, mermaid_diagram, solution_questions)
   - **Logic**: Designs architecture, identifies risks with severity, generates Mermaid diagram
   - **Exit condition**: `ready_for_next_phase=True` when solution is approved

3. **formatter** (Agent 3)
   - **Input**: All previous fields
   - **Output**: `final_proposal.markdown_content`
   - **Logic**: Assembles Markdown template with all data (deterministic)
   - **Exit condition**: Always proceeds to `END`

### Conditional Edges

Conditional edges decide flow based on state:

```python
# Edge: problem_definer → technical_solver | END
def route_after_phase1(state: ProposalGenerationState) -> Literal["technical_solver", "__end__"]:
    if state.get("ready_for_next_phase", False):
        state["current_phase"] = "phase_2"  # Auto-advance
        return "technical_solver"
    return "__end__"  # UI handles HITL

# Edge: technical_solver → formatter | END
def route_after_phase2(state: ProposalGenerationState) -> Literal["formatter", "__end__"]:
    if state.get("ready_for_next_phase", False):
        state["current_phase"] = "phase_3"  # Auto-advance
        return "formatter"
    return "__end__"  # UI handles HITL
```

**Important**: The UI controls iterations, NOT the backend. When a node completes with `ready_for_next_phase=False`, the workflow terminates and the UI decides when to re-invoke it with feedback.

### Phase State Machine

```mermaid
stateDiagram-v2
    [*] --> Phase1: Initial user_input

    Phase1 --> Phase1: Feedback received<br/>(iteration_count < 3)
    Phase1 --> Phase2: ready_for_next_phase=True<br/>(sufficient information)

    Phase2 --> Phase2: Solution feedback received<br/>(iteration_count < 3)
    Phase2 --> Phase3: ready_for_next_phase=True<br/>(solution approved)

    Phase3 --> [*]: final_proposal generated

    note right of Phase1
        Agent 1: Problem Definer
        Generates clarification questions
        Identifies stakeholders
        Makes explicit assumptions
    end note

    note right of Phase2
        Agent 2: Technical Solver
        Designs architecture
        Identifies risks (high/medium/low)
        Generates Mermaid diagram
    end note

    note right of Phase3
        Agent 3: Formatter
        Assembles final Markdown
        Professional formatting
    end note
```

### Persistence and Checkpointing

**Checkpointers** (future): LangGraph supports state persistence through checkpointers. This enables:

- Resuming interrupted workflows
- Debugging intermediate states
- Implementing "time travel" for inspection

Currently, state is maintained in Streamlit session state memory.

### Error Handling in Nodes

Each node implements try-catch for:

1. **JSON parsing errors**: Retry with stricter prompt
2. **LLM errors**: Log error and return partial state
3. **Timeouts**: Configure appropriate timeout in LLM calls

Critical errors propagate to the UI for user display.

---

## 4. INTERFACE AND USER EXPERIENCE (STREAMLIT)

Streamlit implements a chat-based interface following the **Passive Interface** pattern. The UI only reads state and captures user input; all business logic resides in the agents.

### Session State Structure

```python
st.session_state = {
    # Backend workflow (orchestrator)
    "workflow": ProposalOrchestrator,

    # Current state mirror (LangGraph State)
    "current_state": ProposalGenerationState,

    # Chat interface
    "messages": List[Dict[role, content]],  # Conversation history

    # HITL flags
    "awaiting_feedback": bool,  # True if waiting for user response
    "iteration_count": int,      # Iteration counter (0-3)

    # Observability
    "agent_thoughts": List[str], # Agent thoughts for display
}
```

**Key**: `st.session_state.current_state` is a mirror of the LangGraph State. When the backend returns an updated state, the UI completely replaces this field.

### UI Components

The component architecture is organized in three layers:

```mermaid
graph TB
    subgraph "LAYER 1: Data Renderers"
        MC[render_message_history<br/>Chat history]
        AC[render_actors<br/>Stakeholder cards]
        QC[render_questions<br/>Clarification questions]
        AS[render_assumptions<br/>Agent assumptions]
        TSC[render_technical_solution_details<br/>Solution expander]
        MR[render_mermaid_diagram<br/>Interactive diagrams]
        FP[render_final_proposal<br/>Markdown document]
    end

    subgraph "LAYER 2: Input Components"
        II[render_initial_input<br/>Problem textarea]
        FI[render_feedback_input<br/>Feedback form]
    end

    subgraph "LAYER 3: Event Handlers"
        HIS[handle_initial_submission<br/>Start workflow]
        HFS[handle_feedback_submission<br/>Route to Phase 1/2 handler]
        HP2[handle_phase2_transition<br/>Auto-advance to Phase 2]
        HS2[handle_solution_feedback_submission<br/>Phase 2 HITL]
        HR[handle_reset<br/>Clear session]
    end

    MC -.->|Reads| current_state
    AC -.->|Reads| current_state
    QC -.->|Reads| current_state
    TSC -.->|Reads| current_state

    II --> HIS
    FI --> HFS
    HIS -->|Invokes| workflow
    HFS -->|Invokes| workflow
    HP2 -->|Detects| current_state
    HS2 -->|Invokes| workflow

    style MC fill:#e3f2fd
    style AC fill:#e3f2fd
    style TSC fill:#fff3e0
    style FP fill:#e8f5e9
    style HIS fill:#fce4ec
    style HFS fill:#fce4ec
```

### User Journey Flow

```mermaid
flowchart TD
    START([User opens app]) --> WELCOME[Welcome Screen]

    WELCOME --> INPUT[User describes problem]
    INPUT --> HIS[handle_initial_submission]

    HIS --> WORKFLOW1[Workflow executes Agent 1]

    WORKFLOW1 --> CHECK{Has<br/>questions?}

    CHECK -->|Yes| QUESTIONS[Show questions in chat]
    CHECK -->|No| PHASE2_READY[Mark ready_for_next_phase]

    QUESTIONS --> FEEDBACK[User responds]
    FEEDBACK --> HFS[handle_feedback_submission]

    HFS --> WORKFLOW1

    PHASE2_READY --> HP2[handle_phase2_transition]
    HP2 --> WORKFLOW2[Workflow executes Agent 2]

    WORKFLOW2 --> CHECK2{Has technical<br/>questions?}

    CHECK2 -->|Yes| SOLUTION_Q[Show solution + questions]
    CHECK2 -->|No| PHASE3_READY[Mark ready_for_next_phase]

    SOLUTION_Q --> SOLUTION_FEEDBACK[User gives feedback]
    SOLUTION_FEEDBACK --> HS2[handle_solution_feedback_submission]

    HS2 --> WORKFLOW2

    PHASE3_READY --> WORKFLOW3[Workflow executes Agent 3]
    WORKFLOW3 --> FINAL[Show final proposal]

    FINAL --> DONE([Process completed])

    style WELCOME fill:#e1f5fe
    style QUESTIONS fill:#fff9c4
    style SOLUTION_Q fill:#fff9c4
    style FINAL fill:#c8e6c9
    style DONE fill:#c8e6c9
```

### Phase-Specific Features

**Phase 1 - Problem Definition:**
- 💬 Chat-based questions display
- 👥 Actor cards with roles/interests
- 💭 Assumptions list
- 📋 Problem context (in-scope, out-of-scope)
- 🔄 Iteration indicator (X/3)

**Phase 2 - Technical Solution:**
- 🏗️ Architecture summary in chat
- ⚠️ Technical risks with severity tags (🔴high, 🟡medium, 🟢low)
- 📊 Interactive Mermaid diagram (Kroki.io renderer)
- 🤔 Technical questions in chat
- 🔍 Expander with full details

**Phase 3 - Final Proposal:**
- 📄 Rendered Markdown document
- 💾 Download button (.md file)
- 📋 Copy to clipboard button
- 🔍 Expanders to review Phase 1 and Phase 2

---

## 5. COMMUNICATION CONTRACT

The contract between Streamlit and LangGraph is defined through the **State Schema** (`ProposalGenerationState`). This TypedDict is the single source of truth and specifies which fields each agent reads/writes.

### State Schema

```python
class ProposalGenerationState(TypedDict):
    # =========================================================================
    # INPUT FIELDS (Populated by UI)
    # =========================================================================
    user_input: str  # Raw business problem description

    # =========================================================================
    # PHASE 1: PROBLEM DEFINITION (Agent 1 - Problem Definer)
    # =========================================================================
    actors: list[Actor]  # Identified stakeholders
    system_inputs: list[str]  # System inputs
    system_outputs: list[str]  # System outputs
    clarification_questions: list[str]  # 3-5 HITL questions
    assumptions: list[str]  # Explicit assumptions
    problem_context: dict[str, Any]  # Structured analysis

    # =========================================================================
    # HITL STATE (Read/Write by both UI and Agents)
    # =========================================================================
    feedback_history: list[str]  # Phase 1 feedback history
    solution_feedback_history: list[str]  # Phase 2 feedback history
    iteration_count: int  # Current iteration (0-3)
    ready_for_next_phase: bool  # Phase transition flag
    current_phase: Literal["phase_1", "phase_2", "phase_3"]  # Routing

    # =========================================================================
    # PHASE 2: TECHNICAL SOLUTION (Agent 2 - Technical Solver)
    # =========================================================================
    technical_solution: TechnicalSolution  # Pydantic model with:
        # - architecture_summary: str (2-3 line summary)
        # - architecture_description: str (detailed)
        # - technical_risks: list[dict] (severity, category)
        # - risk_mitigations: list[dict] (strategies)
        # - mermaid_diagram: str (code)
        # - solution_questions: list[str] (HITL)
        # - solution_assumptions: list[str]

    # =========================================================================
    # PHASE 3: FORMATTING (Agent 3 - Formatter)
    # =========================================================================
    final_proposal: FinalProposal  # Pydantic model with:
        # - markdown_content: str (final document)
```

### Pydantic Model: Actor

```python
class Actor(BaseModel):
    name: str  # Stakeholder name
    role: str  # Role in the system
    interests: list[str]  # Interests or concerns
    expectations: list[str]  # Expectations or requirements
```

### Data Flow Between Components

**1. UI → Backend (Initial Request)**
```json
{
  "user_input": "I need an inventory management system for my retail stores",
  "current_phase": "phase_1",
  "iteration_count": 0,
  "feedback_history": [],
  "ready_for_next_phase": false,
  "actors": [],
  "clarification_questions": [],
  "assumptions": []
}
```

**2. Backend → UI (After Agent 1)**
```json
{
  "actors": [
    {
      "name": "Store Manager",
      "role": "Operations",
      "interests": ["Real-time visibility", "Low stock alerts"],
      "expectations": ["Inventory dashboard", "Automated reports"]
    }
  ],
  "clarification_questions": [
    "How many stores do you need to connect?",
    "Do you need supplier integration?",
    "What SKU volume do you handle?"
  ],
  "assumptions": [
    "System must support real-time updates",
    "There will be a web interface for store staff"
  ],
  "current_phase": "phase_1",
  "ready_for_next_phase": false,
  "iteration_count": 0
}
```

**3. UI → Backend (With Feedback)**
```json
{
  "user_input": "...",  // Original
  "feedback_history": ["We have 5 stores in Bogotá, handling 1000 SKUs"],
  "iteration_count": 1,
  "ready_for_next_phase": false,
  "actors": [...],  // Preserved from previous
  "assumptions": [...],  // Preserved
  "current_phase": "phase_1"
}
```

**4. Backend → UI (Phase 2 Complete)**
```json
{
  "technical_solution": {
    "architecture_summary": "Cloud-based system with microservices, REST API, PostgreSQL database for inventory and Redis for cache.",
    "architecture_description": "Technical details...",
    "technical_risks": [
      {"risk": "Synchronization latency", "severity": "high", "category": "performance"},
      {"risk": "Data loss from disconnection", "severity": "medium", "category": "availability"}
    ],
    "risk_mitigations": [
      {"mitigation": "Implement message queue for async sync", "addresses": "Latency"},
      {"mitigation": "Offline mode with sync when reconnects", "addresses": "Data loss"}
    ],
    "mermaid_diagram": "graph TD\n  A[Web Frontend] --> B[API Gateway]\n  B --> C[Inventory Service]\n  ...",
    "solution_questions": [
      "Do you prefer on-premise or cloud deployment?",
      "Do you need authentication with roles per store?"
    ],
    "solution_assumptions": [
      "PostgreSQL will be used as main database",
      "Architecture will be microservices for scalability"
    ]
  },
  "current_phase": "phase_2",
  "ready_for_next_phase": false,
  "iteration_count": 0
}
```

### Validation Rules

**In Backend (Agents):**
- `clarification_questions` must have 3-5 items
- `technical_risks` must include `severity` field ("high", "medium", "low")
- `mermaid_diagram` must use basic syntax (graph TD/LR, nodes, edges)
- `iteration_count` must never exceed `MAX_FEEDBACK_ITERATIONS`

**In Frontend (UI):**
- `current_state` must always be a valid dict
- `feedback_input` cannot be empty before submitting
- `workflow` must be initialized before invoking

---

## 6. INSTALLATION AND DEPLOYMENT GUIDE

### Prerequisites

- **Python**: 3.10 or higher
- **uv**: Package manager (install with `pip install uv`)
- **OpenAI API Key**: Get it at https://platform.openai.com/api-keys

### Quick Installation (5 minutes)

#### 1. Clone and Navigate to Project

```bash
git clone <repository-url>
cd xpertgroup_ai_test
```

#### 2. Install Dependencies

```bash
uv sync
```

This will install all required packages:
- `langchain-openai` - LLM integration
- `langgraph` - Workflow orchestration
- `pydantic-settings` - Configuration
- `streamlit` - UI framework

#### 3. Configure Environment Variables

Create `.env` file in project root:

```bash
cp .env.example .env
```

Edit `.env` and add your API key:

```bash
# Required
OPENAI_API_KEY=sk-your-actual-api-key-here

# Optional (with defaults)
LLM_MODEL=gpt-5.4-mini
LLM_TEMPERATURE=0.7
MAX_FEEDBACK_ITERATIONS=3
LOG_LEVEL=INFO
```

#### 4. Start the Application

```bash
# From project root
uv run streamlit run frontend/app.py
```

The UI will open automatically at `http://localhost:8501`

---

## Design Principles

1. **Strict Separation of Concerns**
   - Passive Interface: UI only reads state and captures input
   - Isolated Agents: No direct communication, only via State
   - Centralized Orchestration: LangGraph manages all flow

2. **Prompts as Code**
   - Semantic versioning with mandatory changelog
   - Externalized from source code
   - Dynamic injection via environment variables

3. **State-Based Architecture**
   - LangGraph State is the single source of truth
   - TypedDict ensures strict contracts
   - Serializable state mutations

4. **Contract-Based Testing**
   - Format validation (Markdown, Mermaid, JSON schemas)
   - Unit tests per agent
   - Mandatory regression when changing prompts

5. **Observability**
   - Flat-file logs for each execution
   - Agent thoughts exposed in UI
   - Iterable feedback history

---

## Project Structure

```
xpertgroup_ai_test/
├── backend/
│   ├── agents/
│   │   ├── problem_definer.py      # Agent 1: Problem Definer
│   │   ├── technical_solver.py     # Agent 2: Technical Solver
│   │   └── formatter.py            # Agent 3: Formatter
│   ├── config.py                   # Pydantic Settings
│   ├── logs_config.py              # Logging setup (flat-file)
│   ├── orchestrator.py             # LangGraph workflow orchestration
│   └── state.py                    # Typed State definition
├── frontend/
│   ├── app.py                      # Streamlit UI application
│   ├── components.py               # Reusable UI components
│   └── .env.example               # Environment variables template
├── prompts/
│   ├── v1/
│   │   ├── problem_definer_prompt.txt
│   │   ├── technical_solver_prompt.txt
│   │   └── formatter_prompt.txt
│   └── CHANGELOG.md               # Prompt version history
├── tests/                         # Contract-based unit tests
├── logs/                          # Agent thought logs (gitignored)
└── docs/                          # Requirements and documentation
```

---
MIT

David Jimenez Melo (djm9826@hotmail.com)
