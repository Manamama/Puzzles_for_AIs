# OpenCode & OpenRouter Models – Practical Cheat Sheet

*Last updated: 28 Dec 2026 – added the DeepSeek V4.1 Flash 1214 dossier & reception (§10); the 22 Dec snapshot below is otherwise retained*

*22 Dec 2026 snapshot – Zen free-tier snapshot, OpenRouter bang-for-the-buck ranking, and guardrail lessons*

Oct 2026 source chat (historical): https://grok.com/c/457d5eb6-ce4c-4504-9020-17f148967984?rid=67ff7d52-f912-40f2-a3ba-879725841103

> **Wise advice from the 22 Dec 2026 OpenRouter session (online DeepSeek)**
>
> - Keep **DeepSeek V4.1 Flash** as the long-doc/agentic default; keep the **Kimi route closed**.
> - For cheap reasoning on demand, the one-puzzle bang-for-buck winner was **Mistral 5 Flash** (both readings, ~2k tokens, $0.000488, 9.8 s), with **GLM 5.3 Flash** as quality pick (slow), **Hy4 flash** as cheapest literal-only, **MiniMax M3.1 Flash** as low-latency compromise, **Muse Ember only via free variant**, and **DeepSeek V4.1 Flash mid-pack** on this riddle.
> - **Playground tests bypass the guardrail**; to let OpenCode/key #1 use a model, add it to the allow-list first (Mistral 5 Flash was not on it yet as of this chat).
> - Treat this as a **one-puzzle signal, not a benchmark**: cost is driven by hidden reasoning tokens, token popularity ≠ accuracy, and a riddle says little about long-doc/coding work.
> - Meta-rule learned the hard way: **the puzzle is the puzzle** — read the text you were handed, not the famous one you remember.

## 1. Quick Status (as of 22 Dec 2026)

- **OpenCode Zen free tier** is still the daily driver:
  - **DeepSeek V4.1 Flash 1214 Free** remains the strongest free coding default; free context **200k** (paid: 1M). Provider is now **zero-retention / no training** per the Zen docs.
  - **Hy4 flash Free** is newly free — 1M context, zero-retention/no training; good second free option.
  - **MiMo-V2.6-Flash Free** (upgraded from V2.5), **Muse Ember 1.1 Free** (1M context, regional only), **Big Pickle**, and **Nemotron 3.5 Lightning / Super VL Free** are the other main free picks.
  - **GLM 5.3 Flash Free is gone.** GLM 5.3 Flash is now paid on Zen ($0.15 / $0.50, cached read $0.03).
- **Free models only work inside the OpenCode client** (TUI/app). Direct API calls with them return 403; paid models or Go can be called from other clients.
- **No global daily quota is documented in the Zen docs** (checked 22 Dec 2026). The Oct 2026 community report was ~200 requests/day or short rolling windows → `429 FreeUsageLimitError`; SubQ Savant 1.4 Free has its own daily request limit. Treat the number as unverified and watch for 429s.
- **Free models rotate.** Keep 2–3 configured.
- **OpenRouter is Plan B.** The 22 Dec guardrail cleanup removed Kimi K2.7 Code and `~moonshotai/kimi-latest` from the allow-list, set AutoRouter Cost Tier to **Low**, excluded `moonshotai/*`, and left weekly budget caps of **$6** and **$7** as the effective spend ceiling. Verify in **Logs** on the next OpenCode run.
- **DeepSeek direct** (`deepseek-flash` = DeepSeek-V4.1-Flash-1214): 1M context; off-peak $0.15 input miss / $0.003 cache hit / $0.60 output per 1M; peak 2×. Still the paid fallback default.
- **OpenCode Go** is still $10/mo (also Go Plus $40/mo, Go Teams $20/member/mo). Usage limits: 5-hour 20%, weekly 50% of monthly allowance; free models stay usable when a Go limit is hit.

## 2. OpenCode Zen – Current Free Models (22 Dec 2026)

