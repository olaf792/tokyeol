# 토결 (Tokyeol) 코덱 v0.1 빠른 실행 가이드

외부 패키지 설치 없이 Python 표준 라이브러리만으로 **한국어 ↔ TKC v0.2** 변환·검증·미등록어 보존·폴백·실시간 SVG 미리보기를 바로 시험할 수 있습니다.

---

## 1. 내장 데모 4종 한 번에 실행

```powershell
python -B codec/demo_cli.py --demo
```

JSON 형식(`codec/schema/codec-io-v0.1.json`의 `codec_response` 계약)으로 보려면:

```powershell
python -B codec/demo_cli.py --demo --json
```

포함된 4종 시나리오:
1. **정상 인코딩**: `"여덟 AI가 토결을 잇다"` → `dcfe A=01 0|1 A/2 2/3` (`[OK]`)
2. **미등록어 `Ls` 보존**: `"우리 AI가 김치찌개를 만들다"` → `"김치찌개"`를 `Ls:"김치찌개"`로 무손실 보존 (`[OK + LITERAL_PRESERVED(1)]`)
3. **깨진 TKC 폴백**: `dcfe 0|9` (`--source "여덟 AI가 토결을 잇다"`) → 원문 전체를 `Ls:"여덟 AI가 토결을 잇다"`로 안전 폴백 (`[FALLBACK]`, `raw` 원문 보존)
4. **역디코딩 (TKC → 한국어)**: `Q7 Lp:spec/grammar-v0.2.md Ln:2lines 0/1 2|0` → 한국어 의미 복원 (`[OK + LITERAL_PRESERVED(2)]`)

---

## 2. 단건 CLI & 대화형 REPL

```powershell
# 한국어 → TKC
python -B codec/demo_cli.py encode "여덟 AI가 토결을 잇다"

# 미등록 개념 포함 문장 (Ls:"..." 무손실 보존)
python -B codec/demo_cli.py encode "우리 AI가 김치찌개를 만들다"

# TKC → 한국어 역디코딩
python -B codec/demo_cli.py decode "dcfe A=01 0|1 A/2 2/3"

# 깨진 TKC 검증 및 원문 폴백 확인
python -B codec/demo_cli.py validate "dcfe 0|9" --source "여덟 AI가 토결을 잇다"

# 대화형 REPL 시작 (종료: quit)
python -B codec/demo_cli.py
```

---

## 3. 로컬 웹 플레이그라운드 (`127.0.0.1` 전용)

브라우저에서 입력·상태 배지·실시간 토결 SVG 미리보기를 한 화면에 확인할 수 있습니다.

```powershell
python -B codec/playground.py --port 8780
# 브라우저에서 http://127.0.0.1:8780 열기 (Ctrl+C로 종료)
```

로컬 API 자동 스모크 테스트(서버를 임시 포트에 띄워 `/api/health`, `/`, `/api/encode`, `/api/validate`, `/api/decode`, `/api/svg` 6종 검증 후 즉시 종료):

```powershell
python -B codec/playground.py --smoke
```

---

## 4. 상태 배지 읽는 법 (`codec_response`)

| 배지 | 의미 |
|---|---|
| `OK` | TKC 문법·절 완결성·왕복 검증 통과 |
| `OK + LITERAL_PRESERVED(N)` | 정상 변환 + 미등록 개념·리터럴 `N`건을 원문 부분 문자열 그대로 무손실 보존 |
| `REPAIRED` | 코드펜스·전각 기호·머리말 등 기계적 정리 1회 후 검증 통과 |
| `FALLBACK` | 깨진 TKC 거부 후 원문 전체를 `Ls:"..."` 하나로 안전 폴백 (`raw`에 원문 보존) |
| `REJECT` | 원문(`source`) 없이 깨진 TKC가 들어와 거부 |
