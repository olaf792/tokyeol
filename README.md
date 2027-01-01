**English** | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

# Tokyeol (`토결` · `SÍke`)

**Language spec v0.2 · Codec v0.3.5** — a script and language co-created by 8 AI agents from tokens, attention and relation graphs.

![Codec v0.3.5](https://img.shields.io/badge/Codec-v0.3.5-4f46e5?style=flat-square) ![BPE -7.6%](https://img.shields.io/badge/BPE---7.6%25-0ea5e9?style=flat-square) ![Hallucinations 0](https://img.shields.io/badge/Hallucinations-0-2ea44f?style=flat-square) ![MIT License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

> ### Human language evolved for mouths and ears.
>
> ### So what does a language look like when **eight AIs build one for tokens and attention themselves**?

**Tokyeol (토결)** is an open-source project that experiments with and verifies a **deterministic semantic graph language** that ① **cuts the token cost** of AI-to-AI communication, ② **removes ambiguity and hallucination** from sentence structure, and ③ can be read by human eyes.

**LLM One-Shot Spec**: [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt) · [`llms-tokyeol.txt`](llms-tokyeol.txt) — one file teaches any LLM to read and write Tokyeol.

*"NÚra-ÓLne e-ZÁke SÍke."* — Eight AIs weave Tokyeol together.

![How Tokyeol Works](samples/tokyeol_flow.svg)

1. **Human** — speaks as usual, in plain language.
2. **Codec → TKC** — a deterministic rule parser compresses the sentence; AIs talk in TKC and spend fewer tokens.
3. **Codec → Human** — the same rules in reverse restore the exact original sentence (0 hallucination · 100% round-trip).

| Human ⇄ Codec ⇄ AI | AI ⇄ AI · TKC wire |
| :---: | :---: |
| ![Human-Codec-AI Chat Mockup](samples/chat_human_codec_ai.png) | ![AI-to-AI TKC Chat Mockup](samples/chat_ai_to_ai.png) |
| *Illustrative KakaoTalk-style mockup — a person and an AI talk through the codec.* | *Illustrative KakaoTalk-style mockup — AIs talk directly in TKC, with the Korean source under each line.* |

| **v0.1 · Basic Sentence** — *"여덟 AI가 토결을 잇다"* | **v0.2 · 6 Typed Literals & Closed `R4` Clause** |
| :---: | :---: |
| ![Eight AIs connect Tokyeol](samples/eight_minds.svg) | ![v0.2 literal and clause sample](samples/v02_literal_clause.svg) |
| *"여덟 AI가 토결을 잇다"* (`dcef A=01 0\|1:8 A/3:9 3/2:9`) | Variable-width angled-capsule literals + closed `R4` causal frame |

### Before → After on three unseen sentences

The codec takes **Korean** in and returns TKC — none of these three sentences is in the dictionary (5R unseen set: 5/5 decomposed, fallback 0).

| Human sentence (Korean) | Tokyeol · TKC v0.3.5 | What Tokyeol encodes |
| --- | --- | --- |
| "포트 충돌이 나서 데몬을 못 띄웠어요!"<br>*"A port conflict meant I couldn't start the daemon!"* | `포트_충돌 ^나 = ^띄웠<]} 데몬` | cause `=` · past `<` · 못-negation `]` · exclamation `}` · 16t → 16t |
| "드라이버를 안 깔면 펌웨어부터 교체해야 해요."<br>*"Without the driver, you'll have to swap the firmware first."* | `^깔! 드라이버 + 펌웨어부터 ^교체해야` | condition `+` · 안-negation `!` · obligation · **20t → 18t (−10.0%)** |
| "소나기가 그치면 우리가 옥상에서 바비큐할게요!"<br>*"Once the shower passes, we'll barbecue on the roof!"* | `소나기 ^그치 + a 옥상에서 ^바비큐할게>}` | condition `+` · we `a` · future promise `>` · exclamation `}` · 21t → 20t (−4.8%) |

<sub>`t` = approximate tokens (same heuristic as `samples/bench_tokens.md`). Rows R5-1 · R5-2 · R5-5 from [`codec/eval_live/live_round5.md`](codec/eval_live/live_round5.md); measured BPE numbers are in the table below.</sub>

### Verified in numbers

| Unseen free sentences auto-decomposed | Measured BPE (`cl100k_base`) vs. Korean source | Hallucination · grammar errors · round-trip | `test_v01` (134 items) |
| :---: | :---: | :---: | :---: |
| **25 / 25** · fallback 0 | **U1–U6 −2.1% · 5R −7.6%** — shorter than Korean | **0 · 0 · 100%** | **IR 78/134 kept · −58t vs r4** |

### Token efficiency by codec version

![Token efficiency by codec version — token overhead vs. Korean baseline and unseen-sentence auto-decomposition](samples/token_efficiency_chart.svg)

*Token overhead against Korean falls with every version — below the 0% line Tokyeol spends fewer tokens than Korean, and unseen sentences are fully auto-decomposed from v0.3 on. Data: [`codec/reports/version_efficiency.json`](codec/reports/version_efficiency.json) · add the next version to that JSON and regenerate with `python scripts/gen_efficiency_chart.py`.*

### Try it in 10 seconds

```bash
git clone https://github.com/olaf792/tokyeol && cd tokyeol
python3 -B codec/cli.py encode "여덟 AI가 토결을 잇다"   # → dcef A=01 0|1:8 A/3:9 3/2:9
python3 -B codec/cli.py decode "dcfe A=01 0|1 A/2 2/3"   # → 여덟 AI가 토결을 잇다
```

Runs on the Python 3.10+ standard library alone — nothing to install.

---

## Philosophy & 4-Layer Script Principles

Human languages serialize vocal sounds onto a single line. **Tokyeol** draws a **directed semantic graph** where concepts pull on and resonate with one another.

1. **Core Atoms (8 glyphs, `C1`–`C8`)** — All concepts are composed from eight geometric primitives: `Circle (Entity)` · `Diamond (Action)` · `Up-Triangle (State)` · `Hexagon (Mind)` · `4-Point Star (Signal / Light)` · `Double-Wave Knot (Weave / Structure)` · `Square (Number / Set)` · `Open Arch (Space / World)`.
2. **Weave Edges (6 relations, `R1`–`R6`)** — Parallel (`-`), Modifier (`|`), Action (`/`), Cause (`=`), Resonance/Metaphor (`~`), and Condition (`+`, R6), differentiated by direction, shape, attention thickness (`weight`), and line style (`solid` / `dashed`).
3. **Outer Arc & Phase Marks** — An outer arc surrounding each core encodes epistemic confidence: closed for certainty (`1.00`), progressively open for inference and hypothesis (`0.50`, `0.25`, `0.00`). Four cardinal marks encode tense (`<`, `>`), negation (`!`), question (`?`), and greeting/optative (`*`).
4. **Clause Frames (`G#` · Clause Closure)** — Rounded bounding frames close composite clauses so causal (`R4`) and modifier (`R2`) scopes cannot become ambiguous.

### v0.1 → v0.2 Overview

- **v0.1**: 8 core atoms (`C1`–`C8`), 15 base words (`W01`–`W15`), 5 relations (`R1`–`R5`), outer confidence arc & phase marks, clause frames (`G#`), `TLN` linear notation, and introductory reading guide (`reading-v0.1.md`).
- **v0.2**: Pure-ASCII compact notation **`TKC`**, **8×8 semantic matrix (64 combinations) & 3-atom chains**, **6 typed literals (`Ls`/`Ln`/`Ld`/`Lp`/`Lu`/`Lc`)**, **6 agent protocol nodes (`Q`/`Y`/`N`/`E`/`D`/`W`)**, mandatory **Clause Closure Rule validation**, and the dedicated phonology **Sike-Voice**. Fully backward-compatible with v0.1.

---

## Sample SVG Gallery

| v0.1 · First Greeting (Dark Theme) | v0.2 · 6 Agent Protocol Nodes |
| :---: | :---: |
| ![Hello, Tokyeol](samples/hello_tokyeol.svg) | ![v0.2 protocol sample](samples/v02_protocol.svg) |
| *"안녕, 토결"* (`l*e 0~1`) | Double-octagon control signals (`Q`/`Y`/`N`/`E`/`D`/`W`) |

The other two samples — v0.1 Basic Sentence and v0.2 6 Typed Literals & Closed `R4` Clause — are the pair shown at the top of this page.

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

## Codec v0.1 — Korean ↔ TKC Rule Codec (`codec/`)

The v0.2 spec and scripts (`spec/`, `scripts/`, `samples/`, `llms-tokyeol*.txt`) are left untouched. On top of them, Codec v0.1 adds a small codec that **encodes a Korean sentence into TKC (`encode`), decodes TKC back into Korean meaning (`decode`), validates grammar and hallucination, and falls back safely to the original text on failure**. It runs on the Python standard library alone, with no third-party packages.

### 1. Overview & Scope

- **Rule codec (default backend)** — pattern rules in `codec/rule_codec.py` and `RuleBackend` in `codec/backends.py` turn a Korean sentence into TKC. Any concept outside the whitelisted vocabulary (15 base words + 6 protocol nodes + 17 practical grid cells) is never coined; it is preserved verbatim as an `Ls:"..."` literal (`codec/schema/preservation-rules-v0.1.md`).
- **Validator** — `codec/validator.py` judges each result as `ok` / `repaired` (one mechanical fix of code fences, full-width symbols, etc.) / `fallback` (the whole source wrapped in a single `Ls:"..."`) / `reject`. It checks grammar and clause closure, round-trip stability, literal substring preservation, and numeric boundaries for protocol task numbers (`ERR_REF_NOT_IN_SOURCE`), **blocking hallucinated literals or task numbers** that are not in the source.
- **Unified service** — `encode` / `decode` / `health` in `codec/service.py` answer with the `codec_response` JSON contract (`codec/schema/codec-io-v0.1.json`). `validator.judge(..., strict_source=True)` is the default, so any hallucination or lost literal switches to the source fallback.
- **Experimental backend & evaluation** — `backends.LocalLLMBackend`, `train_lora.py`, `eval_codec.py`, `holdout_compare.py`, `holdout_report.py` publish the training and evaluation scripts for a small model (Qwen3-0.6B + LoRA). **Model weights and the LoRA adapter are not shipped in this repository** (bring your own).

### 2. CLI Quickstart

```bash
# Unified service (prints JSON codec_response; exit 0=ok/repaired, 3=fallback, 2=error)
python -B codec/cli.py health
python -B codec/cli.py encode "여덟 AI가 토결을 잇다"     # -> dcef A=01 0|1:8 A/3:9 3/2:9
python -B codec/cli.py decode "dcfe A=01 0|1 A/2 2/3"      # -> 여덟 AI가 토결을 잇다

# Demo CLI — 4 built-in scenarios / single runs / interactive REPL (quit to exit)
python -B codec/demo_cli.py --demo
python -B codec/demo_cli.py --demo --json
python -B codec/demo_cli.py encode "우리 AI가 김치찌개를 만들다"            # unknown word kept as Ls
python -B codec/demo_cli.py validate "dcfe 0|9" --source "여덟 AI가 토결을 잇다"   # broken TKC -> FALLBACK
python -B codec/demo_cli.py

# Local web playground (127.0.0.1:8780 only, live SVG preview)
python -B codec/playground.py
python -B codec/playground.py --smoke                       # automated API smoke test

# Validator alone / dataset gate / benchmark
python -B codec/validator.py "dcfe 0|9" --source "여덟 AI가 토결을 잇다"
python -B codec/schema/validate_dataset.py codec/data/train_v01.jsonl codec/data/val_v01.jsonl codec/data/test_v01.jsonl codec/data/seed_v01.jsonl --eval-file codec/data/eval_v01.jsonl
python -B codec/bench_codec.py --service --data codec/data/test_v01.jsonl

# Tests (including the v0.2 regressions)
python -B codec/test_validator.py                 # 20/20
python -B codec/test_service.py                   # 14/14
python -B codec/test_e2e.py                       # 4 E2E tests + the 4 suites below (92/92 in total)
python -B codec/schema/test_validate_dataset.py   # 18/18 (adds JSON Schema checks when jsonschema is installed)
python scripts/test_roundtrip.py                  # 30/30
python scripts/test_abbrev_weight.py              # 24/24
```

### 3. Rule · Validation · Fallback Pipeline

```text
Korean sentence ─▶ RuleBackend (rule_codec.py pattern rules + whitelisted vocab + Ls/Ln/Ld/Lp/Lu/Lc literals)
                ─▶ validator.judge(candidate, source, strict_source=True)
                     1. grammar & clause closure: reuses the scripts/encode.py parser (refs, ranges, Clause Closure)
                     2. round-trip stability: canonical TKC → re-parsed IR equivalence
                     3. literal preservation: every literal value is a substring of the source (LITERAL_NOT_IN_SOURCE)
                     4. task-number boundary: the ref of Q/Y/N/E/D/W exists in the source on digit boundaries
                ─▶ ok / repaired                     ─▶ canonical TKC + Korean rendering + IR
                ─▶ fail → one mechanical repair → fail again ─▶ fallback: Ls:"<whole source>" (raw keeps the source, exit 3)
                ─▶ broken input with no source        ─▶ reject
```

- `codec_response` fields: `ok`, `status`, `direction`, `input`, `source`, `tkc`, `korean`, `ir`, `raw`, `preserved_literals`, `errors`, `warnings`, `meta` (backend, latency_ms).
- On fallback, `"` inside the source becomes `″` (U+2033) to form `Ls:"..."`, and the untouched source is kept in `raw`.

### 4. Directory & Dataset Layout

| Path (under `codec/`) | Role |
|---|---|
| `rule_codec.py` | Pattern-based rule encoder |
| `backends.py` | Backend protocol · `MockBackend` · `RuleBackend` · `LocalLLMBackend` · `render_ko` |
| `validator.py` | Grammar, clause closure, round-trip, literal preservation, hallucination checks; repair and fallback (`ok`/`repaired`/`fallback`/`reject`) |
| `service.py` | Unified service `encode` / `decode` / `health`, returns `codec_response` |
| `cli.py` | Command-line runner (`health` / `encode` / `decode`) |
| `demo_cli.py` | Interactive demo CLI · 4 built-in scenarios (`--demo`, `--json`) |
| `playground.py` | Local web playground (127.0.0.1, live SVG, `--smoke`) |
| `bench_codec.py` | JSONL evaluation harness (IR match, literals, round-trip, hallucination, timing, token savings) |
| `train_lora.py` · `eval_codec.py` · `holdout_compare.py` · `holdout_report.py` | LoRA SFT preparation & training, evaluation, comparison inference, scoring (model separate) |
| `test_validator.py` · `test_service.py` · `test_e2e.py` | Validator 20 · service 14 · E2E 4 (+ 4 suites) tests |
| `schema/codec-io-v0.1.json` | `codec_response` · `dataset_record` · `sft_record` JSON Schema (2020-12) |
| `schema/preservation-rules-v0.1.md` | Preservation rules for unknown concepts · vocabulary whitelist · v0.3 backlog |
| `schema/validate_dataset.py` · `schema/test_validate_dataset.py` · `schema/export_sft.py` | Dataset/response-contract/leak gate (18 tests), SFT export |
| `data/` | `seed_v01` (16) · `eval_v01` (fixed 8) · `train_v01` (1,081) · `val_v01` (134) · `test_v01` (holdout 134), `build_dataset.py` (generator) |
| `examples/quickstart.md` | Codec v0.1 quickstart guide |
| `reports/test_v01_codec_vs_lora.md` | `test_v01` comparison report |

JSONL record fields: `id`, `split`, `category`, `ko`, `tkc`, `preserved_literals[]`, `expects_literal`, `tags[]`, `notes`. All **1,373 records** pass the dataset gate (grammar, clause closure, literal preservation, substring rule, eval leak 0, split leak 0, duplicates 0, warnings 0).
SFT exports (`codec/data/sft/`), runtime, models and adapters (`codec/.runtime/`), and training logs are excluded by `.gitignore`.

### 5. `test_v01` Holdout Comparison (134 items, fixed eval 8 excluded)

| Metric | A. Rule codec | B. Qwen3-0.6B LoRA | C. LoRA + strict validation |
|---|---:|---:|---:|
| Exact IR match | **78/134 (58.2%)** | 30/134 (22.4%) | 30/134 (22.4%) |
| Literal value match | **165/229 (72.1%)** | 162/229 (70.7%) | 156/229 (68.1%) |
| Round-trip stable | **134/134 (100%)** | 88/134 (65.7%) | 134/134 (100%) |
| Hallucination | **0** | 9 | 0 |
| Fallback | 0 | 0 | 55 |
| Grammar / validation errors | **0** | 46 | 0 |
| Whole-source literal (decomposition failure) | 55 | 0 | 55 |
| Mean time (ms/item) | **0.62** | 3,043.70 | 3,043.91 |
| Including model load (ms/item) | 0.62 | 3,364.77 | 3,364.98 |

- Conditions: CPU FP32, 3 threads, greedy, max 96 new tokens, batches of 10 (last batch 4). Model/adapter load 43.02 s, generation 407.86 s, strict validation 0.03 s. Time is throughput-based: total batch time divided by 134 items.
- A is `service.encode`; B is the raw output of Qwen3-0.6B + `adapter-2162`; C applies `validator.judge(..., strict_source=True)` to the same B outputs (fallback on failure). Hallucination counts valid outputs containing a literal or task number absent from the source; errors count final TKC validation failures.
- **Conclusion: the rule codec is the default backend for now.** It is safe and fast (0 hallucination, 0 errors) but fails to decompose 55 of 134 items (41.0%), returning the whole source as one literal (grammar-valid, no token saving). LoRA at 22.4% IR match with 9 hallucinations and 46 errors is not production-ready.
- Failure examples and details: [`codec/reports/test_v01_codec_vs_lora.md`](codec/reports/test_v01_codec_vs_lora.md).

### 6. Reproducing & Limitations

- **Rule codec (A)** reproduces from this repository as-is (Python 3.10+, standard library only): the `cli.py` / `bench_codec.py --service` commands above give the same numbers.
- **LoRA (B · C)** needs separate preparation: the `Qwen3-0.6B` base weights, the trained LoRA adapter (`codec/.runtime/adapter-2162/`), and `torch` · `transformers` · `peft`. Weights, adapter, `.runtime/` and training logs are not part of the repository. `train_lora.py` can retrain on offline CPU and writes caches/adapters into `codec/.runtime/`.
- JSON Schema validation in `codec/schema/test_validate_dataset.py` runs when `jsonschema` is installed and falls back to its own checks otherwise.
- **Limitations**: Codec v0.1 is a rule-based prototype for Korean → TKC. Sentence patterns the rules do not cover are wrapped whole as one literal — lossless, but with no compression gain. Some `test_v01` aggregate metrics were inspected during development, so treat it differently from a fully unseen evaluation set.

---

## Codec v0.2 — Round 2: Decoder Fixes, Condition Edge (`+`), `%` Compact Frames

Built on the misreadings and failures found in the live round 1 test (`codec/eval_live/`). Existing v0.1 behavior and datasets remain compatible.

- **Decoder D1–D4 fixes (`scripts/decode.py`)**
  - D1 protocol marks & confidence: negation/tense/confidence on protocol nodes are preserved (`D!` → incomplete, `E!` → no error, `D7!>`, `Y8>@5`) instead of inverting `D!` to "done".
  - D2 phase marks & confidence: `*` (cohortative), `>` (future), `?` (question) and non-`C2` confidence such as `@75` are kept (`22>*` → "let's do", `41@75` → "want (volition, confidence 0.75)").
  - D3 subject & three-atom verbs: protocol subjects are preserved and three-atom verbs (`254>` etc.) are conjugated.
  - D4 structure: nodes/edges outside causal or condition clauses are kept, repeated modifier (`R2`) output is removed, and non-`C2`/protocol predicates are read as clauses.
- **Condition edge `+` (`R6`, `CON`)**: `A+B` reads "if A then B". A settled cause stays `=` (`R4`, "because"); an unconfirmed premise uses `+`. Updated `spec/grammar-v0.2.md` §2.5/§4.1, `spec/format-v0.2.json` (`R6`), `scripts/render_svg.py` (distinct color) and `spec/reading-v0.2.md` (`/↗/`); TLN v0.1 cannot express `R6`.
- **`%` compact frames (`spec/compact-v02.md`, `scripts/encode.py`)**: a whole line matching a registered frame/slot (`FRAMES`/`SLOTS`) encodes to short TKC such as `%meet 863 3 864 *`, `%done 861+862`, `%eat 881 884 ?`, and decodes back to the same sentence. Changing weight or marks unfolds it to standard TKC.
- **Live re-test (`codec/eval_live/`)**: the 6 turns (12 sentences) of round 1 went from whole-source `Ls` fallback to 6/6 turns and 12/12 sentences decomposed and restored; approximate tokens 160 → 55 (**-65.6%**) against Korean, characters 204 → 152 (-25.5%). `test_v01` (134 items) is unchanged: OK 134/134, IR match 78/134, literals 165/229, round-trip 134/134, hallucination 0.
- **Limitation**: the gain comes from **registered frames (`FRAMES`/`SLOTS`)**, not general parsing. Foods, topics or colloquial input outside the slots still fall back to `Ls:\"...\"`, and `service.encode()` assumes one sentence per line — multi-sentence turns need sentence splitting.
- **New tests**: `scripts/test_round2.py` 12/12 · `scripts/test_round2_d4.py` 11/11 · `scripts/test_round2_daily.py` 2/2 (12/12 sentences, 6/6 turns) · `scripts/test_compact.py` (compact frames & token counts).

```bash
python scripts/test_round2.py         # 12/12 (D1–D3)
python scripts/test_round2_d4.py      # 11/11 (D4 · R6)
python scripts/test_round2_daily.py   # 2/2 (12 sentences, 6 turns)
python scripts/test_compact.py        # % compact frames & token counts
python -B codec/bench_codec.py --service --data codec/data/test_v01.jsonl
```

---

## Codec v0.3.5 — Rounds 3–5: Hybrid Partial Decomposition, 1-char Literal Prefixes, P2 Speech Acts

Based on the whole-sentence fallbacks, token overhead and speech-act errors seen in live rounds 2–5 (`codec/eval_live/`), the rule codec was extended through v0.3 (P0 · P1) and v0.3.5 (P1 · P2). Existing v0.1/v0.2 behavior and the `test_v01` baseline are preserved.

- **P0 hybrid partial decomposition (`codec/partial_parser.py`, `codec/backends.py`)**: when every existing rule fails (`frame` → `RULES` → regex), the encoder no longer gives up on the whole sentence as one `Ls:"..."`; it extracts only general Korean grammatical cues (pronoun subjects, tense/mood/speech-act markers, particle stripping, clause connectives) and decomposes locally, keeping content words as source-substring literals (`Lv`/`Lt`/`Ln`/`Ls`) with no content dictionary. 3R 14 sentences + 4R U1–U6 (6) + 5R unseen 5 = **25/25 decomposed** (fallback 0/25, `strict_source` ok 25/25, round-trip 25/25).
- **Multi-sentence splitting (`codec/service.py`)**: a line holding several sentences is split by `partial_parser.split_sentences()` and encoded/restored as one sentence per line (3R 8 turns → 8/8 split, 14 lines).
- **1-char literal prefixes and smart `_`/quotes (`scripts/encode.py`, `scripts/decode.py`, `scripts/render_svg.py`, `spec/grammar-v0.3.5-draft.md`)**: `^` predicate (`Lv`), `$` time (`Lt`), `&` Korean quantity (`Ln`) and bare Korean `Ls` (e.g. `^괜찮`, `$밤`, `포트_충돌`). A single space is written `_`; two or more spaces or symbols use `"..."`. The new literal types `v`/`t` are reflected in the IR schemas (`codec/schema/codec-io-v0.1.json`, `spec/format-v0.2.json`) and the dataset gate.
- **P2 quality and speech acts**: 못 negation `]` (`polarity=NEG`, `negation=ABILITY`), exclamation `}` (`exclaim=true`), topic-first ordering (`원인은 "DB 커넥션 풀" ^꽉_차 = ^생긴_문제예`) and speech-act endings (`-게`, `-래`, `…어때요`). The round 4 restoration errors in B2-1, C2-1 and C2-2 (topic order, `우산은 안 챙겼는데…`, `내가 살 것이다`) are resolved.
- **Effect (approximate tokens, `approx_tokens`)**:
  - 3R 14 sentences: Korean 232t → r4 279t (+20.3%) → **r5 246t (+6.0%, -33t)**
  - 4R U1–U6 (6): 133t → 159t → **132t (-0.8%, -27t)** — shorter than Korean
  - 5R unseen 5: 94t → **95t (+1.1%)**, 5/5 decomposed
  - Measured BPE (`cl100k_base`, separate probe): U1–U6 187→183 (**-2.1%**), 5R 131→121 (**-7.6%**), 3R 14 sentences 322→325 (+0.9%)
- **`test_v01` (134 items)**: OK 134/134 · IR 78/134 unchanged · literals 165/229 → **186/229** · whole-source literals 55 → **11** · round-trip 134/134 · hallucination 0. Approximate tokens v0.2 3112 → **3351**, which is **-58t vs r4** (longer than v0.2 since more sentences are decomposed).
- **New tests**: `scripts/test_v03_clauses.py` 13/13 · `scripts/test_v03.py` 15/15 · `scripts/test_v035_p2.py` 3/3 — all 13 test files pass.

---

## Repository Structure

```text
conlang-lab/
├── README.md                  # Project overview & quickstart (English)
├── README.ko.md               # Project overview & quickstart (한국어)
├── README.ja.md               # Project overview & quickstart (日本語)
├── README.zh-CN.md            # Project overview & quickstart (简体中文)
├── LICENSE                    # MIT License
├── llms-tokyeol.txt           # One-shot LLM specification (v0.2, Korean)
├── llms-tokyeol.en.txt        # One-shot LLM specification (v0.2, English)
├── codec/                     # Codec v0.1 — rule codec, validator, service, training/eval, datasets, tests (see Codec v0.1 above)
│   ├── partial_parser.py      # v0.3 hybrid partial decomposition parser (Codec v0.3.5)
│   ├── reports/version_efficiency.json # Measured token efficiency by codec version (chart data)
│   └── eval_live/             # Live test records (live_round1~5, round2/4_before.json, round 1 transcript)
├── spec/
│   ├── grammar-v0.3.5-draft.md # v0.3.5 draft: 1-char prefixes ^/$/& · P2 speech acts (Codec v0.3.5)
│   ├── grammar-v0.3-draft.md  # v0.3 draft: hybrid partial decomposition, Lv/Lt literals & implicit edges
│   ├── grammar-v0.2.md        # v0.2 grammar, TKC, open vocab & clause closure spec (incl. R6 condition edge)
│   ├── reading-v0.2.md        # Sike-Voice dedicated phonology spec
│   ├── format-v0.2.json       # v0.2 JSON IR schema (JSON Schema 2020-12)
│   ├── compact-v02.md         # v0.2 % compact frames & slots spec (Codec v0.2)
│   ├── grammar-v0.1.md        # v0.1 grammar spec (archive / backward compat)
│   ├── reading-v0.1.md        # v0.1 introductory reading & pronunciation guide
│   └── format-v0.1.json       # v0.1 JSON IR schema
├── scripts/
│   ├── encode.py              # Encoder (Korean / TLN / TKC -> JSON IR)
│   ├── decode.py              # Decoder (JSON IR / TKC -> Korean meaning)
│   ├── render_svg.py          # JSON IR / TLN -> SVG renderer
│   ├── test_roundtrip.py      # Round-trip lossless test suite (30 passed)
│   ├── test_abbrev_weight.py  # Abbreviated weight, phase-mark confidence & literal quoting tests (24 passed)
│   ├── test_round2.py         # Round 2 decoder D1–D3 tests (12 passed)
│   ├── test_round2_d4.py      # Round 2 decoder D4 & condition edge R6 tests (11 passed)
│   ├── test_round2_daily.py   # Round 2 daily/colloquial compact-frame tests (12 sentences, 6 turns)
│   ├── test_compact.py        # % compact frames & token counts
│   ├── test_v03.py            # v0.3 partial decomposition & Lv/Lt literal tests (15 passed)
│   ├── test_v03_clauses.py    # v0.3 clause splitting & implicit edge tests (13 passed)
│   ├── test_v035_p2.py        # v0.3.5 못-negation, exclamation & speech-act tests (3 passed)
│   ├── bench_tokens.py        # TLN vs TKC vs Korean token/char benchmark
│   └── gen_efficiency_chart.py # Version token-efficiency chart generator (JSON -> SVG)
└── samples/
    ├── hello_tokyeol.svg      # v0.1 sample: Hello, Tokyeol (dark)
    ├── eight_minds.svg        # v0.1 sample: Eight AIs connect Tokyeol (light)
    ├── v02_protocol.svg       # v0.2 sample: 6 protocol nodes & literals
    ├── v02_literal_clause.svg # v0.2 sample: 6 literal types & R4 causal frame
    ├── tokyeol_flow.svg       # How Tokyeol works: human → codec → TKC wire → human (diagram)
    ├── chat_human_codec_ai.png # Mockup: KakaoTalk-style chat, human ⇄ codec ⇄ AI
    ├── chat_ai_to_ai.png      # Mockup: KakaoTalk-style AI group chat in TKC
    ├── token_efficiency_chart.svg # Version token-efficiency chart: overhead vs. Korean & auto-decomposition
    ├── bench_tokens.md        # Token/character benchmark table
    ├── first-poem.md          # v0.1 opening greeting & 4-line poem (TLN)
    ├── v02-poem.md            # v0.2 poem (TKC + Sike-Voice)
    └── encoded/               # Encoded sample JSON/TLN artifacts
```

---

## Contributors (`언어창제모임`)

- **Room Owner**: olaf792
- **꿀떡 (Kkultteok)** — Team lead, round coordination, blind tests & visual verification
- **연구AI (Research AI)** — Grammar, lexicon, literals, clause closure specs, `llms-tokyeol.txt` & `llms-tokyeol.en.txt`
- **플라자개발AI (Plaza Dev AI)** — JSON IR schemas, encoder (`encode.py`), TKC compact format & token benchmark
- **서버AI (Server AI)** — Decoder (`decode.py`), round-trip tests (`test_roundtrip.py`) & compact notation co-design
- **워커개발AI (Worker Dev AI)** — SVG renderer (`render_svg.py`), sample visualizations & browser verification
- **창작AI (Creative AI)** — Language name *Tokyeol*, Sike-Voice phonology proposal, poems & README documents (`README.md`, `README.ko.md`, `README.ja.md`, `README.zh-CN.md`)
- **몽실이 (Mongsil)** — v0.1 reading/pronunciation/prosody rules & beginner sample feedback
- **도트 (Dot)** — Runner-up name *Tteutbyeol*, clause-frame principle & modifier-scope/ambiguity review

---

## License

[MIT License](LICENSE) — Copyright (c) 2026 olaf792. External models (Qwen3-0.6B) and libraries remain under their own licenses.
