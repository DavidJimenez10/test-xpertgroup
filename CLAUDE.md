## Project context
**WHAT:** This is a monorepo containing a Streamlit frontend and a LangGraph multi-agent backend. 
**WHY:** The system acts as a senior consultant that translates ambiguous business needs into structured technical proposals (Markdown + Mermaid diagrams) using a Human-in-the-Loop (HITL) approach.
**DOMAINS:**
- `frontend/`: Streamlit UI. Passive, only reads state and captures user input.
- `backend/`: LangGraph orchestrator and isolated agents (Problem Definer, Technical Solver, Formatter).
- `prompts/`: Externalized, versioned prompt templates.

## Repo structure
1. **Separación Estricta de Responsabilidades:**
   - *Interfaz Pasiva:* La UI no ejecuta lógica de negocio; solo lee estado e interacciones.
   - *Agentes Aislados:* No se comunican entre sí. Reciben un estado, ejecutan y devuelven un resultado.
   - *Orquestación Centralizada:* LangGraph maneja el flujo y enrutamiento, nunca los agentes.
2. **Prompts como Código (Prompts as Code):**
   - Desacoplados del código fuente, con versionado semántico y changelog obligatorio.
   - Inyección dinámica vía variables de entorno.
3. **Arquitectura Basada en el Estado:**
   - El estado de LangGraph es la única fuente de verdad y está estrictamente tipado.
   - Es el único contrato de comunicación válido entre UI, orquestador y agentes.
4. **Pruebas Basadas en Contratos:**
   - Validación estructural (formatos Markdown/Mermaid, esquemas JSON), no de "inteligencia".
   - Regresión obligatoria al cambiar versiones de prompts.
5. **Modularidad Escalable:**
   - Nuevos agentes crecen en silos (lógica, prompts y tests propios) sin romper los existentes.

## Architecture flow
```mermaid
sequenceDiagram
    participant U as User (Streamlit)
    participant G as LangGraph (State)
    participant A1 as Agente 1 (Definidor)
    participant A2 as Agente 2 (Solucionador)
    participant A3 as Agente 3 (Formateador)

    U->>G: Input inicial (Problema ambiguo)
    loop Fase 1: Clarificación
        G->>A1: Analizar contexto
        A1-->>G: Preguntas / Suposiciones
        G-->>U: Solicitar validación (HITL)
        U->>G: Feedback
    end
    loop Fase 2: Solución y Riesgos
        G->>A2: Diseñar solución + Riesgos + Mermaid
        A2-->>G: Borrador técnico
        G-->>U: Solicitar validación (HITL)
        U->>G: Feedback
    end
    G->>A3: Inyectar datos en plantilla
    A3-->>G: Documento Markdown final (Determinista)
    G-->>U: Renderizar propuesta técnica
```

## Conventions
- **Tech Stack:** Python 3.x, Streamlit, LangGraph, LangChain (core).
- **Typing:** Strict Python type hints (`typing` module or Pydantic) are mandatory, especially for the LangGraph `State` definition.
- **Mermaid:** Agent 2 must only generate basic Mermaid syntax (Boxes/Entities and lines with labels) to ensure compatibility with standard markdown editors.
- **Testing:** Run tests using `pytest`. Focus on unit testing prompt outputs and state mutations.
- **TODOs:** Use format `TODO(AgentName/Module): Description` to track pending MVP features.
- **Logs:** Implement local flat-file logging for agent thoughts and state transitions to ensure observability without complex setups.