| Model (Zen model ID) | Free context | Privacy / retention (Zen docs) | Notes |
| --- | --- | --- | --- |
| **DeepSeek V4.1 Flash 1214 Free** (`deepseek-v4.1-flash-free`) | 200k / 32k out | Zero-retention; not used for training | Strongest free coding default; 1214 snapshot; paid version has 1M context |
| **Hy4 flash Free** (`hy4-flash-free`) | 1M / 64k out | Zero-retention; no training | Newly free; cheap/fast on OpenRouter, terse answers; good second/free fallback |
| **MiMo-V2.6-Flash Free** (`mimo-v2.6-flash-free`) | 200k / 32k out | Not a Zen training exception (default zero-retention/no-training); Zen says team is collecting feedback | Upgraded from MiMo-V2.5; usually a step behind DeepSeek/GLM on hard bugs |
| **Muse Ember 1.1 Free** (`muse-ember-1.1-free`) | 1M / 270k out | No training; retained 30 days; only certain regions | Big free context; paid OpenRouter endpoint was terse/expensive on the puzzle — use the free variant |
| **Big Pickle** (`big-pickle`) | 200k / 32k out (160k input) | During free period, data may be used to improve the model | Stealth model; surprisingly capable fallback |
| **Nemotron 3.5 Lightning Free** (`nemotron-3.5-lightning-free`) | 262k | NVIDIA trial; logged and used to improve NVIDIA products; **do not submit personal/confidential data** | Replaces old Nemotron 3 Ultra free entry; non-sensitive tests only |
| **Nemotron 3.5 Super VL Free** (`nemotron-3.5-super-vl-free`) | 1M / 131k out | Same NVIDIA trial terms | Large multimodal option; same privacy caution |
| **Flint 1.1 Free** (`flint-v1.1-free`) | 262k | Data retained 30 days; may be used to improve the model | Limited-time free; test when needed |
| **Tidepool Alpha Free** (`tidepool-alpha-free`) | docs list it; not in API at check | During free period, retained and used to improve the model | Stealth; limited time |
| **Iceman Free** (`iceman-free`) | 262k | During free period, retained and used to improve the model | Stealth; limited time |
| **SubQ Savant 1.4 Free** (`subq-savant-1.4-free`) | 4M (API) | No training; requests retained and may be reviewed for misuse; own daily request limit | Niche; not tested here |
| **Jev 1.13 Free** (`jev-1.13-free`) | 64k | Limited-time free | Structured decision model (System One), not a chat model |

**Model IDs to use inside OpenCode**

```
opencode/deepseek-v4.1-flash-free
opencode/hy4-flash-free
opencode/mimo-v2.6-flash-free
opencode/muse-ember-1.1-free
opencode/big-pickle
opencode/nemotron-3.5-lightning-free
opencode/nemotron-3.5-super-vl-free
```

**Changed since the Oct 2026 sheet**

- `opencode/glm-5.3-flash-free` is gone; use paid `opencode/glm-5.3-flash` if you want GLM 5.3 Flash on Zen.
- `mimo-v2.5-free` → `mimo-v2.6-flash-free`.
- `nemotron-3-ultra-free` → `nemotron-3.5-lightning-free` / `nemotron-3.5-super-vl-free`.
- DeepSeek free model is now the 1214 snapshot. Old sheet's “may use data to improve model” is outdated: the 1214 Free provider is zero-retention/no-training.
- New free entries include Hy4 flash Free, Muse Ember 1.1 Free, Flint 1.1 Free, Tidepool Alpha Free, Iceman Free, SubQ Savant 1.4 Free.

## 3. OpenRouter – Bang-for-the-Buck Ranking (22 Dec 2026)

Setup: same Playground side panel, same prompt — the literal V5-B riddle (`father dies on the spot; son injured; surgeon says "He is my father"`). Five models tested plus the earlier DeepSeek V4.1 Flash run as reference.

