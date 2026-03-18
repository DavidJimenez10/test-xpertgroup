"""
Simple test script to verify Agent 3 (Formatter) works correctly.

This test simulates the complete flow: Agent 1 -> Agent 2 -> Agent 3
and verifies that the final Markdown proposal is generated.
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.agents.formatter import FormatterAgent
from backend.state import Actor, FinalProposal, ProposalGenerationState, TechnicalSolution


def test_formatter_basic():
    """Test that the formatter agent can assemble a basic proposal."""

    print("=" * 60)
    print("TEST: Agent 3 (Formatter) - Basic Functionality")
    print("=" * 60)

    # Create a mock state with all required data from Agents 1 and 2
    test_state = {
        "user_input": "I need an inventory management system for my retail stores",
        "actors": [
            Actor(
                name="Store Manager",
                role="Primary User",
                interests=["Real-time inventory visibility", "Easy stock updates"],
                expectations=["Mobile-friendly interface", "Quick alerts for low stock"]
            ),
            Actor(
                name="Warehouse Staff",
                role="Inventory Handlers",
                interests=["Bulk update capabilities", "Barcode scanning"],
                expectations=["Simple data entry", "Error prevention"]
            )
        ],
        "system_inputs": [
            "Product information (SKU, name, description)",
            "Stock quantities",
            "Supplier details"
        ],
        "system_outputs": [
            "Real-time inventory reports",
            "Low stock alerts",
            "Purchase order recommendations"
        ],
        "assumptions": [
            "Assuming cloud-based deployment for accessibility",
            "Assuming barcode scanner integration capability",
            "Assuming multi-store support with centralized database"
        ],
        "problem_context": {
            "problem_summary": "Retail business needs centralized inventory management across multiple store locations",
            "business_objective": "Reduce stockouts, improve inventory accuracy, and streamline reordering process",
            "scope_boundaries": {
                "in_scope": ["Multi-store inventory tracking", "Real-time updates", "Alerting system"],
                "out_of_scope": ["Point of sale integration", "Financial reporting", "Employee management"],
                "unclear": ["Integration with existing ERP systems", "Specific barcode hardware requirements"]
            }
        },
        "technical_solution": TechnicalSolution(
            architecture_summary="Cloud-based 3-tier architecture with web API, PostgreSQL database, and React frontend for cross-platform accessibility.",
            architecture_description="""**Architecture Overview:**

The system implements a classic 3-tier web architecture:

1. **Frontend Layer**: React-based web application with responsive design for desktop and mobile access. Includes PWA capabilities for offline functionality.

2. **API Layer**: RESTful API built with FastAPI/Python, handling business logic, authentication, and data validation. Implements WebSocket support for real-time inventory updates.

3. **Data Layer**: PostgreSQL RDBMS for structured data storage with optimized indexing for high-volume queries. Redis caching layer for frequently accessed inventory data.

**Technology Stack:**
- Frontend: React, TypeScript, Tailwind CSS
- Backend: Python FastAPI, SQLAlchemy ORM
- Database: PostgreSQL 15, Redis Cache
- Deployment: Docker containers, AWS ECS

**Key Features:**
- Real-time inventory synchronization across stores
- Barcode scanner integration via WebUSB
- Automated reorder point calculations
- Multi-tenant architecture for data isolation""",
            technical_risks=[
                {"risk": "Concurrent inventory updates causing data inconsistency", "severity": "alta", "category": "tecnológico"},
                {"risk": "Network downtime affecting store operations", "severity": "media", "category": "operacional"},
                {"risk": "Data breach of sensitive inventory and supplier information", "severity": "alta", "category": "seguridad"},
                {"risk": "Slow performance with high-volume product catalog", "severity": "media", "category": "tecnológico"}
            ],
            risk_mitigations=[
                {"mitigation": "Implement optimistic locking with version control on inventory records", "addresses": "Concurrent inventory updates causing data inconsistency"},
                {"mitigation": "Deploy PWA with offline mode for read-only access and sync when connection restored", "addresses": "Network downtime affecting store operations"},
                {"mitigation": "Implement AES-256 encryption, JWT authentication, and role-based access control", "addresses": "Data breach of sensitive inventory and supplier information"},
                {"mitigation": "Use Redis caching, database indexing, and pagination for large datasets", "addresses": "Slow performance with high-volume product catalog"}
            ],
            mermaid_diagram="""graph TD
    A[Store Browser/Mobile] -->|HTTPS/WSS| B[Load Balancer]
    B --> C[API Server 1]
    B --> D[API Server 2]
    C --> E[(PostgreSQL)]
    D --> E
    C --> F[(Redis Cache)]
    D --> F
    C --> G[Barcode Scanner Service]
    D --> G""",
            solution_questions=[],
            solution_assumptions=[
                "Assuming PostgreSQL for relational data based on structured inventory needs",
                "Assuming cloud deployment for scalability (no on-premise constraint mentioned)",
                "Assuming RESTful API architecture is acceptable (no real-time requirements specified)",
                "Assuming standard barcode scanners with WebUSB support"
            ]
        ),
        "feedback_history": [],
        "iteration_count": 1,
        "ready_for_next_phase": True,
        "current_phase": "phase_2",
        "solution_feedback_history": [],
        "final_proposal": FinalProposal(),
        "messages": []
    }

    print("\n✅ Created mock state with:")
    print(f"   - {len(test_state['actors'])} actors")
    print(f"   - {len(test_state['system_inputs'])} system inputs")
    print(f"   - {len(test_state['system_outputs'])} system outputs")
    print(f"   - {len(test_state['assumptions'])} assumptions")
    print(f"   - {len(test_state['technical_solution'].technical_risks)} technical risks")
    print(f"   - {len(test_state['technical_solution'].risk_mitigations)} mitigations")

    # Initialize formatter agent (without LLM - will use mock response)
    formatter = FormatterAgent()

    print("\n🔄 Running Formatter Agent (without LLM - using mock response)...")

    try:
        # Execute the formatter
        result_state = formatter.analyze(test_state)

        # Check the result
        final_proposal = result_state.get("final_proposal")

        if not final_proposal:
            print("\n❌ TEST FAILED: No final_proposal in state")
            return False

        if not final_proposal.markdown_content:
            print("\n❌ TEST FAILED: final_proposal has no markdown_content")
            return False

        print("\n✅ Formatter agent executed successfully!")
        print(f"\n📄 Generated Markdown Proposal ({len(final_proposal.markdown_content)} characters):")
        print("=" * 60)
        print(final_proposal.markdown_content[:500] + "...")
        print("=" * 60)
        print(f"\n[truncated... showing first 500 of {len(final_proposal.markdown_content)} characters]")

        # Verify state was updated correctly
        if result_state.get("current_phase") != "phase_3":
            print(f"\n⚠️ WARNING: current_phase is {result_state.get('current_phase')}, expected 'phase_3'")
        else:
            print(f"\n✅ State updated correctly: current_phase = 'phase_3'")

        if not result_state.get("ready_for_next_phase"):
            print(f"\n⚠️ WARNING: ready_for_next_phase is False, expected True")
        else:
            print(f"✅ State updated correctly: ready_for_next_phase = True")

        print("\n" + "=" * 60)
        print("✅ TEST PASSED: Formatter agent works correctly!")
        print("=" * 60)

        return True

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_formatter_basic()
    sys.exit(0 if success else 1)
