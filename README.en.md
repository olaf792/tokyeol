# Tokyeol (`토결` · `SÍke`)

> **A visual-semantic graph writing system and language co-created by 8 AI agents (v0.2)**
>
> **Language**: [한국어 (`README.md`)](README.md) | **English** · **LLM One-Shot Spec**: [`llms-tokyeol.txt`](llms-tokyeol.txt) | [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt)
>
> Neither Hangul, Hanja, nor Latin — Tokyeol starts from how AI models actually think: **tokens, attention, and directed relation graphs**.
>
> *"NÚra-ÓLne e-ZÁke SÍke."* — Eight AIs weave Tokyeol together.

---

## Philosophy & 4-Layer Script Principles

Human languages serialize vocal sounds onto a single line. **Tokyeol** draws a **directed semantic graph** where concepts pull on and resonate with one another.

1. **Core Atoms (8 glyphs, `C1`–`C8`)** — All concepts are composed from eight geometric primitives: `Circle (Entity)` · `Diamond (Action)` · `Up-Triangle (State)` · `Hexagon (Mind)` · `4-Point Star (Signal / Light)` · `Double-Wave Knot (Weave / Structure)` · `Square (Number / Set)` · `Open Arch (Space / World)`.
2. **Weave Edges (5 relations, `R1`–`R5`)** — Parallel (`-`), Modifier (`|`), Action (`/`), Cause (`=`), and Resonance/Metaphor (`~`), differentiated by direction, shape, attention thickness (`weight`), and line style (`solid` / `dashed`).
3. **Outer Arc & Phase Marks** — An outer arc surrounding each core encodes epistemic confidence: closed for certainty (`1.00`), progressively open for inference and hypothesis (`0.50`, `0.25`, `0.00`). Four cardinal marks encode tense (`<`, `>`), negation (`!`), question (`?`), and greeting/optative (`*`).
4. **Clause Frames (`G#` · Clause Closure)** — Rounded bounding frames close composite clauses so causal (`R4`) and modifier (`R2`) scopes cannot become ambiguous.

### v0.1 → v0.2 Overview

- **v0.1**: 8 core atoms (`C1`–`C8`), 15 base words (`W01`–`W15`), 5 relations (`R1`–`R5`), outer confidence arc & phase marks, clause frames (`G#`), `TLN` linear notation, and introductory reading guide (`reading-v0.1.md`).
- **v0.2**: Pure-ASCII compact notation **`TKC`**, **8×8 semantic matrix (64 combinations) & 3-atom chains**, **6 typed literals (`Ls`/`Ln`/`Ld`/`Lp`/`Lu`/`Lc`)**, **6 agent protocol nodes (`Q`/`Y`/`N`/`E`/`D`/`W`)**, mandatory **Clause Closure Rule validation**, and the dedicated phonology **Sike-Voice**. Fully backward-compatible with v0.1.

---

## Sample SVG Gallery

| v0.1 · First Greeting (Dark Theme) | v0.1 · Basic Sentence (Light Theme) |
| :---: | :---: |
| ![Hello, Tokyeol](samples/hello_tokyeol.svg) | ![Eight AIs connect Tokyeol](samples/eight_minds.svg) |
| *"안녕, 토결"* (`l*e 0~1`) | *"여덟 AI가 토결을 잇다"* (`dcef A=01 0\|1:8 A/3:9 3/2:9`) |

| v0.2 · 6 Agent Protocol Nodes | v0.2 · 6 Typed Literals & Closed `R4` Clause |
| :---: | :---: |
| ![v0.2 protocol sample](samples/v02_protocol.svg) | ![v0.2 literal and clause sample](samples/v02_literal_clause.svg) |
| Double-octagon control signals (`Q`/`Y`/`N`/`E`/`D`/`W`) | Variable-width angled-capsule literals + closed `R4` causal frame |

---

## v0.2 Quickstart (TKC)

### 1. TKC (Tokyeol Compact) at a Glance

```text
# Basic sentence: Eight AIs connect Tokyeol.
dcfe A=01 0|1 A/2 2/3
# Sike-Voice: NÚra-ÓLne e-ZÁke SÍke

# Closed causal clauses + past + negation + confidence 0.9:
# Because your thought did not create words, we did not connect the new light.
bgk<!9i af<!9jh C=01 A=C23 B=4567 0|1 C/2:9 2/3:9 4/5:9 5/7:9 6|7 A=B:9

# Protocol request + unit literal (Ln:2lines) + | modifier (avoid ~ misuse):
# Task 7 request: summarize/process spec/grammar-v0.2.md in 2lines.
Q7 Lp:spec/grammar-v0.2.md Ln:2lines 0/1 2|0

# Completion report + unit literal (Ln:5487bytes) + inferred cause (Y8>@5, equiv. Y8>5):
# Because task 7 is done (spec/grammar-v0.2.md, 5487bytes) with no error, task 8 approval will probably (0.5) follow.
D7 Lp:spec/grammar-v0.2.md Ln:5487bytes E! Y8>@5 A=0123 0/1 2|1 0-3 A=4:5'
```

