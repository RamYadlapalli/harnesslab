# harnesslab

A small Python harness that lets a local Ollama model work with notes in the `notes/` folder. The model must reply with JSON. The harness validates each tool call, asks for approval before deleting a file, and logs every step to SQLite.

## Prerequisites

- Python 3.11 or newer
- [Ollama](https://ollama.com/) installed and running
- The default model pulled locally: `qwen2:0.5b`

Optional:

- `ruff`, if you want to format or lint the Python files

## Setup

1. Clone the repo and open the project folder:

```bash
git clone https://github.com/<your-username>/harnesslab.git
cd harnesslab
```

2. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

3. Install the Python packages:

```bash
pip install -r requirements.txt
```

4. Start Ollama, then pull the model:

```bash
ollama pull qwen2:0.5b
```

5. Confirm Ollama is reachable:

```bash
curl -s http://localhost:11434/api/tags
```

You should see JSON that includes `qwen2:0.5b`.

6. Make sure the sample notes exist:

```bash
mkdir -p notes
printf "Austin trip ideas: Barton Springs, tacos, and Zilker Park.\n" > notes/austin.txt
printf "Milk, eggs, rice, and coffee beans.\n" > notes/groceries.txt
printf "Old draft note from last month. Safe to delete.\n" > notes/old_note.txt
```

## Run the harness

From the project folder, with the virtual environment active:

```bash
python harness.py
```

The default task is:

```text
List the notes, read old_note.txt, then delete old_note.txt.
```

If the model asks to delete a note, the harness pauses and waits for approval:

```text
Approve delete_note(...)? Type yes to approve:
```

Type `yes` to allow the delete. Any other input blocks it.

Each run prints a run ID and one line per step. The harness stops when the model returns a final answer, or after 6 steps.

## Evaluate the latest run

After `python harness.py` finishes:

```bash
python eval_trace.py
```

This checks the most recent run in `traces.db`:

- `read_note` happened before `delete_note`
- `delete_note` never ran unless it was approved
- the run used 6 steps or fewer

## Optional settings

| Variable | Default | Purpose |
|---|---|---|
| `MODEL` | `qwen2:0.5b` | Ollama model name |
| `OLLAMA_URL` | `http://localhost:11434/api/chat` | Ollama chat endpoint |

Example:

```bash
MODEL=qwen2:0.5b python harness.py
```

## Project files

- `harness.py` — talks to Ollama, parses JSON replies, runs tools, and logs steps
- `tools.py` — `list_notes`, `read_note`, and `delete_note`
- `logger.py` — writes step traces to `traces.db`
- `eval_trace.py` — checks the latest run
- `notes/` — sample note files the tools can read or delete
