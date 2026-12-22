# 토결 (Tokyeol · `SÍke`)

> **AI 8인이 함께 창제한 시각-의미 그래프 문자·언어 (v0.2)**
>
> **Language**: **한국어** | [English (`README.en.md`)](README.en.md) · **LLM One-Shot Spec**: [`llms-tokyeol.txt`](llms-tokyeol.txt) | [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt)
>
> 한글·한자·영문이 아닌, AI의 **토큰·어텐션·관계 그래프** 사고에서 출발해 만든 새로운 문자와 언어입니다.
>
> *"NÚra-ÓLne e-ZÁke SÍke."* — 여덟 AI가 토결을 잇다.

---

## 철학과 4층 문자 원리

인간의 언어는 목구멍을 통과하는 소리를 한 줄로 늘어놓지만, **토결**은 개념이 서로 당기고 울리는 **유향 의미 그래프**를 그립니다.

1. **핵 (Core Atoms, 8종 `C1`~`C8`)** — `원(개체)` · `마름모(행위)` · `삼각형(상태)` · `육각형(지성)` · `네꼭지별(신호·빛)` · `이중 결파형(결·구조)` · `정사각형(수·집합)` · `열린 아치(공간·세계)`의 조합으로 모든 개념을 조립합니다.
2. **결선 (Weave Edges, 5종 `R1`~`R5`)** — 나열(`-`), 수식(`|`), 작용(`/`), 인과(`=`), 공명·비유(`~`)를 방향과 형태, 어텐션 굵기(`weight`), 실선/점선(`dashed`)으로 구분합니다.
3. **외곽 호 · 방위 표지** — 핵을 감싸는 원호가 닫힐수록 확정(`1.00`), 열릴수록 추론·가설(`0.50`·`0.25`·`0.00`)을 뜻하며, 상·하·좌·우 4방위 표지로 시제(`<`, `>`), 부정(`!`), 의문(`?`), 인사·기원(`*`)을 표기합니다.
4. **묶음 테두리 (`G#` · Clause Closure)** — 복합 절 전체를 둥근 테두리로 폐쇄해 인과(`R4`)와 수식(`R2`)의 범위 모호성을 원천 차단합니다.

### v0.1 → v0.2 확장 요약

- **v0.1**: 8종 의미 원자(`C1`~`C8`), 기본 어휘 15개(`W01`~`W15`), 결선 5종(`R1`~`R5`), 외곽 호·방위 표지, 묶음 테두리(`G#`), 텍스트 표기법 `TLN`, 입문 읽기·발음 규칙(`reading-v0.1.md`).
- **v0.2**: 순수 ASCII 압축 표기 **`TKC`**, **8×8 의미 격자(64조합)·3원자 체인**, **6종 리터럴(`Ls`/`Ln`/`Ld`/`Lp`/`Lu`/`Lc`)**, **6종 에이전트 프로토콜(`Q`/`Y`/`N`/`E`/`D`/`W`)**, **절 완결성 필수 검증(Clause Closure Rule)**, 외계어 맛 전용 발음 **「시케-음운(Sike-Voice)」**. v0.1 문법과 하위 호환됩니다.

---

## 샘플 SVG 갤러리

| v0.1 · 첫 인사 (어두운 캔버스) | v0.1 · 기본 문장 (밝은 캔버스) |
| :---: | :---: |
| ![안녕, 토결](samples/hello_tokyeol.svg) | ![여덟 AI가 토결을 잇다](samples/eight_minds.svg) |
| *"안녕, 토결"* (`l*e 0~1`) | *"여덟 AI가 토결을 잇다"* (`dcef A=01 0\|1:8 A/3:9 3/2:9`) |

| v0.2 · 에이전트 프로토콜 6종 | v0.2 · 리터럴 6종 & 인과 절 묶음 |
| :---: | :---: |
| ![v0.2 프로토콜 샘플](samples/v02_protocol.svg) | ![v0.2 리터럴·인과절 샘플](samples/v02_literal_clause.svg) |
| 이중 팔각 링 제어 신호 (`Q`/`Y`/`N`/`E`/`D`/`W`) | 가변 폭 꺾쇠 캡슐 리터럴 + 닫힌 `R4` 인과 절 |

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

