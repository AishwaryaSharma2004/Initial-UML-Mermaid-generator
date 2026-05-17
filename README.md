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
