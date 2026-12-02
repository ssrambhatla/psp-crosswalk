"""Readable spec view + per-spec approval for the PSP Crosswalk UI.

Pure functions — no Streamlit import here, so this module is unit-testable
on its own. chat_app.py imports it for the Specs tab.

A spec is an OpenSpec spec.md under openspec/specs/<name>/spec.md.
Approval is recorded next to the spec as approval.json:
{"spec", "approved_at" (UTC), "approved_by", "spec_sha256"}.
If the spec file changes after approval (sha mismatch), the approval is stale
and the UI asks for a re-approval.
"""
import hashlib
import json
import os
import re
from datetime import datetime, timezone

APPROVAL_FILENAME = "approval.json"


def list_specs(specs_dir):
    """Return [{name, path, dir}] for every spec.md under specs_dir."""
    specs = []
    if not os.path.isdir(specs_dir):
        return specs
    for name in sorted(os.listdir(specs_dir)):
        spec_dir = os.path.join(specs_dir, name)
        spec_path = os.path.join(spec_dir, "spec.md")
        if os.path.isdir(spec_dir) and os.path.isfile(spec_path):
            specs.append({"name": name, "path": spec_path, "dir": spec_dir})
    return specs


def split_spec_name(name):
    """Split a spec dir name into (psp, flow).

    Convention: <psp>-<flow>-mapping, e.g. "pix-charge-mapping" ->
    ("pix", "charge"). Names without the "-mapping" suffix fall back to
    first segment = PSP, rest = flow.
    """
    parts = name.split("-")
    if len(parts) >= 3 and parts[-1] == "mapping":
        return parts[0], "-".join(parts[1:-1])
    if len(parts) >= 2:
        return parts[0], "-".join(parts[1:])
    return name, ""


def group_specs(specs):
    """Group list_specs() output by PSP: {psp: [{"flow", "spec"}]}."""
    groups = {}
    for spec in specs:
        psp, flow = split_spec_name(spec["name"])
        groups.setdefault(psp, []).append({"flow": flow, "spec": spec})
    for entries in groups.values():
        entries.sort(key=lambda e: e["flow"])
    return groups


def _required_from_bullet(bullet):
    """Required marker in a field bullet, e.g. "(required)", "(optional)",
    "(conditional — only when ...)". Returns ("Y" | "N" | "—", detail).

    The marker means "mandatory in the TARGET API" for the requirement's
    direction (for WU → Pix field mapping: mandatory in the Pix charge API).
    "Y" = required, "N" = optional or conditional (the condition stays in
    the notes), "—" = the bullet has no marker (unknown — never guessed)."""
    match = re.search(
        r"\((required|optional|conditional)(?:\s*[—\-–]\s*([^)]*))?\)",
        bullet,
        re.IGNORECASE,
    )
    if not match:
        return "—", ""
    kind = match.group(1).lower()
    return ("Y" if kind == "required" else "N"), (match.group(2) or "").strip()


def _parse_row(bullet, is_field_mapping=False):
    """Parse one mapping bullet into a row dict, or None if not a mapping row.

    For field mappings, WU fields use the `payment.*` namespace (the shared
    WU template's convention), so an UNMAPPED field without that prefix is a
    processor-side field: it renders on the Target side with Source "—"
    instead of sitting in the WU column. Status/error values have no such
    namespace, so their UNMAPPED rows keep the spec's own order.

    Field rows also carry "required" ("Y" / "N" / "—") from a
    (required)/(optional)/(conditional — ...) marker in the bullet; the
    marker is stripped from the notes.
    """
    tokens = re.findall(r"`([^`]+)`", bullet)
    if not tokens:
        return None
    required, _req_detail = _required_from_bullet(bullet)
    # Notes: bullet text with code spans, the mapping phrase, and the
    # required marker removed (a conditional's detail text is kept).
    notes = re.sub(r"`[^`]+`", "", bullet)
    notes = re.sub(r"\bmaps to\b", "", notes)
    notes = re.sub(r"\bis UNMAPPED\b", "", notes)
    notes = re.sub(
        r"\((?:required|optional|conditional)(?:\s*[—\-–]\s*([^)]*))?\)",
        lambda m: (m.group(1) or "").strip(),
        notes,
        flags=re.IGNORECASE,
    )
    notes = re.sub(r"\s+", " ", notes).strip(" —-.,;")
    if "UNMAPPED" in bullet:
        if is_field_mapping and not tokens[0].startswith("payment."):
            if not notes:
                notes = "Processor field — no WU equivalent"
            return {
                "source": "—",
                "target": tokens[0],
                "status": "UNMAPPED",
                "required": required,
                "notes": notes,
            }
        return {
            "source": tokens[0],
            "target": "UNMAPPED",
            "status": "UNMAPPED",
            "required": required,
            "notes": notes,
        }
    if "maps to" in bullet:
        target = tokens[1] if len(tokens) > 1 else "?"
        status = "REVIEW" if "HUMAN-REVIEW" in bullet else "Mapped"
        return {
            "source": tokens[0],
            "target": target,
            "status": status,
            "required": required,
            "notes": notes,
        }
    return None


