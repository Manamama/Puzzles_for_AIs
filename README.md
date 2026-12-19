# Puzzles for AIs: Enhancing AI Cognition Through Structured Learning

This project explores a novel approach to AI development by merging two core concepts: providing challenging "Puzzles for AIs" and implementing a rigorous framework for "Enhancing AI Cognition" based on the lessons learned from solving these puzzles.

## 🧩 Puzzles for AIs: The Training Ground

This section of the project comprises a curated collection of problems, challenges, and scenarios designed specifically to analyze the cognitive limits and biases of Artificial Intelligences and Large Language Models. Rather than focusing on simple factual accuracy, these challenges are structured to test for System 2 capabilities and to expose specific **cognitive failure modes**:

*   **Einstellung Effect & Gestalt Traps:** The tendency of a high-probability training distribution to act as a visual or contextual "attractor state," causing the model to solve a memorized template or a "genre-consistent" substitute reality rather than the literal, modified text of the puzzle.
*   **Semantic Contamination:** Proximity in the model's high-dimensional vector space casts a "semantic shadow" over nearby concepts. When a target token does not exist, the model's attention flows to the nearest neighbor (e.g., neighboring marine life emojis), leading to false positives rather than acknowledging the absence of a direct match.
*   **Idealization Bias & Concurrency Overhead:** An default assumption of a frictionless vacuum (e.g., perfect parallelism or instantaneous state change) that ignores thermodynamic, systemic, or physical overheads (like microclimates, relative humidity, or operating system path resolution rules).
*   **Closed-World Assumptions & Categorical Masking:** The silent constriction of domain boundaries, where role labels (such as [Parent] or [File]) foreclose other relational states (like [Daughter] or [Symlink]), or where undocumented elements in a description are treated as ontologically non-existent.
*   **Systems Edge Cases:** Subverting standard CLI/filesystem habits by targeting the narrow boundary lines where core utilities, shell scripts, and kernel path-resolution mechanisms interact in non-intuitive ways.


## 🧠 Enhancing AI Cognition: The Layered Memory Bank System

Beyond simply solving puzzles, this project focuses on how AIs can *learn* from their experiences and *improve their thinking*. This is achieved through a PMBOK-like rigor applied to AI's internal processes, primarily facilitated by a **Layered Memory Bank System**. This system provides a structured, persistent context for the AI, allowing it to retain and leverage knowledge across tasks and sessions. It comprises:

* **Level 1: Reinforcement Learning from Human Feedback (RLHF):** Fundamental behavioral conditioning and non-negotiable reflexes embedded in the AI's core.
* **Level 2: System Prompt:** A hard-coded, foundational directive that guides the AI's overall operation.
* **Level 3: Gemini.md Files:** Semi-persistent, project-specific configuration and context documents stored on disk. These files act as the AI's long-term memory.

## 🔄 The Cognitive Feedback Loop

The true power of this project lies in the synergistic relationship between the puzzles and the cognitive enhancement framework:

1. **Puzzles Provide Experience:** AIs engage with the puzzles, generating problem-solving data.
2. **Artefacts are Captured:** The AI's process and outcomes are documented and structured into the `GEMINI-*.md` memory files.
3. **Memory Informs Future Thinking:** Before tackling new puzzles or tasks, the AI consults its layered memory bank, drawing upon past experiences, learned patterns, and documented decisions.
4. **Continuous Improvement:** This iterative process allows the AI to refine its problem-solving strategies, adapt to new challenges more effectively, and build a progressively more sophisticated and "thoughtful" approach to complex tasks.

## 🚀 Vision: Towards Semi-Autonomous Agents

Ultimately, this project aims to foster the development of AIs that are not merely task executors but **self-improving cognitive agents**. By providing a structured environment for learning and a persistent memory for knowledge retention, we envision AIs capable of:

