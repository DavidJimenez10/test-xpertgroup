# Prompt Version Changelog

This document tracks all changes to prompt templates across versions.

## Format
- Version: `vX.Y.Z` (following semantic versioning)
- Date: YYYY-MM-DD
- Description: Summary of changes
- Breaking Changes: Major changes that affect agent behavior

---

## v1.0.0 - 2026-03-17

### Problem Definer Prompt (`problem_definer_prompt.txt`)

**Status**: ✅ Initial Version

**Description**:
- Initial prompt template for Agent 1 (Problem Definer)
- Comprehensive instructions for analyzing ambiguous business requirements
- Structured JSON output format for actors, inputs, outputs, questions, and assumptions
- HITL (Human-in-the-Loop) guidance with iteration behavior
- Clarification strategy (3-5 questions max)
- Assumption guidelines (explicit and justified)
- Two detailed few-shot examples (inventory system, customer feedback portal)

**Key Features**:
- Role definition as senior technical consultant
- Clear task breakdown (actors, inputs, outputs, ambiguities, assumptions)
- JSON output schema with nested structures
- Quality criteria for questions (specific, actionable, non-yes/no)
- Best/worst assumption examples
- Iteration handling with acknowledgment and refinement
- Scope boundary identification (in_scope, out_of_scope, unclear)

**Expected Behavior**:
- Identifies 2-5 actors per problem
- Generates 3-5 clarification questions
- Makes 2-4 explicit assumptions
- Structures problem context with summary, objectives, and boundaries
- Adapts to feedback in subsequent iterations

**Known Limitations**:
- Assumes JSON output (may fail if LLM adds conversational text)
- No support for multi-round refinement within single iteration
- Fixed question limit (3-5) regardless of problem complexity

**Future Improvements**:
- Add more few-shot examples for different domains
- Include examples of handling vague vs. detailed inputs
- Add guidance on when to stop asking questions

---

## Version History Summary

| Version | Date | Agent | Changes |
|---------|------|-------|---------|
| v1.0.0 | 2026-03-17 | Problem Definer | Initial version with comprehensive HITL prompt |

---

## Breaking Changes Notice

No breaking changes yet. This is the first version of the prompt system.

---

## Migration Guide

No migrations needed. This is version 1.0.0.
