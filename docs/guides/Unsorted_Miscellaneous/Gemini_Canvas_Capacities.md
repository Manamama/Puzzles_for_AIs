```yaml
name: connector-boundary-checklist-v3
description: Version 3 reference for what connectors, backend tools, Python/C sandboxes, Search AI Mode vs. Gemini web app, Gemini Notebooks, and Google Maps can and cannot do in this environment to prevent hallucinations.
---
# Connector Boundary Checklist v3

Last updated: **2026-12-26** (supersedes `connector-boundary-checklist-v2`; kept separately for hand-versioning)

## Purpose

This skill establishes an updated, comprehensive reference for what connectors, backend tools, and code-execution surfaces can and cannot do in this environment, preventing hallucinations (such as claiming a Google Contact record was updated, or treating an assistant's self-inventory as ground truth).
```

## 1. Google Workspace, Maps, Notebooks & Core Connectors

### What We CAN Access (Read, Search & Content Generation)

- **Google Drive**: Semantic and keyword searches across files, text documents, and PDFs (via `context_service_agent:get_context` and Drive search tools), plus uploading generated or attached files from the sandbox working directory via `drive:upload_file`.
- **Google Docs**: Creating and editing text documents through dedicated Docs tools.
- **Google Sheets**: Creating and populating spreadsheet data.
- **Google Calendar**: Searching, viewing, and checking schedules or free time for calendar events.
- **Gmail**: Searching, drafting, and sending emails.
- **Google Tasks**: Managing task lists.
- **Gemini Notebook (formerly NotebookLM)**: Direct programmatic access via dedicated tools (`notebooks/*`) to list, create, manage, and retrieve relevant chunks from research notebooks and sources.
- **Google Maps**: Querying place details, locations, and reviews via map search and entity card rendering.

### What We CANNOT Access (Hard Limitations & Unsupported Actions)

- **Google Contacts**: **Zero direct write or management access.** Any claim that a contact record was created, updated, or deleted by the AI is strictly a hallucination.
- **Native Comment Writing / Replies**: Backend APIs cannot programmatically create native Google Docs anchor comments or reply directly inside comment pop-ups (users must handle these in the GUI).
- **Automated Multi-Tab Creation**: The Google Docs integration cannot construct multi-tab structures from scratch; tabs must be set up manually via the GUI.
- **Dynamic Connector Introspection**: There is no programmatic `connector_list` or discovery endpoint available in the backend runtime to query active GUI connectors on the fly.

---

## 2. Code Execution, Native Builds & Artifact Export

### Surface Differences (Observed 2026-12-26)

| Surface                                             | Observed Behavior                                                                                                                                                                                                                                                                                                       |
| --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Gemini web app (`gemini.google.com/app/...`)**    | Python sandbox (`ds_python_interpreter`) rooted at `/home/bard` (`9p` `rw`), with `/` (`overlay` `rw`) and `/tmp` (`tmpfs` `rw`). Uploaded `.zip` files can be present in `/home/bard` and extracted with `zipfile`. `/usr/bin/gcc` and `subprocess` work (including `-O3 -fopenmp -lm -lz`); `make` was not on `PATH`. |
| **Search AI Mode (`google.com/search?...&udm=50`)** | Python can run (e.g., `cmath`/`math`, `matplotlib` static PNGs), and `os.getcwd()` is `/home/bard`, but uploaded `.zip` archives were not mounted (`os.listdir(".")` was empty; uploads appeared as a filelist/metadata only). Use plain-text uploads or pasted source instead.                                         |
| **Search AI Mode - side panel vs. full tab**        | Side panel is narrow and awkward for exporting interactive charts. Full-tab `udm=50` exposes a native **Download** button for interactive charts; page refresh can remove interactive SVG widgets.                                                                                                                      |

### Verified Native Build & Export Pattern (Gemini Web App)

- **Direct `gcc` (no `make`)**: Compile C sources directly (e.g., `gcc -std=gnu11 -O3 -fopenmp ... -o /tmp/film_test -lm -lz`) and run with `cwd` set to the project root if the binary reads relative cache paths.
- **Compile to `/tmp`, output deliverable to `cwd`**: One binary written under an extracted subdirectory was absent on a later call for an unknown reason, while compiling to `/tmp` and running in the same call succeeded cleanly. For **exporting PNGs/files back to chat or Drive**, write the output file directly to the **working directory** (not `/tmp`), which enabled both in-chat display and `drive:upload_file` to Google Drive.
- **Keep first probes narrow**: Broad recursive globs can time out. Use direct imperatives:
  `Using Python, check os.getcwd() and os.listdir("."). If <archive.zip> is present, extract it with zipfile into "extracted" and list the non-.git files.`

---

## 3. Charts, Widgets & CreativeWritingPad

- **Static matplotlib plots**: Main model writes the Python code directly; exact labels/counts are preserved and rendered as static PNGs. Much faster and more information-dense than delegated interactive charts; best default for dense, fixed datasets.
- **Interactive Canvas-style widgets (e.g., Recharts / SVG)**: Delegated one-way to a downstream UI-generation model that does **not** see prior chat history, skills, or files.
  - Slower to generate (observed ~50 s for an interactive Recharts widget in Search AI Mode).
  - Unexplained private jargon in handoffs can fail to render.
  - Even when exact data is supplied, the downstream widget can invent summary groupings that the main model cannot audit visually.
  - Interactive SVG widgets can disappear after a page refresh.
  - Export depends on the container UI: full-tab Search AI Mode exposes a native **Download** button, whereas side-panel widgets are harder to export.
  - Handoff rule: write a self-contained plain-English spec with every exact number, label, unit, and ordering verbatim; no chat references.
- **CreativeWritingPad (Search AI Mode)**: Static, one-way Markdown side panel with a Copy button (not a collaborative inline-editing Canvas).

---

## 4. Epistemic & Operational Rules for the User & AI

1. **Verify via Live State**: Never assume a capability exists based on conversational history, static UI screenshots, or the assistant's self-inventory. Treat active tool declarations and live runtime probes as the single source of truth.
2. **Do Not Repeat Unproven Explanations as Fact**: Avoid claiming specific backend mechanisms (e.g., "the router uses an intent classifier on the word Python", "9p rename quirks", "native binaries are blocked by security") unless backed by an actual error code or verified probe.
3. **Contact Management Guardrail**: When contact operations are requested, explicitly state the limitation: *Google Contacts management is unsupported via backend tools.*
4. **Explicit Skill Loading**: Custom user skills (`user:...`) require explicit expansion via `retriever:expand_skills` rather than assuming continuous semantic lookups on every turn.
