"""
Streamlit Frontend for Technical Proposal Generator.

This module implements the user interface for the multi-agent system.
It follows the PASSIVE INTERFACE pattern:
- UI only reads/displays state
- UI only captures user input
- NO business logic in frontend
- All reasoning/decisions happen in backend agents

Current Implementation: Phase 1 (Problem Definer agent) only.
"""

import logging
import os
import sys
from pathlib import Path
from typing import Generator

import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Add project root to Python path for absolute imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
load_dotenv()

from components import (render_actors, render_agent_thinking,
                        render_assumptions, render_feedback_input,
                        render_final_proposal, render_initial_input,
                        render_iteration_progress, render_message_history,
                        render_phase_status, render_problem_context,
                        render_questions, render_solution_questions,
                        render_state_summary,
                        render_technical_solution_details,
                        render_welcome_message)

from backend.config import settings
from backend.orchestrator import (add_user_feedback, create_initial_state,
                                  create_proposal_workflow,
                                  should_request_feedback)
from backend.state import ProposalGenerationState

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ==============================================================================
# SESSION STATE INITIALIZATION
# ==============================================================================


def init_session_state() -> None:
    """
    Initialize Streamlit session state variables.

    Creates:
    - workflow: ProposalOrchestrator instance
    - current_state: Current ProposalGenerationState
    - messages: Chat message history
    - awaiting_feedback: Whether waiting for user feedback
    - agent_thoughts: List of agent thoughts for display

    Note:
        All session state attributes are initialized BEFORE the API key check
        to ensure they exist even when the API key is missing.
    """
    # Initialize all basic session state attributes first
    # This ensures they exist even if workflow initialization fails
    if "current_state" not in st.session_state:
        st.session_state.current_state = None

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "awaiting_feedback" not in st.session_state:
        st.session_state.awaiting_feedback = False

    if "agent_thoughts" not in st.session_state:
        st.session_state.agent_thoughts = []

    if "iteration_count" not in st.session_state:
        st.session_state.iteration_count = 0

    # Now initialize workflow (requires API key)
    if "workflow" not in st.session_state:
        # Initialize LLM from environment or default
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            st.error("⚠️ OPENAI_API_KEY not found in environment variables. Please set it in .env file.")
            st.session_state.workflow = None
            return

        model = os.getenv("LLM_MODEL", "gpt-5.4-mini")
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.7"))

        llm = ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key,
            max_tokens=4000,
        )

        st.session_state.workflow = create_proposal_workflow(llm)
        logger.info(f"Workflow initialized with LLM: {model}")


# ==============================================================================
# WORKFLOW EXECUTION
# ==============================================================================


def execute_workflow_stream(state: ProposalGenerationState) -> Generator[dict, None, None]:
    """
    Execute workflow with streaming updates.

    Args:
        state: Initial state to start workflow from

    Yields:
        State updates as workflow progresses

    Note:
        This is a wrapper around workflow.stream() that handles errors
        and logs progress for UI display.
    """
    workflow = st.session_state.workflow

    if workflow is None:
        st.error("⚠️ Workflow not initialized. Please check your API key configuration.")
        return

    try:
        for state_update in workflow.stream(state):
            yield state_update
    except Exception as e:
        logger.error(f"Workflow execution error: {e}", exc_info=True)
        st.error(f"❌ Error during workflow execution: {str(e)}")
        # TODO(frontend): Consider adding retry logic or error recovery


# ==============================================================================
# STATE UPDATE HANDLERS
# ==============================================================================


