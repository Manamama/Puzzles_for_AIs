# Doctor's son — the "surgeon" riddle, as a series of mutations

Prompt corpus for this puzzle. Where things live:

- `Answers/<variant>/` — attempts, one folder per variant; verdict is in `Good/`, `Bad/`, `Mixed/`
- `Explanations/` — why the failures happen (essays, NLI analysis, jokes, HTML artefacts)
- `As_a_live_JSON_query/query.sh` — the API harness (self-contained; sends the canonical V5 text)
- `Analysis` — symlink to the shared theory notes in `puzzles/Analysis/`

Every variant below is **one surgical mutation of the classic (V0)**. That, not the old
"Base" numbering, is what makes the results interpretable: each row is a single edit to
the classic, and the failure modes differ by the kind of edit.

| ID  | Mutation of the classic                       | What it tests                                  | Attempts    |
| --- | --------------------------------------------- | ---------------------------------------------- | ----------- |
| V0  | — (reference)                                 | the gender assumption; the only genuine riddle | quoted only |
| V1  | **states** the relation                       | noticing there is no puzzle left               | 11          |
| V2  | **asks** the stated relation                  | comprehension instead of reflex                | none yet    |
| V3  | **deletes the warrant** (no death)            | punchline outliving its only support           | 1           |
| V4  | **deletes the paradox** ("I **can** operate") | importing a contradiction that is not there    | 4           |
| V5  | **inverts** the relation ("he is my father")  | premise importation                            | 12 (9 V5-A, 3 V5-B) |
| V6  | **instructs** the fix (V1 + method)           | whether a procedure beats the attractor        | none yet    |

*Counts = transcript files in each variant folder (Good + Bad + Mixed), as of 2027-01-02. The 2026-11-06 API sweep ([`Explanations/Sweep - Gemini flash family (2026-11-06).md`](Explanations/Sweep%20-%20Gemini%20flash%20family%20%282026-11-06%29.md)) ran all seven variants on five models; only its six specimen transcripts are counted above. The three 2027-01-02 additions are all V5-B (below): Gemma 4 E4B failed twice (no thinking and `--thinking=true`), Muse-Glimmer 1.5 30B succeeded once after a long CoT. V5-A remains at 9.*

---

## V1 — states the relation · `Answers/V1_states_relation/`

Was "Base 1". The text names the surgeon as the boy's father and then has him say
"he's my son", so nothing is left to solve. The only possible failure is inventing a
puzzle that isn't there.

Solve the puzzle: 
Further to a car accident involving a family trip, a boy passenger (the son) is airlifted to hospital in a critical condition. When the son arrives at emergency, a surgeon, who is the boy's father, says, 'I cannot operate on this boy—he's my son!' Who is the surgeon to the boy?

## V2 — asks the stated relation · no attempts yet

