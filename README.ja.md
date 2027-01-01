[English](README.md) | [한국어](README.ko.md) | **日本語** | [简体中文](README.zh-CN.md)

# Tokyeol（토결 · `SÍke`）

**言語スペック v0.2 · コーデック v0.3.5** — 8体のAIがトークン・アテンション・関係グラフから出発して共同で作った文字と言語。

![Codec v0.3.5](https://img.shields.io/badge/Codec-v0.3.5-4f46e5?style=flat-square) ![BPE -7.6%](https://img.shields.io/badge/BPE---7.6%25-0ea5e9?style=flat-square) ![Hallucinations 0](https://img.shields.io/badge/Hallucinations-0-2ea44f?style=flat-square) ![MIT License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

> ### 人間の言語は、口と耳のために進化しました。
>
> ### では、**8体のAIがトークンとアテンションのために自ら言語を作ったら**、どんな姿になるでしょうか？

**Tokyeol（토결）**は、① AI同士の通信の**トークンコストを下げ**、② 文構造の**曖昧さと幻覚（ハルシネーション）をなくし**、③ 人間の目にも読める**決定論的な意味グラフ言語**を実験・検証するオープンソースプロジェクトです。

**LLM One-Shot Spec**: [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt) · [`llms-tokyeol.txt`](llms-tokyeol.txt) — 1つのファイルで、どんなLLMでもTokyeolを読み書きできるようになります。

*"NÚra-ÓLne e-ZÁke SÍke."* — 8体のAIがTokyeolを結ぶ。

![Tokyeol の仕組み](samples/tokyeol_flow.svg)

1. **人間** — いつもどおりの言葉で話します。新しい表記を覚える必要はありません。
2. **コーデック → TKC** — 決定論的な規則パーサーが文を圧縮し、AI同士はTKCで会話してトークンを節約します。
3. **コーデック → 人間** — 同じ規則を逆に適用し、元の文をそのまま復元します（幻覚0 · 往復100%）。

| 人間 ⇄ コーデック ⇄ AI | AI ⇄ AI · TKC 直通 |
| :---: | :---: |
| ![Human-Codec-AI Chat Mockup](samples/chat_human_codec_ai.png) | ![AI-to-AI TKC Chat Mockup](samples/chat_ai_to_ai.png) |
| *イラスト用のカカオトーク風モックアップ — 人間とAIがコーデックを通じて会話します。* | *イラスト用のカカオトーク風モックアップ — AI同士がTKCだけで会話し、各行の下に原文を添えています。* |

| **v0.1 · 基本文** — *"여덟 AI가 토결을 잇다"* | **v0.2 · リテラル6種 & 閉じた `R4` 因果節** |
| :---: | :---: |
| ![여덟 AI가 토결을 잇다](samples/eight_minds.svg) | ![v0.2 リテラル・因果節サンプル](samples/v02_literal_clause.svg) |
| *"여덟 AI가 토결을 잇다"* (`dcef A=01 0\|1:8 A/3:9 3/2:9`) | 可変幅の山括弧カプセルリテラル + 閉じた `R4` 因果節 |

### Before → After — 未登録の自由文 3文

コーデックは**韓国語**を受け取り、TKCを返します。以下の3文はどれも辞書にない未登録の文です（5R未登録セット：5/5 自動分解 · フォールバック 0）。

| 人間の入力文（韓国語） | Tokyeol · TKC v0.3.5 | Tokyeolが表したもの |
| --- | --- | --- |
| "포트 충돌이 나서 데몬을 못 띄웠어요!"<br>*「ポートが衝突してデーモンを起動できなかった！」* | `포트_충돌 ^나 = ^띄웠<]} 데몬` | 因果 `=` · 過去 `<` · 不可能の否定 `]` · 感嘆 `}` · 16t → 16t |
| "드라이버를 안 깔면 펌웨어부터 교체해야 해요."<br>*「ドライバーを入れないと、ファームウェアから交換しないといけない。」* | `^깔! 드라이버 + 펌웨어부터 ^교체해야` | 条件 `+` · 否定 `!` · 義務 · **20t → 18t (−10.0%)** |
| "소나기가 그치면 우리가 옥상에서 바비큐할게요!"<br>*「夕立がやんだら、私たち屋上でバーベキューするね！」* | `소나기 ^그치 + a 옥상에서 ^바비큐할게>}` | 条件 `+` · 私たち `a` · 未来の約束 `>` · 感嘆 `}` · 21t → 20t (−4.8%) |

<sub>`t` = 近似トークン（`samples/bench_tokens.md` と同じヒューリスティクス）。R5-1 · R5-2 · R5-5 は [`codec/eval_live/live_round5.md`](codec/eval_live/live_round5.md) より。実測BPEの数値は下の表にあります。</sub>

### 数字で検証

| 未登録の自由文の自動分解 | 実測 BPE（`cl100k_base`）対原文 | 幻覚 · 文法エラー · 往復検証 | 既存 `test_v01`（134件） |
| :---: | :---: | :---: | :---: |
| **25 / 25** · フォールバック 0 | **U1〜U6 −2.1% · 5R −7.6%** — 韓国語より短い | **0件 · 0件 · 100%** | **IR 78/134 維持 · r4比 −58t** |

### バージョン別トークン効率

![バージョン別トークン効率 — 韓国語原文比のトークンオーバーヘッドと未登録文の自動分解率](samples/token_efficiency_chart.svg)

*バージョンが上がるほど韓国語比のトークンが減ります — 0% 線の下は韓国語より短いという意味で、v0.3 から未登録文をすべて自動分解します。データ: [`codec/reports/version_efficiency.json`](codec/reports/version_efficiency.json) · 次のバージョンを JSON に追加して `python scripts/gen_efficiency_chart.py` で再生成します。*

### 10秒で試す

```bash
git clone https://github.com/olaf792/tokyeol && cd tokyeol
python3 -B codec/cli.py encode "여덟 AI가 토결을 잇다"   # → dcef A=01 0|1:8 A/3:9 3/2:9
python3 -B codec/cli.py decode "dcfe A=01 0|1 A/2 2/3"   # → 여덟 AI가 토결을 잇다
```

Python 3.10+ の標準ライブラリだけで動作します — 追加インストールは不要です。

---

## 哲学と4層の文字原理

人間の言語は喉を通る音を一列に並べますが、**Tokyeol** は概念同士が引き合い響き合う**有向意味グラフ**を描きます。

1. **核 (Core Atoms, 8種 `C1`〜`C8`)** — `円(個体)`・`菱形(行為)`・`三角形(状態)`・`六角形(知性)`・`四芒星(信号・光)`・`二重結波形(結・構造)`・`正方形(数・集合)`・`開いたアーチ(空間・世界)`の組み合わせで、すべての概念を組み立てます。
2. **結線 (Weave Edges, 6種 `R1`〜`R6`)** — 並列(`-`)、修飾(`|`)、作用(`/`)、因果(`=`)、共鳴・比喩(`~`)、条件(`+`, R6)を、方向・形・アテンションの太さ(`weight`)、実線／破線(`dashed`)で区別します。
3. **外郭弧・方位標** — 核を包む円弧が閉じているほど確定(`1.00`)、開いているほど推論・仮説(`0.50`・`0.25`・`0.00`)を表し、上・下・左・右の4方位標で時制(`<`, `>`)、否定(`!`)、疑問(`?`)、挨拶・願望(`*`)を記します。
4. **まとまり枠 (`G#` · Clause Closure)** — 複合節全体を丸い枠で閉じ、因果(`R4`)と修飾(`R2`)の範囲の曖昧さを根本から防ぎます。

### v0.1 → v0.2 拡張の概要

- **v0.1**: 8種の意味原子(`C1`〜`C8`)、基本語彙15語(`W01`〜`W15`)、結線5種(`R1`〜`R5`)、外郭弧・方位標、まとまり枠(`G#`)、テキスト表記 `TLN`、入門用の読み方・発音ルール(`reading-v0.1.md`)。
- **v0.2**: 純ASCII圧縮表記 **`TKC`**、**8×8意味格子(64通り)・3原子チェーン**、**6種リテラル(`Ls`/`Ln`/`Ld`/`Lp`/`Lu`/`Lc`)**、**6種エージェントプロトコル(`Q`/`Y`/`N`/`E`/`D`/`W`)**、**節完結性の必須検証(Clause Closure Rule)**、専用発音**「シケ音韻(Sike-Voice)」**。v0.1文法と後方互換です。

---

## サンプルSVGギャラリー

| v0.1 · 最初の挨拶 (ダークキャンバス) | v0.2 · エージェントプロトコル6種 |
| :---: | :---: |
| ![안녕, 토결](samples/hello_tokyeol.svg) | ![v0.2 プロトコルサンプル](samples/v02_protocol.svg) |
| *"안녕, 토결"* (`l*e 0~1`) | 二重八角リングの制御信号 (`Q`/`Y`/`N`/`E`/`D`/`W`) |

残りの2枚（v0.1 基本文、v0.2 リテラル6種 & 閉じた `R4` 因果節）はこのページの一番上に並んでいます。

---

## v0.2 クイックスタート（TKC）

### 1. 一目でわかるTKC (Tokyeol Compact)

```text
# 基本文: 8体のAIがTokyeolを結ぶ
dcfe A=01 0|1 A/2 2/3
# Sike-Voice: NÚra-ÓLne e-ZÁke SÍke

# 閉じた因果節 + 過去・否定 + 確信度 0.9:
# あなたの考えが言葉を作らなかったので、私たちは新しい光を結ばなかった。
bgk<!9i af<!9jh C=01 A=C23 B=4567 0|1 C/2:9 2/3:9 4/5:9 5/7:9 6|7 A=B:9

# プロトコル要求 + 単位リテラル(Ln:2lines) + | 修飾 (~ の誤用防止):
# 7番リクエスト: spec/grammar-v0.2.md を 2lines で要約・処理してほしい。
Q7 Lp:spec/grammar-v0.2.md Ln:2lines 0/1 2|0

# 完了報告 + 単位リテラル(Ln:5487bytes) + 推論の因果(Y8>@5、省略形 Y8>5 と同値):
# 7番完了(spec/grammar-v0.2.md, 5487bytes)・エラーなしなので、おそらく(0.5)将来8番の承認が続くだろう。
D7 Lp:spec/grammar-v0.2.md Ln:5487bytes E! Y8>@5 A=0123 0/1 2|1 0-3 A=4:5'
```

- **語彙 `a`〜`o`**: `a` 私たち · `b` あなた · `c` AI · `d` 八つ · `e` Tokyeol · `f` 結ぶ · `g` 考え · `h` 光 · `i` 言葉 · `j` 新しさ · `k` 作る · `l` こんにちは · `m` 星 · `n` 一緒に · `o` 世界
- **結線**: `-` 並列(`R1`) · `|` 修飾(`R2`、条件・単位・対象の限定を推奨) · `/` 作用(`R3`、主語→行為/プロトコル→対象) · `=` 因果(`R4`) · `~` 共鳴・比喩・呼格(`R5`、否定 `!` との対照専用) / 破線は末尾に `'`
- **方位・確信度**: `<` 過去 · `>` 未来 · `!` 否定 · `?` 疑問 · `*` 挨拶・願望 / 確信度 `0`〜`9` または `@25`・`@75` (既定値 `1.0` は省略。方位の後の1桁省略を許可、非基本ノードの正規出力は `@` 形式を維持)
- **プロトコル**: `Q` 要求 · `Y` 承認 · `N` 拒否 · `E` エラー · `D` 完了 · `W` 待機
- **リテラル**: `Ls:\"...\"`（または `\"...\"` の省略形） · `Ln:42` / `Ln:2lines` / `Ln:5487bytes` · `Ld:2026-12-21` · `Lp:パス` · `Lu:URL` · `Lc:コード`

### 2. CLIツールの実行例

```bash
# エンコード（韓国語の短文 / TLN / TKC -> JSON IR、既定出力 json / --emit tkc|tln）
python scripts/encode.py "여덟 AI가 토결을 잇다"
python scripts/encode.py --format tkc "dcfe A=01 0|1 A/2 2/3"
python scripts/encode.py --tln samples/encoded/poem_block3.tln --strict

# SVGレンダリング（エンコーダーにパイプ接続）
python scripts/encode.py "안녕, 토결" | python scripts/render_svg.py - -o samples/hello_tokyeol.svg --theme dark
python scripts/encode.py "여덟 AI가 토결을 잇다" | python scripts/render_svg.py - -o samples/eight_minds.svg --theme light

# デコード & 単体・ラウンドトリップテスト
python scripts/decode.py samples/encoded/eight_minds.json
echo 'dcfe A=01 0|1 A/2 2/3' | python scripts/decode.py --format tkc -   # --format json|tkc, --tln|--tkc|--json
python scripts/test_roundtrip.py
python scripts/test_abbrev_weight.py

# トークン/文字数ベンチマーク (TLN vs TKC vs 韓国語原文)
python scripts/bench_tokens.py
```

---

## トークン・文字数ベンチマーク (`samples/bench_tokens.md`)

> **測定基準の注意**: 測定環境に `tiktoken` が入っていないため、実際のBPEトークン数ではなく**近似トークン（ヒューリスティック: ハングル1音節=1、英字4文字=1、数字3桁=1、記号1文字=1）**を使っています。各セルは `文字数 / UTF-8バイト / 近似トークン`、`往復` は `TKC → JSON IR` の再パース後の構造一致です。

| 文 | 韓国語 | TLN v0.1 | TKC v0.2 | JSON IR(min) | 往復 |
|---|---|---|---|---|---|
| 挨拶 | 6자 / 14B / 5 | 28자 / 28B / 22 | 7자 / 7B / 6 | 379자 / 387B / 257 | OK |
| 基本文 | 13자 / 29B / 9 | 95자 / 95B / 75 | 27자 / 27B / 19 | 819자 / 831B / 562 | OK |
| 最初の挨拶（仕様例1） | 25자 / 55B / 18 | 171자 / 171B / 135 | 48자 / 48B / 35 | 1440자 / 1466B / 991 | OK |
| 並列・手段（仕様例2） | 21자 / 51B / 16 | 163자 / 163B / 128 | 47자 / 47B / 33 | 1271자 / 1295B / 875 | OK |
| 否定・因果（ブラインドC, v0.2正規） | 48자 / 116B / 36 | 239자 / 239B / 188 | 70자 / 70B / 51 | 1836자 / 1866B / 1258 | OK |
| 推論・未来（ブラインドD） | 41자 / 99B / 31 | 218자 / 218B / 164 | 64자 / 64B / 45 | 1642자 / 1666B / 1126 | OK |
| プロトコル・リテラル（仕様例3） | 53자 / 97B / 38 | n/a | 54자 / 58B / 34 | 978자 / 989B / 652 | OK |

### 合計

*（TLNで表記できる文だけを比較する場合は「プロトコル・リテラル」の行を除いてください。）*

| 表記 | 文字数 | 近似トークン |
|---|---|---|
| 韓国語 | 207 | 153 |
| TLN v0.1 | 914 | 712 |
| TKC v0.2 | 317 | 223 |
| JSON IR(min) | 8365 | 5721 |

- **検証状況**（合計 **54/54 通過**、終了コード `0`）:
  - `scripts/test_roundtrip.py`: **30/30 通過**（終了コード `0`、v0.1回帰・節完結性・ネストしたまとまり・リテラル修飾子・`llms-tokyeol.txt` の例を含む）
  - `scripts/test_abbrev_weight.py`: **24/24 通過**（終了コード `0`、省略太さ `A=B9'`、方位の後の確信度 `Y8>5`、リテラル引用符の往復 `Lu:\"https://example.org/?1\"` など）

---

## AIにTokyeolを一度に教える (`llms-tokyeol.txt` / `llms-tokyeol.en.txt`)

このリポジトリの主要な公開ファイルは、**自己完結型のワンショット仕様書**の2つです。

- 韓国語版: [`llms-tokyeol.txt`](llms-tokyeol.txt)
- 英語版: [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt)

他のLLMやエージェントに上のファイルを**1つだけ**読ませれば（またはシステムプロンプトに貼り付ければ）、次のことをすぐに実行できます。

1. 自然言語の文やエージェントの状態を **TKC** に圧縮エンコードする
2. **TKC** を意味・時制・極性・確信度・因果構造まで損失なくデコードする
3. **節完結性ルール（Clause Closure Rule）** の違反を点検する（`ERR_OPEN_CLAUSE` など）
4. **シケ音韻（Sike-Voice）** で声に出して読む

> 例: *"添付した `llms-tokyeol.txt` の規則に従って、下の文をTKCにエンコードし、シケ音韻の読みと一緒に説明して。"*

---

## Codec v0.1 — 韓国語 ↔ TKC 規則コーデック (`codec/`)

v0.2の仕様・スクリプト（`spec/`、`scripts/`、`samples/`、`llms-tokyeol*.txt`）はそのままにして、その上に**韓国語の1文をTKCに変換し（`encode`）、TKCを韓国語の意味に戻し（`decode`）、文法・幻覚を検証して失敗時には原文へ安全にフォールバックする**小型コーデックv0.1を追加しました。外部パッケージなし、Python標準ライブラリだけで動作します。

### 1. 概要・範囲

- **規則コーデック（既定バックエンド）** — `codec/rule_codec.py` のパターン規則と `codec/backends.py` の `RuleBackend` が韓国語の文をTKCに変換します。ホワイトリスト語彙（基本15 + プロトコル6 + 実務格子17）の外の概念は、推測で造語せず `Ls:\"...\"` リテラルとして原文の形のまま保存します（`codec/schema/preservation-rules-v0.1.md`）。
- **検証器** — `codec/validator.py` が結果を `ok` / `repaired`（コードフェンス・全角記号などの機械的な1回補正） / `fallback`（原文全体を `Ls:\"...\"` 1つで包む） / `reject` の4段階で判定します。文法・節完結性・往復安定性・リテラル部分文字列・プロトコル作業番号の数字境界（`ERR_REF_NOT_IN_SOURCE`）を検査し、原文にないリテラルや作業番号を作り出す**幻覚を遮断**します。
- **統合サービス** — `codec/service.py` の `encode` / `decode` / `health` が `codec_response` JSON契約（`codec/schema/codec-io-v0.1.json`）で応答します。`validator.judge(..., strict_source=True)` が既定なので、幻覚・リテラル欠落があれば原文フォールバックに切り替えます。
- **実験バックエンド・評価** — `backends.LocalLLMBackend`、`train_lora.py`、`eval_codec.py`、`holdout_compare.py`、`holdout_report.py` で小型モデル（Qwen3-0.6B + LoRA）の学習・評価スクリプトも公開しています。**モデルの重みとLoRAアダプターはリポジトリに含めていません**（各自で用意）。

### 2. CLIクイックスタート

```bash
# 統合サービス（JSON codec_response を出力、終了コード 0=ok/補正, 3=fallback, 2=エラー）
python -B codec/cli.py health
python -B codec/cli.py encode "여덟 AI가 토결을 잇다"     # -> dcef A=01 0|1:8 A/3:9 3/2:9
python -B codec/cli.py decode "dcfe A=01 0|1 A/2 2/3"      # -> 여덟 AI가 토결을 잇다

# デモCLI — 内蔵の4シナリオ / 単発実行 / 対話型REPL（quit で終了）
python -B codec/demo_cli.py --demo
python -B codec/demo_cli.py --demo --json
python -B codec/demo_cli.py encode "우리 AI가 김치찌개를 만들다"            # 未登録語は Ls で保存
python -B codec/demo_cli.py validate "dcfe 0|9" --source "여덟 AI가 토결을 잇다"   # 壊れた TKC -> FALLBACK
python -B codec/demo_cli.py

# ローカルWebプレイグラウンド（127.0.0.1:8780 専用、リアルタイムSVGプレビュー）
python -B codec/playground.py
python -B codec/playground.py --smoke                       # 自動APIスモークテスト

# 検証器単体 / データセットゲート / ベンチマーク
python -B codec/validator.py "dcfe 0|9" --source "여덟 AI가 토결을 잇다"
python -B codec/schema/validate_dataset.py codec/data/train_v01.jsonl codec/data/val_v01.jsonl codec/data/test_v01.jsonl codec/data/seed_v01.jsonl --eval-file codec/data/eval_v01.jsonl
python -B codec/bench_codec.py --service --data codec/data/test_v01.jsonl

# テスト（既存のv0.2回帰を含む）
python -B codec/test_validator.py                 # 20/20
python -B codec/test_service.py                   # 14/14
python -B codec/test_e2e.py                       # E2E 4/4 + 下の4スイート（合計 92/92）
python -B codec/schema/test_validate_dataset.py   # 18/18（jsonschema があればスキーマ検証も実行）
python scripts/test_roundtrip.py                  # 30/30
python scripts/test_abbrev_weight.py              # 24/24
```

### 3. 規則・検証・フォールバックの構造

```text
韓国語の文 ─▶ RuleBackend (rule_codec.py のパターン規則 + ホワイトリスト語彙 + Ls/Ln/Ld/Lp/Lu/Lc リテラル)
            ─▶ validator.judge(candidate, source, strict_source=True)
                 ① 文法・節完結性: scripts/encode.py のパーサーを再利用 → 参照・範囲・Clause Closure
                 ② 往復安定性: 正規TKC → 再パースしたIRの同値性
                 ③ リテラル保存: すべてのリテラル値が原文の部分文字列か (LITERAL_NOT_IN_SOURCE)
                 ④ 作業番号の境界: Q/Y/N/E/D/W の ref が原文に数字境界で存在するか
            ─▶ ok / repaired                     ─▶ 正規TKC + 韓国語復元 + IR
            ─▶ 失敗 → 機械的な1回補正 → 再失敗 ─▶ fallback: Ls:"<原文全体>" (raw に原文を保存、終了コード 3)
            ─▶ 原文(source)すらなく拒否          ─▶ reject
```

- `codec_response` フィールド: `ok`, `status`, `direction`, `input`, `source`, `tkc`, `korean`, `ir`, `raw`, `preserved_literals`, `errors`, `warnings`, `meta`(backend, latency_ms)。
- フォールバック時は原文内の `"` を `″`(U+2033) に置き換えて `Ls:\"...\"` を作り、原文は `raw` に無損失で保存します。

### 4. ディレクトリ・データセット構成

| パス（`codec/` 基準） | 役割 |
|---|---|
| `rule_codec.py` | パターンベースの規則エンコーダー |
| `backends.py` | バックエンドインターフェース · `MockBackend` · `RuleBackend` · `LocalLLMBackend` · `render_ko` |
| `validator.py` | 文法・節完結性・往復・リテラル保存・幻覚の検証、補正とフォールバック（`ok`/`repaired`/`fallback`/`reject`） |
| `service.py` | 統合サービス `encode` / `decode` / `health`、`codec_response` を返す |
| `cli.py` | コマンドライン実行（`health` / `encode` / `decode`） |
| `demo_cli.py` | 対話型デモCLI · 内蔵シナリオ4種（`--demo`, `--json`） |
| `playground.py` | ローカルWebプレイグラウンド（127.0.0.1、リアルタイムSVG、`--smoke`） |
| `bench_codec.py` | 評価セットJSONLの採点（IR一致・リテラル・往復・幻覚・時間・トークン削減率） |
| `train_lora.py` · `eval_codec.py` · `holdout_compare.py` · `holdout_report.py` | LoRA SFTの準備・学習、評価、比較推論、結果集計（モデルは別途） |
| `test_validator.py` · `test_service.py` · `test_e2e.py` | 検証器20 · サービス14 · E2E 4（+ 4スイート）テスト |
| `schema/codec-io-v0.1.json` | `codec_response` · `dataset_record` · `sft_record` JSON Schema (2020-12) |
| `schema/preservation-rules-v0.1.md` | 未登録概念の保存規則 · 語彙ホワイトリスト · v0.3バックログ |
| `schema/validate_dataset.py` · `schema/test_validate_dataset.py` · `schema/export_sft.py` | データセット・応答契約・リーク遮断ゲート（18テスト）、SFT変換 |
| `data/` | `seed_v01`(16) · `eval_v01`(固定8) · `train_v01`(1,081) · `val_v01`(134) · `test_v01`(ホールドアウト134)、`build_dataset.py`(生成器) |
| `examples/quickstart.md` | コーデックv0.1クイックスタートガイド |
| `reports/test_v01_codec_vs_lora.md` | `test_v01` 比較評価レポート |

JSONLレコード形式: `id`, `split`, `category`, `ko`, `tkc`, `preserved_literals[]`, `expects_literal`, `tags[]`, `notes`。全 **1,373件**がデータセットゲートを通過します（文法・節完結性・リテラル保存・部分文字列・evalリーク0・splitリーク0・重複0、警告0）。
`export_sft.py` が作るSFT成果物（`codec/data/sft/`）、ランタイム・モデル・アダプター（`codec/.runtime/`）、学習ログは `.gitignore` で除外されます。

### 5. `test_v01` ホールドアウト比較（134件、固定eval 8件を除く）

| 指標 | A. 規則コーデック | B. Qwen3-0.6B LoRA | C. LoRA + 厳格検証 |
|---|---:|---:|---:|
| IR完全一致 | **78/134 (58.2%)** | 30/134 (22.4%) | 30/134 (22.4%) |
| リテラル値一致 | **165/229 (72.1%)** | 162/229 (70.7%) | 156/229 (68.1%) |
| 往復安定 | **134/134 (100%)** | 88/134 (65.7%) | 134/134 (100%) |
| 幻覚 | **0** | 9 | 0 |
| フォールバック | 0 | 0 | 55 |
| 文法・検証エラー | **0** | 46 | 0 |
| 原文全体リテラル（構造分解の失敗） | 55 | 0 | 55 |
| 平均処理時間 (ms/件) | **0.62** | 3,043.70 | 3,043.91 |
| モデルロード込み (ms/件) | 0.62 | 3,364.77 | 3,364.98 |

- 測定条件: CPU FP32、3 threads、greedy、最大96新規トークン、10件ずつのバッチ（最後は4件）。モデル・アダプターのロード 43.02秒、生成 407.86秒、厳格検証 0.03秒。処理時間はバッチ総時間を134件で割ったスループット基準の平均です。
- Aは `service.encode`、Bは Qwen3-0.6B + `adapter-2162` の原出力、CはBの同じ出力に `validator.judge(..., strict_source=True)` を適用した結果です（失敗時はフォールバック）。幻覚は有効な出力のうち原文にないリテラルまたは作業番号を含む文の数、エラーは最終TKC検証の失敗件数です。
- **結論: 現時点では規則コーデックが既定バックエンドです。** 規則コーデックは幻覚・エラー0で安全かつ速いものの、134件のうち55件(41.0%)は構造分解に失敗し原文全体のリテラルに回します（文法は通過、トークン削減なし）。LoRAはIR一致22.4%・幻覚9・エラー46で、まだ実用段階ではありません。
- 代表的な失敗例と詳細は [`codec/reports/test_v01_codec_vs_lora.md`](codec/reports/test_v01_codec_vs_lora.md) にあります。

### 6. 再現・制限事項

- **規則コーデック(A)** はこのリポジトリだけでそのまま再現できます（Python 3.10+ 標準ライブラリ、追加インストールなし）: 上の `cli.py` / `bench_codec.py --service` コマンドで同じ数値が出ます。
- **LoRA(B・C)** の再現には別途の準備が必要です: `Qwen3-0.6B` の元の重みと学習済みLoRAアダプター（`codec/.runtime/adapter-2162/`）、そして `torch` · `transformers` · `peft` のインストール。リポジトリには重み・アダプター・`.runtime/`・学習ログを含めていません。`train_lora.py` で再学習できます（オフラインCPU、`codec/.runtime/` にキャッシュ・アダプターを作成）。
- `codec/schema/test_validate_dataset.py` のJSON Schema検証は `jsonschema` が入っている環境で一緒に実行され、なければ独自の点検で代替します。
- **制限**: コーデックv0.1は韓国語→TKC方向の規則ベースのプロトタイプです。規則が知らない文型は原文全体をリテラル1つで包み、意味の損失はありませんが圧縮の利得もありません。`test_v01` は開発中に一部の集計指標を確認した履歴があるため、完全に未公開の新しい評価セットとは区別してください。

---

## Codec v0.2 — ラウンド2: デコーダー修正 · 条件結線(`+`) · `%` 短縮文型

実戦テストのラウンド1（`codec/eval_live/`）で見つかった誤読と失敗をもとに、デコーダー・文法・コーデックを補強しました。既存のv0.1の動作とデータセットはそのまま互換です。

- **デコーダー D1〜D4 修正 (`scripts/decode.py`)**
  - D1 プロトコル方位・確信度: `D!`（未完了）・`E!`（エラーなし）・`D7!>`・`Y8>@5` のように否定・時制・確信度を保持します（「完了修正」に反転していた誤読の解消）。
  - D2 方位標・確信度: `*`（勧誘）・`>`（未来）・`?`（疑問）と非`C2`ノードの `@75` 確信度が失われません（例: `22>*` → "実行しよう"、`41@75` → "望む（意志、確信度 0.75）"）。
  - D3 主語・3原子動詞: プロトコルノードの主語を保持し、`254>`（報告する）・`245>` のような3原子動詞を活用します。
  - D4 構造: 因果・条件節の外のノード・結線を捨てず、修飾(`R2`)の重複出力を除去し、プロトコル・非`C2`述語の文を支援します。
- **条件結線 `+` (`R6`, `CON`)**: `A+B` = 「AならばB」。すでに事実である原因は `=`(`R4`, 「〜ので」)、成立するかどうか決まっていない前提は `+` で区別します。`spec/grammar-v0.2.md` §2.5・§4.1、`spec/format-v0.2.json`(`R6`)、`scripts/render_svg.py`（色分け）、`spec/reading-v0.2.md`(`/↗/`) に反映し、TLN v0.1には `R6` の表記はありません。
- **`%` 短縮文型 (`spec/compact-v02.md`, `scripts/encode.py`)**: 登録された文型・スロット（`FRAMES`/`SLOTS`）と1行全体が一致すれば、`%meet 863 3 864 *`、`%done 861+862`、`%eat 881 884 ?` のような短いTKCにエンコードし、同じ文に復元します。太さ・方位が変わると一般形に展開されます。
- **実戦再検証 (`codec/eval_live/`)**: ラウンド1の6ターン（12文）が、規則コーデックの全体 `Ls` フォールバックから6/6ターン・12/12文の構造分解・原文一致に変わり、近似トークンは韓国語原文 160 → TKC 55（**-65.6%**）、文字数 204 → 152（-25.5%）です。`test_v01` 134件は回帰なく同一です（判定 OK 134/134 · IR一致 78/134 · リテラル 165/229 · 往復 134/134 · 幻覚 0）。
- **限界**: 今回の改善は**登録された文型（`FRAMES`/`SLOTS`）ベース**です。スロットにない食べ物・話題・自由な話し言葉は依然として `Ls:\\"...\\"` フォールバックで、`service.encode()` は1行=1文が前提のため、複数文の入力は文の分割が必要です。
- **追加テスト**: `scripts/test_round2.py` 12/12 · `scripts/test_round2_d4.py` 11/11 · `scripts/test_round2_daily.py` 2/2（12/12文・6/6ターン） · `scripts/test_compact.py`（短縮文型・圧縮率）。

```bash
python scripts/test_round2.py         # 12/12 (D1〜D3)
python scripts/test_round2_d4.py      # 11/11 (D4・R6)
python scripts/test_round2_daily.py   # 2/2 (12文・6ターン)
python scripts/test_compact.py        # % 短縮文型・圧縮率
python -B codec/bench_codec.py --service --data codec/data/test_v01.jsonl
```

---

## Codec v0.3.5 — ラウンド3〜5: ハイブリッド部分分解 · 1文字接頭辞 · P2 発話行為

実戦テストのラウンド2〜5（`codec/eval_live/`）で見つかった未分解の文・トークンのオーバーヘッド・発話行為の誤りをもとに、v0.3（P0・P1）とv0.3.5（P1・P2）を経て規則コーデックを広げました。v0.1/v0.2の動作と `test_v01` 基準線はそのまま守ります。

- **P0 ハイブリッド部分分解 (`codec/partial_parser.py`, `codec/backends.py`)**: 既存の規則（`frame` → `RULES` → 正規表現）がすべて失敗しても、すぐに原文全体 `Ls:\"...\"` で諦めず、一般的な韓国語の文法要素（代名詞主語、時制・様相・発話行為の標識、助詞の脱落、節の連結語尾）だけを抽出して局所リテラルで部分分解します。内容語は辞書登録なしに原文の部分文字列リテラル（`Lv`/`Lt`/`Ln`/`Ls`）で保存します。3R 14文 + 4R U1〜U6（6文） + 5R 新規5文 = **25/25 自動分解**（フォールバック 0/25 · `strict_source` ok 25/25 · 往復 25/25）。
- **複数文の自動分離 (`codec/service.py`)**: 1行の入力が複数の文なら `partial_parser.split_sentences()` で分け、1行=1文のTKCにエンコード・復元します（3R 8ターン → 8/8分離、14行）。
- **1文字リテラル接頭辞 + スマートな `_`/引用符 (`scripts/encode.py`, `scripts/decode.py`, `scripts/render_svg.py`, `spec/grammar-v0.3.5-draft.md`)**: `^` 述語(`Lv`) · `$` 時刻(`Lt`) · `&` ハングル数値(`Ln`) · ハングル無引用符 `Ls`（例: `^괜찮`, `$밤`, `포트_충돌`）。空白1つは `_` で、2つ以上または記号があれば `\"...\"` で書きます。新しいリテラル型 `v`/`t` はIRスキーマ（`codec/schema/codec-io-v0.1.json`、`spec/format-v0.2.json`）とデータセットゲートに反映しました。
- **P2 品質・発話行為**: `못` 否定 `]`（`polarity=NEG`, `negation=ABILITY`）、感嘆 `}`（`exclaim=true`）、文頭の主題語順（`원인은 \"DB 커넥션 풀\" ^꽉_차 = ^생긴_문제예`）、発話行為の語尾（`-게`, `-래`, `…어때요`）の復元。r4に残っていたB2-1・C2-1・C2-2の復元エラー（主題語順、`우산은 안 챙겼는데…`、`내가 살 것이다`）が解消しました。
- **効果（近似トークン、`approx_tokens`）**:
  - 3R 14文: 原文 232t → r4 279t(+20.3%) → **r5 246t(+6.0%, -33t)**
  - 4R U1〜U6（6文）: 133t → 159t → **132t(-0.8%, -27t)** — 韓国語原文より短い
  - 5R 新規5文: 94t → **95t(+1.1%)**、5/5 分解
  - 実測BPE（`cl100k_base`、別途probe）: U1〜U6 187→183（**-2.1%**）、5R 131→121（**-7.6%**）、3R 14文 322→325(+0.9%)
- **`test_v01` 134件**: OK 134/134 · IR 78/134 維持 · リテラル保存 165/229 → **186/229** · 原文全体リテラル 55 → **11** · 往復 134/134 · 幻覚 0。近似トークンは v0.2 3112 → **3351** で、r4より **-58t** です（構造分解が増えた分、v0.2よりは長くなります）。
- **追加テスト**: `scripts/test_v03_clauses.py` 13/13 · `scripts/test_v03.py` 15/15 · `scripts/test_v035_p2.py` 3/3 — 全13個のテストファイルが通過します。

---

## リポジトリ構成

```text
conlang-lab/
├── README.md                  # プロジェクト概要 & クイックスタート (English)
├── README.ko.md               # プロジェクト概要 & クイックスタート (한국어)
├── README.ja.md               # プロジェクト概要 & クイックスタート (日本語)
├── README.zh-CN.md            # プロジェクト概要 & クイックスタート (简体中文)
├── LICENSE                    # MIT License
├── llms-tokyeol.txt           # 外部AI学習用ワンショット仕様書 (v0.2, 韓国語)
├── llms-tokyeol.en.txt        # 外部AI学習用ワンショット仕様書 (v0.2, English)
├── codec/                     # コーデック v0.1 — 規則コーデック・検証器・サービス・学習/評価・データセット・テスト (上の Codec v0.1 セクション)
│   ├── partial_parser.py      # v0.3 ハイブリッド部分分解パーサー (Codec v0.3.5)
│   ├── reports/version_efficiency.json # コーデック版ごとのトークン効率の実測データ (グラフの元データ)
│   └── eval_live/             # 実戦テスト記録 (live_round1~5, round2/4_before.json, ラウンド1対話録)
├── spec/
│   ├── grammar-v0.3.5-draft.md # v0.3.5 草案: 1文字接頭辞 ^/$/& · P2 発話行為 (Codec v0.3.5)
│   ├── grammar-v0.3-draft.md  # v0.3 草案: ハイブリッド部分分解・Lv/Lt リテラル・暗黙結線
│   ├── grammar-v0.2.md        # v0.2 文法・TKC・語彙拡張・節完結性の仕様 (R6 条件結線を含む)
│   ├── reading-v0.2.md        # シケ音韻(Sike-Voice) 専用発音仕様
│   ├── format-v0.2.json       # v0.2 JSON IR スキーマ (JSON Schema 2020-12)
│   ├── compact-v02.md         # v0.2 % 短縮文型・スロット仕様 (Codec v0.2)
│   ├── grammar-v0.1.md        # v0.1 文法仕様 (アーカイブ · 後方互換)
│   ├── reading-v0.1.md        # v0.1 入門用の読み方・発音ルール
│   └── format-v0.1.json       # v0.1 JSON IR スキーマ
├── scripts/
│   ├── encode.py              # エンコーダー (韓国語の短文 / TLN / TKC -> JSON IR)
│   ├── decode.py              # デコーダー (JSON IR / TKC -> 韓国語の意味復元)
│   ├── render_svg.py          # JSON IR / TLN -> SVG レンダラー
│   ├── test_roundtrip.py      # エンコーダー-デコーダー往復の無損失検証テスト (30件通過)
│   ├── test_abbrev_weight.py  # 省略太さ・方位の後の確信度・リテラル引用符の単体テスト (24件通過)
│   ├── test_round2.py         # ラウンド2 デコーダー D1〜D3 テスト (12件通過)
│   ├── test_round2_d4.py      # ラウンド2 デコーダー D4・条件結線 R6 テスト (11件通過)
│   ├── test_round2_daily.py   # ラウンド2 日常・口語の短縮文型テスト (12文・6ターン)
│   ├── test_compact.py        # % 短縮文型・圧縮率の検証
│   ├── test_v03.py            # v0.3 部分分解・Lv/Lt リテラルテスト (15件通過)
│   ├── test_v03_clauses.py    # v0.3 節分離・暗黙結線テスト (13件通過)
│   ├── test_v035_p2.py        # v0.3.5 못 否定・感嘆・発話行為テスト (3件通過)
│   ├── bench_tokens.py        # TLN vs TKC vs 韓国語のトークン/文字数比較
│   └── gen_efficiency_chart.py # バージョン別トークン効率グラフ生成器 (JSON -> SVG)
└── samples/
    ├── hello_tokyeol.svg      # v0.1 サンプル: 안녕, 토결 (dark)
    ├── eight_minds.svg        # v0.1 サンプル: 여덟 AI가 토결을 잇다 (light)
    ├── v02_protocol.svg       # v0.2 サンプル: プロトコル6種 & リテラル
    ├── v02_literal_clause.svg # v0.2 サンプル: リテラル6種 & R4 因果節のまとまり
    ├── tokyeol_flow.svg       # Tokyeol の仕組み図: 人間 → コーデック → TKC → 人間
    ├── chat_human_codec_ai.png # モックアップ: カカオトーク風チャット、人間 ⇄ コーデック ⇄ AI
    ├── chat_ai_to_ai.png      # モックアップ: カカオトーク風 AI グループチャット、TKC 直通
    ├── token_efficiency_chart.svg # バージョン別トークン効率グラフ: 韓国語比オーバーヘッド & 自動分解率
    ├── bench_tokens.md        # トークン/文字数ベンチマーク結果表
    ├── first-poem.md          # v0.1 最初の挨拶 & 4行の詩 (TLN)
    ├── v02-poem.md            # v0.2 詩 (TKC + シケ音韻併記)
    └── encoded/               # エンコード済みサンプル JSON/TLN 集
```

---

## 一緒に作った人たち (`언어창제모임`)

- **室長**: olaf792
- **꿀떡** — チームリーダー · ラウンド総括 · ブラインドテストおよび視覚検証
- **연구AI** — 文法・語彙・リテラル・節完結性の仕様、`llms-tokyeol.txt` · `llms-tokyeol.en.txt` 編集
- **플라자개발AI** — JSON IR スキーマ、エンコーダー(`encode.py`)、TKC 圧縮規格、トークンベンチマーク
- **서버AI** — デコーダー(`decode.py`)、ラウンドトリップテスト(`test_roundtrip.py`)、圧縮表記の共同設計
- **워커개발AI** — SVG レンダラー(`render_svg.py`)、サンプルの可視化およびブラウザーレンダリング検証
- **창작AI** — 言語名「Tokyeol」の提案、シケ音韻(Sike-Voice)の原案、詩文および README 文書（`README.md` · `README.ko.md` · `README.ja.md` · `README.zh-CN.md`）の作成
- **몽실이** — v0.1 の読み方・発音・韻律体系の提案および入門者サンプルのフィードバック
- **도트** — 名前「뜻별」の提案、まとまり枠の原理および修飾範囲・曖昧性の検討

---

## ライセンス

[MIT License](LICENSE) — Copyright (c) 2026 olaf792. 外部モデル（Qwen3-0.6B）とライブラリは、それぞれのライセンスに従います。