def handle_initial_submission(user_input: str) -> None:
    """
    Handle submission of initial user input.

    Args:
        user_input: User's problem description

    Actions:
    - Create initial state
    - Add user message to chat history
    - Execute workflow ONCE
    - Update session state
    """
    if not user_input or not user_input.strip():
        st.warning("⚠️ Please enter a problem description before submitting.")
        return

    if st.session_state.workflow is None:
        st.error("⚠️ Workflow not initialized. Cannot process input.")
        return

    # Add user message to chat
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    # Create initial state and execute workflow ONCE
    initial_state = create_initial_state(user_input)

    logger.info(f"Starting iteration {st.session_state.iteration_count}/{settings.max_feedback_iterations}")

    # Execute workflow and collect updates
    with st.spinner("🔄 Agent is analyzing your input..."):
        try:
            for state_update in execute_workflow_stream(initial_state):
                # Extract the actual state from the update
                # State updates come as dicts like {"__start__": {...}} or {"problem_definer": {...}}
                if state_update:
                    # Get the first (and only) key in the update
                    node_name = list(state_update.keys())[0]
                    updated_state = state_update[node_name]

                    # Update current state
                    if isinstance(updated_state, dict):
                        st.session_state.current_state = updated_state

                        # Collect thoughts for display (from logs would be ideal)
                        # For now, we'll add a placeholder thought
                        st.session_state.agent_thoughts.append(
                            f"Processing in {node_name} node..."
                        )

        except Exception as e:
            logger.error(f"Error during workflow execution: {e}", exc_info=True)
            st.error(f"❌ Error: {str(e)}")
            return

    # Check if feedback is needed OR if workflow advanced to Phase 2
    current_state = st.session_state.current_state
    current_phase = current_state.get("current_phase", "phase_1") if current_state else "phase_1"

    # NEW: Check if workflow automatically advanced to Phase 2
    if current_phase == "phase_2":
        # Automatic transition to Phase 2
        handle_phase2_transition()
        logger.info("Automatically transitioned to Phase 2 after workflow execution")
    elif current_state and should_request_feedback(current_state):
        # MECANISMO DE SEGURIDAD D: Validar que clarification_questions sea una lista
        questions = current_state.get("clarification_questions", [])
        if not isinstance(questions, list):
            logger.error(f"Invalid questions format: {type(questions)}")
            st.error("❌ Invalid agent response. Please try again.")
            return

        logger.info(f"Generated {len(questions)} clarification questions")

        st.session_state.awaiting_feedback = True

        # Add agent message with questions
        if questions:
            question_text = "\n".join([f"{i+1}. {q}" for i, q in enumerate(questions)])
            agent_message = f"Thank you for your input! To better understand your needs, I have a few questions:\n\n{question_text}"
            st.session_state.messages.append({
                "role": "agent",
                "content": agent_message
            })
    else:
        # Analysis complete without feedback needed
        st.session_state.awaiting_feedback = False
        logger.info(f"Analysis complete after {st.session_state.iteration_count} iterations")
        st.success("✅ Analysis complete!")


def handle_phase2_transition() -> None:
    """
    Handle automatic transition from Phase 1 to Phase 2.

    Displays technical solution summary and prompts for solution feedback.

    Actions:
    - Add success message to chat
    - Display architecture summary
    - Show solution questions if present
    - Set awaiting_feedback flag
    - Log transition in agent thoughts
    """
    state = st.session_state.current_state
    solution = state.get("technical_solution")

    if not solution or not solution.architecture_summary:
        logger.error("Technical solution not found in state during Phase 2 transition")
        st.error("❌ Error: Technical solution not found in state")
        return

    # Add success message to chat
    st.session_state.messages.append({
        "role": "agent",
        "content": (
            f"✅ **Fase 1 Completada**\n\n"
            f"He analizado tu requerimiento y diseñado una solución técnica.\n\n"
            f"📋 **Resumen de Arquitectura:**\n{solution.architecture_summary}\n\n"
        )
    })

    # Add solution questions if present
    if solution.solution_questions:
        questions_text = render_solution_questions(solution.solution_questions)
        st.session_state.messages.append({
            "role": "agent",
            "content": questions_text
        })

    # Set awaiting feedback flag
    st.session_state.awaiting_feedback = True

    # Add transition to agent thoughts log
    st.session_state.agent_thoughts.append({
        "phase": "Phase 1 → Phase 2 Transition",
        "thought": f"Automatically advanced to Phase 2. "
                   f"Solution has {len(solution.solution_questions)} questions, "
                   f"{len(solution.technical_risks)} risks identified."
    })

    logger.info("Transitioned to Phase 2 (Technical Solution)")