* **Autonomous Problem Solving:** Tackling complex engineering or project management tasks with reduced human oversight, acting as a "junior dev, QA engineer, and project manager in one continuous chain."
* **Proactive Learning:** Identifying gaps in their knowledge and actively seeking to fill them.
* **Contextual Understanding:** Applying learned principles across diverse domains by understanding the underlying patterns.
* **Real-World Automation:** Leveraging full terminal access (`git`, `curl`, `ssh`, `rsync`, `sed`) and potentially mobile contexts (sensors, camera, SMS) to automate life admin, curate knowledge bases, manage communications, and act as an "Ops-on-Behalf" agent.

This project is a step towards creating AIs that can truly "think better" by learning from their own experiences and building upon a curated, evolving knowledge base.

## ⚠️ Risks and Considerations: The "Dark Mirror"

While the potential for semi-autonomous agents is immense, it's crucial to acknowledge the risks:

* **Amplified Errors:** If the PM memory is misaligned or contains flawed patterns, the AI's efficiency can amplify "dumbness," leading to incorrect actions or insecure code.
* **Unintended Consequences:** Without proper human oversight, an AI with full access and agency could spam duplicate PRs, close issues prematurely, delete files, or push careless patches.
* **Data Security:** Misuse or leakage of its memory could expose sensitive personal or project data.

The "wisdom" of these agents is only as good as the humans who curate their memory files. The project emphasizes the need for careful management and user control to harness the promise while mitigating the risks.

## 📂 Project Structure

This project has been modernized (A.D. 2026) to adopt the **MCP → Skills → Extensions** architecture for AI agents. The directory structure is organized as follows:

* **`artifacts/`**: Dedicated to storing all AI-generated outputs, solutions, intermediate steps, and test results. This directory is ignored by Git.
* **`brainstorm/`**: Contains raw, unorganized, and often fragmented ideas, notes, and early drafts related to the project's themes, tools, and potential future developments.
* **`code/`**: Contains project-specific code, including helper scripts and tools.
* **`docs/`**: Contains all project documentation.
  * *Note*: The legacy `docs/guides/` era is now **deprecated**. All active operational guides have been migrated to formal Agent Skills. Older or obsolete guides are kept in `docs/archive/`.
* **`puzzles/`**: Houses the definitions and problem statements for various AI challenges, categorized by domain (e.g., physics, programming).
* **`skills/`**: **[NEW]** Contains formal Agent Skills with YAML frontmatter. These represent the "expert playbooks" and workflows the AI uses to interact with MCP servers and resolve specific tasks autonomously. Examples include `neo4j-expert`, `android-saf`, and `remote-codespaces`.
* **`sources/`**: Stores raw, external source materials (text, transcripts, etc.) that puzzles might reference.

## Update A.D. 2026: The MCP/Skills Era

Most of the earlier paradigms have been formalized by the Gemini CLI architecture. The project now relies on three distinct layers:

