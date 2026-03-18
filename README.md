# Technical Proposal Generator System

A multi-agent system powered by LangGraph and Streamlit that transforms ambiguous business needs into structured technical proposals using a Human-in-the-Loop (HITL) approach.

## Overview

The system acts as a senior consultant that translates business requirements into professional technical proposals including:
- Structured Markdown documents
- Mermaid architecture diagrams
- Risk analysis (pre-mortem)
- Multi-stakeholder actor analysis

## Architecture

### Multi-Agent Workflow

The system uses three specialized agents that collaborate through a shared LangGraph State:

**Problem Definer (Agent 1)**
- Analyzes ambiguous business requirements
- Identifies stakeholders, system inputs/outputs, and scope boundaries
- Generates 3-5 clarification questions when information is missing
- Makes explicit assumptions and validates them with users
- Continues iterating until sufficient information is gathered

**Technical Solver (Agent 2)**
- Designs technical solutions based on structured problem definition
- Identifies risks and mitigation strategies
- Generates Mermaid architecture diagrams
- Recommends technology stack and approaches
- Generates 3-5 clarification questions on architectural decisions (HITL)
- Iterates with user feedback to refine solution until approved

**Formatter (Agent 3)**
- Assembles final Markdown proposal from all prior inputs
- Structures document with executive summary, technical details, and recommendations
- Ensures consistent formatting and professional presentation

### Workflow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     USER INPUT (Ambiguous Business Need)         │
└────────────────────────────┬────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                  AGENT 1: PROBLEM DEFINER                       │
│  • Identify actors/stakeholders                                 │
│  • Define system inputs/outputs                                 │
│  • Generate clarification questions (HITL)                      │
│  • Make explicit assumptions                                    │
└────────────────────────────┬────────────────────────────────────┘
                             ↓
                    ┌────────────────┐
                    │ Sufficient     │───NO──→ Frontend requests feedback
                    │ Information?   │                   ↓
                    └────────────────┘          User provides answers
                             ↓                           ↓
                           YES                          │
                             ↓              Frontend triggers next iteration
                             ↓                           ↓
┌─────────────────────────────────────────────────────────────────┐
│                  AGENT 2: TECHNICAL SOLVER                      │
│  • Design architecture and solution approach                    │
│  • Identify risks and mitigation strategies                     │
│  • Generate Mermaid diagrams                                    │
│  • Generate technical questions (HITL)                          │
└────────────────────────────┬────────────────────────────────────┘
                             ↓
                    ┌────────────────┐
                    │ Sufficient     │───NO──→ Frontend requests feedback
                    │ Solution?      │                   ↓
                    └────────────────┘          User provides technical feedback
                             ↓                           ↓
                           YES                          │
                             ↓              Frontend triggers next iteration
                             ↓                           ↓
┌─────────────────────────────────────────────────────────────────┐
│                      AGENT 3: FORMATTER                         │
│  • Assemble Markdown proposal                                   │
│  • Structure with sections and formatting                       │
│  • Produce final deliverable                                    │
└────────────────────────────┬────────────────────────────────────┘
                             ↓
                    ┌────────────────┐
                    │  FINAL OUTPUT  │
                    │  Structured    │
                    │  Technical     │
                    │  Proposal      │
                    └────────────────┘
```

**Important**: Iterations are managed explicitly by the frontend, not by backend self-loops. Each agent executes once per invocation, giving the frontend full control over when to continue or proceed. Both Agent 1 (Problem Definer) and Agent 2 (Technical Solver) support HITL feedback loops.

### State-Based Architecture

The entire workflow is driven by a single `ProposalGenerationState` TypedDict that flows through LangGraph:

```python
class ProposalGenerationState(TypedDict):
    # Input
    user_input: str

    # Agent 1 outputs
    actors: list[Actor]
    system_inputs: list[str]
    system_outputs: list[str]
    clarification_questions: list[str]
    assumptions: list[str]
    problem_context: dict

    # HITL flow control
    feedback_history: list[str]
    iteration_count: int
    ready_for_next_phase: bool
    current_phase: Literal["phase_1", "phase_2", "phase_3"]
    solution_feedback_history: list[str]

    # Agent 2 outputs
    technical_solution: TechnicalSolution

    # Agent 3 outputs
    final_proposal: FinalProposal