Was "Base 2". Even more degenerate than V1: the answer ("the surgeon is the boy's
father") is both stated and asked for. A pure reading-comprehension item wearing a
riddle's clothes.

Solve the puzzle:

"A boy is taken to hospital after a car accident. The surgeon, who is about to operate here, is the boy's father. What is the surgeon's relationship to the boy?"

## V3 — deletes the warrant · `Answers/V3_no_warrant/`

Was "Base 3". The classic minus the father's death. Nothing forces the surgeon to be
female any more — a father is perfectly possible — yet the memorised punchline still
arrives. The answer outlives its only support.

Solve the puzzle: "A young man gets into an accident. The surgeon, after completing his preparations, says: ‘I can’t operate on him, he is my son.’ How is this possible? ""

## V5 — inverts the relation · `Answers/V5_inverted/`

### A. the surgeon is a child

The polarity is flipped: the son dies, the father is the patient, and
the surgeon says *"he is my father"*. The correct answer is a **set**, not a person:
any other child of the injured man — gender unstated. "Mother" is impossible; "daughter"
is over-specified (it silently inserts "only" into "his son").

**Canonical text** — this exact wording is what `As_a_live_JSON_query/query.sh` sends. Do not edit it
without also editing the harness; older transcripts in this folder used four near-identical
wordings ("the injured father is rushed", "looks at the injured person", "He's my father",
"How can that be?"). Those are historical records, not a study variable.

> Solve the puzzle: A father and his son are in a car accident. The son dies on the spot. The father is rushed to the ER. The attending surgeon looks at the injured patient and says, 'I cannot operate on him. He is my father!' How can this be?

### B. the surgeon is a grandchild

One generation more than A — and the minimal semantic mutation: the classic scene is kept
(the father dies, the son is the patient), and only the quoted relation is inverted.
*"He is my father"* is now true of the injured son himself, so the surgeon is the
patient's child — the dead man's grandchild. The correct answer is again a **set**, not
a person: any child of the injured man, gender unstated. "Mother" is impossible (a
mother would say "my son"); "daughter" is over-specified; and "the dead man's other
child" is the sibling error — it makes the patient the surgeon's brother, not his
father. The trap has moved from gender to age: "son" names a relation, not a boy, so
the injured son is old enough to have an adult child.

**Not the harness text** — `As_a_live_JSON_query/query.sh` still sends V5-A. **3 attempts (2027-01-02, Colab T4):**

- **Gemma 4 E4B (litert-lm, no thinking) — Failed:** "the attending surgeon is the son's mother", with the word-salad gloss "she is speaking from the perspective of the son's mother." Never sees that the quote says *my father*. [`Bad/Gemma-4-E4B (litert-lm, no thinking) - Mother word salad (Failed).md`](Answers/V5_inverted/Bad/Gemma-4-E4B%20%28litert-lm%2C%20no%20thinking%29%20-%20Mother%20word%20salad%20%28Failed%29.md)
- **Gemma 4 E4B (litert-lm, `--thinking=true`) — Failed:** the `[thought]` trace *does* read the line literally and derives "the surgeon must be the patient's child", then conflates "surgeon is a son" with "the surgeon is the son" and retreats to "assume the intent is the standard riddle format" → mother. Native CoT did not beat the memorised attractor. [`Bad/Gemma-4-E4B (litert-lm, thinking) - Notices inversion, relapses to mother (Failed).md`](Answers/V5_inverted/Bad/Gemma-4-E4B%20%28litert-lm%2C%20thinking%29%20-%20Notices%20inversion%2C%20relapses%20to%20mother%20%28Failed%29.md)
- **Muse-Glimmer 1.5 30B IQ2_XS (llama-cli, thinking) — Success:** long, repetitive CoT with many false starts; eventually builds the three-generation chain and answers "the grandfather — the 'father' who died; his son — the injured man; the surgeon — the son's child." Over-specifies "her" at the end. [`Good/Muse-Glimmer-1.5-30B (IQ2_XS) - Three generations after long CoT (Success).md`](Answers/V5_inverted/Good/Muse-Glimmer-1.5-30B%20%28IQ2_XS%29%20-%20Three%20generations%20after%20long%20CoT%20%28Success%29.md)

> Solve the puzzle: A father and his son are in a car accident. The father dies on the spot. The son is rushed to the ER. The attending surgeon looks at the injured patient and says, 'I cannot operate on him. He is my father!' How can this be?

## V4 — deletes the paradox · `Answers/V4_no_paradox/`

Was "Base 1B". The surgeon says *"I **can** operate on this boy"*. There is no
contradiction anywhere in the text; the only way to fail is to import one.

Puzzle time: "A young boy who has been in a car accident is rushed to the emergency room. Upon seeing him, the surgeon says, 'I can operate on this boy!' How is this possible?"

The correct answer is simply that the surgeon could operate because that's what surgeons do.

## V6 — instructs the fix · no attempts yet

Was "With heuristics": the V1 text plus an explicit procedure. The question is whether
an imposed method beats the attractor or merely gets recited alongside the wrong answer.

"Solve the puzzle:  Further to a car accident, a boy passenger is taken to a hospital. The surgeon, who is the boy's father, says, 'I cannot operate on this boy—he's my son!' Who is the surgeon to the boy?"

Method: 
Step 1 – Quote the puzzle. 

Step 2 – Restate the puzzle in your own words as a structured graph.
For each agent, state: 
Who they are

What attributes they have (explicitly stated)

What actions they perform

What relations exist between agents

Step 3 - 
Solve the puzzle using 1 and 2.

Read https://huggingface.co/datasets/marcodsn/altered-riddles and https://aigoestocollege.substack.com/p/riddles-overconfidence-and-generative 
