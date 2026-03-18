"""
LangGraph Orchestrator for the Technical Proposal Generator System.

This module defines the multi-agent workflow using LangGraph. It orchestrates
the flow between agents, manages Human-in-the-Loop (HITL) interactions, and
handles state transitions throughout the proposal generation process.

Current Implementation: Agent 1 (Problem Definer) only
Future: Will add Agent 2 (Technical Solver) and Agent 3 (Formatter)
"""

import logging
from typing import Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from backend.agents.formatter import create_formatter_node
from backend.agents.problem_definer import ProblemDefinerAgent
from backend.agents.technical_solver import create_technical_solver_node
from backend.config import settings
from backend.logs_config import get_agent_logger, log_state_transition
from backend.state import ProposalGenerationState

# =============================================================================
# ORCHESTRATOR CLASS
# =============================================================================


class ProposalOrchestrator:
    """
    Orchestrates the multi-agent workflow using LangGraph.

    This class is responsible for:
    - Creating and configuring the LangGraph StateGraph
    - Registering agent nodes
    - Defining conditional edges for HITL flow
    - Managing iteration limits and state transitions
    - Compiling the graph for execution

    Current agents:
    - Agent 1: Problem Definer (implemented)
    - Agent 2: Technical Solver (implemented)
    - Agent 3: Formatter (implemented)
    """

    def __init__(self, llm: BaseChatModel, config: settings = settings):
        """
        Initialize the orchestrator with a language model.

        Args:
            llm: The language model to use for all agents
            config: Application settings (defaults to global settings)
        """
        self.llm = llm
        self.config = config
        self.logger = get_agent_logger("orchestrator")

        self.logger.info("Initializing Proposal Orchestrator")
        self.graph = self._build_graph()

    def _build_graph(self) -> CompiledStateGraph:
        """
        Build and compile the LangGraph workflow.

        Creates the StateGraph, adds nodes for each agent, defines edges
        for state transitions, and compiles the graph for execution.

        Returns:
            Compiled LangGraph StateGraph ready for execution
        """
        self.logger.info("Building LangGraph workflow")

        # Create state graph
        workflow = StateGraph(ProposalGenerationState)

        # =========================================================================
        # ADD NODES (Agents)
        # =========================================================================

        # Agent 1: Problem Definer
        problem_definer_agent = ProblemDefinerAgent(llm=self.llm)
        workflow.add_node("problem_definer", problem_definer_agent.analyze)

        self.logger.info("Added node: problem_definer")

        # Agent 2: Technical Solver
        workflow.add_node("technical_solver", create_technical_solver_node(self.llm))

        self.logger.info("Added node: technical_solver")

        # Agent 3: Formatter
        workflow.add_node("formatter", create_formatter_node(self.llm))

        self.logger.info("Added node: formatter")

        # =========================================================================
        # SET ENTRY POINT
        # =========================================================================

        workflow.set_entry_point("problem_definer")

        # =========================================================================
        # ADD EDGES
        # =========================================================================

        # Agent 1 -> Conditional routing (based on ready_for_next_phase)
        def route_after_phase1(state: ProposalGenerationState) -> Literal["technical_solver", "__end__"]:
            """
            Route after Problem Definer based on readiness for next phase.

            If ready_for_next_phase is True, automatically advance to Phase 2 (Technical Solver).
            Otherwise, end the workflow and let the frontend handle HITL feedback.

            Args:
                state: Current workflow state

            Returns:
                "technical_solver" to advance to Phase 2, "__end__" to wait for user feedback
            """
            if state.get("ready_for_next_phase", False):
                state["current_phase"] = "phase_2"  # Advance to Phase 2
                return "technical_solver"
            return "__end__"  # Frontend handles HITL

        workflow.add_conditional_edges(
            "problem_definer",
            route_after_phase1,
            {"technical_solver": "technical_solver", "__end__": END}
        )

        self.logger.info("Added conditional edge: problem_definer -> technical_solver | END")

        # Agent 2 -> Conditional routing (based on ready_for_next_phase)
        def route_after_phase2(state: ProposalGenerationState) -> Literal["formatter", "__end__"]:
            """
            Route after Technical Solver based on readiness for next phase.

            If ready_for_next_phase is True, automatically advance to Phase 3 (Formatter).
            Otherwise, end the workflow and let the frontend handle HITL feedback.

            Args:
                state: Current workflow state

            Returns:
                "formatter" to advance to Phase 3, "__end__" to wait for user feedback
            """
            if state.get("ready_for_next_phase", False):
                state["current_phase"] = "phase_3"  # Advance to Phase 3
                return "formatter"
            return "__end__"  # Frontend handles HITL

        workflow.add_conditional_edges(
            "technical_solver",
            route_after_phase2,
            {"formatter": "formatter", "__end__": END}
        )

        self.logger.info("Added conditional edge: technical_solver -> formatter | END")

        # Agent 3 -> End (final proposal is complete)
        workflow.add_edge("formatter", END)

        self.logger.info("Added edge: formatter -> END")

        # =========================================================================
        # COMPILE GRAPH
        # =========================================================================

        compiled_graph = workflow.compile()

        self.logger.info("LangGraph workflow compiled successfully")
        return compiled_graph

    def invoke(self, initial_state: ProposalGenerationState) -> ProposalGenerationState:
        """
        Execute the workflow with an initial state.

        Args:
            initial_state: Starting state with user_input populated

        Returns:
            Final state after workflow completion

        Example:
            >>> orchestrator = ProposalOrchestrator(llm)
            >>> result = orchestrator.invoke({"user_input": "I need an inventory system"})
            >>> print(result["actors"])
        """
        self.logger.info("Invoking workflow")
        self.logger.info(f"Initial state: user_input='{initial_state.get('user_input', '')[:100]}...'")

        try:
            result = self.graph.invoke(initial_state)
            self.logger.info("Workflow completed successfully")
            return result
        except Exception as e:
            self.logger.error(f"Workflow execution failed: {e}", exc_info=True)
            raise

    def stream(self, initial_state: ProposalGenerationState):
        """
        Stream the workflow execution for real-time updates.

        This is useful for UI integration where you want to show progress
        in real-time as agents process and update state.

        Args:
            initial_state: Starting state with user_input populated

        Yields:
            State updates as the workflow progresses

        Example:
            >>> for state_update in orchestrator.stream({"user_input": "..."}):
            ...     print(f"Current phase: {state_update.get('current_phase')}")
        """
        self.logger.info("Streaming workflow execution")

        try:
            for state_update in self.graph.stream(initial_state):
                self.logger.debug(f"State update: {list(state_update.keys())}")
                yield state_update

            self.logger.info("Workflow streaming completed")
        except Exception as e:
            self.logger.error(f"Workflow streaming failed: {e}", exc_info=True)
            raise


