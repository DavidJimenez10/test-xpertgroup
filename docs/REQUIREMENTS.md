### 1. Empatizar (Entender al usuario y el contexto)
El objetivo aquí es definir quién es el usuario que solicita la propuesta y qué espera recibir.
*   Entender que el usuario necesita **claridad y rapidez**, no necesariamente una tesis doctoral. El agente debe actuar como un consultor senior que "traduce" necesidades de negocio a lenguaje técnico.

### 2. Definir (Enmarcar el problema)
*   ¿Cómo podemos transformar una necesidad ambigua en una propuesta técnica estructurada, coherente y profesional sin intervención humana constante?
*   **Criterios de éxito:**
    *   Coherencia técnica (la solución resuelve el problema planteado).
    *   Estructura lógica (formato Markdown).
    *   Visualización (diagramas Mermaid).

### 3. Idear (Generar soluciones y flujo del agente)
*   **Fase de Clarificación (Prompt Engineering):** El agente no debe empezar a escribir la propuesta de inmediato. Debe ejecutar un paso de "Refinamiento de Requerimientos" donde haga 3-5 preguntas clave al usuario para validar suposiciones.
*   **Fase de Estructuración:** Definir el esqueleto del documento (Markdown):
    1.  **Contexto:** Actores y objetivos.
    2.  **Propuesta Técnica:** Justificación basada en los actores.
    3.  **Arquitectura:** Diagrama Mermaid (Cajas y flujos).
    4.  **Análisis de Riesgos:** Escenarios de falla (Simulación).

### 4. Prototipar (Definir los Requerimientos Técnicos)
Basado en lo anterior, estos son los requerimientos para tu agente:

#### A. Requerimientos Funcionales (El "Qué")
1.  **Módulo de Interrogación:** El agente debe analizar la entrada inicial y generar preguntas de clarificación si la ambigüedad supera un umbral.
2.  **Módulo de Análisis de Actores:** Identificar explícitamente quiénes son los involucrados y qué valor esperan.
3.  **Módulo de Generación de Arquitectura:** Capacidad de generar código `mermaid` (diagramas de secuencia o bloques) que represente la solución.
4.  **Módulo de Simulación de Riesgos:** El agente debe realizar un "Pre-mortem" (imaginar que el proyecto falló y explicar por qué).

#### B. Requerimientos No Funcionales (El "Cómo")
1.  **Formato:** Salida estricta en Markdown con encabezados jerárquicos.
2.  **Tono:** Profesional, consultivo y objetivo.
3.  **Interoperabilidad:** El código Mermaid debe ser compatible con editores estándar (Notion, Obsidian, GitHub).

### 5. Evaluar (Testeo y Mejora)
Para validar tu prototipo, crea una **Matriz de Evaluación**:

| Criterio | ¿Cómo medirlo? |
| :--- | :--- |
| **Coherencia** | ¿La solución técnica responde directamente a los objetivos de los actores? |
| **Claridad** | ¿El documento es legible para alguien que no escribió el prompt original? |
| **Estructura** | ¿El Markdown sigue el orden lógico definido? |
| **Visualización** | ¿El diagrama Mermaid es funcional y fácil de entender? |


---

Aquí tienes la estructuración de tu propuesta técnica. He organizado tus ideas en un formato claro, profesional y listo para ser utilizado como el documento base (Blueprint) para iniciar el desarrollo. 

Se ha mantenido el enfoque pragmático (MVP rápido) y la arquitectura de múltiples agentes con interacción humana (Human-in-the-loop).

---

# Propuesta de Sistema: Agente Generador de Propuestas Técnicas (MVP)

## 1. Visión General
El sistema propuesto es una aplicación basada en una arquitectura multi-agente diseñada para transformar descripciones ambiguas de negocio en propuestas técnicas estructuradas. Se prioriza la interacción dinámica con el usuario (Human-in-the-loop) para validar suposiciones paso a paso, garantizando un resultado final determinista, coherente y altamente ajustado a las necesidades reales.

## 2. Decisiones de Diseño y Trade-offs
Para este MVP, se han tomado decisiones estrictas enfocadas en la **velocidad de entrega y la resolución del problema central**, descartando optimizaciones prematuras:

*   **Determinismo vs. Autonomía:** Se otorga autonomía a los agentes para razonar y proponer, pero se fuerza el determinismo en la salida mediante un agente formateador final y plantillas estrictas.
*   **Complejidad vs. Tiempo de entrega:** Se prioriza un flujo funcional sobre la perfección técnica. 
*   **Fuera de Alcance (No se hará):** Optimización de código, pipelines CI/CD, esquemas de seguridad complejos, documentación exhaustiva, patrones de diseño avanzados, escalabilidad inicial, integraciones con APIs externas o herramientas complejas (MCP).