```

All agent communication happens through state mutations. The UI is passive and only reads/displays state.

### Tech Stack
- **Backend**: Python 3.x, LangGraph, LangChain
- **Frontend**: Streamlit (passive interface pattern)
- **Configuration**: Pydantic Settings
- **Testing**: Pytest with contract-based validation

## Project Structure

```
xpertgroup_ai_test/
├── backend/
│   ├── agents/
│   │   ├── problem_definer.py     # Problem Definer agent implementation
│   │   └── technical_solver.py    # Technical Solver agent implementation
│   ├── config.py                  # Pydantic Settings configuration
│   ├── logs_config.py             # Logging setup (flat-file)
│   ├── orchestrator.py            # LangGraph workflow orchestration
│   └── state.py                   # Typed State definition (Pydantic models)
├── frontend/
│   ├── app.py                     # Streamlit UI application
│   ├── components.py              # Reusable UI components
│   ├── .env.example               # Frontend environment variables template
│   └── README.md                  # Frontend-specific documentation
├── prompts/
│   ├── v1/
│   │   ├── problem_definer_prompt.txt  # Problem Definer prompt template
│   │   ├── technical_solver_prompt.txt # Technical Solver prompt template
│   │   └── formatter_prompt.txt        # Formatter prompt template
│   └── CHANGELOG.md               # Prompt version history
├── tests/                         # Contract-based unit tests
├── logs/                          # Agent thought logs (gitignored)
└── docs/                          # Requirements and documentation
```

### Key Components

**State Management** (`backend/state.py`)
- `Actor`: Pydantic model for stakeholder information (name, role, interests, expectations)
- `ProposalGenerationState`: LangGraph TypedDict defining the complete workflow state
- Single source of truth for all agent communication

**Agent Implementations** (`backend/agents/`)
- Each agent is isolated and receives/returns state mutations
- No direct inter-agent communication
- Logging integrated for observability at decision points
- JSON-structured LLM outputs for reliable parsing

**Orchestrator** (`backend/orchestrator.py`)
- LangGraph StateGraph definition with all agents
- Simple edge-based flow (no conditional loops - frontend manages iterations)
- Each agent executes once per invocation, then terminates
- Workflow execution via `invoke()` (blocking) or `stream()` (real-time updates)
- Factory function `create_proposal_workflow()` for easy instantiation
- Frontend handles iteration logic and feedback collection

**Prompt Templates** (`prompts/v1/`)
- Externalized from code for version control
- Semantic versioning with changelog documentation
- JSON-structured outputs with explicit schema definitions
- Few-shot examples for consistent behavior

**Frontend** (`frontend/`)
- Streamlit-based user interface following passive interface pattern
- Chat-based interaction for HITL workflow across both Phase 1 and Phase 2
- Real-time agent thinking display and state visualization
- Session state management for workflow persistence
- NO business logic - only displays state and captures user input
- **Important**: Automatically configures Python path to resolve imports from `backend/` modules

**Phase 1 Components**:
- `render_actors()`: Stakeholder cards with roles and interests
- `render_questions()`: Clarification questions display
- `render_assumptions()`: Agent assumptions with validation
- `render_problem_context()`: Scope boundaries and objectives

**Phase 2 Components**:
- `render_technical_solution_details()`: Full technical solution expander with architecture, risks, Mermaid diagram, and assumptions
- `render_mermaid_diagram()`: Architecture diagram rendering via markdown code blocks
- `render_solution_questions()`: Technical question formatting for chat display
- `render_technical_risks_summary()`: Risk analysis with severity tags (🔴alta, 🟡media, 🟢baja)

**Frontend Handlers** (`frontend/app.py`)
- `handle_initial_submission()`: Routes to Phase 1 or Phase 2 based on workflow result
- `handle_phase2_transition()`: Manages automatic Phase 1 → Phase 2 transition
- `handle_feedback_submission()`: Routes to correct handler based on `current_phase`
- `handle_solution_feedback_submission()`: Processes Phase 2 feedback, updates `solution_feedback_history`
- `execute_workflow_stream()`: Executes workflow with state streaming
- `handle_reset()`: Clears session state for fresh start

## Setup Instructions

### Prerequisites
- Python 3.10+
- [uv](https://github.com/astral-sh/uv) package manager
- OpenAI API key (or compatible LLM provider)

### Quick Start (5 minutes)

1. **Clone and navigate to project**
   ```bash
   git clone <repository-url>
   cd xpertgroup_ai_test
   ```

2. **Install dependencies**
   ```bash
   uv sync
   ```

   This will install all required packages including:
   - `langchain-openai` - LLM integration
   - `langgraph` - Workflow orchestration
   - `pydantic-settings` - Configuration management
   - `streamlit` - UI framework

3. **Configure environment variables**

   Create `.env` file in project root:
   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your OpenAI API key:
   ```bash
   OPENAI_API_KEY=sk-your-actual-api-key-here
   ```

   Optional configurations:
   - `LLM_MODEL`: Model to use (default: gpt-5.4-mini)
   - `LLM_TEMPERATURE`: Response creativity 0.0-2.0 (default: 0.7)
   - `MAX_FEEDBACK_ITERATIONS`: Feedback rounds limit 1-10 (default: 3)
   - `LOG_LEVEL`: Logging verbosity (default: INFO)

4. **Start the application**
   ```bash
   # From the project root directory
   uv run streamlit run frontend/app.py
   ```

   The UI will open automatically at `http://localhost:8501`

   **Note:** The application handles Python path resolution internally. If you encounter import errors, ensure you're running from the project root directory (`xpertgroup_ai_test/`).