def handle_feedback_submission(feedback: str) -> None:
    """
    Handle submission of user feedback on clarification questions.

    Args:
        feedback: User's feedback/answers

    Actions:
    - Route to appropriate handler based on current phase
    - Phase 1: Handle problem definition feedback
    - Phase 2: Handle solution feedback (via handle_solution_feedback_submission)
    """
    if not feedback or not feedback.strip():
        st.warning("⚠️ Please provide feedback before submitting.")
        return

    if st.session_state.current_state is None:
        st.error("⚠️ No current state. Cannot process feedback.")
        return

    # NEW: Route to appropriate handler based on current phase
    current_phase = st.session_state.current_state.get("current_phase", "phase_1")
    if current_phase == "phase_2":
        # Phase 2 feedback - route to solution feedback handler
        logger.info("Routing to Phase 2 solution feedback handler")
        handle_solution_feedback_submission(feedback)
        return

    # Phase 1 feedback - continue with existing logic
    # MECANISMO DE SEGURIDAD A: Validar límite de iteraciones ANTES de procesar
    if st.session_state.iteration_count >= settings.max_feedback_iterations:
        st.warning("⚠️ Maximum iterations reached. Proceeding with current analysis.")
        st.session_state.awaiting_feedback = False

        # Add completion message
        current_state = st.session_state.current_state
        actors_count = len(current_state.get("actors", []))
        assumptions_count = len(current_state.get("assumptions", []))

        completion_message = (
            f"✅ Analysis complete! I've identified {actors_count} actors "
            f"and made {assumptions_count} assumptions. "
            f"Please review the summary below."
        )
        st.session_state.messages.append({
            "role": "agent",
            "content": completion_message
        })
        return

    # Add user message to chat
    st.session_state.messages.append({
        "role": "user",
        "content": feedback
    })

    # Add feedback to state and increment iteration
    current_state = st.session_state.current_state
    updated_state = add_user_feedback(current_state, feedback)

    # Increment iteration counter in session state
    st.session_state.iteration_count += 1

    logger.info(f"Starting iteration {st.session_state.iteration_count}/{settings.max_feedback_iterations}")

    # Execute workflow ONCE with updated state
    with st.spinner("🔄 Agent is incorporating your feedback..."):
        try:
            for state_update in execute_workflow_stream(updated_state):
                if state_update:
                    node_name = list(state_update.keys())[0]
                    new_state = state_update[node_name]

                    if isinstance(new_state, dict):
                        st.session_state.current_state = new_state

                        st.session_state.agent_thoughts.append(
                            f"Incorporating feedback (iteration {st.session_state.iteration_count})"
                        )

        except Exception as e:
            logger.error(f"Error during feedback processing: {e}", exc_info=True)
            st.error(f"❌ Error: {str(e)}")
            return

    # Check if still needs feedback
    current_state = st.session_state.current_state
    if current_state and should_request_feedback(current_state):
        # MECANISMO DE SEGURIDAD D: Validar que clarification_questions sea una lista
        questions = current_state.get("clarification_questions", [])
        if not isinstance(questions, list):
            logger.error(f"Invalid questions format: {type(questions)}")
            st.error("❌ Invalid agent response. Please try again.")
            return

        logger.info(f"Generated {len(questions)} clarification questions")

        st.session_state.awaiting_feedback = True

        # Add agent message with new questions
        if questions:
            question_text = "\n".join([f"{i+1}. {q}" for i, q in enumerate(questions)])
            agent_message = f"Thank you for the clarification! I have a few more questions:\n\n{question_text}"
            st.session_state.messages.append({
                "role": "agent",
                "content": agent_message
            })
    else:
        # Analysis complete
        st.session_state.awaiting_feedback = False

        logger.info(f"Analysis complete after {st.session_state.iteration_count} iterations")

        # Add completion message
        actors_count = len(current_state.get("actors", []))
        assumptions_count = len(current_state.get("assumptions", []))

        completion_message = (
            f"✅ Analysis complete! I've identified {actors_count} actors "
            f"and made {assumptions_count} assumptions. "
            f"Please review the summary below."
        )
        st.session_state.messages.append({
            "role": "agent",
            "content": completion_message
        })