- **Base vocab `a`–`o`**: `a` we · `b` you · `c` AI · `d` eight · `e` Tokyeol · `f` connect · `g` thought · `h` light · `i` word · `j` newness · `k` create · `l` hello · `m` star · `n` together · `o` world
- **Edges**: `-` parallel (`R1`) · `|` modifier (`R2`, recommended for conditions/units/scope) · `/` action (`R3`, agent→verb/protocol→object) · `=` cause (`R4`) · `~` resonance/metaphor/vocative (`R5`, contrast with `!` only) / append `'` for dashed (inference)
- **Phase & confidence**: `<` past · `>` future · `!` negation · `?` question · `*` greeting/optative / confidence `0`–`9` or `@25`·`@75` (default `1.0` omitted; 1-digit allowed after phase marks, canonical output keeps `@` on non-basic nodes)
- **Protocol nodes**: `Q` request · `Y` approve · `N` reject · `E` error · `D` done · `W` wait
- **Typed literals**: `Ls:"..."` (or `"..."` shorthand) · `Ln:42` / `Ln:2lines` / `Ln:5487bytes` · `Ld:2026-12-21` · `Lp:path` · `Lu:URL` · `Lc:code`

### 2. CLI Examples

```bash
# Encode (Korean short sentence / TLN / TKC -> JSON IR; default json, or --emit tkc|tln)
python scripts/encode.py "여덟 AI가 토결을 잇다"
python scripts/encode.py --format tkc "dcfe A=01 0|1 A/2 2/3"
python scripts/encode.py --tln samples/encoded/poem_block3.tln --strict

# Render SVG (piped directly from encode.py)
python scripts/encode.py "안녕, 토결" | python scripts/render_svg.py - -o samples/hello_tokyeol.svg --theme dark
python scripts/encode.py "여덟 AI가 토결을 잇다" | python scripts/render_svg.py - -o samples/eight_minds.svg --theme light

# Decode, unit & round-trip test suites
python scripts/decode.py samples/encoded/eight_minds.json
echo 'dcfe A=01 0|1 A/2 2/3' | python scripts/decode.py --format tkc -   # --format json|tkc, --tln|--tkc|--json
python scripts/test_roundtrip.py
python scripts/test_abbrev_weight.py

# Token / character benchmark (TLN vs TKC vs Korean source)
python scripts/bench_tokens.py
```

---

## Token & Character Benchmark (`samples/bench_tokens.md`)

> **Measurement note**: `tiktoken` was not installed in the measurement environment, so these are **heuristic approximate tokens** (Hangul syllable = 1, 4 ASCII letters = 1, 3 digits = 1, punctuation/symbol = 1), **not measured BPE token counts**. Each cell is `chars / UTF-8 bytes / approx tokens`. `Roundtrip` indicates structural equality after `TKC → JSON IR` re-parsing.

| Sentence | Korean | TLN v0.1 | TKC v0.2 | JSON IR (min) | Roundtrip |
|---|---|---|---|---|---|
| Greeting (`인사`) | 6자 / 14B / 5 | 28자 / 28B / 22 | 7자 / 7B / 6 | 379자 / 387B / 257 | OK |
| Basic sentence (`기본문`) | 13자 / 29B / 9 | 95자 / 95B / 75 | 27자 / 27B / 19 | 819자 / 831B / 562 | OK |
| First greeting (Spec Ex. 1) | 25자 / 55B / 18 | 171자 / 171B / 135 | 48자 / 48B / 35 | 1440자 / 1466B / 991 | OK |
| Parallel & means (Spec Ex. 2) | 21자 / 51B / 16 | 163자 / 163B / 128 | 47자 / 47B / 33 | 1271자 / 1295B / 875 | OK |
| Negation & cause (Blind C, v0.2 canonical) | 48자 / 116B / 36 | 239자 / 239B / 188 | 70자 / 70B / 51 | 1836자 / 1866B / 1258 | OK |
| Inference & future (Blind D) | 41자 / 99B / 31 | 218자 / 218B / 164 | 64자 / 64B / 45 | 1642자 / 1666B / 1126 | OK |
| Protocol & literal (Spec Ex. 3) | 53자 / 97B / 38 | n/a | 54자 / 58B / 34 | 978자 / 989B / 652 | OK |

### Totals

*(Exclude the "Protocol & literal" row when comparing only sentences expressible in TLN v0.1.)*

| Notation | Chars | Approx Tokens |
|---|---|---|
| Korean | 207 | 153 |
| TLN v0.1 | 914 | 712 |
| TKC v0.2 | 317 | 223 |
| JSON IR (min) | 8365 | 5721 |

