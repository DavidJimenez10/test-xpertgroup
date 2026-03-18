"""
UI Components for Streamlit Frontend.

This module provides reusable UI components for rendering the
Technical Proposal Generator interface. All components follow
the passive interface pattern - they only display data, no business logic.
"""

import sys
from pathlib import Path
from typing import Any

import streamlit as st

# Add project root to Python path for absolute imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.state import Actor, ProposalGenerationState

# ==============================================================================
# WELCOME COMPONENTS
# ==============================================================================


def render_welcome_message() -> None:
    """
    Render the initial welcome message and onboarding text.

    Displays:
    - App title and description
    - Agent capabilities overview
    - Instructions for getting started
    """
    st.title("🤖 Technical Proposal Generator")
    st.markdown("""
    Welcome! I'm your AI-powered senior consultant. I'll help you transform
    ambiguous business needs into structured technical proposals.

    **How it works:**
    1. Describe your business problem or need
    2. I'll ask clarifying questions to understand your context
    3. We'll iterate until I have sufficient information
    4. You'll receive a structured technical proposal

    **Current Phase:** Problem Definition (Agent 1)

    Let's get started! Please describe your business problem below.
    """)

    st.info("💡 **Tip:** The more specific you are, the better I can understand your needs. Don't worry about perfection - I'll ask questions to fill in the gaps.")


# ==============================================================================
# MESSAGE COMPONENTS
# ==============================================================================


def render_chat_message(role: str, content: str) -> None:
    """
    Render a single chat message with role-based styling.

    Args:
        role: Message role ("user" or "agent")
        content: Message content (markdown-formatted text)

    Display:
    - User messages: Blue bubble, right-aligned
    - Agent messages: Green bubble, left-aligned
    """
    if role == "user":
        st.markdown(f"""
        <div style="background-color: #e3f2fd; padding: 1rem; border-radius: 10px;
                    margin: 0.5rem 0; text-align: right;">
            <strong>You:</strong><br/>{content}
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="background-color: #e8f5e9; padding: 1rem; border-radius: 10px;
                    margin: 0.5rem 0;">
            <strong>🤖 Agent:</strong><br/>{content}
        </div>
        """, unsafe_allow_html=True)


def render_message_history(messages: list[dict[str, str]]) -> None:
    """
    Render the complete chat message history.

    Args:
        messages: List of message dicts with 'role' and 'content' keys

    Display:
    - Scrollable container with all messages in chronological order
    """
    st.markdown("### 💬 Conversation")

    if not messages:
        st.info("No messages yet. Start by describing your problem!")
        return

    for msg in messages:
        render_chat_message(msg["role"], msg["content"])


# ==============================================================================
# AGENT THINKING COMPONENTS
# ==============================================================================


def render_agent_thinking(thoughts: list[str]) -> None:
    """
    Render agent thoughts in a collapsible expander.

    Args:
        thoughts: List of thought strings from agent logs

    Display:
    - Collapsible section showing agent reasoning process
    - Each thought on separate line
    """
    if not thoughts:
        return

    with st.expander("🧠 Agent Thinking (click to expand)", expanded=False):
        for thought in thoughts:
            st.markdown(f"- {thought}")


def render_processing_indicator() -> None:
    """
    Render a loading indicator while agent is processing.

    Display:
    - Spinner with "Analyzing..." message
    - Info message explaining chat is disabled
    """
    with st.spinner("🔄 Agent is analyzing..."):
        st.info("⏸️ Chat is temporarily disabled while the agent processes your input.")


# ==============================================================================
# ACTOR DISPLAY COMPONENTS
# ==============================================================================


def render_actor_card(actor: Actor) -> None:
    """
    Render a single actor as a card.

    Args:
        actor: Actor object with name, role, interests, expectations

    Display:
    - Card with actor name and role
    - Bullet points for interests and expectations
    """
    with st.container():
        st.markdown(f"**{actor.name}** - *{actor.role}*")

        if actor.interests:
            st.markdown("*Interests:*")
            for interest in actor.interests:
                st.markdown(f"  - {interest}")

        if actor.expectations:
            st.markdown("*Expectations:*")
            for expectation in actor.expectations:
                st.markdown(f"  - {expectation}")

        st.markdown("---")


def render_actors(actors: list[Actor]) -> None:
    """
    Render all identified actors.

    Args:
        actors: List of Actor objects

    Display:
    - Section header
    - Actor cards in grid layout (2 columns if possible)
    """
    if not actors:
        st.info("No actors identified yet.")
        return

    st.markdown("#### 👥 Identified Actors")

    # Try to render in 2 columns if screen space allows
    cols = st.columns(2)
    for idx, actor in enumerate(actors):
        col_idx = idx % 2
        with cols[col_idx]:
            render_actor_card(actor)


# ==============================================================================
# QUESTIONS AND ASSUMPTIONS COMPONENTS
# ==============================================================================


def render_questions(questions: list[str]) -> None:
    """
    Render clarification questions for user feedback.

    Args:
        questions: List of question strings

    Display:
    - Numbered list of questions
    - Warning about question limit
    """
    if not questions:
        return

    st.markdown("#### ❓ Clarification Questions")

    for idx, question in enumerate(questions, 1):
        st.markdown(f"**{idx}.** {question}")

    st.warning("👆 Please answer these questions to help me better understand your needs.")


def render_assumptions(assumptions: list[str]) -> None:
    """
    Render agent assumptions with explanation.

    Args:
        assumptions: List of assumption strings

    Display:
    - Bulleted list of assumptions
    - Info message explaining assumptions are tentative
    """
    if not assumptions:
        st.info("No assumptions made yet.")
        return

    st.markdown("#### 💭 Assumptions Made")

    for assumption in assumptions:
        st.markdown(f"- {assumption}")

    st.info("ℹ️ These assumptions are based on the context provided. Please correct me if any of these are inaccurate!")


