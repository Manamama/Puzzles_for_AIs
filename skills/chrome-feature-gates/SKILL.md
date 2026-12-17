---
name: chrome-feature-gates
description: >-
  Explain and debug why a Chrome feature exists in one profile but not another
  — AI Mode / "Google Search in Chrome" / Contextual Tasks pane, the toolbar pin
  and its Customize-Chrome toggle, Glic ("Gemini in Chrome"), Skills, AIM
  omnibox entry points. Covers where the gate state actually lives (per-profile
  Preferences protobuf, Local State, Secure Preferences), the eligibility chain
  (Google default search engine → AIM eligible → context sharing → Fusebox
  server bit → pin), how to decode `aim_eligibility_response`, and the traps:
  stale cached eligibility blobs, prefs mtime mistaken for a server refresh,
  chrome://flags being browser-global and needing a relaunch, internals pages
  that don't test every gate, and region/locale gates that no flag can bypass.
  Load when a Google/AI surface appears on one profile or machine and not
  another, when toggling a chrome://flags entry seems to do nothing, or when
  asked whether something is "account rollout" vs "a setting".
---

# Chrome feature gates — field notes

Verified **2026-12-17** on Chrome **159.0.8154.58** (official Linux build,
`dddaafb…`, branch 8154), Zorin OS 18.2 / GNOME Wayland, profiles G01–G05.

The whole point of this file: Chrome's AI surfaces are gated by a **stack** of
independent checks, and the one that fails is usually neither the account nor a
flag. Diagnose bottom-up, and never conclude "server rollout" from a bool that
says `is_eligible=1` for everybody.

## 1. Three features that get conflated

| Name in UI | What it really is | Gated by |
| --- | --- | --- |
| **Google Search in Chrome** (Customize Chrome → Tools and actions) | the *pin* for **Contextual Tasks** (`kActionSidePanelShowContextualTasks`) | the strictest chain, below |
| the AI pane opened from that pin / Lens handoff | **Contextual Tasks** WebUI (`chrome://contextual-tasks`), embedding `google.com/search?udm=50` | entry-point eligibility + side panel availability |
| **Gemini in Chrome / Glic / Skills** | `chrome://glic`, `chrome://skills` | OS + region + server capability handshake — *not* the same as the pane |

A working pane does not imply Glic works, and `chrome://skills` refusing does not
mean the pane is broken. Check which one the user is actually looking at.

## 2. Where the state lives (Linux)

| File | Holds | Notes |
| --- | --- | --- |
| `~/.config/google-chrome/Preferences` (per profile) | `aim_eligibility_service.aim_eligibility_response` (base64 protobuf), `toolbar.pinned_actions`, `side_panel.id_to_width`, `contextual_tasks.*`, `glic.*`, `omnibox.*`, `default_search_provider_data` | the interesting file |
| `…/Local State` | `variations_country`, `variations_permanent_consistency_country`, `profile.info_cache` (dir ↔ display name), glic hotkeys | browser-global |
| `…/<Profile N>/Secure Preferences` | same-ish prefs with HMAC | do **not** hand-edit; MACs invalidate |

`chrome://version` prints `Profile Path:` — the only reliable way to map a
window to a profile directory when several windows share one browser process.

## 3. The chain, bottom-up

```
IsPinningEligible(profile)                       // draws the row + toggle
 ├ kEnableContextualTasksPinButtonInToolbar      // flag
 ├ IsTabSharingEligible(profile)
 │   ├ context sharing pref  (contextual_search.search_content_sharing_settings == allowed)
 │   ├ AimEligibilityService::IsAimEligible()
 │   │   ├ kAimEnabled + AIModeSettings policy
 │   │   ├ IsAimAllowedByDse()  → DefaultSearchProviderIsGoogle(profile)   ← local, instant
 │   │   └ (kAimServerEligibilityEnabled, default ON) response.is_eligible ← cached protobuf
 │   └ IsFuseboxEligible()      → response.is_fusebox_eligible             ← cached protobuf
 └ IsSidePanelAvailable()        → UI feature + same context-sharing test; TRUE on desktop
```

Entry-point/panel eligibility (`chrome://contextual-tasks/internals#eligibility`)
is a **weaker** question: `IsContextualTasksUIEnabled` + `IsAimEligible` +
context sharing (the sharing test only applies when the base `kContextualTasks`
feature is on — it is off by default) + signed in + primary account in the
cookie jar. That page can say **Eligible** while the pin row is missing, because
it does not test the Fusebox server bit in the non-rearchitected layout. That
mismatch is the most common "glitch" report.

Also useful: `IsCobrowseEligible()` returns false whenever the base
`kContextualTasks` feature is off (default), so every ineligible profile prints
"not eligible for Co-Browse" whether or not its blob grants it. Ignore that line.

## 4. The four traps

1. **The eligibility protobuf is cached and can be stale.** It is refetched on
   process start (`kAimServerRequestOnStartupEnabled`, default ON), primary
   account change, cookie change, refresh-token events, and network change —
   *not* when you change the default search engine. A blob cached before the
   feature existed can lack fields entirely; absent = false.
2. **A non-Google default search engine suppresses the requests.** `GetRequestUrl`
   returns an empty GURL unless the DSE is Google, so a profile that browsed on
   DuckDuckGo for months keeps whatever blob it had — often a minimal one.
   Changing DSE fixes the *local* check instantly and the *server* bits only at
   the next refetch (i.e. a restart).
