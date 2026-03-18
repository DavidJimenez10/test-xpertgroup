# Frontend Documentation

Streamlit-based user interface for the Technical Proposal Generator system.

## Overview

The frontend implements a **passive interface pattern** - it does not contain business logic. Instead, it:
- Reads and displays state from the backend
- Captures user input
- Delegates all reasoning to backend agents

**Current Implementation:** Phase 1 (Problem Definer agent) only.

## Architecture

### Passive Interface Pattern

```
┌─────────────────────────────────────────────────────────────┐
│                    STREAMLIT FRONTEND                        │
│  - Displays state (read-only)                               │
│  - Captures user input                                      │
│  - NO business logic                                        │
└────────────────────┬────────────────────────────────────────┘
                     │ invoke() / stream()
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                   BACKEND (LangGraph)                        │
│  - Orchestrator manages workflow                            │
│  - Agents reason and make decisions                         │
│  - State is single source of truth                          │
└─────────────────────────────────────────────────────────────┘
```

### Session State Management

Streamlit's `st.session_state` is used to maintain workflow state across user interactions:

```python
st.session_state.workflow = ProposalOrchestrator(llm)
st.session_state.current_state = ProposalGenerationState
st.session_state.messages = list[dict]  # Chat history
st.session_state.awaiting_feedback = bool
st.session_state.agent_thoughts = list[str]
st.session_state.iteration_count = int
```

### UI Components

Located in `frontend/components.py`:
- `render_welcome_message()` - Initial onboarding
- `render_chat_message()` - Message bubbles (user/agent)
- `render_actors()` - Actor cards display
- `render_questions()` - Clarification questions
- `render_assumptions()` - Assumption list
- `render_state_summary()` - Tabbed state overview
- `render_iteration_progress()` - Progress bar

## Setup Instructions

### 1. Install Dependencies

Dependencies are already installed via `uv`. Ensure you have:
```bash
uv sync
```

### 2. Configure Environment Variables

Copy the example environment file:
```bash
cp frontend/.env.example frontend/.env
```

Edit `frontend/.env` and add your OpenAI API key:
```bash
OPENAI_API_KEY=your_actual_api_key_here
```

### 3. Run the Application

```bash
uv run streamlit run frontend/app.py
```

The UI will open at `http://localhost:8501`

## Usage Flow

### 1. Welcome Screen
- User sees welcome message and instructions
- Enters initial problem description in text area
- Clicks "Start Analysis"

### 2. Agent Processing
- Chat is disabled during processing
- "Agent is analyzing..." spinner shown
- Agent thinking logged in sidebar (if enabled)

### 3. Clarification Cycle (if needed)
- Agent displays identified actors, inputs, outputs
- Agent asks 3-5 clarification questions
- User provides answers in feedback text area
- User clicks "Submit Feedback"

### 4. Iteration
- Steps 2-3 repeat until:
  - Agent has sufficient information, OR
  - Iteration limit reached (default: 3)

### 5. Final State Display
- Complete problem definition shown in tabs:
  - Overview (counts, status)
  - Actors (stakeholder cards)
  - Inputs/Outputs (system boundaries)
  - Context (summary, objectives, scope)
  - Assumptions (explicit assumptions made)

## Screenshots

### Welcome Screen
```
┌──────────────────────────────────────────────────────────┐
│  🤖 Technical Proposal Generator                         │
│                                                          │
│  Welcome! I'm your AI-powered senior consultant...      │
│                                                          │
│  📝 Describe Your Problem                               │
│  ┌────────────────────────────────────────────────┐    │
│  │ What business problem or need would you        │    │
│  │ like help with?                                │    │
│  │                                                │    │
│  │                                                │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│              [🚀 Start Analysis]                        │
└──────────────────────────────────────────────────────────┘
```

### Chat Interface
```
┌──────────────────────────────────────────────────────────┐
│ 💬 Conversation                                         │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │ You: I need an inventory system...             │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │ 🤖 Agent: Thank you! To better understand...    │    │
│  │ 1. How many retail stores do you operate?       │    │
│  │ 2. What inventory tracking method?              │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│  💬 Your Feedback                                      │
│  ┌────────────────────────────────────────────────┐    │
│  │ Your answers and any additional info...        │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│              [💬 Submit Feedback]                       │
└──────────────────────────────────────────────────────────┘
```

### Final State Display
```
┌──────────────────────────────────────────────────────────┐
│ 📊 Final Problem Definition                              │
│                                                          │
│ [📊 Overview] [👥 Actors] [🔄 I/O] [📋 Context] [💭 Assumptions] │
│                                                          ││
│ **Actors:**                                              │
│ ┌─────────────────────────────────┐ ┌────────────────┐ │
│ │ Store Manager                   │ │ Warehouse Staff│ │
│ │ Role: Operational oversight     │ │ Role: Physical │ │
│ │ Interests:                      │ │   inventory    │ │
│ │ - Real-time visibility          │ │   handling     │ │
│ │ - Reorder notifications         │ │                │ │
│ └─────────────────────────────────┘ └────────────────┘ │
│                                                          │
│ ✅ Analysis complete!                                    │
└──────────────────────────────────────────────────────────┘
```

