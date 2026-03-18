"""
LangGraph State definition for the Technical Proposal Generator System.

This module defines the typed state that flows through the multi-agent workflow.
All agents communicate through state mutations - this is the single source of truth.
"""

from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import add_messages
from pydantic import BaseModel, Field


# =============================================================================
# Pydantic Models for Structured Data
# =============================================================================


class Actor(BaseModel):
    """
    Represents a stakeholder or actor in the system.

    Used by Agent 1 (Problem Definer) to catalog identified stakeholders.
    """

    name: str = Field(..., description="Name of the actor/stakeholder")
    role: str = Field(..., description="Role or position in the system")
    interests: list[str] = Field(
        default_factory=list,
        description="List of interests or concerns this actor has",
    )
    expectations: list[str] = Field(
        default_factory=list,
        description="List of expectations or requirements from the system",
    )


class TechnicalSolution(BaseModel):
    """
    Represents the technical solution designed by Agent 2 (Technical Solver).

    Will be populated in Phase 2.
    """

    architecture_summary: str = Field(
        default="",
        description="Brief 2-3 line summary of the proposed solution for chat display"
    )
    architecture_description: str = Field(
        default="", description="Detailed technical architecture description"
    )
    technical_risks: list[dict] = Field(
        default_factory=list,
        description="Identified technical and business risks with severity levels"
    )
    risk_mitigations: list[dict] = Field(
        default_factory=list, description="Concrete risk mitigation strategies"
    )
    mermaid_diagram: str = Field(default="", description="Mermaid architecture diagram code")
    solution_questions: list[str] = Field(
        default_factory=list, description="Technical clarification questions for HITL"
    )
    solution_assumptions: list[str] = Field(
        default_factory=list, description="Explicit technical assumptions made"
    )


class FinalProposal(BaseModel):
    """
    Represents the final Markdown proposal assembled by Agent 3 (Formatter).

    Will be populated in Phase 3.
    """

    markdown_content: str = Field(
        default="", description="Final Markdown proposal document"
    )


# =============================================================================
# LangGraph State Definition
# =============================================================================


class ProposalGenerationState(TypedDict):
    """
    Main state that flows through the LangGraph workflow.

    This TypedDict defines the contract between all agents and the UI.
    All agents read from this state and mutate it to pass information downstream.

    State Flow:
    - UI initializes with user_input
    - Agent 1 reads user_input, writes actors/inputs/outputs/questions
    - Agent 2 reads actors/inputs/outputs, writes technical_solution
    - Agent 3 reads all prior data, writes final_proposal
    - UI reads final_proposal and displays to user
    """

    # =========================================================================
    # INPUT FIELDS (Populated by UI or previous agents)
    # =========================================================================

    # Initial user input - the raw business problem description
    user_input: str

    # =========================================================================
    # PHASE 1: PROBLEM DEFINITION (Agent 1 - Problem Definer)
    # =========================================================================

    # Actors/stakeholders identified by Agent 1
    actors: list[Actor]

    # System inputs and outputs identified by Agent 1
    system_inputs: list[str]
    system_outputs: list[str]

    # Clarification questions for HITL validation (3-5 questions)
    clarification_questions: list[str]

    # Explicit assumptions made by Agent 1
    assumptions: list[str]

    # Structured problem context and analysis
    problem_context: dict[str, Any]

    # =========================================================================
    # HUMAN-IN-THE-LOOP (HITL) STATE
    # =========================================================================

    # History of user feedback across iterations
    feedback_history: list[str]

    # Current iteration count (starts at 0, increments each feedback cycle)
    iteration_count: int

    # Flag indicating if current phase is ready to proceed
    ready_for_next_phase: bool

    # Current phase of the workflow (for routing and UI display)
    current_phase: Literal["phase_1", "phase_2", "phase_3"]

    # History of user feedback for Phase 2 (solution refinement)
    solution_feedback_history: list[str]

    # =========================================================================
    # PHASE 2: TECHNICAL SOLUTION (Agent 2 - Technical Solver)
    # =========================================================================

    # Technical solution designed by Agent 2
    technical_solution: TechnicalSolution

    # =========================================================================
    # PHASE 3: FORMATTING (Agent 3 - Formatter)
    # =========================================================================

    # Final Markdown proposal assembled by Agent 3
    final_proposal: FinalProposal

    # =========================================================================
    # LANGGRAPH MESSAGING (Optional for chat-based interfaces)
    # =========================================================================

    # LangGraph message history (for chat-based interactions)
    messages: Annotated[list, add_messages]
