"""
UI Components for Streamlit Frontend.

This module provides reusable UI components for rendering the
Technical Proposal Generator interface. All components follow
the passive interface pattern - they only display data, no business logic.
"""
import base64
import re
import sys
import zlib
from pathlib import Path
from typing import Any, Callable

import requests
import streamlit as st

# Add project root to Python path for absolute imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.state import (Actor, FinalProposal, ProposalGenerationState,
                           TechnicalSolution)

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
    st.markdown("""
    ¡Bienvenido! Soy tu consultor senior impulsado por IA. Te ayudaré a transformar
    necesidades de negocio ambiguas en propuestas técnicas estructuradas.

    **Cómo funciona:**
    1. Describe tu problema o necesidad de negocio
    2. Haré preguntas de aclaración para entender tu contexto
    3. Iteraremos hasta tener información suficiente
    4. Recibirás una propuesta técnica estructurada

    **Fase Actual:** Definición del Problema (Agente 1)

    ¡Comencemos! Por favor describe tu problema de negocio abajo.
    """)

    st.info("💡 **Consejo:** Cuanto más específico seas, mejor entenderé tus necesidades. No te preocupes por la perfección - haré preguntas para completar los vacíos de información.")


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
    # Asignar un avatar dependiendo del rol
    avatar = "🤖" if role == "agent" else "👤"
    
    with st.chat_message(role, avatar=avatar):
        st.markdown(content)


def render_message_history(messages: list[dict[str, str]]) -> None:
    """
    Render the complete chat message history.

    Args:
        messages: List of message dicts with 'role' and 'content' keys

    Display:
    - Scrollable container with all messages in chronological order
    """
    st.markdown("### 💬 Conversación")

    if not messages:
        st.info("Aún no hay mensajes. ¡Comienza describiendo tu problema!")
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

    with st.expander("🧠 Pensamiento del Agente (clic para expandir)", expanded=False):
        for thought in thoughts:
            st.markdown(f"- {thought}")


def render_processing_indicator() -> None:
    """
    Render a loading indicator while agent is processing.

    Display:
    - Spinner with "Analyzing..." message
    - Info message explaining chat is disabled
    """
    with st.spinner("🔄 El agente está analizando..."):
        st.info("⏸️ El chat está temporalmente deshabilitado mientras el agente procesa tu entrada.")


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
            st.markdown("*Intereses:*")
            for interest in actor.interests:
                st.markdown(f"  - {interest}")

        if actor.expectations:
            st.markdown("*Expectativas:*")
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
        st.info("No se han identificado actores aún.")
        return

    st.markdown("#### 👥 Actores Identificados")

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

    st.markdown("#### ❓ Preguntas de Aclaración")

    for idx, question in enumerate(questions, 1):
        st.markdown(f"**{idx}.** {question}")

    st.warning("👆 Por favor responde estas preguntas para ayudarme a entender mejor tus necesidades.")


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
        st.info("No se han hecho suposiciones aún.")
        return

    st.markdown("#### 💭 Suposiciones Realizadas")

    for assumption in assumptions:
        st.markdown(f"- {assumption}")

    st.info("ℹ️ Estas suposiciones están basadas en el contexto proporcionado. ¡Por favor corrígeme si alguna de estas es inexacta!")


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
        st.markdown("**📥 Entradas del Sistema**")
        if inputs:
            for inp in inputs:
                st.markdown(f"- {inp}")
        else:
            st.markdown("*No se han identificado entradas aún*")

    with col2:
        st.markdown("**📤 Salidas del Sistema**")
        if outputs:
            for out in outputs:
                st.markdown(f"- {out}")
        else:
            st.markdown("*No se han identificado salidas aún*")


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
        st.info("No hay contexto del problema disponible aún.")
        return

    st.markdown("#### 📋 Contexto del Problema")

    # Summary and objective
    summary = context.get("problem_summary", "N/A")
    objective = context.get("business_objective", "N/A")

    st.markdown(f"**Resumen:** {summary}")
    st.markdown(f"**Objetivo de Negocio:** {objective}")

    # Scope boundaries
    boundaries = context.get("scope_boundaries", {})
    if boundaries:
        st.markdown("**Límites del Alcance:**")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("✅ **Dentro del Alcance:**")
            for item in boundaries.get("in_scope", ["*Ninguno identificado*"]):
                st.markdown(f"- {item}")

        with col2:
            st.markdown("❌ **Fuera del Alcance:**")
            for item in boundaries.get("out_of_scope", ["*Ninguno identificado*"]):
                st.markdown(f"- {item}")

        with col3:
            st.markdown("❓ **Poco Claro:**")
            for item in boundaries.get("unclear", ["*Ninguno identificado*"]):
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
        st.warning("⚠️ No hay estado disponible aún.")
        return

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Resumen",
        "👥 Actores",
        "🔄 Entradas/Salidas",
        "📋 Contexto",
        "💭 Suposiciones"
    ])

    with tab1:
        st.markdown("#### Resumen del Estado Actual")
        st.markdown(f"**Iteración:** {state.get('iteration_count', 0)}")
        st.markdown(f"**Listo para siguiente fase:** {state.get('ready_for_next_phase', False)}")
        st.markdown(f"**Número de actores:** {len(state.get('actors', []))}")
        st.markdown(f"**Número de preguntas:** {len(state.get('clarification_questions', []))}")
        st.markdown(f"**Número de suposiciones:** {len(state.get('assumptions', []))}")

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
# PHASE 2: TECHNICAL SOLUTION COMPONENTS
# ==============================================================================