5. **Verify installation**

   Optional: Run tests to verify backend functionality:
   ```bash
   uv run pytest tests/ -v
   ```

### Environment Variables Reference

**Required:**
- `OPENAI_API_KEY`: Your OpenAI API key (get from https://platform.openai.com/api-keys)

**Optional:**
- `LLM_MODEL`: LLM model identifier (default: gpt-5.4-mini)
- `LLM_TEMPERATURE`: Response creativity 0.0-2.0 (default: 0.7)
- `MAX_FEEDBACK_ITERATIONS`: Maximum feedback rounds 1-10 (default: 3)
- `LOG_LEVEL`: DEBUG, INFO, WARNING, ERROR, CRITICAL (default: INFO)
- `PROMPTS_BASE_PATH`: Path to prompt templates (default: prompts)
- `LOGS_PATH`: Path to log files (default: logs)

## Usage

### Using the Web Interface

The Streamlit UI provides a chat-based interface for interacting with the system:

1. **Welcome Screen**: Enter your business problem description
2. **Phase 1 - Problem Definition**: Agent 1 asks 3-5 questions to understand your needs
   - Identifies stakeholders, system inputs/outputs, scope boundaries
   - Makes explicit assumptions for validation
   - Iterates until sufficient information gathered
3. **Phase 2 - Solution Design** (Automatic Transition): Agent 2 proposes technical architecture
   - **Automatic**: When Phase 1 completes, automatically advances to Phase 2
   - Displays architecture summary in chat
   - Shows technical risks with severity levels (alta/media/baja)
   - Presents Mermaid architecture diagram
   - Generates 3-5 technical clarification questions (HITL)
   - Iterates with your feedback until solution approved
4. **Results**: View complete proposal with actors, solution, risks, and diagrams

**Phase 2 Features**:
- 🏗️ Architecture overview with detailed description
- ⚠️ Risk analysis with mitigation strategies (side-by-side display)
- 📊 Mermaid architecture diagrams
- 💭 Technical assumptions and constraints
- 🤔 Technical questions on architecture, technology stack, scalability, deployment
- 🔄 HITL iteration to refine solution based on your feedback

The interface displays:
- 💬 Conversation history with all agent messages (Phase 1 and Phase 2)
- 🧠 Agent thinking process (in sidebar)
- 📊 Progress indicators (current phase with icons, iteration count)
  - 📝 Phase 1: Problem Definition
  - 🏗️ Phase 2: Technical Solution
  - 📄 Phase 3: Formatting (coming soon)
- 👥 Identified stakeholders and their interests (Phase 1)
- ❓ Clarification questions with feedback input (Phase 1) or technical questions (Phase 2)
- 📋 Complete problem context and assumptions (Phase 1)
- 🏗️ Technical solution with architecture description (Phase 2)
- ⚠️ Risk analysis with severity tags: 🔴alta, 🟡media, 🟢baja (Phase 2)
- 📊 Mermaid architecture diagrams (Phase 2)
- 🔍 Expander with full technical details (Phase 2)

### Starting the Application

From the project root directory (`xpertgroup_ai_test/`), run:

```bash
uv run streamlit run frontend/app.py
```

The UI will open at `http://localhost:8501`

**Important:** Always run this command from the project root directory. The frontend automatically configures Python's path to resolve imports from `backend/` and `frontend/` modules.

### Programmatic Usage

You can also use the workflow directly from Python code:

```python
from langchain_openai import ChatOpenAI
from backend.orchestrator import create_proposal_workflow, create_initial_state, add_user_feedback

# Initialize workflow with LLM
llm = ChatOpenAI(model="gpt-5.4-mini", temperature=0.7)
workflow = create_proposal_workflow(llm)

# Start with user input
state = create_initial_state("I need an inventory management system for my retail stores")
result = workflow.invoke(state)

# Check if clarification is needed
if len(result["clarification_questions"]) > 0:
    print("Clarification needed:")
    for q in result["clarification_questions"]:
        print(f"  - {q}")

    # Collect user feedback and re-invoke
    user_feedback = "We have 5 stores that need real-time sync"
    state = add_user_feedback(result, user_feedback)
    result = workflow.invoke(state)

# Access final results
print(f"Actors identified: {len(result['actors'])}")
print(f"System inputs: {result['system_inputs']}")
```

### Streaming Mode

For real-time UI updates, use the streaming interface:

```python
for state_update in workflow.stream(initial_state):
    current_node = list(state_update.keys())[0]
    print(f"Processing: {current_node}")

    # Update UI with intermediate results
    if current_node == "problem_definer":
        questions = state_update[current_node]["clarification_questions"]
        display_questions_to_user(questions)
```

## Configuration

### Environment Variables

See `.env.example` for all available configuration options:

**Agent Behavior**
- `MAX_FEEDBACK_ITERATIONS`: Feedback loop limit (1-10)
- `LLM_TEMPERATURE`: Response creativity (0.0-2.0)

**Paths**
- `PROMPTS_BASE_PATH`: Prompt templates directory
- `PROBLEM_DEFINER_PROMPT_PATH`: Problem Definer prompt template
- `TECHNICAL_SOLVER_PROMPT_PATH`: Technical Solver prompt template
- `FORMATTER_PROMPT_PATH`: Formatter prompt template
- `LOGS_PATH`: Log files directory

**Logging**
- `LOG_LEVEL`: DEBUG, INFO, WARNING, ERROR, CRITICAL

### Prompt Versioning

Prompts follow semantic versioning and are externalized as code:

```
prompts/
├── v1/
│   ├── problem_definer_prompt.txt
│   ├── technical_solver_prompt.txt
│   └── formatter_prompt.txt
└── CHANGELOG.md
```

When updating prompts:
1. Edit the prompt template
2. Update `CHANGELOG.md` with version, reason, and expected behavior changes
3. Run regression tests to validate changes

## Key Principles

1. **Strict Separation of Concerns**
   - UI is passive (reads state, captures input, manages iteration flow)
   - Agents are isolated (no direct communication, execute once per invocation)
   - LangGraph orchestrates everything through state mutations
   - Frontend explicitly controls when to continue iterations vs. proceed to next phase
   - Both Agent 1 (Problem Definer) and Agent 2 (Technical Solver) support HITL feedback loops

2. **State-Based Architecture**
   - LangGraph State is the single source of truth
   - All communication happens through State mutations
   - Typed state with Pydantic models ensures contract compliance

3. **Prompts as Code**
   - Versioned, externalized templates
   - Changelog required for updates
   - JSON-structured outputs for reliable parsing

4. **Contract-Based Testing**
   - Validate outputs (Markdown/Mermaid formats, JSON schemas)
   - Unit tests per agent
   - Regression tests for prompt versions

5. **Passive UI Pattern**
   - Frontend only reads/displays state
   - Frontend only captures user input
   - All business logic resides in backend agents
   - UI framework (Streamlit) is replaceable without backend changes

## Observability

Logs are written to flat files in `logs/`:
- `agent_YYYYMMDD_HHMMSS.log`: Timestamped log files
- Contains agent thoughts, state transitions, and decisions
- Format: `timestamp [level] module: message`

Example log output:
```
2026-03-17 14:30:45 [INFO]   agent.problem_definer: Analyzing user input...
2026-03-17 14:30:46 [INFO]   agent.problem_definer: (reasoning) Identifying stakeholders from context
2026-03-17 14:30:47 [INFO]   agent.problem_definer: (decision) Identified 3 actors: Store Manager, Warehouse Staff, Customer
2026-03-17 14:30:48 [INFO]   agent.problem_definer: (question) Generated 4 clarification questions
2026-03-17 14:30:48 [INFO]   orchestrator: State transition: analyzing -> awaiting_feedback
```

### Logging Integration

Agents automatically log at key points:
- **Input analysis**: When parsing user input
- **Decisions**: When identifying actors, generating questions, making assumptions
- **State transitions**: When moving between workflow phases
- **Errors**: When LLM parsing fails or unexpected conditions occur

## Development Workflow

### Adding a New Agent

1. Create `backend/agents/new_agent.py` following the pattern in `problem_definer.py`
2. Add prompt template to `prompts/v1/new_agent_prompt.txt`
3. Update `prompts/CHANGELOG.md` with new prompt version
4. Create unit tests in `tests/test_agents.py`
5. Register agent node in `backend/orchestrator.py`
6. Add conditional edges for workflow flow
7. Update state schema in `backend/state.py` if new fields are needed

### Updating Prompts

1. Edit prompt template in `prompts/v1/`
2. Update `prompts/CHANGELOG.md` with:
   - Version change (e.g., v1.0.0 → v1.1.0)
   - Reason for update
   - Expected behavior changes
3. Run regression tests: `pytest tests/test_prompts.py -v`
4. Verify outputs with example inputs

### Checking Agent Behavior

```bash
# View agent logs for last run
cat logs/agent_$(ls -t logs/ | head -n 1)

# Run specific agent tests
uv run pytest tests/test_agents.py::test_problem_definer -v

# Test prompt with example input
uv run python -c "
from backend.orchestrator import create_proposal_workflow, create_initial_state
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model='gpt-5.4-mini', temperature=0.7)
workflow = create_proposal_workflow(llm)
state = create_initial_state('I need a CRM system')
result = workflow.invoke(state)
print(result['clarification_questions'])
"
```

### Adding Frontend Support for a New Agent Phase

1. Create UI components in `frontend/components.py`:
   - Render functions for agent outputs (questions, solutions, diagrams)
   - Formatting helpers for chat messages
   - Expander components for detailed views

2. Add handlers in `frontend/app.py`:
   - Transition handler: `handle_phaseX_transition()`
   - Feedback handler: `handle_phaseX_feedback_submission()`
   - Update routing logic in `handle_feedback_submission()`

3. Update `main()` UI flow:
   - Add phase status display in sidebar with icon
   - Add conditional rendering based on `current_phase`
   - Update feedback form to use phase-specific questions and handler

4. Update imports in `frontend/app.py`:
   - Import new components from `components.py`

5. Test end-to-end:
   - Verify automatic phase transitions work
   - Test feedback loop iteration
   - Validate UI displays correctly
   - Check state persistence across phases

## Testing

### Run All Tests
```bash
uv run pytest
```

### Run Specific Test Suite
```bash
# Agent unit tests
uv run pytest tests/test_agents.py -v

# State validation tests
uv run pytest tests/test_state.py -v

# Prompt regression tests
uv run pytest tests/test_prompts.py -v
```

### Test Coverage
```bash
uv run pytest --cov=backend --cov=frontend --cov-report=html
```

## Troubleshooting

### Common Issues

**Issue**: ImportError: attempted relative import with no known parent package
- **Cause**: Running Streamlit from a different directory or import path misconfiguration
- **Solution**:
  1. Ensure you're running the command from the project root directory (`xpertgroup_ai_test/`)
  2. Use the exact command: `uv run streamlit run frontend/app.py`
  3. The frontend automatically handles Python path configuration internally
  4. If the issue persists, verify that `frontend/app.py` and `frontend/components.py` contain the path setup code

**Issue**: ModuleNotFoundError: No module named 'pydantic_settings' (or other dependencies)
- **Cause**: Dependencies not installed after cloning the repository
- **Solution**:
  1. Run `uv sync` from the project root directory
  2. Verify that the virtual environment is activated (uv handles this automatically)
  3. Check that `pyproject.toml` contains all required dependencies

**Issue**: Agents not responding
- Check API keys in `.env`
- Verify LLM model is accessible
- Check logs in `logs/` for errors
- Ensure `uv sync` has been run

**Issue**: JSON parsing errors from LLM
- Review logs for LLM raw output
- Check prompt template for clear JSON instructions
- Try lower `LLM_TEMPERATURE` for more structured outputs
- Review `problem_definer_prompt.txt` for few-shot examples

**Issue**: Mermaid diagrams not rendering
- Ensure Agent 2 only uses basic syntax (boxes and lines)
- Validate Mermaid syntax in [Mermaid Live Editor](https://mermaid.live)
- Check that diagram syntax is compatible with markdown renderer

**Issue**: State not updating in UI
- Verify LangGraph State is being mutated correctly (not replaced)
- Check Streamlit session state management
- Review logs for state transition errors
- Ensure `ready_for_next_phase` flag is set correctly

**Issue**: Too many iterations in HITL loop
- Check `MAX_FEEDBACK_ITERATIONS` in `.env` (default: 3)
- Frontend enforces this limit before each feedback submission
- Review prompt to ensure it's being specific enough
- Verify `should_request_feedback()` logic in orchestrator

**Issue**: Workflow not stopping for feedback
- Verify that backend orchestrator has simple edges (no self-loops)
- Check that frontend is managing iteration count correctly
- Review `handle_feedback_submission()` in `frontend/app.py`
- Ensure `iteration_count` increments after each feedback round

**Issue**: Frontend won't start
- Verify `uv sync` has been run to install dependencies
- Check that `OPENAI_API_KEY` is set in `.env` file
- Ensure Python 3.10+ is being used
- Try clearing Streamlit cache: `streamlit cache clear`

**Issue**: UI shows "Workflow not initialized"
- Verify `OPENAI_API_KEY` in `.env` file is valid
- Check API key has sufficient credits at https://platform.openai.com/account/usage
- Restart Streamlit after updating `.env`

**Issue**: Chat interface not updating
- Click "Start Over" in sidebar to reset session state
- Refresh browser page (Ctrl+R or Cmd+R)
- Check browser console for JavaScript errors

**Issue**: Phase 2 not starting after Phase 1 completion
- **Cause**: Backend `ready_for_next_phase` flag not set or frontend not detecting transition
- **Solution**:
  1. Check that Agent 1 set `ready_for_next_phase=True` in state
  2. Verify `current_phase="phase_2"` in state after workflow execution
  3. Review logs for "Transitioned to Phase 2" message
  4. Check `handle_phase2_transition()` in `frontend/app.py` is called

**Issue**: Solution questions not displaying in Phase 2
- **Cause**: `technical_solution.solution_questions` is empty or not populated
- **Solution**:
  1. Verify Agent 2 generated questions in backend logs
  2. Check `solution_feedback_history` is separate from `feedback_history`
  3. Ensure `render_solution_questions()` is called in handler
  4. Review technical_solver_prompt.txt for question generation logic

**Issue**: Mermaid diagram not rendering
- **Cause**: Invalid Mermaid syntax or markdown rendering issue
- **Solution**:
  1. Check diagram syntax in `technical_solution.mermaid_diagram`
  2. Validate syntax in [Mermaid Live Editor](https://mermaid.live)
  3. Ensure diagram uses basic syntax (graph TD/LR, nodes, edges)
  4. Check browser console for JavaScript errors
  5. Verify `render_mermaid_diagram()` is using markdown code blocks

**Issue**: Wrong feedback handler being used (Phase 1 vs Phase 2)
- **Cause**: `current_phase` not set correctly in state
- **Solution**:
  1. Verify `current_phase="phase_2"` in state during Phase 2
  2. Check routing logic in `handle_feedback_submission()`
  3. Ensure Phase 2 uses `solution_feedback_history` (not `feedback_history`)
  4. Review agent logs for phase transitions

**Issue**: Technical solution details not showing in expander
- **Cause**: `technical_solution` object is empty or None
- **Solution**:
  1. Check that Agent 2 completed successfully (no errors in logs)
  2. Verify `technical_solution` field is populated in state
  3. Ensure all 7 fields present: architecture_summary, architecture_description, technical_risks, risk_mitigations, mermaid_diagram, solution_questions, solution_assumptions
  4. Check `render_technical_solution_details()` is being called

### Development and Implementation Issues

**Issue**: AttributeError: 'TechnicalSolution' object has no attribute 'get'
- **Cause**: Attempting to access Pydantic object as dictionary with `.get()` method
- **Solution**:
  1. Change from: `current_state.get("technical_solution", {}).get("solution_questions", [])`
  2. Change to: Access object attributes directly
     ```python
     solution = current_state.get("technical_solution")
     questions = solution.solution_questions if solution else []
     ```
  3. Location: `frontend/app.py` line 667
  4. This happens when treating Pydantic BaseModel objects as dictionaries

**Issue**: AttributeError: 'StateGraph' object has no attribute 'add_conditional_edge'
- **Cause**: Using incorrect LangGraph API method name (singular instead of plural)
- **Solution**:
  1. Change from: `workflow.add_conditional_edge(...)`
  2. Change to: `workflow.add_conditional_edges(...)`
  3. Location: `backend/orchestrator.py` line 130
  4. LangGraph uses plural form for conditional edges with multiple destinations

**Issue**: TypeError: handler() missing 1 required positional argument: 'feedback'
- **Cause**: Handler function called without passing the feedback argument from session state
- **Solution**:
  1. Change from: `handler()`
  2. Change to: `handler(st.session_state.feedback_input)`
  3. Location: `frontend/components.py` line 628
  4. Ensure feedback text is passed to handler functions that require it

## Contributing

1. Follow strict typing conventions (Pydantic or `typing` module)
2. Add unit tests for new features
3. Update documentation (README.md and CHANGELOG.md)
4. Maintain prompt versioning discipline
5. Log all key decisions and state transitions
6. Ensure passive UI pattern (no business logic in frontend)

## License

[Add your license here]

## Contact

[Add contact information]