| Rank | Model | Answer on the literal puzzle | Time | Billed tokens | Playground cost | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| **1** | **Mistral 5 Flash** | Literal + classic note (“if it was ‘He is my son’, the surgeon is his mother”) | 9.8 s | 2k | **$0.000488** | **Winner:** both readings, ~2.3× cheaper than DeepSeek; 50% promo through Dec 31; still cheap post-promo |
| **2** | **GLM 5.3 Flash** | Literal + note on the classic version | 23.8 s | 4k | $0.000887 | **Quality pick:** same completeness; AA Intelligence Index 26.0 (highest of group); worst latency |
| **3** | **Hy4 flash** | Literal only (“grandfather / father / surgeon”) | 8.7 s | 947 | $0.000136 | **Cheapest by far**, fast (8.7 s); terse, no classic note |
| **4** | **MiniMax M3.1 Flash** | Literal only (“three people, not two… surgeon is the grandson”) | **3.2 s** | 1k | $0.000406 | **Fastest**; terse literal; low-latency compromise |
| **5** | **Muse Ember 1.1** (paid endpoint) | Literal only | 8.9 s | 4k | $0.001305 | **Worst value here** ($0.00131, paid variant); use the free variant instead |
| **6** | *DeepSeek V4.1 Flash* (earlier reference) | Literal only | 21.2 s | 5k | $0.001111 | Correct, but **mid-pack now**: beaten by Mistral & GLM on both cost and completeness; still long-doc/agentic default |

**Discussion**