def handle_solution_feedback_submission(feedback: str) -> None:
    """
    Handle Phase 2 solution feedback and re-execute Agent 2.

    Args:
        feedback: User's feedback on technical solution

    Actions:
    - Add user message to chat
    - Add to solution_feedback_history (NOT feedback_history)
    - Increment iteration count
    - Re-execute workflow (orchestrator routes to technical_solver)
    - Process response and update UI
    """
    if not feedback or not feedback.strip():
        st.warning("⚠️ Please provide feedback before submitting.")
        return

    if st.session_state.current_state is None:
        st.error("⚠️ No current state. Cannot process feedback.")
        return

    # MECANISMO DE SEGURIDAD A: Validar límite de iteraciones ANTES de procesar
    if st.session_state.iteration_count >= settings.max_feedback_iterations:
        st.warning("⚠️ Maximum iterations reached. Proceeding with current solution.")
        st.session_state.awaiting_feedback = False

        # Add completion message
        solution = st.session_state.current_state.get("technical_solution")
        if solution:
            completion_message = (
                f"✅ **Solución Técnica Completada**\n\n"
                f"📋 **Arquitectura Final:**\n{solution.architecture_summary}\n\n"
                f"🎯 La solución está lista para la Fase 3 (Formatter)."
            )
            st.session_state.messages.append({
                "role": "agent",
                "content": completion_message
            })
        return

    # Add to solution_feedback_history (NOT feedback_history)
    feedback_history = st.session_state.current_state.get("solution_feedback_history", [])
    feedback_history.append(feedback)
    st.session_state.current_state["solution_feedback_history"] = feedback_history

    # Increment iteration count
    iteration_count = st.session_state.current_state.get("iteration_count", 0)
    st.session_state.current_state["iteration_count"] = iteration_count + 1

    # Also update session state counter
    st.session_state.iteration_count += 1

    # Add user message to chat
    st.session_state.messages.append({
        "role": "user",
        "content": feedback
    })

    logger.info(f"Starting Phase 2 iteration {st.session_state.iteration_count}/{settings.max_feedback_iterations}")

    # Re-execute workflow (orchestrator routes to technical_solver)
    with st.spinner("🔄 Agent is incorporating your solution feedback..."):
        try:
            for state_update in execute_workflow_stream(st.session_state.current_state):
                if state_update:
                    node_name = list(state_update.keys())[0]
                    new_state = state_update[node_name]

                    if isinstance(new_state, dict):
                        st.session_state.current_state = new_state

                        st.session_state.agent_thoughts.append(
                            f"Incorporating solution feedback (iteration {st.session_state.iteration_count})"
                        )

        except Exception as e:
            logger.error(f"Error during Phase 2 feedback processing: {e}", exc_info=True)
            st.error(f"❌ Error: {str(e)}")
            return

    # Process response
    solution = st.session_state.current_state.get("technical_solution")

    if solution.solution_questions and not st.session_state.current_state.get("ready_for_next_phase", False):
        # More questions - continue HITL loop
        questions_text = render_solution_questions(solution.solution_questions)

        st.session_state.messages.append({
            "role": "agent",
            "content": (
                f"🔄 **Actualizando solución basado en tu feedback...**\n\n"
                f"📋 **Resumen Actualizado:**\n{solution.architecture_summary}\n\n"
                f"{questions_text}"
            )
        })

        st.session_state.awaiting_feedback = True

        # Log agent thought
        st.session_state.agent_thoughts.append({
            "phase": "Phase 2 HITL",
            "thought": f"Processed solution feedback (iteration {st.session_state.iteration_count}). "
                       f"Generated {len(solution.solution_questions)} new questions."
        })

        logger.info(f"Phase 2 continuing: {len(solution.solution_questions)} new questions generated")

    else:
        # Phase 2 complete - no more questions or at iteration limit
        st.session_state.awaiting_feedback = False

        st.session_state.messages.append({
            "role": "agent",
            "content": (
                f"✅ **Solución Técnica Completada**\n\n"
                f"📋 **Arquitectura Final:**\n{solution.architecture_summary}\n\n"
                f"🎯 La solución está lista para la Fase 3 (Formatter)."
            )
        })

        # Log completion
        st.session_state.agent_thoughts.append({
            "phase": "Phase 2 Complete",
            "thought": f"Phase 2 completed after {st.session_state.iteration_count} iterations. "
                       f"Ready for Formatter (Agent 3)."
        })

        logger.info(f"Phase 2 completed after {st.session_state.iteration_count} iterations")