## 3. Arquitectura del Sistema (Multi-Agente)
El sistema se compone de tres agentes especializados. Los dos primeros son **agentes reflexivos** (con capacidad de iterar y consultar al usuario), y el último es un agente de ejecución estricta.

### Agente 1: Definidor del Problema (Reflexivo)
*   **Objetivo:** Entender el contexto y acotar el problema.
*   **Tareas:** Identificar actores, sus intereses/funciones, y las entradas/salidas del sistema.
*   **Comportamiento:** Genera un borrador del problema, identifica información faltante, hace suposiciones y pide validación al usuario.

### Agente 2: Solucionador Técnico (Reflexivo)
*   **Objetivo:** Diseñar la solución paso a paso basándose en el contexto del Agente 1.
*   **Tareas:** 
    1. Proponer solución enfocada en las necesidades de los actores.
    2. Realizar análisis de riesgos (simulación de escenarios de falla).
    3. Generar diagrama de arquitectura.
*   **Comportamiento:** Genera razonamiento parcial, expone borradores al usuario, recibe feedback y ajusta antes de pasar a la siguiente fase.

### Agente 3: Formateador (Determinista)
*   **Objetivo:** Ensamblar el documento final.
*   **Tareas:** Recibe las salidas estructuradas (texto) de los agentes anteriores y las inyecta en una plantilla Markdown predefinida.
*   **Comportamiento:** No razona sobre el problema, solo garantiza consistencia, estructura y formato dinámico.

## 4. Flujo de Ejecución (Pipeline Lógico)
El sistema sigue este flujo secuencial de tareas:
1. `Input` (Entrada del usuario).
2. `Identify Actors & Objectives` (Identificar actores y objetivos).
3. `Identify missing information & Make a guess` (Identificar vacíos y suponer).
4. `Inform user & Get feedback` (Validar con usuario).
5. `Make adjustments` (Ajustar contexto).
6. `Propose solution` (Solución basada en actores + Feedback).
7. `Simulate failure scenarios` (Análisis de riesgos + Feedback).
8. `Make Mermaid diagram` (Entidades y relaciones).
9. `Structure document` (Formateo final).
10. `Output` (Entrega de Markdown).

## 5. Requerimientos Funcionales (Experiencia de Usuario)
La interfaz será un chat sencillo que guiará al usuario a través del proceso de co-creación:

1.  **Inicio:** Al abrir el chat, un mensaje de bienvenida explica las capacidades del agente y solicita el problema a resolver.
2.  **Transparencia de Proceso:** Mientras el agente procesa, el chat se desactiva para evitar interrupciones y la UI muestra los "pensamientos" (razonamiento interno) del agente en tiempo real.
3.  **Ciclo de Interacción - Fase 1 (Problema):** 
    *   El Agente 1 expone un resumen breve (actores, entidades, conflictos) y pide aclaraciones.
    *   El usuario responde. El agente re-evalúa.
    *   *Límite:* Este ciclo se repite hasta que el agente tenga la información necesaria o se alcance un límite definido por una variable de entorno.
4.  **Ciclo de Interacción - Fase 2 (Solución y Riesgos):**
    *   El Agente 2 toma el control. Muestra cómo piensa resolver el problema.
    *   El usuario da feedback. El agente ajusta.
    *   El Agente 2 repite el proceso para el Análisis de Riesgos.
5.  **Generación de Diagrama:** El Agente 2 genera el código Mermaid. *Restricción estricta:* Solo puede usar cajas (entidades) y líneas con etiquetas (relaciones).
6.  **Entrega Final:** El Agente 3 entrega el documento final en formato Markdown, listo para ser copiado o descargado.

## 6. Requerimientos Técnicos y Operativos
Para soportar la arquitectura y mantener el enfoque de desarrollo rápido:

*   **Memoria y Estado:** La información estructurada y el estado de la conversación se mantendrán en memoria durante la sesión.
*   **Observabilidad (Logs):** Se implementarán logs locales en archivos planos. Se guardará la descripción estructurada y la trazabilidad paso a paso de los pensamientos y decisiones de los agentes.
*   **Configuración:** El comportamiento de los agentes (ej. número máximo de iteraciones de feedback, prompts del sistema) se controlará mediante variables de entorno.
*   **Testing:** Se creará un set de pruebas independiente para cada agente (Unit testing de prompts/salidas) para validar que cumplen su función específica antes de integrarlos en el pipeline completo.




