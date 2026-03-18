"""
Agent 1: Problem Definer

This agent is responsible for analyzing ambiguous business requirements and
structuring them into a clear problem definition. It identifies actors,
system inputs/outputs, and generates clarification questions using a
Human-in-the-Loop (HITL) approach.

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
from backend.state import Actor, ProposalGenerationState


class ProblemDefinerAgent:
    """
    Agent 1: Problem Definer - Analyzes and structures ambiguous business requirements.

    This agent acts as a senior consultant who translates business needs into
    technical context by identifying stakeholders, system boundaries, and
    asking clarifying questions when information is missing.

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
        Initialize the Problem Definer agent.

        Args:
            config: Application settings (defaults to global settings)
            prompt_path: Path to prompt template (defaults to config value)
            llm: Language model instance (optional, for dependency injection)
        """
        self.config = config
        self.prompt_path = prompt_path or config.problem_definer_prompt_path
        self.logger = get_agent_logger("problem_definer")
        self.llm = llm

        self.logger.info(f"Initialized Problem Definer agent with prompt: {self.prompt_path}")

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
        Analyze user input and identify actors, inputs, outputs, and gaps.

        This is the main entry point for Agent 1. It processes the user's input,
        identifies stakeholders and system boundaries, and generates clarification
        questions when information is missing or ambiguous.

        Args:
            state: Current LangGraph state containing user_input

        Returns:
            Updated state with actors, inputs, outputs, questions, and assumptions

        Workflow:
            1. Log the start of analysis
            2. Load prompt template
            3. Prepare context (user input + feedback history if iterating)
            4. Invoke LLM with prompt
            5. Parse JSON response
            6. Update state with results
            7. Log completion
        """
        log_state_transition(
            self.logger,
            from_state="idle",
            to_state="analyzing",
            context={"iteration": state.get("iteration_count", 0)},
        )

        user_input = state.get("user_input", "")
        iteration = state.get("iteration_count", 0)
        feedback_history = state.get("feedback_history", [])

        log_agent_thought(
            self.logger,
            "problem_definer",
            f"Analyzing user input (iteration {iteration}): '{user_input[:100]}...'",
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
            HumanMessage(content=f"User Input:\n{user_input}\n\nContext:\n{json.dumps(context, indent=2)}"),
        ]

        # Invoke LLM
        try:
            if self.llm is None:
                # This will be replaced by actual LLM injection in orchestrator
                self.logger.warning("No LLM provided, returning mock response")
                response = self._get_mock_response(user_input)
            else:
                response_message = self.llm.invoke(messages)
                response_text = response_message.content
                response = self._parse_llm_response(response_text)

            # MECANISMO DE SEGURIDAD D: Validar que la respuesta tenga la estructura correcta
            if not isinstance(response, dict):
                self.logger.error(f"LLM response is not a dictionary: {type(response)}")
                raise ValueError(f"LLM response must be a dictionary, got {type(response)}")

            # Validar campos obligatorios sean listas
            required_list_fields = ["actors", "clarification_questions", "assumptions", "system_inputs", "system_outputs"]
            for field in required_list_fields:
                if field not in response:
                    self.logger.error(f"Missing required field: {field}")
                    raise ValueError(f"LLM response missing required field: {field}")
                if not isinstance(response[field], list):
                    self.logger.error(f"Field '{field}' is not a list: {type(response[field])}")
                    raise ValueError(f"Field '{field}' must be a list, got {type(response[field])}")

            log_agent_thought(
                self.logger,
                "problem_definer",
                f"Identified {len(response.get('actors', []))} actors, "
                f"{len(response.get('clarification_questions', []))} questions, "
                f"{len(response.get('assumptions', []))} assumptions",
                thought_type="decision",
            )

            # Update state
            state["actors"] = [
                Actor(**actor) for actor in response.get("actors", [])
            ]
            state["system_inputs"] = response.get("system_inputs", [])
            state["system_outputs"] = response.get("system_outputs", [])
            state["clarification_questions"] = response.get("clarification_questions", [])
            state["assumptions"] = response.get("assumptions", [])
            state["problem_context"] = response.get("problem_context", {})

            # Determine if ready for next phase (no questions = sufficient info)
            has_questions = len(state["clarification_questions"]) > 0
            at_iteration_limit = iteration >= self.config.max_feedback_iterations
            state["ready_for_next_phase"] = not has_questions or at_iteration_limit

            if state["ready_for_next_phase"]:
                log_agent_thought(
                    self.logger,
                    "problem_definer",
                    "Sufficient information gathered, ready for next phase",
                    thought_type="decision",
                )
            else:
                log_agent_thought(
                    self.logger,
                    "problem_definer",
                    f"Waiting for user feedback ({len(state['clarification_questions'])} questions)",
                    thought_type="question",
                )

            log_state_transition(
                self.logger,
                from_state="analyzing",
                to_state="awaiting_feedback" if not state["ready_for_next_phase"] else "complete",
                context={"iteration": iteration, "has_questions": has_questions},
            )

            return state

        except Exception as e:
            self.logger.error(f"Error during analysis: {e}", exc_info=True)
            log_agent_thought(
                self.logger,
                "problem_definer",
                f"Analysis failed: {str(e)}",
                thought_type="error",
            )
            raise

    def _prepare_context(self, state: ProposalGenerationState) -> dict[str, Any]:
        """
        Prepare context information for the LLM prompt.

        Args:
            state: Current LangGraph state

        Returns:
            Context dictionary with feedback history and previous assumptions
        """
        context = {
            "iteration": state.get("iteration_count", 0),
            "feedback_history": state.get("feedback_history", []),
            "previous_assumptions": state.get("assumptions", []),
        }

        if context["feedback_history"]:
            log_agent_thought(
                self.logger,
                "problem_definer",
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
        You are a senior technical consultant. Analyze the user's input and identify:
        1. Actors/stakeholders
        2. System inputs
        3. System outputs
        4. Clarification questions (3-5 max)
        5. Assumptions made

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
            "actors": [
                {
                    "name": "User",
                    "role": "Primary stakeholder",
                    "interests": ["System functionality", "Ease of use"],
                    "expectations": ["Reliable performance", "Clear output"],
                }
            ],
            "system_inputs": [user_input],
            "system_outputs": ["Analysis results", "Recommendations"],
            "clarification_questions": [
                "What are your main success criteria for this system?",
                "Who are the primary users or stakeholders?",
                "Are there any technical constraints or preferences?",
            ],
            "assumptions": [
                "Assuming standard web-based delivery",
                "Assuming single-user workflow unless specified",
            ],
            "problem_context": {
                "problem_summary": user_input,
                "business_objective": "To be determined based on clarification",
                "scope_boundaries": {
                    "in_scope": [],
                    "out_of_scope": [],
                    "unclear": ["Most details need clarification"],
                },
            },
        }


# =============================================================================
# HELPER FUNCTIONS FOR LANGGRAPH INTEGRATION
# =============================================================================


def create_problem_definer_node(llm: BaseChatModel) -> callable:
    """
    Create a LangGraph node function for the Problem Definer agent.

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
        >>> graph.add_node("problem_definer", create_problem_definer_node(llm))
    """
    agent = ProblemDefinerAgent(llm=llm)

    def problem_definer_node(state: ProposalGenerationState) -> ProposalGenerationState:
        """LangGraph node function for Problem Definer agent."""
        return agent.analyze(state)

    return problem_definer_node
