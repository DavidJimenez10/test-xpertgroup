"""
Agent 2: Technical Solver

This agent is responsible for designing technical solutions based on the
structured problem definition from Agent 1. It generates architecture designs,
identifies risks, proposes mitigations, and creates Mermaid diagrams using a
Human-in-the-Loop (HITL) approach for refinement.

Agent Type: REFLEXIVE (autonomous reasoning, iteration, user consultation)
"""

import json
import logging
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from backend.config import settings
from backend.logs_config import (
    get_agent_logger,
    log_agent_thought,
    log_state_transition,
)
from backend.state import ProposalGenerationState, TechnicalSolution


class TechnicalSolverAgent:
    """
    Agent 2: Technical Solver - Designs technical solutions and architecture.

    This agent acts as a senior software architect who translates business
    requirements into technical designs, identifies risks, and proposes
    mitigation strategies.

    Attributes:
        config: Application settings
        prompt_path: Path to the prompt template file
        logger: Agent-specific logger instance
        llm: Language model instance (injected for testing/flexibility)
    """

    def __init__(
        self,
        config: settings = settings,
        prompt_path: Path | None = None,
        llm: BaseChatModel | None = None,
    ):
        """
        Initialize the Technical Solver agent.

        Args:
            config: Application settings (defaults to global settings)
            prompt_path: Path to prompt template (defaults to config value)
            llm: Language model instance (optional, for dependency injection)
        """
        self.config = config
        self.prompt_path = prompt_path or config.technical_solver_prompt_path
        self.logger = get_agent_logger("technical_solver")
        self.llm = llm

        self.logger.info(f"Initialized Technical Solver agent with prompt: {self.prompt_path}")

    def load_prompt(self) -> str:
        """
        Load the prompt template from disk.

        Returns:
            The prompt template as a string

        Raises:
            FileNotFoundError: If the prompt file doesn't exist
            IOError: If there's an error reading the file
        """
        try:
            with open(self.prompt_path, "r", encoding="utf-8") as f:
                prompt = f.read()
            self.logger.debug(f"Loaded prompt template from {self.prompt_path}")
            return prompt
        except FileNotFoundError:
            self.logger.error(f"Prompt file not found: {self.prompt_path}")
            raise
        except IOError as e:
            self.logger.error(f"Error reading prompt file: {e}")
            raise

    def analyze(self, state: ProposalGenerationState) -> ProposalGenerationState:
        """
        Design technical solution based on problem definition from Agent 1.

        This is the main entry point for Agent 2. It processes the structured
        problem context, designs an architecture, identifies risks, and
        generates clarification questions when information is missing.

        Args:
            state: Current LangGraph state with problem context from Agent 1

        Returns:
            Updated state with technical_solution, solution_questions, and assumptions

        Workflow:
            1. Validate that problem context exists from Agent 1
            2. Log the start of analysis
            3. Load prompt template
            4. Prepare context (problem definition + feedback history if iterating)
            5. Invoke LLM with prompt
            6. Parse JSON response
            7. Update state with results
            8. Log completion
        """
        log_state_transition(
            self.logger,
            from_state="idle",
            to_state="designing",
            context={"iteration": state.get("iteration_count", 0)},
        )

        # Validate that Agent 1 has completed
        problem_context = state.get("problem_context", {})
        if not problem_context:
            self.logger.error("No problem_context found - Agent 1 may not have completed")
            raise ValueError("Cannot design solution without problem context from Agent 1")

        iteration = state.get("iteration_count", 0)
        feedback_history = state.get("solution_feedback_history", [])

        log_agent_thought(
            self.logger,
            "technical_solver",
            f"Designing technical solution (iteration {iteration})",
            thought_type="reasoning",
        )

        # Load prompt template
        try:
            system_prompt = self.load_prompt()
        except FileNotFoundError:
            # Fallback to basic prompt if file not found
            self.logger.warning("Prompt file not found, using fallback prompt")
            system_prompt = self._get_fallback_prompt()

        # Prepare context for LLM
        context = self._prepare_context(state)

        # Construct messages
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Problem Context:\n{json.dumps(context, indent=2)}"),
        ]

        # Invoke LLM
        try:
            if self.llm is None:
                # This will be replaced by actual LLM injection in orchestrator
                self.logger.warning("No LLM provided, returning mock response")
                response = self._get_mock_response(state.get("user_input", ""))
            else:
                response_message = self.llm.invoke(messages)
                response_text = response_message.content
                response = self._parse_llm_response(response_text)

            # MECANISMO DE SEGURIDAD D: Validar que la respuesta tenga la estructura correcta
            if not isinstance(response, dict):
                self.logger.error(f"LLM response is not a dictionary: {type(response)}")
                raise ValueError(f"LLM response must be a dictionary, got {type(response)}")

            # Validar campos obligatorios
            required_fields = [
                "architecture_summary",
                "architecture_description",
                "technical_risks",
                "risk_mitigations",
                "mermaid_diagram",
                "solution_questions",
                "solution_assumptions",
            ]
            for field in required_fields:
                if field not in response:
                    self.logger.error(f"Missing required field: {field}")
                    raise ValueError(f"LLM response missing required field: {field}")

            # Validar que campos de lista sean listas
            list_fields = ["technical_risks", "risk_mitigations", "solution_questions", "solution_assumptions"]
            for field in list_fields:
                if not isinstance(response[field], list):
                    self.logger.error(f"Field '{field}' is not a list: {type(response[field])}")
                    raise ValueError(f"Field '{field}' must be a list, got {type(response[field])}")

            log_agent_thought(
                self.logger,
                "technical_solver",
                f"Designed solution with {len(response.get('technical_risks', []))} risks, "
                f"{len(response.get('risk_mitigations', []))} mitigations, "
                f"{len(response.get('solution_questions', []))} questions",
                thought_type="decision",
            )

            # Create TechnicalSolution object
            technical_solution = TechnicalSolution(
                architecture_summary=response.get("architecture_summary", ""),
                architecture_description=response.get("architecture_description", ""),
                technical_risks=response.get("technical_risks", []),
                risk_mitigations=response.get("risk_mitigations", []),
                mermaid_diagram=response.get("mermaid_diagram", ""),
                solution_questions=response.get("solution_questions", []),
                solution_assumptions=response.get("solution_assumptions", []),
            )

            # Update state
            state["technical_solution"] = technical_solution

            # Determine if ready for next phase (no questions = sufficient info, or at limit)
            has_questions = len(technical_solution.solution_questions) > 0
            at_iteration_limit = iteration >= self.config.max_feedback_iterations
            state["ready_for_next_phase"] = not has_questions or at_iteration_limit

            # Update current_phase
            if not state["ready_for_next_phase"]:
                state["current_phase"] = "phase_2"  # Still in Phase 2
            else:
                # Phase 2 complete, ready for Phase 3 (when implemented)
                state["current_phase"] = "phase_2"  # Stay at phase_2 until Agent 3 exists

            if state["ready_for_next_phase"]:
                log_agent_thought(
                    self.logger,
                    "technical_solver",
                    "Technical solution approved, ready for next phase",
                    thought_type="decision",
                )
            else:
                log_agent_thought(
                    self.logger,
                    "technical_solver",
                    f"Waiting for user feedback on solution ({len(technical_solution.solution_questions)} questions)",
                    thought_type="question",
                )

            log_state_transition(
                self.logger,
                from_state="designing",
                to_state="awaiting_feedback" if not state["ready_for_next_phase"] else "complete",
                context={"iteration": iteration, "has_questions": has_questions},
            )

            return state

        except Exception as e:
            self.logger.error(f"Error during solution design: {e}", exc_info=True)
            log_agent_thought(
                self.logger,
                "technical_solver",
                f"Solution design failed: {str(e)}",
                thought_type="error",
            )
            raise

    def _prepare_context(self, state: ProposalGenerationState) -> dict[str, Any]:
        """
        Prepare context information for the LLM prompt.

        Args:
            state: Current LangGraph state

        Returns:
            Context dictionary with problem definition and feedback history
        """
        context = {
            "problem_context": state.get("problem_context", {}),
            "actors": [
                {"name": actor.name, "role": actor.role, "interests": actor.interests, "expectations": actor.expectations}
                for actor in state.get("actors", [])
            ],
            "system_inputs": state.get("system_inputs", []),
            "system_outputs": state.get("system_outputs", []),
            "assumptions": state.get("assumptions", []),
            "iteration": state.get("iteration_count", 0),
            "feedback_history": state.get("solution_feedback_history", []),
        }

        if context["feedback_history"]:
            log_agent_thought(
                self.logger,
                "technical_solver",
                f"Incorporating {len(context['feedback_history'])} previous feedback entries",
                thought_type="reasoning",
            )

        return context

    def _parse_llm_response(self, response_text: str) -> dict[str, Any]:
        """
        Parse LLM response and extract JSON.

        Args:
            response_text: Raw LLM response text

        Returns:
            Parsed JSON dictionary

        Raises:
            json.JSONDecodeError: If response is not valid JSON
            ValueError: If JSON structure is invalid
        """
        # Try to extract JSON from response (in case there's extra text)
        try:
            # First, try parsing the whole response
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            import re

            # Look for ```json ... ``` or ``` ... ```
            json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))

            # Look for raw JSON objects
            json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))

            # If all else fails, raise error
            self.logger.error(f"Could not extract JSON from LLM response: {response_text[:500]}")
            raise ValueError(f"LLM response is not valid JSON: {response_text[:200]}...")

    def _get_fallback_prompt(self) -> str:
        """
        Get a minimal fallback prompt if the prompt file is not found.

        Returns:
            Basic prompt string
        """
        return """
        You are a senior software architect. Design a technical solution based on the problem context.
        Provide:
        1. Architecture overview
        2. Technical risks with severity levels
        3. Risk mitigation strategies
        4. Simple Mermaid diagram
        5. 3-5 clarification questions

        Return your response as valid JSON.
        """

    def _get_mock_response(self, user_input: str) -> dict[str, Any]:
        """
        Generate a mock response for testing when no LLM is available.

        Args:
            user_input: The user's input string

        Returns:
            Mock response dictionary
        """
        return {
            "architecture_summary": "3-tier web application with REST API, PostgreSQL database, and React frontend.",
            "architecture_description": "The system follows a classic 3-tier architecture:\n\n**Frontend Layer**: React SPA for user interaction.\n\n**API Layer**: REST API handling business logic and data access.\n\n**Data Layer**: PostgreSQL for structured data storage.\n\n**Deployment**: Docker containers with cloud hosting.",
            "technical_risks": [
                {"risk": "Performance bottlenecks with high concurrent users", "severity": "media", "category": "tecnológico"},
                {"risk": "Data loss without proper backup strategy", "severity": "alta", "category": "operacional"},
                {"risk": "Security vulnerabilities in authentication", "severity": "alta", "category": "seguridad"},
            ],
            "risk_mitigations": [
                {"mitigation": "Implement Redis caching and database connection pooling", "addresses": "Performance bottlenecks"},
                {"mitigation": "Set up automated database backups with retention policy", "addresses": "Data loss risk"},
                {"mitigation": "Use JWT tokens with refresh token rotation and HTTPS only", "addresses": "Security vulnerabilities"},
            ],
            "mermaid_diagram": "graph TD; A[User Browser] -->|HTTPS| B[API Server]; B --> C[(PostgreSQL)]; B --> D[(Redis)]",
            "solution_questions": [
                "What is your expected concurrent user load? (affects scaling strategy)",
                "Do you need real-time features like WebSocket connections?",
                "Are there specific compliance requirements (GDPR, PCI-DSS)?",
                "What is your team's technology expertise and preference?",
            ],
            "solution_assumptions": [
                "Assuming RESTful API architecture is acceptable (no real-time requirements specified)",
                "Assuming PostgreSQL for relational data based on structured data needs",
                "Assuming cloud deployment for scalability (no on-premise constraint mentioned)",
            ],
        }


# =============================================================================
# HELPER FUNCTIONS FOR LANGGRAPH INTEGRATION
# =============================================================================


def create_technical_solver_node(llm: BaseChatModel) -> callable:
    """
    Create a LangGraph node function for the Technical Solver agent.

    This function is designed to be used directly in the LangGraph StateGraph.

    Args:
        llm: The language model to use for this agent

    Returns:
        A function that takes state and returns updated state

    Example:
        >>> from langgraph.graph import StateGraph
        >>> from backend.state import ProposalGenerationState
        >>>
        >>> graph = StateGraph(ProposalGenerationState)
        >>> graph.add_node("technical_solver", create_technical_solver_node(llm))
    """
    agent = TechnicalSolverAgent(llm=llm)

    def technical_solver_node(state: ProposalGenerationState) -> ProposalGenerationState:
        """LangGraph node function for Technical Solver agent."""
        return agent.analyze(state)

    return technical_solver_node