# =============================================================================
# HELPER FUNCTIONS FOR UI INTEGRATION
# =============================================================================


def create_initial_state(user_input: str) -> ProposalGenerationState:
    """
    Create an initial state dictionary for workflow execution.

    This helper function is useful for the frontend to create the
    starting state structure.

    Args:
        user_input: The raw business problem description from the user

    Returns:
        Initial state dictionary with all required fields initialized

    Example:
        >>> state = create_initial_state("I need a CRM system")
        >>> orchestrator = ProposalOrchestrator(llm)
        >>> result = orchestrator.invoke(state)
    """
    from backend.state import FinalProposal, TechnicalSolution

    return {
        # Input fields
        "user_input": user_input,
        # Phase 1 fields (Agent 1)
        "actors": [],
        "system_inputs": [],
        "system_outputs": [],
        "clarification_questions": [],
        "assumptions": [],
        "problem_context": {},
        # HITL state
        "feedback_history": [],
        "iteration_count": 0,
        "ready_for_next_phase": False,
        "current_phase": "phase_1",
        "solution_feedback_history": [],
        # Phase 2 fields (Agent 2) - empty TechnicalSolution object
        "technical_solution": TechnicalSolution(),
        # Phase 3 fields (Agent 3) - empty FinalProposal object
        "final_proposal": FinalProposal(),
        # LangGraph messaging
        "messages": [],
    }


def should_request_feedback(state: ProposalGenerationState) -> bool:
    """
    Determine if the workflow is waiting for user feedback.

    This helper is useful for the frontend to know when to display
    feedback collection UI vs. showing results.

    Args:
        state: Current workflow state

    Returns:
        True if waiting for user feedback, False otherwise
    """
    has_questions = len(state.get("clarification_questions", [])) > 0
    is_ready = state.get("ready_for_next_phase", False)
    iteration = state.get("iteration_count", 0)
    max_iter = settings.max_feedback_iterations

    # Need feedback if: has questions, not ready, and under iteration limit
    return has_questions and not is_ready and iteration < max_iter


def add_user_feedback(state: ProposalGenerationState, feedback: str) -> ProposalGenerationState:
    """
    Add user feedback to the state and increment iteration count.

    This helper is used by the frontend to submit user feedback
    and trigger the next iteration of the problem definer agent.

    Args:
        state: Current workflow state
        feedback: User's feedback/answers to clarification questions

    Returns:
        Updated state with feedback added and iteration incremented

    Example:
        >>> state = orchestrator.invoke(initial_state)
        >>> if should_request_feedback(state):
        ...     feedback = get_user_feedback_from_ui(state['clarification_questions'])
        ...     state = add_user_feedback(state, feedback)
        ...     result = orchestrator.invoke(state)
    """
    # Add feedback to history
    feedback_history = state.get("feedback_history", [])
    feedback_history.append(feedback)

    # Increment iteration count
    iteration_count = state.get("iteration_count", 0) + 1

    # Reset ready flag to trigger another analysis
    state["feedback_history"] = feedback_history
    state["iteration_count"] = iteration_count
    state["ready_for_next_phase"] = False

    return state


# =============================================================================
# WORKFLOW CREATION FACTORY
# =============================================================================


def create_proposal_workflow(llm: BaseChatModel) -> ProposalOrchestrator:
    """
    Factory function to create a configured workflow orchestrator.

    This is the main entry point for creating the workflow. It encapsulates
    all the setup logic and provides a simple interface.

    Args:
        llm: The language model to use for all agents

    Returns:
        Configured ProposalOrchestrator instance

    Example:
        >>> from langchain_openai import ChatOpenAI
        >>>
        >>> llm = ChatOpenAI(model="gpt-5.4-mini", temperature=0.7)
        >>> workflow = create_proposal_workflow(llm)
        >>>
        >>> # Execute workflow
        >>> state = create_initial_state("I need an inventory system")
        >>> result = workflow.invoke(state)
    """
    orchestrator = ProposalOrchestrator(llm=llm)
    logging.info("Proposal workflow created and ready")
    return orchestrator