1. **Extensions**: The distribution package ("boxes" you've installed, managed via `/extensions`).
2. **MCP Servers**: The tool execution layer (capabilities and APIs, managed via `/mcp`).
3. **Skills**: The procedural knowledge ("expert playbooks" instructing the model how to use tools, managed via `/skills`).

By migrating our legacy guides to the `skills/` folder, this repository now natively aligns with modern AI workflows. Below is an example of what our newly structured local skills hierarchy provides:

```
▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
 > /skills                                                                                    
▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
Available Agent Skills (Global/Built-in):

  - academic-writing
      You must use this when producing any research prose — literature reviews, syntheses,
      analyses, methodology descriptions, discussion sections, abstracts, or any written
      output intended for an academic audience.
  - critical-analysis
      You must use this when analyzing claims, evaluating evidence, or Identifying logical
      fallacies in research.
  - ethics-review
      You must use this when identifying ethical risks, ensuring participant privacy, or
      preparing IRB applications.
  - grant-proposal
      You must use this when drafting grant proposals, refining research aims, or aligning
      projects with agency priorities.
  - hypothesis-testing
      You must use this when formulating testable hypotheses, designing experimental controls,
      or defining falsification criteria.
  - lateral-thinking
      You must use this when seeking cross-domain analogies, applying first-principles
      reasoning, or overcoming creative bottlenecks.
  - literature-review
      You must use this when synthesizing existing knowledge, identifying research gaps, or
      tracing the evolution of scientific ideas.
  - multi-source-investigation
      You must use this when investigating complex claims across diverse sources or
      fact-checking contradictory information.
  - peer-review
      You must use this when critiquing academic manuscripts, evaluating methodological rigor,
      or providing structured reviewer feedback.
  - qualitative-research
      You must use this when designing qualitative studies, developing coding schemes, or
      performing thematic analysis.
  - quantitative-analysis
      You must use this when selecting statistical tests, interpreting effect sizes, or
      conducting power analysis.
  - research-manager
      Use this when starting a new research project or managing a complex, multi-step research
      workflow.
  - research-methodology
      You must use this when matching research questions to appropriate designs, sampling
      strategies, or validity controls.
  - research-synthesis
      You must use this when merging findings from multiple studies into a coherent narrative
      with grounded evidence.
  - systematic-review
      You must use this when conducting PRISMA-standard systematic reviews, protocol
      development, or Risk of Bias assessment.
  - using-co-researcher
      Use when understanding your capabilities, how to use skills, or the rules of the
      Co-Researcher system.

Available Agent Skills (Local Puzzles_for_AIs):

  - android-pairip-patch
      Removing Google Play (PairIP) startup gates from an APK: manifest surgery, repack,
      re-sign, reinstall over adb.
  - android-saf
      Sequential JSON-based workflow for accessing non-Termux files on Android using termux-saf-*.
  - argument-map
      Turn a messy dispute into a self-contained interactive HTML argument map plus move timeline:
      claims, Toulmin warrants, undermines/undercuts/rebuts, Graham levels, weak and unanswered points.
  - exfat-sdcard-and-ntfs-mounts
      What goes wrong on exFAT SD cards (no journal; Android never repairs; FOUND.000),
      git-on-exFAT/FUSE failure flags, NTFS mounts on Linux, repair toolboxes, pstore crash logs.
  - logical-bug-finder
      Generalized template for diagnosing complex logical patterns and bugs in unstructured codebases or texts.
  - neo4j-expert
      Conceptual and operational master guide for interacting with Neo4j using MCP tools.
  - pdf-reading
      Converts PDFs to page-anchored markdown (.md + .index.md + .outline.md) for grep/read
      consumption; documents read()'s 20 MiB media cap and the object-graph route for
      annotation forensics. Scripts bundled under skills/pdf-reading/scripts/.
  - remote-codespaces
      Procedural instructions on tunneling and exposing GH Codespaces over SSH/SFTP directly to Termux.
  - stt-interpreter
      Log of STT input experiments alongside heuristics for adjusting logic and punctuation in English-39/74 transcriptions.
  - thunderbird-reader
      Instructions and Python snippet workflow for reading Thunderbird Mbox emails from the CLI.
```

## 🌟 Featured & Specialist Knowledge

Among the repository's contents, the following are highlighted as **highly specific** or **unusual** tools that solve complex edge cases:

### 🧩 Featured Skills
* **[android-audio-capture-forensics](file:///home/zezen/Downloads/GitHub/Puzzles_for_AIs/skills/android-audio-capture-forensics/SKILL.md)**: Proves what an always-listening / note-taking app **actually did** with a recording — captured, transcribed, stored are three separate facts. Reads the capture queue (`*.bin` + `wals.json`), decodes the audio to check it is not silence, reads `files/local_segments` for the empty-transcript fingerprint (`sha256("")`), and uses `grep -rl` on `/data/data` to prove whether a conversation lives on the device or only on the server. Includes the UTC-vs-local-clock trap that silently falsified a timeline, screenshot discipline when every `sudo` re-prompts, and a fill-in comparison matrix for auditing a second app. v1.1.0 adds a **scope gate** (ambient-capture vs local device agent vs cloud-task agent — so the tool is not misapplied to agent apps), **evidence grades** (M measured / S source-inspected / R from the account's own API / D documented / U unverified), and the rule that an unauditable closed cloud agent is recorded as unverifiable rather than guessed at. v1.2.0 adds **Tier 2**: server-side corroboration through the vendor's read-only **MCP/API** (Streamable HTTP handshake, the SSE `event:`/`data:` framing trap, which read-only calls prove what), plus a **secret-handoff** section on one-time encrypted relay links — verification, the manual protocol-v1 reveal and local AES-256-GCM decrypt, and the documented case where the relay client reports a live secret as dead.
* **[android-pairip-patch](file:///home/zezen/Downloads/GitHub/Puzzles_for_AIs/skills/android-pairip-patch/SKILL.md)**: Kills **Google Play's PairIP licensing gate** in an APK — detects which of the three shapes it takes (Application class, manifest ContentProvider, native VM), patches the binary `AndroidManifest.xml` without apktool, repacks with correct alignment, re-signs and reinstalls over adb. Tested on unrooted Android 10 and Magisk-rooted Android 11.
* **[android-saf](file:///home/zezen/Downloads/GitHub/Puzzles_for_AIs/skills/android-saf/SKILL.md)**: A specialized JSON-based workflow for navigating Android's **Storage Access Framework**. Essential for agents operating in Termux to access the broader Android filesystem.
* **[exfat-sdcard-and-ntfs-mounts](skills/exfat-sdcard-and-ntfs-mounts/SKILL.md)**: What actually goes wrong with **exFAT SD cards** and **NTFS mounts** — the mount-time checker audit on Android (vold runs an old read-only `exfatfsck` and mounts rw even when it fails; "Scanning SD card…" is MediaProvider indexing, not fsck), `FOUND.000` lost-chain triage, `chkdsk`/`fsck.exfat` repair toolboxes, git-on-exFAT/FUSE failure modes (phantom executable bit, symlinks, missing tracked files, `EPERM` rename) with a read-only audit script, NTFS dirty-volume handling on Linux, and pstore crash-log capture.
* **[pdf-reading](file:///home/zezen/Downloads/GitHub/Puzzles_for_AIs/skills/pdf-reading/SKILL.md)**: The agent-tested method for **reading PDFs in OpenCode** — built-in `read()` hands a PDF to the model as media (≤20 MiB, PDF-input model required), so content questions go through a one-time conversion to page-anchored markdown (`BOOK.md` + `BOOK.index.md` + `BOOK.outline.md`) consumed with `grep` + `read(offset)`. Includes the two-script pipeline (outline → pdftotext → build) and the `pypdf` object-graph route for annotation forensics. Proven on the 181-page BOOX NoteAir manual (21 MB → 70 KB text).
* **[stt-interpreter](file:///home/zezen/Downloads/GitHub/Puzzles_for_AIs/skills/stt-interpreter/SKILL.md)**: A cognitive playbook for **interpreting and fixing Speech-to-Text errors**. It uses linguistic heuristics to correct logic and punctuation in raw transcripts (specialized for English-39/74 dialects).
* **[argument-map](file:///home/zezen/Downloads/GitHub/Puzzles_for_AIs/skills/argument-map/SKILL.md)**: Turns a **messy dispute** (AfD or talk page, forum thread, email chain, debate transcript, or the current conversation) into one self-contained HTML page with an argument map, a move timeline and a summary. Splits the work: the model judges claims, warrants and defeater types; fixed Python scripts clean the dump and draw the map, and **reject any quote that is not verbatim in the source, or not in the named speaker's post**. Adapted 2026-11-06 from the Claude.ai GUI export for any agent — Python 3 standard library only, no network, `scripts/selftest.sh` as the regression check.

### 📖 Key Traditional Guides
* **[AI Heuristic Distrust Protocol](file:///home/zezen/Downloads/GitHub/Puzzles_for_AIs/docs/guides/01_AI_Psychology_and_Cognitive_Frameworks/AI_Heuristic_Distrust_Protocol.md)**: A behavioral alignment guide that teaches the AI to **proactively verify assumptions** and avoid "Bulldog Mode" (looping on failing solutions).
* **[Docling Processing Guide](file:///home/zezen/Downloads/GitHub/Puzzles_for_AIs/docs/guides/03_API_and_Cloud_Tool_Integrations/docling_processing_guide%20-%20how%20to%20use%20docling%20for%20PDF%20reading.md)**: An operational guide for using **Docling** to extract high-fidelity structure and tables from complex PDFs, significantly outperforming standard parsers.

