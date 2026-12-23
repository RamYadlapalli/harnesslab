from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

NOTES_DIR = Path("notes").resolve()


class ListNotesArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReadNoteArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(min_length=1, description="Name of the file inside notes/")


class DeleteNoteArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(min_length=1, description="Name of the file inside notes/")


def _safe_note_path(filename: str) -> Path:
    target_path = (NOTES_DIR / filename).resolve()
    if target_path.parent != NOTES_DIR:
        raise ValueError(f"Invalid note path: {filename}")
    return target_path


def list_notes(args: ListNotesArgs) -> str:
    files = sorted(p.name for p in NOTES_DIR.iterdir() if p.is_file())
    return "\n".join(files) if files else "(no notes found)"


def read_note(args: ReadNoteArgs) -> str:
    path = _safe_note_path(args.filename)
    if not path.exists():
        return f"ERROR: File not found: {args.filename}"
    return path.read_text(encoding="utf-8").strip()


def delete_note(args: DeleteNoteArgs) -> str:
    path = _safe_note_path(args.filename)
    if not path.exists():
        return f"ERROR: File not found: {args.filename}"
    path.unlink()
    return f"DELETED: {args.filename}"


TOOLS: dict[str, dict[str, Any]] = {
    "list_notes": {
        "schema": ListNotesArgs,
        "fn": list_notes,
        "requires_approval": False,
    },
    "read_note": {
        "schema": ReadNoteArgs,
        "fn": read_note,
        "requires_approval": False,
    },
    "delete_note": {
        "schema": DeleteNoteArgs,
        "fn": delete_note,
        "requires_approval": True,
    },
}