# ==============================================================================
# STATE DISPLAY COMPONENTS
# ==============================================================================


def render_system_inputs_outputs(inputs: list[str], outputs: list[str]) -> None:
    """
    Render system inputs and outputs side by side.

    Args:
        inputs: List of system input strings
        outputs: List of system output strings

    Display:
    - Two columns: inputs (left), outputs (right)
    - Bulleted lists
    """
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**📥 System Inputs**")
        if inputs:
            for inp in inputs:
                st.markdown(f"- {inp}")
        else:
            st.markdown("*No inputs identified yet*")

    with col2:
        st.markdown("**📤 System Outputs**")
        if outputs:
            for out in outputs:
                st.markdown(f"- {out}")
        else:
            st.markdown("*No outputs identified yet*")


def render_problem_context(context: dict[str, Any]) -> None:
    """
    Render the problem context information.

    Args:
        context: Dictionary with problem_summary, business_objective, scope_boundaries

    Display:
    - Summary and objective in text blocks
    - Scope boundaries as columns (in-scope, out-of-scope, unclear)
    """
    if not context:
        st.info("No problem context available yet.")
        return

    st.markdown("#### 📋 Problem Context")

    # Summary and objective
    summary = context.get("problem_summary", "N/A")
    objective = context.get("business_objective", "N/A")

    st.markdown(f"**Summary:** {summary}")
    st.markdown(f"**Business Objective:** {objective}")

    # Scope boundaries
    boundaries = context.get("scope_boundaries", {})
    if boundaries:
        st.markdown("**Scope Boundaries:**")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("✅ **In Scope:**")
            for item in boundaries.get("in_scope", ["*None identified*"]):
                st.markdown(f"- {item}")

        with col2:
            st.markdown("❌ **Out of Scope:**")
            for item in boundaries.get("out_of_scope", ["*None identified*"]):
                st.markdown(f"- {item}")

        with col3:
            st.markdown("❓ **Unclear:**")
            for item in boundaries.get("unclear", ["*None identified*"]):
                st.markdown(f"- {item}")


def render_state_summary(state: ProposalGenerationState) -> None:
    """
    Render a comprehensive state summary in tabs.

    Args:
        state: Current workflow state

    Display:
    - Tabbed interface with different state aspects
    - Tabs: Overview, Actors, Inputs/Outputs, Context, Assumptions
    """
    if not state:
        st.warning("⚠️ No state available yet.")
        return

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Overview",
        "👥 Actors",
        "🔄 Inputs/Outputs",
        "📋 Context",
        "💭 Assumptions"
    ])

    with tab1:
        st.markdown("#### Current State Overview")
        st.markdown(f"**Iteration:** {state.get('iteration_count', 0)}")
        st.markdown(f"**Ready for next phase:** {state.get('ready_for_next_phase', False)}")
        st.markdown(f"**Number of actors:** {len(state.get('actors', []))}")
        st.markdown(f"**Number of questions:** {len(state.get('clarification_questions', []))}")
        st.markdown(f"**Number of assumptions:** {len(state.get('assumptions', []))}")

    with tab2:
        render_actors(state.get("actors", []))

    with tab3:
        render_system_inputs_outputs(
            state.get("system_inputs", []),
            state.get("system_outputs", [])
        )

    with tab4:
        render_problem_context(state.get("problem_context", {}))

    with tab5:
        render_assumptions(state.get("assumptions", []))


# ==============================================================================
# PROGRESS INDICATOR COMPONENTS
# ==============================================================================


def render_iteration_progress(current: int, max_iter: int) -> None:
    """
    Render iteration progress as a progress bar.

    Args:
        current: Current iteration count
        max_iter: Maximum allowed iterations

    Display:
    - Progress bar with percentage
    - Text showing "X / Y iterations"
    - Warning if approaching limit
    """
    percentage = min(current / max_iter, 1.0)

    st.markdown(f"**Iteration Progress:** {current} / {max_iter}")

    st.progress(percentage)

    if current >= max_iter:
        st.error("⚠️ Maximum iteration limit reached!")
    elif current >= max_iter * 0.8:
        st.warning(f"⚠️ Approaching iteration limit ({current}/{max_iter})")


def render_phase_status(phase: str, ready: bool) -> None:
    """
    Render current phase status indicator.

    Args:
        phase: Phase name (e.g., "Problem Definition")
        ready: Whether phase is complete

    Display:
    - Green checkmark if ready, yellow clock if not
    - Phase name text
    """
    if ready:
        st.success(f"✅ {phase} - Complete")
    else:
        st.info(f"⏳ {phase} - In Progress")


# ==============================================================================
# INPUT COMPONENTS
# ==============================================================================


def render_initial_input() -> str:
    """
    Render input field for initial problem description.

    Returns:
        User's input string (empty if not submitted)

    Display:
    - Large text area
    - Submit button
    """
    st.markdown("### 📝 Describe Your Problem")
    user_input = st.text_area(
        "What business problem or need would you like help with?",
        placeholder="Example: I need a system to manage inventory for my retail stores...",
        height=150,
        key="initial_input"
    )

    return user_input


def render_feedback_input() -> str:
    """
    Render input field for user feedback on clarification questions.

    Returns:
        User's feedback string (empty if not submitted)

    Display:
    - Text area with questions visible
    - Submit button
    - Instructions
    """
    st.markdown("### 💬 Your Feedback")
    st.info("Please answer the clarification questions above to help me better understand your needs.")

    feedback = st.text_area(
        "Your answers and any additional information:",
        placeholder="Provide your answers here...",
        height=120,
        key="feedback_input"
    )

    return feedback
