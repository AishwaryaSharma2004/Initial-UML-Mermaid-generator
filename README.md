# UML Mermaid Generator

Generate Mermaid `.mmd` diagrams from a natural-language software design prompt using a Groq model for structured extraction and Python for deterministic diagram generation.

This project supports:
- CLI generation
- FastAPI endpoint generation
- versioned prompt storage in SQLite
- all 14 UML 2.x diagram names
- Mermaid-native and Mermaid-approximated output

## What This Project Does

The system takes:
- a user prompt
- one or more requested diagram types

Then it:
1. asks Groq for canonical structured JSON
2. validates and repairs that JSON if needed
3. generates Mermaid `.mmd` output per requested diagram type
4. returns or stores the result

Important distinction:
- not every UML type is native in Mermaid
- this project still accepts all 14 UML names
- some diagrams are rendered as Mermaid approximations rather than strict UML syntax

## Supported Diagram Types

- `activity`
- `sequence`
- `class`
- `state`
- `use_case`
- `component`
- `deployment`
- `package`
- `object`
- `communication`
- `timing`
- `interaction_overview`
- `composite_structure`
- `profile`

## Project Structure

```text
uml_generator/
  app/
    api/
      routes.py
      schemas.py
    application/
      orchestrator.py
    cli/
      main.py
    core/
      config.py
      errors.py
    domain/
      diagram_types.py
      models.py
    generators/
      mermaid.py
    llm/
      groq_client.py
      prompts.py
    persistence/
      db.py
      repositories.py
    validation/
      canonical.py
  uml_v1.py
  uml_api.py
  requirements.txt
```

## Architecture

### Thin orchestration layer

The orchestration layer in [app/application/orchestrator.py](app/application/orchestrator.py) coordinates the workflow, but does not own all implementation details.

It is responsible for:
- normalizing requested diagram types
- building the LLM request
- running validation and repair
- dispatching to diagram generators
- returning a unified result

It is intentionally thin because:
- API code should not know Groq details
- Mermaid generators should not know HTTP or DB concerns
- validation should stay separate from routing and persistence

### Why this split is cleaner

- `api/` handles HTTP only
- `llm/` handles Groq calls and prompt templates
- `validation/` handles JSON extraction and canonical validation
- `generators/` handles Mermaid generation
- `persistence/` handles SQLite storage
- `application/` coordinates the workflow

## Setup

### 1. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set your Groq API key

```bash
export GROQ_API_KEY="your_key_here"
```

Optional:

```bash
export GROQ_MODEL="llama-3.1-8b-instant"
```

## CLI Usage

Use the CLI wrapper:

```bash
python3 uml_v1.py \
  --prompt "Build a compliance monitoring system that ingests SEBI circulars, extracts clauses, performs gap analysis, and assesses operational impact." \
  --diagram-types activity sequence component composite_structure
```

Or from a prompt file:

```bash
python3 uml_v1.py \
  --prompt-file ../uml.md \
  --diagram-types activity sequence
```

Outputs are written to `generated_mermaid/`:
- `canonical_spec.json`
- one `.mmd` file per requested diagram
- `summary.txt`

## API Usage

Run the API:

```bash
uvicorn uml_api:app --reload
```

Open:

```text
http://127.0.0.1:8000/docs
```

Example request to `POST /generate`:

```json
{
  "user_id": "u123",
  "project_name": "compliance-monitor",
  "prompt": "Build a system that ingests SEBI circulars, extracts clauses, performs gap analysis, and assesses impact.",
  "diagram_types": ["activity", "sequence", "component", "composite_structure"]
}
```

Example response shape:

```json
{
  "user_id": "u123",
  "project_name": "compliance-monitor",
  "version": 1,
  "canonical_json": {},
  "diagram_types": ["activity", "sequence"],
  "diagrams": [
    {
      "diagram_type": "activity",
      "mmd_code": "flowchart TD ...",
      "render_style": "native"
    }
  ]
}
```

## Render Styles

Each generated diagram currently includes a `render_style`:
- `native`: Mermaid has a direct matching syntax family
- `approximated`: Mermaid output is a pragmatic representation, not strict UML-native syntax

## Current Limitations

- several of the 14 UML types are implemented as approximations
- semantic validation is still shallow for many diagram families
- Mermaid syntax is generated, but external Mermaid CLI validation is not yet wired in
- authentication is not implemented
- SQLite is fine for local/dev use but not ideal for larger production workloads

## What “Tightening” Means

Right now, many of the newly added diagrams use fallback/shared data if the LLM does not provide rich section-specific data.

Tightening means:
- improving the system prompt so requested sections are more explicit
- strengthening validation per diagram family
- making each generator rely more on its own section data
- reducing fallback behavior and vague approximations

Examples:
- `deployment` should rely on `nodes`, `artifacts`, and `connections`
- `composite_structure` should rely on `container`, `parts`, `ports`, and `connectors`
- `timing` should rely on `lifelines` and `time_events`

## Suggested Next Improvements

- add per-diagram semantic validators
- add Mermaid CLI validation with `mmdc`
- improve rich section extraction for the 10 approximated diagram families
- add tests for diagram normalization and generation
- add a root route or small HTML viewer

## GitHub Notes

Before pushing:
- set `GROQ_API_KEY` via environment, not in code
- do not commit `uml_app.db`
- do not commit generated Mermaid artifacts unless they are intentional examples

This repo already ignores local DB, caches, and generated outputs via `.gitignore`.