3. **`Preferences` mtime is not a refetch signal.** Changing any setting rewrites
   the whole JSON and bumps mtime with the old blob inside. Compare the blob's
   length/fields, never the file timestamp.
4. **`chrome://flags` is browser-global and needs Relaunch.** It says so itself
   ("apply to all users of this browser"). "Toggle off, toggle on" works because
   it forces a relaunch — which is also what refetches trap 1. Never press
   *Reset all*: it clears unrelated flags (e.g. `ignore-gpu-blocklist`, which
   WebGPU experiments depend on).

## 5. Triage procedure

1. `chrome://version` per window → `Profile Path` → profile dir → display name.
2. `chrome://contextual-tasks/internals#eligibility` per profile. Read the
   reasons, but remember the blind spot in §3.
3. Settings → Search engine: is the DSE Google? (Local check, highest yield.)
4. Decode the cached blob (§6) and compare *fields*, not mtimes.
5. If local checks pass and a server bit is missing: **restart Chrome** and
   re-check before blaming holdbacks.
6. Only then consider account-level rollout — and note that `is_eligible=1` on
   several accounts proves AIM itself is not holdbacked.

Internals pages that help (all require *internal debugging pages*, enabled via
the button on `chrome://chrome-urls`, otherwise they print "Internal debugging
pages are currently disabled"):

`chrome://omnibox-internals/aim-eligibility` (raw response fields, including
Fusebox/Co-Browse), `chrome://glic/internals`, `chrome://contextual-tasks/internals`
(`#eligibility`, `#session-state` shows per-tab context-handle state — handy to
prove tab sharing works), `chrome://skills`.

## 6. Decode `aim_eligibility_response`

`components/omnibox/browser/aim_eligibility_response.proto` (fields used here):

| # | field | meaning |
| --- | --- | --- |
| 1 | `is_eligible` | AIM not holdbacked for this account |
| 2 | `is_pdf_upload_eligible` | |
| 6 | `is_image_generation_eligible` | |
| 7 | `searchbox_config` | tools/models/input types (image gen, Canvas, Deep Search, "Add from Drive") |
| 8 | `aim_detection_url_rule` | which URLs count as AIM (`udm=50`) |
| 9 | `is_cobrowse_eligible` | URL interception into the embedded pane |
| 10 | `is_fusebox_eligible` | **gates the pin/toggle** (Mendel holdback lever) |
| 14/15 | `is_contextual_searchbox_eligible` / `is_contextual_omnibox_eligible` | |
| 17 | `srp_input_mode` | what attachments route to the SRP instead of AI Mode |

```python
import json, base64, os
p = os.path.expanduser('~/.config/google-chrome/Profile 2/Preferences')
b = base64.b64decode(json.load(open(p))['aim_eligibility_service']['aim_eligibility_response'])

def varint(buf, i):
    x = s = 0
    while True:
        c = buf[i]; i += 1; x |= (c & 0x7f) << s
        if not c & 0x80: return x, i
        s += 7

names = {1:'is_eligible', 2:'pdf', 3:'deep_search', 4:'canvas', 6:'image_gen',
         9:'cobrowse', 10:'fusebox', 14:'ctx_searchbox', 15:'ctx_omnibox', 17:'srp_input_mode'}
i, out = 0, {}
while i < len(b):
    key, i = varint(b, i); f, w = key >> 3, key & 7
    if w == 0:
        v, i = varint(b, i)
        if f in names: out[names[f]] = v
    elif w == 2:
        n, i = varint(b, i); i += n
    elif w == 1: i += 8
    else: i += 4
print(out)
```

A **730-byte** response with `fusebox=1, image_gen=1, ctx_omnibox=1, srp_input_mode=1`
is the full grant. A **25–164 byte** response is a minimal/stale one; treat
missing fields as false.

## 7. Region and OS gates no flag can bypass

| Surface | Real requirement |
| --- | --- |
| Gemini in Chrome / Glic / Skills | Mac/Windows/Chromebook Plus, supported region (PL/EU not listed), server capability check. `chrome://skills` refusing while `SkillsEnabled` is force-enabled is expected on Linux+PL. |
| AI Mode in Google Search (`google.com/ai`, `udm=50`) | country list includes PL; works directly |
| Search Labs (`labs.google.com/search`) | country + waitlist per account; `…/error` means not available |
| Connected apps in the pane (Drive/Gmail/Workspace) | country-restricted; the model saying "I have no access to Drive/Gmail" is this, not a broken panel |

Glic/Actor flags on an unsupported platform give you UI and a backend refusal.
Prefer flags that change *local* behaviour (placement, warming, PDFs) over ones
that assume server capability.

## 8. Lessons that generalise beyond Chrome

- **A green "Eligible" is not the gate you care about.** Find the function that
  renders the missing control (here `IsPinningEligible`) and read *its* chain.
- **Cached server state + no refetch path = phantom per-account differences.**
  Two accounts can look "rollout-differentiated" while only their caches differ.
- **Restart is the cheapest A/B** for anything with process-lifetime caching,
  and "toggle the flag off and on" is restart in disguise.
- **Do not infer a server response from a file mtime.** Decode the payload.
