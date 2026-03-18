---
name: langgraph-agent-tester
description: Generates structured testing strategies and pytest code for LangGraph multi-agent systems, enforcing state persistence, Pydantic contract validation, and lightweight binary LLM-as-a-Judge evaluations. Use this skill whenever the user says 'write tests for my LangGraph agent', 'test this human-in-the-loop flow', 'create contract tests for my LangGraph nodes', 'generate an LLM judge for this agent', or 'test state persistence for this graph'. Also activate when the user uploads LangGraph code and asks for testing. Do NOT use this skill for general Python unit testing, frontend UI testing, or simple LangChain chains without cyclic graphs.
---

This skill creates robust, state-aware test suites for LangGraph multi-agent workflows. It shifts testing away from linear paradigms towards stateful, cyclic, and non-deterministic flow testing, specifically targeting Human-in-the-loop (HITL) architectures, while keeping evaluation overhead strictly minimized.

## Workflow

1. Read the provided LangGraph architecture or user request to identify state schemas (`TypedDict` or `Pydantic`), nodes, edges, and `interrupt` points.
2. Generate **State Persistence Tests** using LangGraph's `checkpointer` to simulate pausing the graph, manually updating the state via user input, and resuming execution.
3. Generate **Contract Tests** that isolate specific nodes and validate their structural output against strict Pydantic schemas (ignoring non-deterministic text).
4. Generate a **Constrained LLM-as-a-Judge Evaluation** using a "Golden Dataset" approach. To avoid testing overhead, configure the Judge to use a fast, lightweight model (e.g., `gpt-5.4-minio-mini`, `claude-3-haiku`) with a strict **binary output (True/False or 1/0)** for each specific domain (e.g., Coherence, Markdown Formatting, Consultant Tone). Do NOT use complex grading scales.
5. Output the complete test suite following the exact structure defined in the Output Format section.

## Output Format

Structure your response exactly like this:
- **## 1. Test Architecture Plan:** A bulleted list of the identified nodes, state schemas, and interrupt points to be tested.
- **## 2. State & Interrupt Tests:** `pytest` code implementing `graph.get_state(config)` and `graph.update_state(config, values)`.
- **## 3. Node Contract Tests:** `pytest` code isolating nodes and asserting Pydantic schema compliance.
- **## 4. Binary LLM-as-a-Judge Evaluation:** Python code setting up a lightweight Judge LLM prompt with structured output (Pydantic) to evaluate the agent's final output using strict boolean/binary flags for each domain to minimize overhead.

## Edge Cases

- **Missing State Schema:** If the user provides a LangGraph flow without a defined state schema, define a strict `TypedDict` or `Pydantic` schema yourself before generating the tests.
- **Requests for Exact Text Matching:** If the user asks to use `assert agent_output == "exact string"`, refuse this approach. Explain that agent outputs are non-deterministic and immediately implement the binary LLM-as-a-Judge methodology instead.
- **Missing Checkpointer:** If the user wants to test a Human-in-the-loop flow but their code lacks a `MemorySaver` or checkpointer, inject a `MemorySaver` into the test setup automatically.

## Examples

### Example 1: Human-in-the-Loop Testing (Happy Path)
**Input:**
"Write a test for my LangGraph flow. Agent 1 identifies actors, then the graph interrupts for human feedback, and Agent 2 updates the risk analysis based on the feedback."

**Expected Output:**
## 1. Test Architecture Plan
*   **State:** Requires a schema with `actors` and `risk_analysis`.
*   **Interrupt:** Between Agent 1 and Agent 2.
*   **Focus:** Ensure state persists after human intervention.

## 2. State & Interrupt Tests
```python
import pytest
from langgraph.checkpoint.memory import MemorySaver

def test_human_in_the_loop_persistence(graph_app):
    config = {"configurable": {"thread_id": "test_1"}}
    
    # Run until interrupt
    graph_app.invoke({"input": "Analyze risks"}, config)
    state = graph_app.get_state(config)
    
    assert state.next == ("human_feedback_node",)
    assert "actors" in state.values
    
    # Simulate Human Input
    graph_app.update_state(config, {"human_feedback": "Add Hacker actor"})
    
    # Resume Graph
    final_state = graph_app.invoke(None, config)
    assert "Hacker" in final_state["risk_analysis"]
```
*(Proceeds to generate Sections 3 and 4 as defined in Output Format)*

### Example 2: Deterministic Testing on Non-Deterministic Output (Edge Case)
**Input:**
"I need a test to assert that Agent 3's final markdown proposal is exactly 'Proposal: We recommend X'."

**Expected Output:**
Because Agent 3 relies on a Large Language Model, its output is non-deterministic. Traditional strict string assertions (`assert output == "..."`) will cause flaky tests. Instead, we must use a lightweight LLM-as-a-Judge with strict binary constraints to evaluate the output without adding overhead to the test suite.

## 1. Test Architecture Plan
*   **Focus:** Evaluate subjective Consultant Tone and Markdown structure using a constrained binary LLM evaluator.

## 4. Binary LLM-as-a-Judge Evaluation
```python
import pytest
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate

# 1. Define strict binary constraints to minimize overhead
class EvaluationResult(BaseModel):
    has_valid_mermaid: bool = Field(description="True if the text contains a correctly formatted Mermaid diagram block")
    maintains_consultant_tone: bool = Field(description="True if the tone is strictly professional, objective, and consultant-like")
    addresses_all_actors: bool = Field(description="True if the proposal addresses the user's specified actors")

def test_proposal_quality_and_structure(golden_dataset_input, graph_app):
    # Get main agent output
    agent_output = graph_app.invoke({"input": golden_dataset_input})["final_proposal"]
    
    # Set up a fast, low-overhead Judge (e.g., 4o-mini, temperature=0)
    judge_llm = ChatOpenAI(model="gpt-5.4-minio-mini", temperature=0).with_structured_output(EvaluationResult)
    
    prompt = PromptTemplate.from_template(
        "Evaluate the following proposal against strict binary criteria.\n\n"
        "Proposal:\n{proposal}\n"
    )
    
    # Execute binary evaluation
    eval_result = judge_llm.invoke(prompt.format(proposal=agent_output))
    
    # Assert on binary domains
    assert eval_result.has_valid_mermaid is True, "Failed: Missing or invalid Mermaid diagram."
    assert eval_result.maintains_consultant_tone is True, "Failed: Tone is not professional/consultant-like."
    assert eval_result.addresses_all_actors is True, "Failed: Did not address all identified actors."
```