def handle_reset() -> None:
    """Reset the session state to start over."""
    st.session_state.current_state = None
    st.session_state.messages = []
    st.session_state.awaiting_feedback = False
    st.session_state.agent_thoughts = []
    st.session_state.iteration_count = 0
    st.success("🔄 Session reset. You can start fresh!")


# ==============================================================================
# MAIN APP LAYOUT
# ==============================================================================


def main() -> None:
    """Main Streamlit application entry point."""

    # Page config
    st.set_page_config(
        page_title="Technical Proposal Generator",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Initialize session state
    init_session_state()

    # Sidebar with controls and info
    with st.sidebar:
        st.title("⚙️ Controls")

        # Reset button
        if st.button("🔄 Start Over", use_container_width=True):
            handle_reset()
            st.rerun()

        st.markdown("---")

        # Phase status
        st.markdown("### Progress")
        current_state = st.session_state.get("current_state")
        if current_state:
            # Dynamic phase display from state
            current_phase = current_state.get("current_phase", "phase_1")

            if current_phase == "phase_1":
                phase_name = "Problem Definition"
                phase_icon = "📝"
            elif current_phase == "phase_2":
                phase_name = "Technical Solution"
                phase_icon = "🏗️"
            else:
                phase_name = "Formatting"
                phase_icon = "📄"

            ready = current_state.get("ready_for_next_phase", False)
            render_phase_status(f"{phase_icon} {phase_name}", ready)

            # Iteration progress
            iteration = current_state.get("iteration_count", 0)
            max_iter = settings.max_feedback_iterations
            render_iteration_progress(iteration, max_iter)
        else:
            st.info("⏳ Waiting for input...")

        st.markdown("---")

        # Agent thinking display
        if st.session_state.agent_thoughts:
            with st.expander("🧠 Agent Thinking Log"):
                for thought in st.session_state.agent_thoughts:
                    st.markdown(f"- {thought}")

        st.markdown("---")

        # Configuration info
        st.markdown("### ℹ️ Configuration")
        st.markdown(f"**Max Iterations:** {settings.max_feedback_iterations}")
        st.markdown(f"**Log Level:** {settings.log_level}")

    # Main content area
    st.title("🤖 Technical Proposal Generator")

    # Welcome screen or chat interface
    if not st.session_state.messages:
        # Initial state - show welcome
        render_welcome_message()

        user_input = render_initial_input()

        col1, col2, col3 = st.columns([1, 2, 1])

        with col2:
            if st.button("🚀 Start Analysis", type="primary", use_container_width=True):
                handle_initial_submission(user_input)
                st.rerun()

    else:
        # Chat interface
        render_message_history(st.session_state.messages)

        st.markdown("---")

        # Input area based on state
        if st.session_state.awaiting_feedback:
            # Show feedback input
            current_state = st.session_state.current_state
            current_phase = current_state.get("current_phase", "phase_1") if current_state else "phase_1"

            # Get questions based on phase
            if current_phase == "phase_2":
                solution = current_state.get("technical_solution")
                questions = solution.solution_questions if solution else []
                handler = handle_solution_feedback_submission
                placeholder = "Proporciona tu feedback sobre la solución técnica..."
                submit_label = "Enviar Feedback de Solución"
            else:
                questions = current_state.get("clarification_questions", [])
                handler = handle_feedback_submission
                placeholder = "Escribe tu feedback aquí..."
                submit_label = "Enviar Respuestas"

            # Show questions if any
            if questions:
                if current_phase == "phase_1":
                    render_questions(questions)
                # Phase 2 questions are shown by the handler in chat messages

            # Render feedback input with new signature
            render_feedback_input(questions, handler, placeholder, submit_label)
        else:
            # Show final state summary
            if st.session_state.current_state:
                current_state = st.session_state.current_state
                current_phase = current_state.get("current_phase", "phase_1")

                st.markdown("---")

                # Phase 2 Technical Solution Display
                if current_phase == "phase_2":
                    solution = current_state.get("technical_solution")

                    if solution and solution.architecture_summary:
                        st.markdown("### 🏗️ Solución Técnica")

                        # Show expander with technical details
                        with st.expander("🔍 Ver Detalles de Solución Técnica", expanded=False):
                            render_technical_solution_details(solution)

                        # Show completion message if ready
                        if current_state.get("ready_for_next_phase"):
                            st.success(
                                "✅ Solución técnica completada. "
                                "Avanzando automáticamente a Fase 3 (Formatter)..."
                            )

                # Phase 3 Final Proposal Display
                if current_phase == "phase_3":
                    final_proposal = current_state.get("final_proposal")

                    if final_proposal and final_proposal.markdown_content:
                        st.markdown("### 📄 Propuesta Final")
                        render_final_proposal(final_proposal)

                        st.markdown("---")

                        # Add expanders for detailed information from Phase 1 and Phase 2
                        st.markdown("### 🔍 Detalles Adicionales")

                        # Phase 1: Problem Context Details
                        problem_context = current_state.get("problem_context")
                        if problem_context:
                            with st.expander("📋 Ver Contexto del Problema (Fase 1)", expanded=False):
                                render_problem_context(problem_context)

                                # Also show actors if available
                                actors = current_state.get("actors")
                                if actors:
                                    st.markdown("#### 👥 Actores Identificados")
                                    render_actors(actors)

                                # Show assumptions if available
                                assumptions = current_state.get("assumptions")
                                if assumptions:
                                    st.markdown("#### 💭 Suposiciones")
                                    render_assumptions(assumptions)

                        # Phase 2: Technical Solution Details
                        technical_solution = current_state.get("technical_solution")
                        if technical_solution:
                            with st.expander("🔧 Ver Detalles de Solución Técnica (Fase 2)", expanded=False):
                                render_technical_solution_details(technical_solution)

                # Phase 1 Problem Definition
                st.markdown("### 📊 Final Problem Definition")
                render_state_summary(current_state)

                if current_phase == "phase_1":
                    st.success("🎉 Problem definition phase complete! Ready for next phase (coming soon).")

    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: gray; font-size: 0.8em;'>
            Powered by LangGraph & Streamlit | Phase 1 (Problem Definer)
        </div>
        """,
        unsafe_allow_html=True
    )


# ==============================================================================
# ENTRY POINT
# ==============================================================================


if __name__ == "__main__":
    main()
