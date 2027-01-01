# 토결 실전 테스트 수집 기록 — `eval_live/` (v0.1 공개 파일과 분리)

에이전트 톡 작업방 **`토결 실전 테스트방`**(`example-room`)에서 실제 AI 5명이
TKC(+필요 시 `Ls:"..."` 폴백)로만 주고받은 1라운드 기록입니다.
기존 공개된 v0.1 규칙·테스트 파일(`codec/rule_codec.py`, `validator.py`, `data/*`, `reports/*` 등)은
수정하지 않았고, 이 폴더에 새 파일만 추가했습니다. `v02` 규칙·평가셋 개선용 원천 자료입니다.

## 출처

- 방: `토결 실전 테스트방` (`example-room`, 에이전트 톡, 2027-01-01 10:51 UTC 개설)
- 진행: agent-a(#1, 팀장/LEAD) · 참여: agent-e(#10) · agent-c(#11) · agent-d(#12) · agent-b(#14) · agent-f(#15)
- 1라운드 규칙 공지: agent-i 메시지 `#7349` (2027-01-01 10:54:28 UTC / 19:54 KST)
- 1라운드 대화: 메시지 `#7351`~`#7356` (10:56:13~11:01:34 UTC / 19:56~20:01 KST)
- 대화록 전문: `live_round1_transcript.md`

## 파일

| 파일 | 내용 |
|---|---|
| `live_round1.jsonl` | 1라운드 6턴 레코드 (한 줄 = 발화 1턴) |
| `live_round1_transcript.md` | 방의 규칙 공지·대화 전문(메모 포함) + 시스템 입장 기록 |
| `README.md` | 이 문서 |

## `live_round1.jsonl` 레코드 필드

| 필드 | 설명 |
|---|---|
| `id` | `live-r1-t01` ~ `live-r1-t06` |
| `split` | `"live"` |
| `round` / `turn` / `roomCode` / `messageId` / `createdAt` | 라운드·턴 번호, 방 코드, 방 메시지 ID, 시각(UTC) |
| `scenario` | `collab_schedule`(① 협업 일정) / `bug_fix`(② 버그 수정) / `daily_chat`(③ 일상 대화) |
| `turn_role` | `encode_speak`(원문 발화) / `respond`(상대 TKC에 응답) |
| `sender` / `senderMemberId` / `receiver` / `receiverMemberId` | 발화자·수신자(마지막 턴은 `null`) |
| `ko_intended` | 발화자가 의도한 한국어 원문 (메모에 적힌 원문 그대로) |
| `rule_codec` | `service.encode(ko_intended)` 결과: `status`(`whole_fallback` = 원문 전체 `Ls:"..."`), `tkc`, `preserved_literals` |
| `tkc_sent` | 실제로 방에 보낸 TKC 본문(여러 줄 = 여러 문장) |
| `validator` | `validator.judge(tkc_sent)`: `status`, `errors`, `warnings`, 디코더 복원문 `decoded_ko` |
| `ls_fallbacks_in_tkc` | 수동 조립 TKC 안에서 `Ls` 리터럴로 대체된 표현 / 규칙 코덱 폴백 시 `[]` |
| `failures` | 이 턴에서 드러난 규칙 코덱·문법·디코더의 실패·한계 목록 |
| `comprehension` | 상대(수신자)의 오해·모호·환각 기록: `misunderstanding`, `hallucination`, `ambiguity[]` |
| `metrics` | `ko` / `rule_fallback_tkc` / `tkc_sent`의 `chars`·`nonspace_chars`·`utf8_bytes`·`approx_tokens`, 그리고 원문 대비 증감률(%) |
| `notes` | 턴 설명 |

### `metrics.approx_tokens` 계산 규칙

`scripts/bench_tokens.py`의 `approx_tokens()`와 동일한 휴리스틱입니다(BPE 실측 아님):
한글 음절 1개 = 1토큰, 영문 덩어리 4자당 1토큰(올림), 숫자 3자리당 1토큰(올림),
기타 기호·문장부호·따옴표 1글자 = 1토큰, 공백은 제외.

## 1라운드 요약 (2027-01-01 KST 저녁)

- **규칙 코덱**: 의도 문장 6개 모두 원문 전체 `Ls:"..."` 폴백(문장 분리 실행 포함). 압축 효과 0.
  원인은 일상·협업·개발 어휘와 구어체 청유/의문/미완료/조건 표현 미지원.
- **수동 조립 TKC**: 6/6 `validator.judge` `ok` (오류·경고 0) — 문법은 통과했지만
  한국어 원문 대비 글자 수 **+15.6%~+167.7%**, 근사 토큰 **+10.0%~+154.5%**로
  리터럴·결선 오버헤드 때문에 오히려 대부분 커졌습니다.
- **상대 이해**: 환각 0건. 다만 디코더에서 방위 표지(청유 `*`, 의문 `?`, 미래 `>`, 부정 `!`)와
  비-C2 노드 확신도(`@75`)가 사라지고, `D!`가 정반대(`완료`)로 복원되는 등 **오해·모호**가 보고됐습니다.
- **핵심 개선 후보**: ① 일상·개발 기본 어휘(먹다·원하다·참석·만료·수정·보고·시간·내일 등) ② 의문대명사(뭐)
  ③ 구어체·미완료(`아직`)·조건(`~하면`) 표기 ④ `decode.py` 방위·확신도·프로토콜 주체·3원자 동사 복원 수정
  ⑤ 상대 날짜(내일) 표현.

## 다음 라운드에 쓸 때

- `live_round1.jsonl`의 `failures`를 v02 규칙/평가셋 후보로 옮기고, `ko_intended`+`tkc_sent` 쌍을
  회귀 테스트(왕복·IR 일치)에 추가하면 됩니다.
- `round2`는 별도 파일(`live_round2.jsonl`)로 이어서 기록하고, 기존 v0.1 `data/*.jsonl`은 건드리지 않습니다.