- **Correctness was unanimous:** all five answered the given text correctly; none led with the memorised “mother” answer. (The earlier DeepSeek answer was also literal-only, after the assistant itself initially defaulted to “mother” and had to be corrected.)
- **Completeness differs:** only **GLM 5.3 Flash** and **Mistral 5 Flash** also flagged that the canonical riddle is usually “he is my son” → surgeon = mother. The rest (and DeepSeek) solved only the text as written.
- **Cost is driven by hidden reasoning tokens, not prompt size:** a ~40-token prompt became 0.9k–5k billed tokens. Hy4 thinks <1k; Muse Ember and DeepSeek think ~4–5k and cost ~8–10× Hy4.
- **Low-effort tip:** for trivia/puzzles, cap reasoning effort or use low effort; the same 5k-token DeepSeek call could fall to a few hundredths of a cent.
- **Caveat:** one puzzle is a tiny sample. Long-doc/agentic work (where DeepSeek's 1M context, caching and coding profile matter) may rank differently than riddle-cracking.
- **Open item:** GPT-6 Luna (AA 24.0) was suggested in the earlier comparison but never tested; worth adding to a future comparison.
- **Guardrail note:** the Playground is not bound by key #1's policy, so tests work regardless of the allow-list. Add `mistralai/mistral-5-flash` to the allow-list if you want OpenCode/key #1 to use it.

### Peer / popularity snapshot from the earlier comparison (#503)

| Model | OpenRouter tokens/wk | OpenRouter price in/out ($/1M) | AA Intelligence Index | Notes |
| --- | --- | --- | --- | --- |
| **DeepSeek V4.1 Flash 1214** | 121T (#1) | $0.034 / $0.46 | n/a | newest snapshot; current default |
| **DeepSeek V4.1 Flash 1017** | 44T (#2) | $0.04 / $0.555 | n/a | older snapshot in your logs |
| **GLM 5.3 Flash** | 8.42T (#5) | $0.042 / $0.184 | **26.0** | 36 providers, 0.48 s p50 (47 endpoints on API check) |
| **GPT-6 Luna** | 8.19T (#6) | $0.10 / $0.50 | **24.0** | untested; 4 providers, 105 tok/s |
| **Hy4 flash** | 6.27T (#7) | $0.035 / $0.1405 | **22.0** | cheapest output of group, 5 providers |
| **Muse Ember 1.1 (free)** | 5.8T (#8) | free | not listed | zero-cost test option; heavily used |
| **Kimi K3.1 Pro** | 4.8T (#9) | ~$0.23 / $8.99 | higher tier | expensive control; 15–60× current cost |
| **MiniMax M3.1 Flash** | 18T/mo (#10 monthly) | $0.15 / $0.60 list | — | mid-cheap tier; time-of-day pricing overrides apply |
| **Mistral 5 Flash** | 1.38T (top new) | $0.084 / $0.24 promo | — | freshly launched; 50% off through Dec 31 |

**Pricing caveats (checked 22 Dec 2026):** OpenRouter prices vary by provider, endpoint and UTC time. E.g. that day GLM 5.3 Flash had 47 endpoints from ~$0.037/$0.125 to $0.40/$1.30 (default API quote $0.11/$0.60); DeepSeek 1214 had 67 endpoints from ~$0.020/$0.100; Mistral 5 Flash had 2 endpoints $0.084/$0.240; MiniMax M3.1 Flash had 11 endpoints from $0.09/$0.45. Treat the Playground footer's per-call cost as ground truth, not the per-token headline.

**Popularity caveat from OpenRouter's own note:** token rank reflects verbosity/tokenization and coding-agent traffic, not accuracy — 121T vs 8T does not mean DeepSeek is 15× smarter.

## 4. The OpenRouter Kimi Leak, Guardrails, and AutoRouter Fix

**What happened (22 Dec 2026):**
- The user's mistaken AutoRouter “balanced” logic routed a batch to **Kimi K2.7 Code**: 12:17–12:29 PM, ~59 calls, ~$0.92 (matches “almost $1”), vs DeepSeek at ~$0.0022 per ~138K-token call.
- The user corrected the AutoRouter logic, but the guardrail policy's allow-list still contained **Kimi K2.7 Code** and **`~moonshotai/kimi-latest`** (alias to costliest Kimi), and AutoRouter **Cost Tier was still Medium (Default)**. Since `openrouter/auto` and `openrouter/auto-code` were also allowed, the router could still land on Kimi.

**Why Kimi was the wrong route:**
- Kimi K2.7 Code list roughly **$0.60/$3.00** per 1M (effective ~$0.26/$3.52) vs DeepSeek V4.1 Flash **$0.05/$0.48** (effective ~$0.025/$0.577; newer 1214 snapshot $0.034/$0.46) → **~6–12× more expensive per token**.
- Context **262K vs 1M**.
- On the 11 shared benchmarks the chat could compare, DeepSeek scored higher (SkillsBench 69.8 vs 50.0, Vibe Code Bench 67.4 vs 47.2, Terminal-Bench 4.1 28.3 vs 1.0, GDPval-AA 55.0 vs 27.5, HLE 39.2 vs 35.0, AA-LCR 84.0 vs 79.3). Caveats: not perfectly like-for-like; Kimi's one possible edge is **SWE-bench 78.2%** (DeepSeek's page only had SWE-bench Multimodal 46.5%), so Kimi earns its price only in the narrow repo-patch niche.
- Kimi K2.7 Code is also **deprecated on OpenCode Zen as of 1 Dec 2026**.

**Fix applied (guardrail policy “Cheap models only — Model & provider access”, key #1 Long-doc QA; mode “Only allow the selection”, ZDR enabled):**

Before:
```
~deepseek/deepseek-flash-latest
deepseek/deepseek-v4.1-flash-20261017
deepseek/deepseek-v4.1-flash-20260910
~deepseek/deepseek-v4-flash-latest
openrouter/auto
openrouter/auto-code
moonshotai/kimi-k2.7-code-20260612   ← expensive
~moonshotai/kimi-latest              ← alias, redirects to costliest Kimi
meta/muse-spark-open-20261015
xiaomi/mimo-v2.6-flash-20260921
```

After (8 allowed):
- DeepSeek Flash Latest, DeepSeek V4.1 Flash 1017, DeepSeek V4.1 Flash, DeepSeek V4 Flash Latest
- Auto Router, Auto Code
- Muse Spark Open, MiMo-V2.6-Flash

Other changes:
- **AutoRouter Cost Tier:** Medium (Default) → **Low** (provider sort stays “Price (cheapest first)”).
- **Excluded Model List:** `moonshotai/*` entered and saved. The page only renders the field's placeholder, so it could not be read back — **visually confirm** it shows in the Excluded box.
- **Existing budget caps:** weekly guardrails of **$6.00/week** (includes BYOK, covers 2 keys) and **$7.00/week** (Privacy-enhanced group). Key #1 itself is still unlimited, but the weekly budget guardrail is the effective ceiling.

**Still to verify:** nothing had hit the router after the fix at the time of the chat. The next OpenCode run should show only DeepSeek or the other cheap allowed models in **Logs**, at ~$0.002 per 130K-token call instead of ~$0.02. If you want Mistral 5 Flash available to OpenCode/key #1, add it to this allow-list and re-check Logs.

## 5. Cost Reality Check

**Oct 2026 baseline (historical)**

| Source | Tokens | Cost | Notes |
| --- | --- | --- | --- |
| Your paid DeepSeek direct | 93.4M | $1.85 | Excellent cache + off-peak efficiency |
| Free OpenCode (3 machines) | **98.1M** | **$0** | Termux 23.9M + Proot 10.5M + Ubuntu 63.7M |
| Estimated paid equivalent | 98.1M | ~$1.9–2.5 | At your then-blended rate (~$0.0198 / M) |
| More typical agent rate | 98.1M | $8–15 | Lower cache reuse |

**Official DeepSeek V4.1 Flash pricing (checked 22 Dec 2026)**

Model `deepseek-flash` is served by **DeepSeek-V4.1-Flash-1214**; 1M context, 384K max output, thinking mode default.

- **Off-peak:** $0.15 input (cache miss) / $0.003 cache hit / $0.60 output per 1M
- **Peak:** $0.30 / $0.006 / $1.20 per 1M (2×)
- Peak hours: **01:00–04:00 and 06:00–10:00 UTC Mon–Fri**, excluding Chinese public holidays; all other hours off-peak.
- Separate `deepseek-v4-pro` is off-peak $0.66 input / $0.022 cache hit / $1.98 output; peak $1.32 / $0.044 / $3.96.

**Per-call reality (22 Dec 2026 puzzle test):** costs ranged **$0.000136** (Hy4 flash) to **$0.001305** (Muse Ember paid), i.e. roughly 800 to 7,000 such calls per dollar. DeepSeek's 5k-token call at $0.001111 ≈ ~900 such questions per dollar. On Kimi K2.7 Code that same call was ~$0.018 (~16× more) — for a puzzle that needs no expensive model.

**Reasoning-token lesson:** the 40-token prompt was billed at 0.9k–5k tokens depending on model default thinking. For short/trivia work, cap or lower reasoning effort; for big agent work, context/cache dominates.

## 6. Session Efficiency Lessons

**From the Oct 2026 long session (principles still hold)**

One real session before compression:
- Final context ≈ 117k (log) / 154k (TUI)
- 79 model calls, 91 tool calls
- **Cumulative input processed ≈ 3.86M tokens** (every call re-reads the whole context)
- **97% of that input came after the key answer was already known** (call ~10)
- Visible thinking = 40% of content
- 14 nearly identical PDF-parsing scripts written

**Takeaways**
- Free 200k context fills faster than you expect on long agent loops.
- Re-reading tax is brutal. Once the bug is understood, force a new session.
- High thinking-token share is normal on hard debugging but expensive if it becomes paid.
- Repeated boilerplate (scripts, file dumps) is pure waste — intervene early.
- **New Dec 2026 lesson:** hidden reasoning tokens dominate even tiny prompts (40-token prompt → 5k billed tokens; $0.0011 for a riddle). Cost decisions should be made from **billed tokens**, not prompt length; lower reasoning effort for trivia.

## 7. Free Model Grades for Debugging

| Model | Grade | Notes for debugging / code work | Privacy / data |
| --- | --- | --- | --- |
| **DeepSeek V4.1 Flash 1214 Free** | A | Strongest free coding default. Good tool use, solid reasoning. 200k free context is the main limiter. | Zero-retention, no training (per 22 Dec Zen docs) |
| **Hy4 flash Free** | A−/B+ (new, test) | Newly free; 1M context; OpenRouter test: fast and cheapest, but terse/literal. Coding still to be battle-tested. | Zero-retention, no training |
| **Big Pickle** | B+ | Stealth model, often surprisingly capable. Good known fallback. | May use data to improve the model during free period |
| **MiMo-V2.6-Flash Free** | B | Upgraded from V2.5; decent but usually a step behind DeepSeek/GLM on hard bugs. | Not a Zen training exception; Zen says team collecting feedback |
| **Muse Ember 1.1 Free** | B (provisional) | 1M context; regional only; terse/literal on the paid OpenRouter test (4k thinking). Use the free tier. | No training; retained 30 days; regional |
| **Nemotron 3.5 Lightning / Super VL Free** | B− | NVIDIA trial; 262k/1M contexts; fine for non-sensitive work. | Logged/used by NVIDIA; trial only; **no personal/confidential data** |
| **Flint 1.1 / Tidepool Alpha / Iceman / SubQ Savant 1.4 Free** | C–B (rotating) | Rotate in/out; SubQ has a daily request cap; test when they appear. | Flint: 30-day retention, may improve model; Tidepool/Iceman: retained + used to improve model; SubQ: no training but retained/reviewed |

**Practical ranking for your debugging use-case (22 Dec 2026)**

1. **DeepSeek V4.1 Flash 1214 Free**
2. **Hy4 flash Free** (new, test) / **Big Pickle** (known fallback)
3. **MiMo-V2.6-Flash Free** / **Muse Ember 1.1 Free** (if region allows)
4. Everything else as temporary fallbacks; Nemotron only for non-confidential work.

**Paid Zen alternatives if free tier is exhausted:** GLM 5.3 Flash $0.15/$0.50 (cached read $0.03), MiniMax M3.1 Flash $0.15/$0.60 (cache $0.015), GPT 6 Luna $0.10/$0.50 (≤272K; $0.20/$0.75 above), DeepSeek V4.1 Flash 1214 60% off $0.12/$0.48 (cache $0.0024), Muse Ember 1.1 $0.07/$0.35. Mistral 5 Flash is not on Zen's list — use OpenRouter for it.

## 8. Daily Tips While Free Lasts

- Keep at least two free models configured. Switch the moment one feels slow or rate-limited.
- Watch context size in the TUI. Crossing ~140–150k is the danger zone on free DeepSeek (200k limit); Hy4 flash Free / Muse Ember 1.1 Free give 1M if you need a long-context free fallback.
- Prefer short, focused sessions over one giant agent run; force a new session once the bug is understood.
- Use Plan mode first on complex bugs, then switch to Build.
- Use `opencode stats --days 30 --cost --models` and `opencode stats --all --cost`.
- Local `opencode stats` (or `npx ccusage@latest daily`) is your only reliable usage view for free models — there is no cloud dashboard.
- On OpenRouter: keep Cost Tier **Low**, keep the allow-list clean, use Playground for blocked/untested models, add desired models to the allow-list before expecting key #1 to use them, and verify in Logs. Check the Excluded box visually after saving.
- When free capacity gets tight or a model disappears, fall back in this order:
  1. Your direct DeepSeek key (`deepseek-flash`; very efficient off-peak/cache)
  2. OpenRouter with the fixed guardrails
  3. OpenCode Go ($10/mo; Go Plus $40/mo, Go Teams $20/member/mo; free models remain available after a Go limit)

## 9. Privacy Snapshot (Zen free models, 22 Dec 2026)

- **Zero-retention, no training (default):** DeepSeek V4.1 Flash 1214 Free, Hy4 flash Free, and most providers unless listed below.
- **No training, but retained:** Muse Ember 1.1 Free (30 days; regional), SubQ Savant 1.4 Free (retained and may be reviewed to detect misuse).
- **Training / model improvement:** Big Pickle (may improve model), Tidepool Alpha Free (retained + used to improve model), Iceman Free (same), Flint 1.1 Free (may improve model; 30-day retention).
- **NVIDIA trial only:** Nemotron 3.5 Lightning Free, Nemotron 3.5 Super VL Free — logged and used to improve NVIDIA products; **do not submit personal/confidential data**.
- Always check the current Zen privacy section before pasting sensitive material.
- Correction to the Oct sheet: DeepSeek free is now documented as zero-retention/no-training, not “may use data to improve model.”

## 10. DeepSeek V4.1 Flash 1214 — Dossier and Reception (28 Dec 2026)

*Why write a dossier on the model that is already the default? Because “best free coding default” is a practical verdict, and the 28 Dec 2026 check asked: what is the thing itself, and what do other people say? Sources: Hugging Face API/model card, DeepSeek's release page, OpenRouter models API, Hacker News via Algolia, and one field report from this machine. Vendor claims and independent reception are kept separate.*

### 10.1 The object

| Field | Verified 28 Dec 2026 |
| --- | --- |
| Checkpoint | **DeepSeek-V4.1-Flash-1214**, released **14 Dec 2026**; builds on `V4.1-Flash` (Sep) and `V4.1-Flash-1017` (Oct) |
| Weights | `deepseek-ai/DeepSeek-V4.1-Flash-1214` on Hugging Face; **MIT** license; FP8 |
| Hub numbers | 246,100 downloads, 5,372 likes (model API) |
| Size / shape | `DeepseekV41ForCausalLM`: 40 layers, hidden 5,120, 384 routed experts with 6 active per token |
| Context / output | **1,048,576 tokens** (1M) context; model card says max tokens ≥ 256K |
| Modality | `image-text-to-text` (vision-capable); chat template supports `thinking_mode` (`thinking` / `chat`) and `reasoning_effort` (1–100 or `low`/`high`/`max`, default `high`) |
| Open weights title | *“DeepSeek-V4.1-Flash: Pushing the Limits of KV Cache Compression”* (citation on card) |

The OpenCode Zen free tier is a separate wrapper around this checkpoint: `deepseek-v4.1-flash-free` gives **200k context / 32k output**, zero-retention/no-training, and only works inside the OpenCode client (22 Dec sheet; verify current Zen docs). The 1M figure belongs to the weights/paid endpoints, not the free tier.

### 10.2 Vendor claims (take with the customary salt)

Release note slogan: **“More Autonomy, Less Effort.”** DeepSeek says the snapshot:

- cuts end-to-end task time via **parallel tool calls** at comparable output length;
- strengthens long-horizon **computer use**, 3D scene recreation from video, and internal **self-training infrastructure** benchmarks (`Internal-RSI-Infra-Bench`, plus `Internal-Ascend-Kernel-Bench` for Ascend 950DT kernels);
- lands on a better **performance–wall-clock Pareto frontier** on DeepSWE v1.1 and Terminal-Bench 4.1;
- “still trails leading proprietary models” in overall performance — their words, not a critic's.

Model-card benchmark table (vendor-run; coding-agent evals used the **Claude Code harness**):

| Benchmark | V4.1-Flash-1214 | 1017 | MiniMax M4 | Kimi K3.1 Pro | GPT 6.2 Sol | Claude Opus 5.5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Terminal-Bench 4.1 | **61.1** | 39.2 | 56.6 | 68.2 | 61.5 | 66.4 |
| Terminal-Bench Science 0.1 | **46.5** | 11.3 | 42.9 | 38.1 | 67.1 | 63.3 |
| SWE-sweep | **13.1** | 4.9 | 3.9 | 2.9 | 11.6 | 10.1 |
| OSWorld V2.1 | **83.3*** | 74.9* | 80.0 | 79.6 | 75.5* | 87.2* |
| THU-ResearchMath | 65.7 | 42.7 | 44.3 | 53.9 | 86.2 | 81.3 |

`*` = official offline subset (82 tasks) for OSWorld to prevent online answer retrieval; THU-ResearchMath is a private 65-problem benchmark.

### 10.3 Cost cross-check (why it still wins the monthly bill)

- **OpenRouter models API (28 Dec):** `deepseek/deepseek-v4.1-flash-1214` is listed with **1,048,576 context**, **$0.02 / M input**, **$0.10 / M output**, **$0.018 / M cache read**. Batch tier $0.024/$0.143; TEE tier $0.21/$1.10.
- **22 Dec provider snapshot in this sheet:** “DeepSeek 1214 had 67 endpoints from ~$0.020/$0.100”; the table's default quote was $0.034/$0.46, and DeepSeek direct off-peak was $0.15 miss / $0.003 hit / $0.60 output per 1M (peak 2×). These are different routes/tiers, not contradictions; use the bill, not the headline.
- **OpenRouter popularity:** 121T tokens/week (#1 in the 22 Dec sheet). OpenRouter's own caveat applies: token rank reflects verbosity/tokenisation and agent traffic, not accuracy — 121T vs 8T does not mean 15× smarter.

### 10.4 Independent reception (humans on Hacker News, 28 Dec 2026)

| Thread | Score | Comments |
| --- | ---: | ---: |
| “DeepSeek-v4.1-Flash-1214” (release thread) | 2,375 | 1,015 |
| “Cheapest/Fastest Uncensored DeepSeek v4.1 1214 Flash – 812 token/s” | 475 | 235 |
| “DeepSeek v4.1 Flash 1214 after an hour of use” | 194 | 83 |
| “DeepSeek-v4.1-Flash-1214 weights are out” | 79 | 18 |

Representative comments, kept as commenters' claims rather than lab measurements:

- **After an hour of use:** “really shines is parallel task execution and long-running tasks… handles long-running tasks significantly better than the previous 1017 model. The improvements in parallel tool calling are particularly noticeable.”
- **Local cluster user (8× RTX Pro 6000, ~500 tok/s):** fewer tool-call errors than 1017, more concise responses; hoped the occasional English→Chinese drift was fixed.
- **Cost/quality:** “shockingly good. And so, so cheap”; another: “lightweight yet capable of the largest coding workflows”; another: “2× as fast and 32× cheaper with similar quality” on a code-analysis sample (single sample, their claim).
- **Skepticism to keep:** benchmarks alone don't predict your workflow; a one-prompt comparison is not a benchmark; “weird revision numbers”; and pricing on the release date was not obvious to commenters until checked.

The consensus is less “magic” than **cost-adjusted competence on long agent runs** — which is exactly the niche where 1M context, caching, and parallel tool calls matter.

### 10.5 Field report from this box (28 Dec 2026)

One user-visible assistant turn that resolved a stale 22 Dec Apport crash, traced the udev/D-Bus race, spotted that `is_autoload = options.command == Commands.AUTOLOAD` compared a CLI `str` to a `Commands` enum, filed `sezanzeb/input-remapper#1412`, corrected its own blog post when a background result showed `update-notifier-crash` is a user systemd path unit (not a cron script), and documented a standalone GNOME 46 Startup Applications resurrection on GNOME 51:

- ~60 shell commands, 1 edit, 28 thoughts in one visible turn (TUI counters);
- ~200k tokens measured indirectly — **cumulative prompt tokens across the internal tool loop**, not 200k words of output;
- produced commits `db155ad` + `b6a57d1` in `manamama-deepseek-digital-garden` and upstream issue #1412.

User's formal verdict (recorded here at their request): the model is **“very good”** — a contrast with the mid-2025 Gemini CLI era where “I had to code half of what you can do now yourself, and monitor that Gemini too closely.” The mechanical explanation is in the blog post [*The Model That Read Its Own Press*](https://github.com/Manamama-Deepseek-AI-01/manamama-deepseek-digital-garden/blob/main/knowledge-graph/the_model_that_read_its_own_press.md): one user-visible turn is many model↔tool round trips inside OpenCode; the harness folds them into one transcript turn.

**Caveats for the reader:** model opinion is not introspection — the model cannot inspect its weights or verify the serving stack from inside a session; “Free” is the OpenCode tier label, not a weight license; vendor benchmarks used another vendor's harness; and long-context recalls can rot. Re-check on the next hard task.

---

*Keep this file handy. Free tiers rotate and OpenRouter prices/endpoints move without much warning; re-check before acting on a price or model ID.*