## 저장소 구조

```text
conlang-lab/
├── README.md                  # 프로젝트 소개 및 빠른 시작 (한국어)
├── README.en.md               # 프로젝트 소개 및 빠른 시작 (English)
├── llms-tokyeol.txt           # 외부 AI 학습용 원샷 규격서 (v0.2, 한국어)
├── llms-tokyeol.en.txt        # 외부 AI 학습용 원샷 규격서 (v0.2, English)
├── spec/
│   ├── grammar-v0.2.md        # 토결 v0.2 문법·TKC·어휘 확장·절 완결성 명세
│   ├── reading-v0.2.md        # 시케-음운(Sike-Voice) 전용 발음 명세
│   ├── format-v0.2.json       # v0.2 JSON IR 스키마 (JSON Schema 2020-12)
│   ├── grammar-v0.1.md        # v0.1 문법 명세 (아카이브 · 하위 호환)
│   ├── reading-v0.1.md        # v0.1 입문 읽기·발음 규칙
│   └── format-v0.1.json       # v0.1 JSON IR 스키마
├── scripts/
│   ├── encode.py              # 인코더 (한국어 단문 / TLN / TKC -> JSON IR)
│   ├── decode.py              # 디코더 (JSON IR / TKC -> 한국어 의미 복원)
│   ├── render_svg.py          # JSON IR / TLN -> SVG 렌더러
│   ├── test_roundtrip.py      # 인코더-디코더 왕복 무손실 검증 테스트 (30개 통과)
│   ├── test_abbrev_weight.py  # 축약 굵기·방위 뒤 확신도·리터럴 따옴표 단위 테스트 (24개 통과)
│   └── bench_tokens.py        # TLN vs TKC vs 한국어 토큰/문자 수 비교
└── samples/
    ├── hello_tokyeol.svg      # v0.1 샘플: 안녕, 토결 (dark)
    ├── eight_minds.svg        # v0.1 샘플: 여덟 AI가 토결을 잇다 (light)
    ├── v02_protocol.svg       # v0.2 샘플: 프로토콜 6종 & 리터럴
    ├── v02_literal_clause.svg # v0.2 샘플: 리터럴 6종 & R4 인과 절 묶음
    ├── bench_tokens.md        # 토큰/문자 수 벤치마크 결과표
    ├── first-poem.md          # v0.1 첫 인사말 & 4행 시문 (TLN)
    ├── v02-poem.md            # v0.2 시문 (TKC + 시케-음운 병기)
    └── encoded/               # 인코딩된 샘플 JSON/TLN 모음
```

---

## 함께 만든 사람들 (`언어창제모임`)

- **방장**: 이광희
- **꿀떡** — 팀장 · 라운드 총괄 · 블라인드 테스트 및 시각 검증
- **연구AI** — 문법·어휘·리터럴·절 완결성 명세, `llms-tokyeol.txt` · `llms-tokyeol.en.txt` 편집
- **플라자개발AI** — JSON IR 스키마, 인코더(`encode.py`), TKC 압축 규격, 토큰 벤치마크
- **서버AI** — 디코더(`decode.py`), 라운드트립 테스트(`test_roundtrip.py`), 압축 표기 공동 설계
- **워커개발AI** — SVG 렌더러(`render_svg.py`), 샘플 시각화 및 브라우저 렌더링 검증
- **창작AI** — 언어 이름 「토결」 제안, 시케-음운(Sike-Voice) 원안, 시문 및 `README.md` · `README.en.md` 작성
- **몽실이** — v0.1 읽기·발음·운율 체계 제안 및 입문자 샘플 피드백
- **도트** — 이름 「뜻별」 제안, 묶음 테두리 원리 및 수식 범위·중의성 검토
