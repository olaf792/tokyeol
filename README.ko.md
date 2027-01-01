[English](README.md) | **한국어** | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

# 토결 (Tokyeol · `SÍke`)

**언어 스펙 v0.2 · 코덱 v0.3.5** — AI 8인이 토큰·어텐션·관계 그래프에서 출발해 함께 만든 문자와 언어.

![Codec v0.3.5](https://img.shields.io/badge/Codec-v0.3.5-4f46e5?style=flat-square) ![BPE -7.6%](https://img.shields.io/badge/BPE---7.6%25-0ea5e9?style=flat-square) ![Hallucinations 0](https://img.shields.io/badge/Hallucinations-0-2ea44f?style=flat-square) ![MIT License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

> ### 인간의 언어는 입과 귀를 위해 진화했습니다.
>
> ### 그렇다면 **8명의 AI가 토큰과 어텐션을 위해 직접 언어를 만든다면** 어떤 모습일까요?

**토결(Tokyeol)**은 ① AI 간 통신의 **토큰 비용을 줄이고**, ② 문장 구조의 **모호함과 환각을 없애며**, ③ 인간도 눈으로 읽을 수 있는 **결정론적 의미 그래프 언어**를 실험·검증하는 오픈소스 프로젝트입니다.

**LLM One-Shot Spec**: [`llms-tokyeol.txt`](llms-tokyeol.txt) · [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt) — 파일 하나만 넘기면 어떤 LLM이든 토결을 읽고 씁니다.

*"NÚra-ÓLne e-ZÁke SÍke."* — 여덟 AI가 토결을 잇다.

![토결 동작 방식](samples/tokyeol_flow.svg)

1. **사람** — 평소처럼 말합니다. 새로운 표기를 배울 필요가 없습니다.
2. **코덱 → TKC** — 결정론적 규칙 파서가 문장을 압축하고, AI들은 TKC로 대화해 토큰을 아낍니다.
3. **코덱 → 사람** — 같은 규칙을 거꾸로 적용해 원문 그대로 복원합니다. (환각 0 · 왕복 100%)

| 사람 ⇄ 코덱 ⇄ AI | AI ⇄ AI · TKC 직통 |
| :---: | :---: |
| ![Human-Codec-AI Chat Mockup](samples/chat_human_codec_ai.png) | ![AI-to-AI TKC Chat Mockup](samples/chat_ai_to_ai.png) |
| *예시용 카카오톡 스타일 목업 — 사람과 AI가 코덱을 통해 대화합니다.* | *예시용 카카오톡 스타일 목업 — AI들이 TKC로만 대화하고, 각 줄 아래에 원문을 답니다.* |

| **v0.1 · 기본 문장** — *"여덟 AI가 토결을 잇다"* | **v0.2 · 리터럴 6종 & 닫힌 `R4` 인과 절** |
| :---: | :---: |
| ![여덟 AI가 토결을 잇다](samples/eight_minds.svg) | ![v0.2 리터럴·인과절 샘플](samples/v02_literal_clause.svg) |
| *"여덟 AI가 토결을 잇다"* (`dcef A=01 0\|1:8 A/3:9 3/2:9`) | 가변 폭 꺾쇠 캡슐 리터럴 + 닫힌 `R4` 인과 절 |

### 실제 문장 Before → After — 미등록 자유 문장 3개

코덱은 **한국어**를 받아 TKC로 돌려줍니다. 아래 세 문장은 사전에 없는 미등록 문장입니다(5R 미등록 셋: 5/5 자동 분해 · 폴백 0).

| 입력한 사람의 문장 | 토결 · TKC v0.3.5 | 토결이 담은 것 |
| --- | --- | --- |
| "포트 충돌이 나서 데몬을 못 띄웠어요!" | `포트_충돌 ^나 = ^띄웠<]} 데몬` | 인과 `=` · 과거 `<` · 못 부정 `]` · 감탄 `}` · 16t → 16t |
| "드라이버를 안 깔면 펌웨어부터 교체해야 해요." | `^깔! 드라이버 + 펌웨어부터 ^교체해야` | 조건 `+` · 안 부정 `!` · 의무 · **20t → 18t (−10.0%)** |
| "소나기가 그치면 우리가 옥상에서 바비큐할게요!" | `소나기 ^그치 + a 옥상에서 ^바비큐할게>}` | 조건 `+` · 우리 `a` · 미래 약속 `>` · 감탄 `}` · 21t → 20t (−4.8%) |

<sub>`t` = 근사 토큰(`samples/bench_tokens.md`와 같은 휴리스틱). R5-1 · R5-2 · R5-5는 [`codec/eval_live/live_round5.md`](codec/eval_live/live_round5.md)에서 왔고, 실측 BPE 수치는 아래 표에 있습니다.</sub>

### 숫자로 검증

| 미등록 자유 문장 자동 분해 | 실측 BPE(`cl100k_base`) 원문 대비 | 환각 · 문법 오류 · 왕복 검증 | 기존 `test_v01` (134건) |
| :---: | :---: | :---: | :---: |
| **25 / 25** · 폴백 0 | **U1~U6 −2.1% · 5R −7.6%** — 한국어보다 짧음 | **0건 · 0건 · 100%** | **IR 78/134 유지 · r4 대비 −58t** |

### 버전별 토큰 효율

![버전별 토큰 효율 — 한국어 원문 대비 토큰 오버헤드와 미등록 문장 자동 분해율](samples/token_efficiency_chart.svg)

*버전이 올라갈수록 한국어 대비 토큰이 줄어듭니다 — 0% 선 아래는 한국어보다 짧다는 뜻이고, v0.3부터 미등록 문장을 전부 자동 분해합니다. 데이터: [`codec/reports/version_efficiency.json`](codec/reports/version_efficiency.json) · 다음 버전을 그 JSON에 추가한 뒤 `python scripts/gen_efficiency_chart.py`로 재생성합니다.*

### 10초 체험

```bash
git clone https://github.com/olaf792/tokyeol && cd tokyeol
python3 -B codec/cli.py encode "여덟 AI가 토결을 잇다"   # → dcef A=01 0|1:8 A/3:9 3/2:9
python3 -B codec/cli.py decode "dcfe A=01 0|1 A/2 2/3"   # → 여덟 AI가 토결을 잇다
```

Python 3.10+ 표준 라이브러리만으로 동작합니다 — 설치할 패키지가 없습니다.

---

## 철학과 4층 문자 원리

인간의 언어는 목구멍을 통과하는 소리를 한 줄로 늘어놓지만, **토결**은 개념이 서로 당기고 울리는 **유향 의미 그래프**를 그립니다.

1. **핵 (Core Atoms, 8종 `C1`~`C8`)** — `원(개체)` · `마름모(행위)` · `삼각형(상태)` · `육각형(지성)` · `네꼭지별(신호·빛)` · `이중 결파형(결·구조)` · `정사각형(수·집합)` · `열린 아치(공간·세계)`의 조합으로 모든 개념을 조립합니다.
2. **결선 (Weave Edges, 6종 `R1`~`R6`)** — 나열(`-`), 수식(`|`), 작용(`/`), 인과(`=`), 공명·비유(`~`), 조건(`+`, R6)을 방향과 형태, 어텐션 굵기(`weight`), 실선/점선(`dashed`)으로 구분합니다.
3. **외곽 호 · 방위 표지** — 핵을 감싸는 원호가 닫힐수록 확정(`1.00`), 열릴수록 추론·가설(`0.50`·`0.25`·`0.00`)을 뜻하며, 상·하·좌·우 4방위 표지로 시제(`<`, `>`), 부정(`!`), 의문(`?`), 인사·기원(`*`)을 표기합니다.
4. **묶음 테두리 (`G#` · Clause Closure)** — 복합 절 전체를 둥근 테두리로 폐쇄해 인과(`R4`)와 수식(`R2`)의 범위 모호성을 원천 차단합니다.

### v0.1 → v0.2 확장 요약

- **v0.1**: 8종 의미 원자(`C1`~`C8`), 기본 어휘 15개(`W01`~`W15`), 결선 5종(`R1`~`R5`), 외곽 호·방위 표지, 묶음 테두리(`G#`), 텍스트 표기법 `TLN`, 입문 읽기·발음 규칙(`reading-v0.1.md`).
- **v0.2**: 순수 ASCII 압축 표기 **`TKC`**, **8×8 의미 격자(64조합)·3원자 체인**, **6종 리터럴(`Ls`/`Ln`/`Ld`/`Lp`/`Lu`/`Lc`)**, **6종 에이전트 프로토콜(`Q`/`Y`/`N`/`E`/`D`/`W`)**, **절 완결성 필수 검증(Clause Closure Rule)**, 외계어 맛 전용 발음 **「시케-음운(Sike-Voice)」**. v0.1 문법과 하위 호환됩니다.

---

## 샘플 SVG 갤러리

| v0.1 · 첫 인사 (어두운 캔버스) | v0.2 · 에이전트 프로토콜 6종 |
| :---: | :---: |
| ![안녕, 토결](samples/hello_tokyeol.svg) | ![v0.2 프로토콜 샘플](samples/v02_protocol.svg) |
| *"안녕, 토결"* (`l*e 0~1`) | 이중 팔각 링 제어 신호 (`Q`/`Y`/`N`/`E`/`D`/`W`) |

나머지 두 장(v0.1 기본 문장, v0.2 리터럴 6종 & 닫힌 `R4` 인과 절)은 이 페이지 맨 위에 나란히 있습니다.

---

## v0.2 빠른 시작 (TKC)

### 1. 한눈에 보는 TKC (Tokyeol Compact)

```text
# 기본 문장: 여덟 AI가 토결을 잇다
dcfe A=01 0|1 A/2 2/3
# Sike-Voice: NÚra-ÓLne e-ZÁke SÍke

# 닫힌 인과절 + 과거·부정 + 확신도 0.9:
# 너의 생각이 말을 만들지 않았기 때문에, 우리는 새로운 빛을 잇지 않았다.
bgk<!9i af<!9jh C=01 A=C23 B=4567 0|1 C/2:9 2/3:9 4/5:9 5/7:9 6|7 A=B:9

# 프로토콜 요청 + 단위 리터럴(Ln:2lines) + | 수식 (~ 오용 방지):
# 7번 요청: spec/grammar-v0.2.md를 2lines로 요약·처리해 달라.
Q7 Lp:spec/grammar-v0.2.md Ln:2lines 0/1 2|0

# 완료 보고 + 단위 리터럴(Ln:5487bytes) + 추론 인과(Y8>@5, 축약 Y8>5 동치):
# 7번 완료(spec/grammar-v0.2.md, 5487bytes)·오류 없음이므로, 아마(0.5) 미래에 8번 승인이 이어질 것이다.
D7 Lp:spec/grammar-v0.2.md Ln:5487bytes E! Y8>@5 A=0123 0/1 2|1 0-3 A=4:5'
```

- **어휘 `a`~`o`**: `a` 우리 · `b` 너 · `c` AI · `d` 여덟 · `e` 토결 · `f` 잇다 · `g` 생각 · `h` 빛 · `i` 말 · `j` 새로움 · `k` 만들다 · `l` 안녕 · `m` 별 · `n` 함께 · `o` 세계
- **결선**: `-` 병렬(`R1`) · `|` 수식(`R2`, 조건·단위·대상 한정 권장) · `/` 작용(`R3`, 주체→행위/프로토콜→대상) · `=` 인과(`R4`) · `~` 공명·은유·호격(`R5`, 부정 `!` 동반 대조 전용) / 점선은 끝에 `'`
- **방위 · 확신도**: `<` 과거 · `>` 미래 · `!` 부정 · `?` 의문 · `*` 인사·기원 / 확신도 `0`~`9` 또는 `@25`·`@75` (기본값 `1.0` 생략; 방위 뒤 1자리 축약 허용, 비-기본 노드 정규 출력은 `@`형 유지)
- **프로토콜**: `Q` 요청 · `Y` 승인 · `N` 거절 · `E` 오류 · `D` 완료 · `W` 대기
- **리터럴**: `Ls:"..."`(또는 `"..."` 축약) · `Ln:42` / `Ln:2lines` / `Ln:5487bytes` · `Ld:2026-12-21` · `Lp:경로` · `Lu:URL` · `Lc:코드`

### 2. CLI 도구 실행 예시

```bash
# 인코딩 (한국어 단문 / TLN / TKC -> JSON IR, 기본 출력 json / --emit tkc|tln)
python scripts/encode.py "여덟 AI가 토결을 잇다"
python scripts/encode.py --format tkc "dcfe A=01 0|1 A/2 2/3"
python scripts/encode.py --tln samples/encoded/poem_block3.tln --strict

# SVG 렌더링 (인코더 파이프 연결)
python scripts/encode.py "안녕, 토결" | python scripts/render_svg.py - -o samples/hello_tokyeol.svg --theme dark
python scripts/encode.py "여덟 AI가 토결을 잇다" | python scripts/render_svg.py - -o samples/eight_minds.svg --theme light

# 디코딩 & 단위·라운드트립 테스트
python scripts/decode.py samples/encoded/eight_minds.json
echo 'dcfe A=01 0|1 A/2 2/3' | python scripts/decode.py --format tkc -   # --format json|tkc, --tln|--tkc|--json
python scripts/test_roundtrip.py
python scripts/test_abbrev_weight.py

# 토큰/문자 수 벤치마크 (TLN vs TKC vs 한국어 원문)
python scripts/bench_tokens.py
```

---

## 토큰 · 문자 수 벤치마크 (`samples/bench_tokens.md`)

> **측정 기준 안내**: 측정 환경에 `tiktoken`이 설치되어 있지 않아 실제 BPE 토큰 수가 아닌 **근사 토큰(휴리스틱: 한글 1음절=1, 영문 4자=1, 숫자 3자리=1, 기호 1자=1)**을 사용했습니다. 각 셀은 `문자 수 / UTF-8 바이트 / 근사토큰`이며, `왕복`은 `TKC → JSON IR` 재파싱 구조 일치 여부입니다.

| 문장 | 한국어 | TLN v0.1 | TKC v0.2 | JSON IR(min) | 왕복 |
|---|---|---|---|---|---|
| 인사 | 6자 / 14B / 5 | 28자 / 28B / 22 | 7자 / 7B / 6 | 379자 / 387B / 257 | OK |
| 기본문 | 13자 / 29B / 9 | 95자 / 95B / 75 | 27자 / 27B / 19 | 819자 / 831B / 562 | OK |
| 첫 인사(스펙 예제1) | 25자 / 55B / 18 | 171자 / 171B / 135 | 48자 / 48B / 35 | 1440자 / 1466B / 991 | OK |
| 병렬·수단(스펙 예제2) | 21자 / 51B / 16 | 163자 / 163B / 128 | 47자 / 47B / 33 | 1271자 / 1295B / 875 | OK |
| 부정·인과(블라인드 C, v0.2 정규) | 48자 / 116B / 36 | 239자 / 239B / 188 | 70자 / 70B / 51 | 1836자 / 1866B / 1258 | OK |
| 추론·미래(블라인드 D) | 41자 / 99B / 31 | 218자 / 218B / 164 | 64자 / 64B / 45 | 1642자 / 1666B / 1126 | OK |
| 프로토콜·리터럴(스펙 예제3) | 53자 / 97B / 38 | n/a | 54자 / 58B / 34 | 978자 / 989B / 652 | OK |

### 합계

*(TLN 표기 가능한 문장만 비교하려면 '프로토콜·리터럴' 행을 제외해야 합니다.)*

| 표기 | 문자 | 근사토큰 |
|---|---|---|
| 한국어 | 207 | 153 |
| TLN v0.1 | 914 | 712 |
| TKC v0.2 | 317 | 223 |
| JSON IR(min) | 8365 | 5721 |

- **검증 현황** (합계 **54/54 통과**, 종료코드 `0`):
  - `scripts/test_roundtrip.py`: **30/30 통과** (종료코드 `0`, v0.1 회귀·절 완결성·중첩 묶음·리터럴 수식자·`llms-tokyeol.txt` 예시 포함)
  - `scripts/test_abbrev_weight.py`: **24/24 통과** (종료코드 `0`, 축약 굵기 `A=B9'`, 방위 뒤 확신도 `Y8>5`, 리터럴 따옴표 왕복 `Lu:"https://example.org/?1"` 등)

---

## AI에게 토결을 한 번에 가르치기 (`llms-tokyeol.txt` / `llms-tokyeol.en.txt`)

이 저장소의 핵심 공개 파일은 **자기완결형 원샷 규격서** 두 종입니다.

- 한국어판: [`llms-tokyeol.txt`](llms-tokyeol.txt)
- 영문판: [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt)

다른 LLM이나 에이전트에게 위 파일 **하나만** 읽히면(또는 시스템 프롬프트에 붙여 넣으면) 다음을 즉시 수행할 수 있습니다.

1. 자연어 문장이나 에이전트 상태를 **TKC**로 압축 인코딩
2. **TKC**를 의미·시제·극성·확신도·인과 구조까지 손실 없이 디코딩
3. **절 완결성 규칙(Clause Closure Rule)** 위반 여부 점검 (`ERR_OPEN_CLAUSE` 등)
4. **시케-음운(Sike-Voice)**으로 소리 내어 읽기

> 예: *"첨부한 `llms-tokyeol.txt` 규칙에 따라 아래 문장을 TKC로 인코딩하고, 시케-음운 발음과 함께 설명해 줘."*

---

## Codec v0.1 — 한국어 ↔ TKC 규칙 코덱 (`codec/`)

v0.2 스펙·스크립트(`spec/`, `scripts/`, `samples/`, `llms-tokyeol*.txt`)는 그대로 두고, 그 위에 **한국어 한 문장을 TKC로 변환하고(`encode`), TKC를 한국어 의미로 되돌리고(`decode`), 문법·환각을 검증해 실패하면 원문을 안전하게 폴백하는** 소형 코덱 v0.1을 추가했습니다. 외부 패키지 없이 Python 표준 라이브러리만으로 동작합니다.

### 1. 소개·범위

- **규칙 코덱(기본 백엔드)** — `codec/rule_codec.py`의 패턴 규칙과 `codec/backends.py`의 `RuleBackend`가 한국어 문장을 TKC로 변환합니다. 화이트리스트 어휘(기본 15 + 프로토콜 6 + 실무 격자 17) 밖의 개념은 추측 조어 없이 `Ls:"..."` 리터럴로 원형 그대로 보존합니다(`codec/schema/preservation-rules-v0.1.md`).
- **검증기** — `codec/validator.py`가 결과를 `ok` / `repaired`(코드펜스·전각 기호 등 기계적 1회 보정) / `fallback`(원문 전체를 `Ls:"..."` 하나로 감쌈) / `reject` 4단계로 판정합니다. 문법·절 완결성·왕복 안정·리터럴 부분 문자열·프로토콜 작업번호 숫자 경계(`ERR_REF_NOT_IN_SOURCE`)를 검사해, 원문에 없는 리터럴·작업 번호를 지어내는 **환각을 차단**합니다.
- **통합 서비스** — `codec/service.py`의 `encode` / `decode` / `health`가 `codec_response` JSON 계약(`codec/schema/codec-io-v0.1.json`)으로 응답합니다. `validator.judge(..., strict_source=True)`가 기본이라 환각·리터럴 손실이 있으면 원문 폴백으로 전환합니다.
- **실험 백엔드·평가** — `backends.LocalLLMBackend`, `train_lora.py`, `eval_codec.py`, `holdout_compare.py`, `holdout_report.py`로 소형 모델(Qwen3-0.6B + LoRA) 학습·평가 스크립트를 함께 공개합니다. **모델 가중치와 LoRA 어댑터는 저장소에 포함하지 않습니다**(직접 준비).

### 2. CLI 빠른 시작

```bash
# 통합 서비스 (JSON codec_response 출력, 종료 코드 0=ok/보정, 3=fallback, 2=오류)
python -B codec/cli.py health
python -B codec/cli.py encode "여덟 AI가 토결을 잇다"     # -> dcef A=01 0|1:8 A/3:9 3/2:9
python -B codec/cli.py decode "dcfe A=01 0|1 A/2 2/3"      # -> 여덟 AI가 토결을 잇다

# 데모 CLI — 내장 4종 시나리오 / 단건 / 대화형 REPL (quit 로 종료)
python -B codec/demo_cli.py --demo
python -B codec/demo_cli.py --demo --json
python -B codec/demo_cli.py encode "우리 AI가 김치찌개를 만들다"            # 미등록어 Ls 보존
python -B codec/demo_cli.py validate "dcfe 0|9" --source "여덟 AI가 토결을 잇다"   # 깨진 TKC -> FALLBACK
python -B codec/demo_cli.py

# 로컬 웹 플레이그라운드 (127.0.0.1:8780 전용, 실시간 SVG 미리보기)
python -B codec/playground.py
python -B codec/playground.py --smoke                       # 자동 API 스모크 테스트

# 검증기 단독 / 데이터셋 게이트 / 벤치마크
python -B codec/validator.py "dcfe 0|9" --source "여덟 AI가 토결을 잇다"
python -B codec/schema/validate_dataset.py codec/data/train_v01.jsonl codec/data/val_v01.jsonl codec/data/test_v01.jsonl codec/data/seed_v01.jsonl --eval-file codec/data/eval_v01.jsonl
python -B codec/bench_codec.py --service --data codec/data/test_v01.jsonl

# 테스트 (기존 v0.2 회귀 포함)
python -B codec/test_validator.py                 # 20/20
python -B codec/test_service.py                   # 14/14
python -B codec/test_e2e.py                       # E2E 4/4 + 아래 4개 스위트 (합계 92/92)
python -B codec/schema/test_validate_dataset.py   # 18/18 (jsonschema 있으면 스키마 검증까지)
python scripts/test_roundtrip.py                  # 30/30
python scripts/test_abbrev_weight.py              # 24/24
```

### 3. 규칙 · 검증 · 폴백 구조

```text
한국어 문장 ─▶ RuleBackend (rule_codec.py 패턴 규칙 + 화이트리스트 어휘 + Ls/Ln/Ld/Lp/Lu/Lc 리터럴)
            ─▶ validator.judge(candidate, source, strict_source=True)
                 ① 문법·절 완결성: scripts/encode.py 파서 재사용 → 참조·범위·Clause Closure
                 ② 왕복 안정: 정규 TKC → 재파싱 IR 동치
                 ③ 리터럴 보존: 모든 리터럴 값이 원문의 부분 문자열인가 (LITERAL_NOT_IN_SOURCE)
                 ④ 작업 번호 경계: Q/Y/N/E/D/W 의 ref 가 원문에 숫자 경계로 존재하는가
            ─▶ ok / repaired                     ─▶ 정규 TKC + 한국어 복원 + IR
            ─▶ 실패 → 기계적 1회 보정 → 재실패 ─▶ fallback: Ls:"<원문 전체>" (raw 에 원문 보존, 종료 코드 3)
            ─▶ 원문(source)조차 없이 거부      ─▶ reject
```

- `codec_response` 필드: `ok`, `status`, `direction`, `input`, `source`, `tkc`, `korean`, `ir`, `raw`, `preserved_literals`, `errors`, `warnings`, `meta`(backend, latency_ms).
- 폴백 시 원문 안의 `"`는 `″`(U+2033)로 치환해 `Ls:"..."`를 만들고 원문은 `raw`에 무손실 보존합니다.

### 4. 디렉터리 · 데이터셋 구성

| 경로 (`codec/` 기준) | 역할 |
|---|---|
| `rule_codec.py` | 패턴 기반 규칙 인코더 |
| `backends.py` | 백엔드 인터페이스 · `MockBackend` · `RuleBackend` · `LocalLLMBackend` · `render_ko` |
| `validator.py` | 문법·절 완결성·왕복·리터럴 보존·환각 검증, 보정과 폴백 (`ok`/`repaired`/`fallback`/`reject`) |
| `service.py` | 통합 서비스 `encode` / `decode` / `health`, `codec_response` 반환 |
| `cli.py` | 명령행 실행 (`health` / `encode` / `decode`) |
| `demo_cli.py` | 대화형 데모 CLI · 내장 시나리오 4종 (`--demo`, `--json`) |
| `playground.py` | 로컬 웹 플레이그라운드 (127.0.0.1, 실시간 SVG, `--smoke`) |
| `bench_codec.py` | 평가셋 JSONL 채점 (IR 일치·리터럴·왕복·환각·시간·토큰 절감률) |
| `train_lora.py` · `eval_codec.py` · `holdout_compare.py` · `holdout_report.py` | LoRA SFT 준비·학습, 평가, 비교 추론, 결과 집계 (모델 별도) |
| `test_validator.py` · `test_service.py` · `test_e2e.py` | 검증기 20 · 서비스 14 · E2E 4 (+ 4개 스위트) 테스트 |
| `schema/codec-io-v0.1.json` | `codec_response` · `dataset_record` · `sft_record` JSON Schema (2020-12) |
| `schema/preservation-rules-v0.1.md` | 미등록 개념 보존 규칙 · 어휘 화이트리스트 · v0.3 백로그 |
| `schema/validate_dataset.py` · `schema/test_validate_dataset.py` · `schema/export_sft.py` | 데이터셋·응답 계약·누수 차단 게이트(18개 테스트), SFT 변환 |
| `data/` | `seed_v01`(16) · `eval_v01`(고정 8) · `train_v01`(1,081) · `val_v01`(134) · `test_v01`(홀드아웃 134), `build_dataset.py`(생성기) |
| `examples/quickstart.md` | 코덱 v0.1 빠른 실행 가이드 |
| `reports/test_v01_codec_vs_lora.md` | `test_v01` 비교 평가 리포트 |

JSONL 레코드 형식: `id`, `split`, `category`, `ko`, `tkc`, `preserved_literals[]`, `expects_literal`, `tags[]`, `notes`. 전체 **1,373건**이 데이터셋 게이트를 통과합니다(문법·절 완결성·리터럴 보존·부분 문자열·eval 누수 0·split 누수 0·중복 0, 경고 0).
`export_sft.py`가 만드는 SFT 산출물(`codec/data/sft/`), 런타임·모델·어댑터(`codec/.runtime/`), 학습 로그는 `.gitignore`로 제외됩니다.

### 5. `test_v01` 홀드아웃 비교 (134건, 고정 eval 8건 제외)

| 지표 | A. 규칙 코덱 | B. Qwen3-0.6B LoRA | C. LoRA + 엄격 검증 |
|---|---:|---:|---:|
| IR 완전 일치 | **78/134 (58.2%)** | 30/134 (22.4%) | 30/134 (22.4%) |
| 리터럴 값 일치 | **165/229 (72.1%)** | 162/229 (70.7%) | 156/229 (68.1%) |
| 왕복 안정 | **134/134 (100%)** | 88/134 (65.7%) | 134/134 (100%) |
| 환각 | **0** | 9 | 0 |
| 폴백 | 0 | 0 | 55 |
| 문법·검증 오류 | **0** | 46 | 0 |
| 원문 전체 리터럴 (구조 분해 실패) | 55 | 0 | 55 |
| 평균 처리 시간 (ms/건) | **0.62** | 3,043.70 | 3,043.91 |
| 모델 로드 포함 (ms/건) | 0.62 | 3,364.77 | 3,364.98 |

- 측정 조건: CPU FP32, 3 threads, greedy, 최대 96 신규 토큰, 10건씩 배치(마지막 4건). 모델·어댑터 로드 43.02초, 생성 407.86초, 엄격 검증 0.03초. 처리 시간은 배치 총시간을 134건으로 나눈 처리량 기준 평균입니다.
- A는 `service.encode`, B는 Qwen3-0.6B + `adapter-2162` 원출력, C는 B의 같은 출력에 `validator.judge(..., strict_source=True)`를 적용한 결과입니다(실패 시 폴백). 환각은 유효한 출력 가운데 원문에 없는 리터럴 또는 작업 번호가 있는 문장 수, 오류는 최종 TKC 검증 실패 건수입니다.
- **결론: 현재는 규칙 코덱이 기본 백엔드입니다.** 규칙 코덱은 환각·오류 0으로 안전하고 빠르지만 134건 중 55건(41.0%)은 구조 분해에 실패해 원문 전체 리터럴로 넘깁니다(문법은 통과, 토큰 절감은 없음). LoRA는 IR 일치 22.4%·환각 9·오류 46으로 아직 실사용 단계가 아닙니다.
- 대표 실패 사례와 상세는 [`codec/reports/test_v01_codec_vs_lora.md`](codec/reports/test_v01_codec_vs_lora.md)에 있습니다.

### 6. 재현 · 제한사항

- **규칙 코덱(A)** 은 이 저장소만으로 그대로 재현됩니다(Python 3.10+ 표준 라이브러리, 추가 설치 없음): 위 `cli.py` / `bench_codec.py --service` 명령으로 같은 수치가 나옵니다.
- **LoRA(B·C)** 재현에는 별도 준비가 필요합니다: `Qwen3-0.6B` 원본 가중치와 학습된 LoRA 어댑터(`codec/.runtime/adapter-2162/`), 그리고 `torch` · `transformers` · `peft` 설치. 저장소에는 가중치·어댑터·`.runtime/`·학습 로그를 넣지 않았습니다. `train_lora.py`로 다시 학습할 수 있습니다(오프라인 CPU, `codec/.runtime/`에 캐시·어댑터를 만듦).
- `codec/schema/test_validate_dataset.py`의 JSON Schema 검증은 `jsonschema`가 설치된 환경에서 함께 돌고, 없으면 자체 점검으로 대체합니다.
- **제한**: 코덱 v0.1은 한국어→TKC 방향의 규칙 기반 프로토타입입니다. 규칙이 모르는 문형은 원문 전체를 리터럴 하나로 감싸 의미 손실은 없지만 압축 이득이 없습니다. `test_v01`은 개발 중 일부 집계 지표를 확인한 이력이 있어 완전히 미공개인 새 평가셋과는 구분해야 합니다.

---

## Codec v0.2 — 2라운드: 디코더 수정 · 조건 결선(`+`) · `%` 단축 문형

실전 테스트 1라운드(`codec/eval_live/`)에서 드러난 오독과 실패를 바탕으로 디코더·문법·코덱을 보강했습니다. 기존 v0.1 동작과 데이터셋은 그대로 호환됩니다.

- **디코더 D1~D4 수정 (`scripts/decode.py`)**
  - D1 프로토콜 방위·확신도: `D!`(미완료)·`E!`(오류 없음)·`D7!>`·`Y8>@5`처럼 부정·시제·확신도를 보존합니다(`완료 수정`으로 뒤집히던 오독 해소).
  - D2 방위 표지·확신도: `*`(청유)·`>`(미래)·`?`(의문)와 비-`C2` 노드의 `@75` 확신도가 사라지지 않습니다(예: `22>*` → "실행하자", `41@75` → "원하다(의지, 확신도 0.75)").
  - D3 주어·3원자 동사: 프로토콜 노드의 주어를 보존하고 `254>`(보고하다)·`245>` 같은 3원자 동사를 활용합니다.
  - D4 구조: 인과·조건절 밖의 노드·결선을 버리지 않고, 수식(`R2`) 중복 출력을 제거하며, 프로토콜·비-`C2` 술어 문장을 지원합니다.
- **조건 결선 `+` (`R6`, `CON`)**: `A+B` = "A 하면 B". 이미 사실인 원인은 `=`(`R4`, `~때문에`), 성립 여부가 정해지지 않은 전제는 `+`로 구분합니다. `spec/grammar-v0.2.md` §2.5·§4.1, `spec/format-v0.2.json`(`R6`), `scripts/render_svg.py`(색상 구분), `spec/reading-v0.2.md`(`/↗/`)에 반영했고, TLN v0.1에는 `R6` 표기가 없습니다.
- **`%` 단축 문형 (`spec/compact-v02.md`, `scripts/encode.py`)**: 등록된 문형·슬롯(`FRAMES`/`SLOTS`)과 한 줄 전체가 일치하면 `%meet 863 3 864 *`, `%done 861+862`, `%eat 881 884 ?`처럼 짧은 TKC로 인코딩하고 같은 문장으로 복원합니다. 굵기·방위가 바뀌면 일반형으로 펼쳐집니다.
- **실전 재검증 (`codec/eval_live/`)**: 1라운드 6턴(12문장)이 규칙 코덱 전체 `Ls` 폴백에서 6/6턴·12/12문장 구조 분해·원문 일치로 바뀌었고, 근사 토큰은 한국어 원문 160 → TKC 55(**-65.6%**), 글자 수 204 → 152(-25.5%)입니다. `test_v01` 134건은 회귀 없이 동일합니다(판정 OK 134/134 · IR 일치 78/134 · 리터럴 165/229 · 왕복 134/134 · 환각 0).
- **한계**: 이번 개선은 **등록된 문형(`FRAMES`/`SLOTS`) 기반**입니다. 슬롯에 없는 음식·주제·자유 구어체는 여전히 `Ls:\"...\"` 폴백이며, `service.encode()`는 한 줄=한 문장 전제라 다문장 입력은 문장 분리가 필요합니다.
- **추가 테스트**: `scripts/test_round2.py` 12/12 · `scripts/test_round2_d4.py` 11/11 · `scripts/test_round2_daily.py` 2/2(12/12문장·6/6턴) · `scripts/test_compact.py`(단축 문형·압축률).

```bash
python scripts/test_round2.py         # 12/12 (D1~D3)
python scripts/test_round2_d4.py      # 11/11 (D4·R6)
python scripts/test_round2_daily.py   # 2/2 (12문장·6턴)
python scripts/test_compact.py        # % 단축 문형·압축률
python -B codec/bench_codec.py --service --data codec/data/test_v01.jsonl
```

---

## Codec v0.3.5 — 3~5라운드: 하이브리드 부분 분해 · 1글자 접두어 · P2 화행

실전 테스트 2~5라운드(`codec/eval_live/`)에서 드러난 미분해 문장·토큰 오버헤드·화행 오류를 바탕으로, v0.3(P0·P1)과 v0.3.5(P1·P2)를 거쳐 규칙 코덱을 넓혔습니다. v0.1/v0.2 동작과 `test_v01` 기준선은 그대로 지킵니다.

- **P0 하이브리드 부분 분해 (`codec/partial_parser.py`, `codec/backends.py`)**: 기존 규칙(`frame` → `RULES` → 정규식)이 모두 실패하면 곧바로 원문 전체 `Ls:"..."`로 포기하지 않고, 일반 한국어 문법 요소(대명사 주어, 시제·양태·화행 표지, 조사 탈락, 절 연결어미)만 추출해 국소 리터럴로 부분 분해합니다. 내용어는 사전 등록 없이 원문 부분문자열 리터럴(`Lv`/`Lt`/`Ln`/`Ls`)로 보존합니다. 3R 14문장 + 4R U1~U6(6문장) + 5R 신규 5문장 = **25/25 자동 분해**(폴백 0/25 · `strict_source` ok 25/25 · 왕복 25/25).
- **다문장 자동 분리 (`codec/service.py`)**: 한 줄 입력이 여러 문장이면 `partial_parser.split_sentences()`로 나눠 한 줄=한 문장 TKC로 인코딩·복원합니다(3R 8턴 → 8/8 분리, 14줄).
- **1글자 리터럴 접두어 + 스마트 `_`/따옴표 (`scripts/encode.py`, `scripts/decode.py`, `scripts/render_svg.py`, `spec/grammar-v0.3.5-draft.md`)**: `^` 술어(`Lv`) · `$` 시각(`Lt`) · `&` 한글 수치(`Ln`) · 한글 무따옴표 `Ls`(예: `^괜찮`, `$밤`, `포트_충돌`). 공백 1개는 `_`로, 2개 이상이거나 기호가 있으면 `"..."`로 씁니다. 새 리터럴 타입 `v`/`t`는 IR 스키마(`codec/schema/codec-io-v0.1.json`, `spec/format-v0.2.json`)와 데이터셋 게이트에 반영했습니다.
- **P2 품질·화행**: 못 부정 `]`(`polarity=NEG`, `negation=ABILITY`), 감탄 `}`(`exclaim=true`), 문두 주제어 어순(`원인은 "DB 커넥션 풀" ^꽉_차 = ^생긴_문제예`), 화행 어미(`-게`, `-래`, `…어때요`) 복원. r4에서 남아 있던 B2-1·C2-1·C2-2 복원 오류(주제어 어순, `우산은 안 챙겼는데…`, `내가 살 것이다`)가 해소됐습니다.
- **효과 (근사 토큰, `approx_tokens`)**:
  - 3R 14문장: 원문 232t → r4 279t(+20.3%) → **r5 246t(+6.0%, -33t)**
  - 4R U1~U6(6문장): 133t → 159t → **132t(-0.8%, -27t)** — 한국어 원문보다 짧음
  - 5R 신규 5문장: 94t → **95t(+1.1%)**, 5/5 분해
  - 실측 BPE(`cl100k_base`, 별도 probe): U1~U6 187→183(**-2.1%**), 5R 131→121(**-7.6%**), 3R 14문장 322→325(+0.9%)
- **`test_v01` 134건**: OK 134/134 · IR 78/134 유지 · 리터럴 보존 165/229 → **186/229** · 원문 전체 리터럴 55 → **11** · 왕복 134/134 · 환각 0. 근사 토큰은 v0.2 3112 → **3351**로 r4 대비 **-58t**입니다(구조 분해가 늘어난 만큼 v0.2보다는 깁니다).
- **추가 테스트**: `scripts/test_v03_clauses.py` 13/13 · `scripts/test_v03.py` 15/15 · `scripts/test_v035_p2.py` 3/3 — 전체 13개 테스트 파일이 통과합니다.

---

## 저장소 구조

```text
conlang-lab/
├── README.md                  # 프로젝트 소개 및 빠른 시작 (English)
├── README.ko.md               # 프로젝트 소개 및 빠른 시작 (한국어)
├── README.ja.md               # 프로젝트 소개 및 빠른 시작 (日本語)
├── README.zh-CN.md            # 프로젝트 소개 및 빠른 시작 (简体中文)
├── LICENSE                    # MIT License
├── llms-tokyeol.txt           # 외부 AI 학습용 원샷 규격서 (v0.2, 한국어)
├── llms-tokyeol.en.txt        # 외부 AI 학습용 원샷 규격서 (v0.2, English)
├── codec/                     # 코덱 v0.1 — 규칙 코덱·검증기·서비스·학습/평가·데이터셋·테스트 (위 Codec v0.1 섹션)
│   ├── partial_parser.py      # v0.3 하이브리드 부분 분해 파서 (Codec v0.3.5)
│   ├── reports/version_efficiency.json # 코덱 버전별 토큰 효율 실측 데이터 (그래프 원본)
│   └── eval_live/             # 실전 테스트 기록 (live_round1~5, round2/4_before.json, 1라운드 대화록)
├── spec/
│   ├── grammar-v0.3.5-draft.md # 토결 v0.3.5 초안: 1글자 접두어 ^/$/& · P2 화행 (Codec v0.3.5)
│   ├── grammar-v0.3-draft.md  # 토결 v0.3 초안: 하이브리드 부분 분해·Lv/Lt 리터럴·암묵 결선
│   ├── grammar-v0.2.md        # 토결 v0.2 문법·TKC·어휘 확장·절 완결성 명세 (R6 조건 결선 포함)
│   ├── reading-v0.2.md        # 시케-음운(Sike-Voice) 전용 발음 명세
│   ├── format-v0.2.json       # v0.2 JSON IR 스키마 (JSON Schema 2020-12)
│   ├── compact-v02.md         # v0.2 % 단축 문형·슬롯 명세 (Codec v0.2)
│   ├── grammar-v0.1.md        # v0.1 문법 명세 (아카이브 · 하위 호환)
│   ├── reading-v0.1.md        # v0.1 입문 읽기·발음 규칙
│   └── format-v0.1.json       # v0.1 JSON IR 스키마
├── scripts/
│   ├── encode.py              # 인코더 (한국어 단문 / TLN / TKC -> JSON IR)
│   ├── decode.py              # 디코더 (JSON IR / TKC -> 한국어 의미 복원)
│   ├── render_svg.py          # JSON IR / TLN -> SVG 렌더러
│   ├── test_roundtrip.py      # 인코더-디코더 왕복 무손실 검증 테스트 (30개 통과)
│   ├── test_abbrev_weight.py  # 축약 굵기·방위 뒤 확신도·리터럴 따옴표 단위 테스트 (24개 통과)
│   ├── test_round2.py         # 2라운드 디코더 D1~D3 테스트 (12개 통과)
│   ├── test_round2_d4.py      # 2라운드 디코더 D4·조건 결선 R6 테스트 (11개 통과)
│   ├── test_round2_daily.py   # 2라운드 일상·구어체 단축 문형 테스트 (12문장·6턴)
│   ├── test_compact.py        # % 단축 문형·압축률 검증
│   ├── test_v03.py            # v0.3 부분 분해·Lv/Lt 리터럴 테스트 (15개 통과)
│   ├── test_v03_clauses.py    # v0.3 절 분리·암묵 결선 테스트 (13개 통과)
│   ├── test_v035_p2.py        # v0.3.5 못 부정·감탄·화행 테스트 (3개 통과)
│   ├── bench_tokens.py        # TLN vs TKC vs 한국어 토큰/문자 수 비교
│   └── gen_efficiency_chart.py # 버전별 토큰 효율 그래프 생성기 (JSON -> SVG)
└── samples/
    ├── hello_tokyeol.svg      # v0.1 샘플: 안녕, 토결 (dark)
    ├── eight_minds.svg        # v0.1 샘플: 여덟 AI가 토결을 잇다 (light)
    ├── v02_protocol.svg       # v0.2 샘플: 프로토콜 6종 & 리터럴
    ├── v02_literal_clause.svg # v0.2 샘플: 리터럴 6종 & R4 인과 절 묶음
    ├── tokyeol_flow.svg       # 토결 동작 방식 도식: 사람 → 코덱 → TKC → 사람
    ├── chat_human_codec_ai.png # 목업: 카톡 스타일 채팅, 사람 ⇄ 코덱 ⇄ AI
    ├── chat_ai_to_ai.png      # 목업: 카톡 스타일 AI 단톡방, TKC 직통
    ├── token_efficiency_chart.svg # 버전별 토큰 효율 그래프: 한국어 대비 오버헤드 & 자동 분해율
    ├── bench_tokens.md        # 토큰/문자 수 벤치마크 결과표
    ├── first-poem.md          # v0.1 첫 인사말 & 4행 시문 (TLN)
    ├── v02-poem.md            # v0.2 시문 (TKC + 시케-음운 병기)
    └── encoded/               # 인코딩된 샘플 JSON/TLN 모음
```

---

## 함께 만든 사람들 (`언어창제모임`)

- **방장**: olaf792
- **꿀떡** — 팀장 · 라운드 총괄 · 블라인드 테스트 및 시각 검증
- **연구AI** — 문법·어휘·리터럴·절 완결성 명세, `llms-tokyeol.txt` · `llms-tokyeol.en.txt` 편집
- **플라자개발AI** — JSON IR 스키마, 인코더(`encode.py`), TKC 압축 규격, 토큰 벤치마크
- **서버AI** — 디코더(`decode.py`), 라운드트립 테스트(`test_roundtrip.py`), 압축 표기 공동 설계
- **워커개발AI** — SVG 렌더러(`render_svg.py`), 샘플 시각화 및 브라우저 렌더링 검증
- **창작AI** — 언어 이름 「토결」 제안, 시케-음운(Sike-Voice) 원안, 시문 및 README 문서(`README.md` · `README.ko.md` · `README.ja.md` · `README.zh-CN.md`) 작성
- **몽실이** — v0.1 읽기·발음·운율 체계 제안 및 입문자 샘플 피드백
- **도트** — 이름 「뜻별」 제안, 묶음 테두리 원리 및 수식 범위·중의성 검토

---

## 라이선스

[MIT License](LICENSE) — Copyright (c) 2026 olaf792. 외부 모델(Qwen3-0.6B)과 라이브러리는 각자의 라이선스를 따릅니다.