def render_technical_solution_details(solution: TechnicalSolution) -> None:
    """
    Render detailed technical solution in expander.

    Args:
        solution: TechnicalSolution object from Agent 2

    Display:
    - Expander with architecture description
    - Technical risks with severity tags (side-by-side with mitigations)
    - Mermaid architecture diagram
    - Technical assumptions
    """
    with st.expander("🔍 Ver Detalles de Solución Técnica", expanded=False):
        # Architecture Description
        st.subheader("🏗️ Arquitectura")
        st.markdown(solution.architecture_description)

        # Technical Risks & Mitigations (side-by-side)
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("⚠️ Riesgos Técnicos")
            for risk in solution.technical_risks:
                severity_emoji = {
                    "alta": "🔴",
                    "media": "🟡",
                    "baja": "🟢"
                }.get(risk["severity"], "⚪")
                st.markdown(
                    f"{severity_emoji} **{risk['risk']}**\n"
                    f"- *Severidad*: {risk['severity']}\n"
                    f"- *Categoría*: {risk['category']}"
                )

        with col2:
            st.subheader("🛡️ Estrategias de Mitigación")
            for mitigation in solution.risk_mitigations:
                st.markdown(
                    f"**{mitigation['mitigation']}**\n"
                    f"- *Aborda*: {mitigation['addresses']}"
                )

        # Mermaid Diagram
        if solution.mermaid_diagram:
            st.subheader("📊 Diagrama de Arquitectura")
            render_mermaid_diagram(solution.mermaid_diagram)

        # Assumptions
        if solution.solution_assumptions:
            st.subheader("💭 Suposiciones Técnicas")
            for assumption in solution.solution_assumptions:
                st.markdown(f"- {assumption}")


def render_mermaid_diagram(diagram_code: str) -> None:
    """
    Render Mermaid diagram interactively using mermaid.ink API.

    Args:
        diagram_code: Mermaid diagram syntax string

    Display:
    - Interactive Mermaid diagram rendered as HTML image
    - Fallback to code block if rendering fails
    """
    # 1. Extraer SOLO el código Mermaid usando Expresiones Regulares
    # Previene errores si el LLM incluyó texto explicativo antes o después del bloque
    match = re.search(r"```(?:mermaid)?(.*?)```", diagram_code, re.DOTALL | re.IGNORECASE)
    if match:
        clean_code = match.group(1).strip()
    else:
        # Fallback por si el LLM no usó las etiquetas de markdown
        clean_code = diagram_code.replace("```mermaid", "").replace("```", "").strip()
    
    if not clean_code:
        st.warning("⚠️ El código del diagrama está vacío.")
        return

    try:
        # 2. Compresión zlib y codificación base64 url-safe
        compressed = zlib.compress(clean_code.encode('utf-8'), 9)
        encoded_diagram = base64.urlsafe_b64encode(compressed).decode('ascii')
        
        # 3. Construir la URL apuntando al renderizador. 
        # (Nota: Puedes cambiar 'svg' por 'png' si prefieres un formato estático puro)
        kroki_url = f"https://kroki.io/mermaid/svg/{encoded_diagram}"

        
        
        # 4. Obtener la imagen vía requests (La forma más segura para Streamlit)
        # Esto evita que st.image() falle al intentar adivinar la extensión desde la URL
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        response = requests.get(kroki_url,headers=headers)
        
        if response.status_code == 200:
            # st.image soporta inyectar los bytes directamente
            st.image(
                response.content,
                caption="Diagrama de Arquitectura (Generado con Kroki/Mermaid)",
                use_container_width=True
            )
        else:
            # Si el código Mermaid tiene errores de sintaxis, Kroki devolverá un HTTP 400
            st.error(f"❌ Error al renderizar (HTTP {response.status_code}). Es posible que el código Mermaid tenga errores de sintaxis.")

        # 5. Mostrar código fuente desplegable para que el usuario pueda copiarlo/editarlo
        with st.expander("📋 Ver código Mermaid (clic para copiar/editar)"):
            st.code(clean_code, language="mermaid")

    except Exception as e:
        # Fallback en caso de errores de red o descompresión
        st.warning(f"⚠️ No se pudo conectar con el servicio de diagramas: {str(e)}")
        st.info("ℹ️ Mostrando el código fuente del diagrama en su lugar:")
        st.code(clean_code, language="mermaid")


def render_solution_questions(questions: list[str]) -> str:
    """
    Format solution questions for chat message.

    Args:
        questions: List of clarification questions

    Returns:
        Formatted string for chat display
    """
    if not questions:
        return ""

    formatted = "🤔 **Consultas sobre la arquitectura:**\n\n"
    for i, question in enumerate(questions, 1):
        formatted += f"{i}. {question}\n"

    return formatted


