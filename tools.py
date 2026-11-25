"""Read-only-first tools for the mapping assistant.

Safety rules enforced in code, not just in the prompt:
- read_doc only reads files inside inputs/
- write_file only writes inside outputs/
- in draft mode write_file only allows .md (tables); .java needs --approved
- no shell, no network, no git
"""
import os

from config import INPUTS_DIR, OUTPUTS_DIR


def _safe_join(base, name):
    path = os.path.abspath(os.path.join(base, name))
    if os.path.commonpath([path, base]) != base:
        raise ValueError(f"Refused path outside {base}: {name!r}")
    return path


def list_inputs():
    """List files available in inputs/."""
    return sorted(
        f for f in os.listdir(INPUTS_DIR)
        if os.path.isfile(os.path.join(INPUTS_DIR, f))
    )


def read_doc(path):
    """Read a text (or PDF) document from inputs/.

    path is a file name inside inputs/, e.g. "pix-charge-api-sample.md".
    """
    full = _safe_join(INPUTS_DIR, path)
    if not os.path.isfile(full):
        raise FileNotFoundError(f"No such input file: {path!r}")
    if full.lower().endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError(
                "pypdf is not installed; run: pip install -r requirements.txt"
            ) from exc
        reader = PdfReader(full)
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    with open(full, "r", encoding="utf-8") as fh:
        return fh.read()


def write_file(name, content, approved=False):
    """Write a file inside outputs/.

    Draft mode (approved=False): only .md mapping tables.
    Approved mode (--approved): .md and .java allowed.
    """
    if os.path.sep in name or (os.path.altsep and os.path.altsep in name):
        raise ValueError(f"File name must not contain directories: {name!r}")
    ext = os.path.splitext(name)[1].lower()
    allowed = {".md", ".java"} if approved else {".md"}
    if ext not in allowed:
        raise ValueError(
            f"Refused to write {name!r} in "
            f"{'approved' if approved else 'draft'} mode. "
            f"Allowed: {sorted(allowed)}"
        )
    full = _safe_join(OUTPUTS_DIR, name)
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(content)
    return full
