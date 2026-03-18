"""
Agent 3: Formatter

This agent is responsible for assembling the final Markdown proposal document
by combining all structured outputs from Agents 1 and 2 into a professional,
well-formatted technical proposal.

Agent Type: DETERMINISTIC (no HITL, no iteration, no questions)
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
from backend.state import FinalProposal, ProposalGenerationState


class FormatterAgent:
    """
    Agent 3: Formatter - Assembles final Markdown proposal document.

    This agent acts as a senior technical writer who combines structured data
    from previous agents into a coherent, professional proposal document.
    It is deterministic - no user interaction, no iteration, just assembly.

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
        Initialize the Formatter agent.

        Args:
            config: Application settings (defaults to global settings)
            prompt_path: Path to prompt template (defaults to config value)
            llm: Language model instance (optional, for dependency injection)
        """
        self.config = config
        self.prompt_path = prompt_path or config.formatter_prompt_path
        self.logger = get_agent_logger("formatter")
        self.llm = llm

        self.logger.info(f"Initialized Formatter agent with prompt: {self.prompt_path}")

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
        Assemble final Markdown proposal from all prior agent outputs.

        This is the main entry point for Agent 3. It processes all structured
        data from Agents 1 and 2, combines it into a professional Markdown document,
        and updates the state with the final proposal.

        Args:
            state: Current LangGraph state with outputs from Agents 1 and 2

        Returns:
            Updated state with final_proposal containing complete Markdown document

        Workflow:
            1. Validate that prior phases have completed
            2. Log the start of formatting
            3. Load prompt template
            4. Prepare context (all prior agent outputs)
            5. Invoke LLM with prompt
            6. Parse Markdown response
            7. Update state with final proposal
            8. Log completion
        """
        log_state_transition(
            self.logger,
            from_state="idle",
            to_state="formatting",
            context={"phase": "3"},
        )

        # Validate that Agent 1 has completed
        problem_context = state.get("problem_context", {})
        actors = state.get("actors", [])
        if not problem_context or not actors:
            self.logger.error("No problem_context or actors found - Agent 1 may not have completed")
            raise ValueError("Cannot format proposal without problem context from Agent 1")

        # Validate that Agent 2 has completed
        technical_solution = state.get("technical_solution")
        if not technical_solution or not technical_solution.architecture_description:
            self.logger.error("No technical_solution found - Agent 2 may not have completed")
            raise ValueError("Cannot format proposal without technical solution from Agent 2")

        log_agent_thought(
            self.logger,
            "formatter",
            f"Assembling final proposal with {len(actors)} actors and technical solution",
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

        self.logger.debug(f"Context prepared with {len(context.get('actors', []))} actors")
        self.logger.debug(f"Technical solution exists: {context.get('technical_solution') is not None}")
        if context.get('technical_solution'):
            self.logger.debug(f"Architecture summary length: {len(context.get('technical_solution', {}).get('architecture_summary', ''))}")

        # Construct messages
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Proposal Data:\n{json.dumps(context, indent=2, ensure_ascii=False)}"),
        ]

        # Invoke LLM
        try:
            if self.llm is None:
                # This will be replaced by actual LLM injection in orchestrator
                self.logger.warning("No LLM provided, returning mock response")
                markdown_content = self._get_mock_response(state.get("user_input", ""))
            else:
                self.logger.debug(f"Invoking LLM with {len(messages)} messages")
                self.logger.debug(f"System message length: {len(messages[0].content)} chars")
                self.logger.debug(f"Human message length: {len(messages[1].content)} chars")

                response_message = self.llm.invoke(messages)

                self.logger.debug(f"LLM response type: {type(response_message)}")
                self.logger.debug(f"LLM response content type: {type(response_message.content)}")
                self.logger.debug(f"LLM response content length: {len(response_message.content) if hasattr(response_message.content, '__len__') else 'N/A'}")
                self.logger.debug(f"LLM raw response: {str(response_message.content)[:500]}...")

                markdown_content = self._parse_llm_response(response_message.content)

            log_agent_thought(
                self.logger,
                "formatter",
                f"Generated final proposal ({len(markdown_content)} characters)",
                thought_type="decision",
            )

            # Create FinalProposal object
            final_proposal = FinalProposal(markdown_content=markdown_content)

            # Update state
            state["final_proposal"] = final_proposal
            state["current_phase"] = "phase_3"
            state["ready_for_next_phase"] = True  # Phase 3 is always final

            log_state_transition(
                self.logger,
                from_state="formatting",
                to_state="complete",
                context={"markdown_length": len(markdown_content)},
            )

            return state

        except Exception as e:
            self.logger.error(f"Error during formatting: {e}", exc_info=True)
            log_agent_thought(
                self.logger,
                "formatter",
                f"Formatting failed: {str(e)}",
                thought_type="error",
            )
            raise

    def _prepare_context(self, state: ProposalGenerationState) -> dict[str, Any]:
        """
        Prepare context information for the LLM prompt.

        Args:
            state: Current LangGraph state

        Returns:
            Context dictionary with all prior agent outputs
        """
        context = {
            "user_input": state.get("user_input", ""),
            "actors": [
                {
                    "name": actor.name,
                    "role": actor.role,
                    "interests": actor.interests,
                    "expectations": actor.expectations,
                }
                for actor in state.get("actors", [])
            ],
            "system_inputs": state.get("system_inputs", []),
            "system_outputs": state.get("system_outputs", []),
            "assumptions": state.get("assumptions", []),
            "problem_context": state.get("problem_context", {}),
            "technical_solution": {
                "architecture_summary": state.get("technical_solution").architecture_summary,
                "architecture_description": state.get("technical_solution").architecture_description,
                "technical_risks": state.get("technical_solution").technical_risks,
                "risk_mitigations": state.get("technical_solution").risk_mitigations,
                "mermaid_diagram": state.get("technical_solution").mermaid_diagram,
            } if state.get("technical_solution") else {},
        }

        # Calculate number of risks safely (handle case where technical_solution might be empty)
        num_risks = len(context.get('technical_solution', {}).get('technical_risks', []))

        log_agent_thought(
            self.logger,
            "formatter",
            f"Prepared context with {len(context['actors'])} actors, "
            f"{num_risks} risks",
            thought_type="reasoning",
        )

        return context

    def _parse_llm_response(self, response_text: str) -> str:
        """
        Parse LLM response and extract Markdown content.

        Args:
            response_text: Raw LLM response text

        Returns:
            Cleaned Markdown content
        """
        self.logger.debug(f"Parsing LLM response (length: {len(response_text) if response_text else 0})")

        if not response_text:
            self.logger.error("LLM returned empty response!")
            return ""

        # Try to extract Markdown from code blocks (in case LLM wraps it)
        import re

        # Look for ```markdown ... ``` or ``` ... ```
        markdown_match = re.search(r"```(?:markdown)?\s*(.*?)\s*```", response_text, re.DOTALL)
        if markdown_match:
            content = markdown_match.group(1).strip()
            self.logger.debug(f"Extracted Markdown from code block: {len(content)} chars")
            return content

        # If no code blocks, return the whole response
        self.logger.debug(f"Returning raw LLM response as Markdown: {len(response_text.strip())} chars")
        return response_text.strip()

    def _get_fallback_prompt(self) -> str:
        """
        Get a minimal fallback prompt if the prompt file is not found.

        Returns:
            Basic prompt string
        """
        return """
        You are a senior technical writer. Assemble the provided data into a professional
        Markdown technical proposal with the following sections:
        1. Title and Context
        2. Stakeholder Analysis
        3. Problem Definition and System Boundaries
        4. Technical Solution and Architecture
        5. Risk Analysis
        6. Architecture Diagram (Mermaid)
        7. Recommendations

        Return ONLY the Markdown document, no explanations.
        """

    def _get_mock_response(self, user_input: str) -> str:
        """
        Generate a mock response for testing when no LLM is available.

        Args:
            user_input: The user's input string

        Returns:
            Mock Markdown document
        """
        return f"""# Technical Proposal

## 1. Context and Problem Statement

**User Request:** {user_input[:200]}...

This proposal addresses the technical requirements and architecture needed to implement the requested system.

## 2. Stakeholder Analysis

### Key Actors

| Actor | Role | Interests | Expectations |
|-------|------|-----------|--------------|
| User | Primary Stakeholder | System functionality, ease of use | Reliable performance |

## 3. Problem Definition

### System Inputs
- User input and commands
- Configuration parameters

### System Outputs
- Analysis results and recommendations
- System status updates

### Assumptions
- Standard web-based delivery
- Single-user workflow unless specified

## 4. Technical Solution

### Architecture Overview

The system follows a modular architecture designed for scalability and maintainability.

### Technical Design

The solution implements a 3-tier architecture with clear separation of concerns between presentation, business logic, and data layers.

## 5. Risk Analysis

| Risk | Severity | Category | Mitigation |
|------|----------|----------|------------|
| Performance bottlenecks | Media | Technological | Implement caching and connection pooling |
| Data loss | Alta | Operational | Set up automated backups |
| Security vulnerabilities | Alta | Security | Use JWT tokens with HTTPS |

## 6. Architecture Diagram

```mermaid
graph TD
    A[User] -->|HTTPS| B[API Server]
    B --> C[(Database)]
    B --> D[(Cache)]
```

## 7. Recommendations

1. Implement the solution in phases
2. Prioritize security measures
3. Establish monitoring and alerting

---
*Generated by Multi-Agent Technical Proposal Generator*
"""


# =============================================================================
# HELPER FUNCTIONS FOR LANGGRAPH INTEGRATION
# =============================================================================


def create_formatter_node(llm: BaseChatModel) -> callable:
    """
    Create a LangGraph node function for the Formatter agent.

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
        >>> graph.add_node("formatter", create_formatter_node(llm))
    """
    agent = FormatterAgent(llm=llm)

    def formatter_node(state: ProposalGenerationState) -> ProposalGenerationState:
        """LangGraph node function for Formatter agent."""
        return agent.analyze(state)

    return formatter_node