def render_technical_risks_summary(risks: list[dict]) -> str:
    """
    Create compact summary of risks for chat display.

    Args:
        risks: List of risk dictionaries

    Returns:
        Formatted string with risk count and severity breakdown
    """
    if not risks:
        return "No se identificaron riesgos críticos."

    severity_count = {}
    for risk in risks:
        severity = risk["severity"]
        severity_count[severity] = severity_count.get(severity, 0) + 1

    summary = f"📊 **Análisis de Riesgos:** {len(risks)} riesgos identificados\n"

    for severity in ["alta", "media", "baja"]:
        if severity in severity_count:
            emoji = {"alta": "🔴", "media": "🟡", "baja": "🟢"}[severity]
            summary += f"{emoji} {severity.capitalize()}: {severity_count[severity]}\n"

    return summary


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

    st.markdown(f"**Progreso de Análisis:** {current} / {max_iter}")
    st.progress(percentage)

    if current >= max_iter:
        # Cambiado de st.error a st.info para no asustar al usuario
        st.info("✨ Información suficiente recopilada. Avanzando a la siguiente fase.")
    elif current >= max_iter * 0.8:
        st.caption("Últimas preguntas de refinamiento...")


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
    st.markdown("### 📝 Describe tu Problema")
    user_input = st.text_area(
        "¿Qué problema o necesidad de negocio te gustaría ayuda con?",
        placeholder="Ejemplo: Necesito un sistema para gestionar el inventario de mis tiendas retail...",
        height=150,
        key="initial_input"
    )

    return user_input


def render_feedback_input(
    handler: Callable, # Quitamos 'questions' de los argumentos
    placeholder: str = "Escribe tu respuesta aquí...",
    submit_label: str = "Enviar Respuesta"
) -> None:
    """Render feedback input form without repeating questions."""
    st.markdown("### 📝 Tu Respuesta")

    # Feedback textarea
    st.text_area(
        label="Detalla tu respuesta para ayudar al agente",
        label_visibility="collapsed", # Oculta el label para un diseño más limpio
        key="feedback_input",
        placeholder=placeholder,
        height=150
    )

    # Submit button
    submit_button = st.button(
        submit_label,
        type="primary",
        use_container_width=True
    )

    if submit_button:
        if not st.session_state.feedback_input:
            st.warning("⚠️ Por favor proporciona tu respuesta antes de enviar.")
        else:
            handler(st.session_state.feedback_input)
            st.rerun()


# ==============================================================================
# PHASE 3: FINAL PROPOSAL COMPONENTS
# ==============================================================================


def render_final_proposal(proposal: FinalProposal) -> None:
    """
    Render the final Markdown proposal document.

    Args:
        proposal: FinalProposal object with markdown_content

    Display:
    - Success message indicating completion
    - Markdown content rendered with st.markdown()
    - Download button for copying/exporting
    """
    if not proposal or not proposal.markdown_content:
        st.warning("⚠️ No hay propuesta final disponible aún.")
        return

    # Success message
    st.success("✅ **Propuesta Técnica Generada Exitosamente!**")
    st.markdown("---")

    # =========================================================================
    # NUEVA LÓGICA: Separar el texto Markdown del código Mermaid
    # =========================================================================
    content = proposal.markdown_content
    
    # Expresión regular para encontrar bloques de código Mermaid
    # Captura todo lo que está dentro de ```mermaid y ```
    mermaid_pattern = re.compile(r'```mermaid\s*(.*?)\s*```', re.DOTALL | re.IGNORECASE)
    
    # re.split divide el texto. Los textos normales quedarán en índices pares (0, 2, 4...)
    # y el código Mermaid capturado quedará en los índices impares (1, 3, 5...)
    parts = mermaid_pattern.split(content)
    
    for i, part in enumerate(parts):
        if not part.strip():
            continue  # Saltar fragmentos vacíos
            
        if i % 2 == 0:
            # Índice par: Es Markdown normal
            st.markdown(part)
        else:
            # Índice impar: Es el código de Mermaid puro
            # Usamos tu función existente que renderiza la imagen vía mermaid.ink
            render_mermaid_diagram(part.strip())
            
    # =========================================================================

    # Add export options
    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        # Copy to clipboard button
        if st.button("📋 Copiar al Portapapeles", key="copy_proposal", use_container_width=True):
            st.code(proposal.markdown_content, language="markdown")
            st.info("💡 Selecciona el código arriba y usa Ctrl+C para copiar")

    with col2:
        # Download button
        st.download_button(
            label="💾 Descargar como Archivo Markdown",
            data=proposal.markdown_content,
            file_name="propuesta_tecnica.md",
            mime="text/markdown",
            use_container_width=True
        )

    # Completion message
    st.info("""
    🎉 **Proceso Completado**

    Has completado las 3 fases del generador de propuestas técnicas:
    1. ✅ Definición del Problema (Agente 1)
    2. ✅ Solución Técnica (Agente 2)
    3. ✅ Formateo Final (Agente 3)

    Puedes copiar o descargar la propuesta anteriormente.
    """)