def _direction_from_intro(intro_lines):
    """Direction of a requirement, e.g. "WU → Pix" or "Pix → WU".

    Read from the intro sentence ("map WU payment fields to Pix charge
    fields", "translate Pix charge statuses to WU payment statuses").
    Returns None when the intro does not state a direction.
    """
    text = " ".join(intro_lines)
    match = re.search(
        r"\b(?:map|translate)\s+(WU|Pix)\b[^.]*?\bto\s+(WU|Pix)\b", text
    )
    if match:
        return f"{match.group(1)} → {match.group(2)}"
    return None


def parse_spec(text):
    """Parse a spec.md into readable parts.

    Returns {"title", "purpose", "guardrails", "requirements": [
      {"name", "direction", "intro", "rows": [...], "notes": [...],
       "scenarios": "..."}]}.
    Mapping bullets are the `- ` lines before the first Scenario of a
    requirement; continuation lines (indented) belong to the bullet above.
    """
    title = ""
    purpose = []
    guardrails = []
    requirements = []
    req = None
    mode = None  # purpose | guardrails | requirement | scenario
    bullet = None

    def flush_bullet():
        nonlocal bullet
        if bullet is not None and req is not None:
            is_field = req["name"].lower().startswith("field mapping")
            row = _parse_row(bullet, is_field_mapping=is_field)
            if row is not None:
                req["rows"].append(row)
            else:
                req["notes"].append(bullet.strip("- ").strip())
        bullet = None

    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("# "):
            title = line[2:].strip()
            mode = None
        elif line.startswith("## Purpose"):
            mode = "purpose"
        elif line.startswith("## Requirements"):
            mode = "requirements"
        elif line.startswith("### Requirement:"):
            flush_bullet()
            req = {
                "name": line[len("### Requirement:"):].strip(),
                "direction": None,
                "intro": [],
                "rows": [],
                "notes": [],
                "scenarios": [],
            }
            requirements.append(req)
            mode = "requirement"
        elif line.startswith("#### Scenario:"):
            flush_bullet()
            mode = "scenario"
            if req is not None:
                req["scenarios"].append(line[len("#### "):].strip())
        elif mode == "purpose":
            if line.strip().startswith("Guardrails"):
                mode = "guardrails"
            elif line.strip():
                purpose.append(line.strip())
        elif mode == "guardrails":
            if line.strip().startswith("- "):
                guardrails.append(line.strip()[2:].strip())
        elif mode == "requirement" and req is not None:
            if line.startswith("- "):
                flush_bullet()
                bullet = line[2:].strip()
            elif bullet is not None and line.startswith(" ") and line.strip():
                bullet += " " + line.strip()
            elif line.strip():
                flush_bullet()
                req["intro"].append(line.strip())
                req["direction"] = _direction_from_intro(req["intro"])
        elif mode == "scenario" and req is not None:
            if line.strip():
                req["scenarios"].append(line.strip())
    flush_bullet()
    return {
        "title": title,
        "purpose": " ".join(purpose),
        "guardrails": guardrails,
        "requirements": requirements,
    }


def spec_sha256(spec_path):
    with open(spec_path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def read_approval(spec_dir):
    """Return the approval record dict, or None if not approved."""
    path = os.path.join(spec_dir, APPROVAL_FILENAME)
    if not os.path.isfile(path):
        return None
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def approval_status(spec_dir, spec_path):
    """Return ("approved" | "stale" | "not-approved", approval-or-None)."""
    approval = read_approval(spec_dir)
    if approval is None:
        return "not-approved", None
    try:
        current = spec_sha256(spec_path)
    except OSError:
        return "not-approved", None
    if approval.get("spec_sha256") == current:
        return "approved", approval
    return "stale", approval


def write_approval(spec_dir, spec_path):
    """Record an approval for the current version of the spec. Returns it."""
    approval = {
        "spec": os.path.basename(spec_dir.rstrip("/")),
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approved_by": os.environ.get("USER", "local"),
        "spec_sha256": spec_sha256(spec_path),
    }
    with open(os.path.join(spec_dir, APPROVAL_FILENAME), "w") as fh:
        json.dump(approval, fh, indent=2)
    return approval