## Integration with Backend

The frontend uses existing backend functions without modifications:

### Workflow Creation
```python
from backend.orchestrator import create_proposal_workflow
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-5.4-mini", temperature=0.7)
workflow = create_proposal_workflow(llm)
```

### State Initialization
```python
from backend.orchestrator import create_initial_state

state = create_initial_state("I need an inventory system")
```

### Workflow Execution
```python
# Blocking execution
result = workflow.invoke(state)

# Streaming execution (for real-time updates)
for state_update in workflow.stream(state):
    # Update UI with state_update
    pass
```

### Feedback Handling
```python
from backend.orchestrator import should_request_feedback, add_user_feedback

# Check if feedback needed
if should_request_feedback(state):
    # Collect feedback from UI
    feedback = get_user_feedback()

    # Add to state and re-invoke
    state = add_user_feedback(state, feedback)
    result = workflow.invoke(state)
```

## Troubleshooting

### Issue: "OPENAI_API_KEY not found"
**Solution:** Create `frontend/.env` file with your API key:
```bash
cp frontend/.env.example frontend/.env
# Edit frontend/.env and add your key
```

### Issue: "Workflow not initialized"
**Solution:** Check that:
1. `OPENAI_API_KEY` is set in `.env`
2. API key is valid (check at https://platform.openai.com/api-keys)
3. Restart Streamlit after adding key

### Issue: Chat interface not updating after submission
**Solution:** Click "Start Over" in sidebar to reset session state.

### Issue: Agent thinking log not showing
**Solution:** This is expected - thoughts are only logged during active processing.

### Issue: "Error during workflow execution"
**Possible causes:**
1. LLM parsing error (invalid JSON from agent)
2. Network connectivity issue
3. Rate limiting on API

**Solutions:**
1. Check `logs/` for detailed error messages
2. Try again with a simpler input
3. Verify API key has sufficient credits

## Development Notes

### Adding New UI Components

When adding new features (e.g., Agent 2 integration):

1. Create component function in `frontend/components.py`:
   ```python
   def render_technical_solution(solution: dict) -> None:
       """Render technical solution display."""
       st.markdown("### Technical Solution")
       # ... rendering logic
   ```

2. Add tab to `render_state_summary()`:
   ```python
   tab6 = st.tabs(["🏗️ Technical Solution"])
   with tab6:
       render_technical_solution(state.get("technical_solution"))
   ```

3. Update `app.py` to handle new phase:
   ```python
   # Check which phase we're in
   if current_phase == "problem_definition":
       # Show problem definition UI
   elif current_phase == "technical_solution":
       # Show technical solution UI
   ```

### Session State Best Practices

- **Always initialize** session state variables in `init_session_state()`
- **Check for None** before accessing session state values
- **Use `st.rerun()`** after state updates to refresh UI
- **Reset properly** in "Start Over" to avoid stale state

### Error Handling

The frontend implements basic error handling:
- Workflow initialization failures
- LLM API errors
- State parsing errors
- Network issues

For production use, consider adding:
- Retry logic for transient failures
- User-friendly error messages
- Error reporting/telemetry
- Fallback to mock mode for testing

## Future Enhancements

### Planned Features (when Agents 2 & 3 are implemented):
1. **Phase 2 Integration:**
   - Technical solution display
   - Risk analysis visualization
   - Mermaid diagram rendering

2. **Phase 3 Integration:**
   - Final Markdown proposal display
   - Export/download functionality
   - Copy to clipboard

3. **UX Improvements:**
   - Dark mode toggle
   - Customizable themes
   - Persistent chat history (save to file)
   - Progress persistence across sessions

4. **Advanced Features:**
   - Multi-language support
   - Accessibility improvements (ARIA labels)
   - Mobile-responsive design
   - Keyboard shortcuts

## File Structure

```
frontend/
├── app.py              # Main Streamlit application
├── components.py       # Reusable UI components
├── .env.example        # Environment variables template
└── README.md           # This file
```

## Key Dependencies

- `streamlit` >= 1.28.0 - UI framework
- `langchain-openai` - OpenAI LLM integration
- `backend` - Local module for workflow integration
- `pydantic` - Data validation (via backend)

## Support

For issues or questions:
1. Check logs in `logs/` directory
2. Review main `README.md` for system overview
3. Consult `docs/REQUIREMENTS.md` for design decisions