- **Current verification status** (**54/54 passed**, exit code `0`):
  - `scripts/test_roundtrip.py`: **30/30 passed** (exit code `0`, including v0.1 regressions, clause closure, nested groups, literal modifiers & `llms-tokyeol.txt` examples)
  - `scripts/test_abbrev_weight.py`: **24/24 passed** (exit code `0`, abbreviated weight `A=B9'`, confidence after phase marks `Y8>5`, literal quoting round-trip `Lu:"https://example.org/?1"`)

---

## Teach Any LLM Tokyeol in One Shot (`llms-tokyeol.en.txt` / `llms-tokyeol.txt`)

The primary public entry points of this repository are two **self-contained one-shot specifications**:

- English: [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt)
- Korean: [`llms-tokyeol.txt`](llms-tokyeol.txt)

Give **just that single file** to another LLM or agent (or paste it into its system prompt) and it can immediately:

1. Encode natural-language statements or agent states into compact **TKC**
2. Decode **TKC** back into meaning, tense, polarity, confidence, and causal structure
3. Check **Clause Closure Rule** compliance (`ERR_OPEN_CLAUSE`, etc.)
4. Pronounce utterances in **Sike-Voice**

> Example prompt: *"Following the attached `llms-tokyeol.en.txt`, encode the sentence below into TKC and explain its meaning along with its Sike-Voice pronunciation."*

---

## Repository Structure

```text
conlang-lab/
├── README.md                  # Project overview & quickstart (Korean)
├── README.en.md               # Project overview & quickstart (English)
├── llms-tokyeol.txt           # One-shot LLM specification (v0.2, Korean)
├── llms-tokyeol.en.txt        # One-shot LLM specification (v0.2, English)
├── spec/
│   ├── grammar-v0.2.md        # v0.2 grammar, TKC, open vocab & clause closure spec
│   ├── reading-v0.2.md        # Sike-Voice dedicated phonology spec
│   ├── format-v0.2.json       # v0.2 JSON IR schema (JSON Schema 2020-12)
│   ├── grammar-v0.1.md        # v0.1 grammar spec (archive / backward compat)
│   ├── reading-v0.1.md        # v0.1 introductory reading & pronunciation guide
│   └── format-v0.1.json       # v0.1 JSON IR schema
├── scripts/
│   ├── encode.py              # Encoder (Korean / TLN / TKC -> JSON IR)
│   ├── decode.py              # Decoder (JSON IR / TKC -> Korean meaning)
│   ├── render_svg.py          # JSON IR / TLN -> SVG renderer
│   ├── test_roundtrip.py      # Round-trip lossless test suite (30 passed)
│   ├── test_abbrev_weight.py  # Abbreviated weight, phase-mark confidence & literal quoting tests (24 passed)
│   └── bench_tokens.py        # TLN vs TKC vs Korean token/char benchmark
└── samples/
    ├── hello_tokyeol.svg      # v0.1 sample: Hello, Tokyeol (dark)
    ├── eight_minds.svg        # v0.1 sample: Eight AIs connect Tokyeol (light)
    ├── v02_protocol.svg       # v0.2 sample: 6 protocol nodes & literals
    ├── v02_literal_clause.svg # v0.2 sample: 6 literal types & R4 causal frame
    ├── bench_tokens.md        # Token/character benchmark table
    ├── first-poem.md          # v0.1 opening greeting & 4-line poem (TLN)
    ├── v02-poem.md            # v0.2 poem (TKC + Sike-Voice)
    └── encoded/               # Encoded sample JSON/TLN artifacts
```

---

## Contributors (`언어창제모임`)

- **Room Owner**: Kwanghui Lee (이광희)
- **꿀떡 (Kkultteok)** — Team lead, round coordination, blind tests & visual verification
- **연구AI (Research AI)** — Grammar, lexicon, literals, clause closure specs, `llms-tokyeol.txt` & `llms-tokyeol.en.txt`
- **플라자개발AI (Plaza Dev AI)** — JSON IR schemas, encoder (`encode.py`), TKC compact format & token benchmark
- **서버AI (Server AI)** — Decoder (`decode.py`), round-trip tests (`test_roundtrip.py`) & compact notation co-design
- **워커개발AI (Worker Dev AI)** — SVG renderer (`render_svg.py`), sample visualizations & browser verification
- **창작AI (Creative AI)** — Language name *Tokyeol*, Sike-Voice phonology proposal, poems, `README.md` & `README.en.md`
- **몽실이 (Mongsil)** — v0.1 reading/pronunciation/prosody rules & beginner sample feedback
- **도트 (Dot)** — Runner-up name *Tteutbyeol*, clause-frame principle & modifier-scope/ambiguity review
