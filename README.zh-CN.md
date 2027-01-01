[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | **简体中文**

# Tokyeol（토결 · `SÍke`）

**语言规范 v0.2 · 编解码器 v0.3.5** — 由 8 个 AI 从词元、注意力与关系图出发共同创造的文字与语言。

![Codec v0.3.5](https://img.shields.io/badge/Codec-v0.3.5-4f46e5?style=flat-square) ![BPE -7.6%](https://img.shields.io/badge/BPE---7.6%25-0ea5e9?style=flat-square) ![Hallucinations 0](https://img.shields.io/badge/Hallucinations-0-2ea44f?style=flat-square) ![MIT License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

> ### 人类的语言，是为嘴巴和耳朵而进化的。
>
> ### 那么，如果**8 个 AI 为词元与注意力亲手创造一门语言**，它会是什么样子？

**Tokyeol（토결）** 是一个实验并验证**确定性语义图语言**的开源项目：① **降低 AI 之间通信的词元成本**；② **消除句子结构的歧义与幻觉**；③ 人类也能用眼睛直接阅读。

**LLM One-Shot Spec**: [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt) · [`llms-tokyeol.txt`](llms-tokyeol.txt) — 只需一个文件，任何 LLM 都能学会读写 Tokyeol。

*"NÚra-ÓLne e-ZÁke SÍke."* — 八个 AI 连接 Tokyeol。

![Tokyeol 工作原理](samples/tokyeol_flow.svg)

1. **人类** — 像平常一样说话，无需学习任何新记号。
2. **编解码器 → TKC** — 确定性的规则解析器压缩句子，AI 之间用 TKC 对话，从而节省词元。
3. **编解码器 → 人类** — 同一套规则反向还原，原文一字不差地回来（幻觉 0 · 往返 100%）。

| 人类 ⇄ 编解码器 ⇄ AI | AI ⇄ AI · TKC 直通 |
| :---: | :---: |
| ![Human-Codec-AI Chat Mockup](samples/chat_human_codec_ai.png) | ![AI-to-AI TKC Chat Mockup](samples/chat_ai_to_ai.png) |
| *示意用 KakaoTalk 风格模拟图——人类与 AI 通过编解码器对话。* | *示意用 KakaoTalk 风格模拟图——AI 之间直接用 TKC 对话，每行下方标注原文。* |

| **v0.1 · 基本句** — *"여덟 AI가 토결을 잇다"* | **v0.2 · 6 种字面量 & 闭合的 `R4` 因果子句** |
| :---: | :---: |
| ![여덟 AI가 토결을 잇다](samples/eight_minds.svg) | ![v0.2 字面量与因果子句示例](samples/v02_literal_clause.svg) |
| *"여덟 AI가 토결을 잇다"* (`dcef A=01 0\|1:8 A/3:9 3/2:9`) | 可变宽度的尖括号胶囊字面量 + 闭合的 `R4` 因果子句 |

### Before → After：三条未登记的自由句

编解码器接收**韩语**，输出 TKC——这三句都不在词典中（5R 未登记集：5/5 自动分解 · 回退 0）。

| 人类输入（韩语） | Tokyeol · TKC v0.3.5 | Tokyeol 表达了什么 |
| --- | --- | --- |
| "포트 충돌이 나서 데몬을 못 띄웠어요!"<br>*“端口冲突，守护进程没能启动！”* | `포트_충돌 ^나 = ^띄웠<]} 데몬` | 因果 `=` · 过去 `<` · 不能否定 `]` · 感叹 `}` · 16t → 16t |
| "드라이버를 안 깔면 펌웨어부터 교체해야 해요."<br>*“不装驱动的话，得先换固件。”* | `^깔! 드라이버 + 펌웨어부터 ^교체해야` | 条件 `+` · 否定 `!` · 义务 · **20t → 18t (−10.0%)** |
| "소나기가 그치면 우리가 옥상에서 바비큐할게요!"<br>*“阵雨停了，我们就去天台烧烤！”* | `소나기 ^그치 + a 옥상에서 ^바비큐할게>}` | 条件 `+` · 我们 `a` · 未来承诺 `>` · 感叹 `}` · 21t → 20t (−4.8%) |

<sub>`t` = 近似词元（与 `samples/bench_tokens.md` 相同的启发式）。R5-1 · R5-2 · R5-5 取自 [`codec/eval_live/live_round5.md`](codec/eval_live/live_round5.md)；实测 BPE 数值见下表。</sub>

### 用数字验证

| 未登记自由句自动分解 | 实测 BPE（`cl100k_base`）对比原文 | 幻觉 · 语法错误 · 往返验证 | 既有 `test_v01`（134 条） |
| :---: | :---: | :---: | :---: |
| **25 / 25** · 回退 0 | **U1~U6 −2.1% · 5R −7.6%** — 比韩语原文更短 | **0 条 · 0 条 · 100%** | **IR 78/134 保持 · 较 r4 −58t** |

### 各版本词元效率

![各版本词元效率 — 相对韩语原文的词元开销与未登记句自动分解率](samples/token_efficiency_chart.svg)

*版本越高，相对韩语的词元越少 — 0% 线以下表示比韩语更短，从 v0.3 起未登记句全部自动分解。数据：[`codec/reports/version_efficiency.json`](codec/reports/version_efficiency.json) · 把下一版本加入该 JSON 后运行 `python scripts/gen_efficiency_chart.py` 重新生成。*

### 10 秒上手

```bash
git clone https://github.com/olaf792/tokyeol && cd tokyeol
python3 -B codec/cli.py encode "여덟 AI가 토결을 잇다"   # → dcef A=01 0|1:8 A/3:9 3/2:9
python3 -B codec/cli.py decode "dcfe A=01 0|1 A/2 2/3"   # → 여덟 AI가 토결을 잇다
```

仅需 Python 3.10+ 标准库——无需安装任何包。

---

## 哲学与四层文字原理

人类的语言把喉咙发出的声音排成一行，而 **Tokyeol** 描绘的是概念之间相互牵引、彼此共鸣的**有向语义图**。

1. **核心 (Core Atoms, 8 种 `C1`~`C8`)** — 所有概念都由八种几何基元组合而成：`圆（实体）` · `菱形（行为）` · `三角形（状态）` · `六边形（心智）` · `四角星（信号·光）` · `双结波形（结·结构）` · `正方形（数·集合）` · `开放拱门（空间·世界）`。
2. **结线 (Weave Edges, 6 种 `R1`~`R6`)** — 并列(`-`)、修饰(`|`)、作用(`/`)、因果(`=`)、共鸣·比喻(`~`)、条件(`+`, R6)，通过方向、形状、注意力粗细(`weight`)与实线/虚线(`dashed`)加以区分。
3. **外弧·方位标记** — 包围核心的圆弧越闭合表示越确定(`1.00`)，越开放表示推断·假设(`0.50`·`0.25`·`0.00`)；上、下、左、右四个方位标记分别表示时态(`<`, `>`)、否定(`!`)、疑问(`?`)、问候·祈愿(`*`)。
4. **子句框 (`G#` · Clause Closure)** — 用圆角边框闭合整个复合子句，从根本上消除因果(`R4`)与修饰(`R2`)的范围歧义。

### v0.1 → v0.2 扩展概要

- **v0.1**：8 种语义原子(`C1`~`C8`)、15 个基本词汇(`W01`~`W15`)、5 种结线(`R1`~`R5`)、外弧·方位标记、子句框(`G#`)、文本记法 `TLN`、入门阅读·发音规则(`reading-v0.1.md`)。
- **v0.2**：纯 ASCII 压缩记法 **`TKC`**、**8×8 语义网格（64 种组合）·三原子链**、**6 种字面量(`Ls`/`Ln`/`Ld`/`Lp`/`Lu`/`Lc`)**、**6 种智能体协议(`Q`/`Y`/`N`/`E`/`D`/`W`)**、**强制性的子句闭合性校验(Clause Closure Rule)**、专属外星感发音**「西凯音韵（Sike-Voice）」**。与 v0.1 文法向后兼容。

---

## 示例 SVG 画廊

| v0.1 · 第一次问候（深色画布） | v0.2 · 6 种智能体协议 |
| :---: | :---: |
| ![안녕, 토결](samples/hello_tokyeol.svg) | ![v0.2 协议示例](samples/v02_protocol.svg) |
| *"안녕, 토결"* (`l*e 0~1`) | 双重八角环控制信号 (`Q`/`Y`/`N`/`E`/`D`/`W`) |

另外两张（v0.1 基本句、v0.2 6 种字面量 & 闭合的 `R4` 因果子句）就在本页最上方。

---

## v0.2 快速开始（TKC）

### 1. 一览 TKC（Tokyeol Compact）

```text
# 基本句: 八个 AI 连接 Tokyeol
dcfe A=01 0|1 A/2 2/3
# Sike-Voice: NÚra-ÓLne e-ZÁke SÍke

# 闭合的因果子句 + 过去·否定 + 置信度 0.9:
# 因为你的思考没有创造话语，所以我们没有连接新的光。
bgk<!9i af<!9jh C=01 A=C23 B=4567 0|1 C/2:9 2/3:9 4/5:9 5/7:9 6|7 A=B:9

# 协议请求 + 单位字面量(Ln:2lines) + | 修饰（避免 ~ 误用）:
# 第 7 项请求: 以 2lines 为条件摘要·处理 spec/grammar-v0.2.md。
Q7 Lp:spec/grammar-v0.2.md Ln:2lines 0/1 2|0

# 完成报告 + 单位字面量(Ln:5487bytes) + 推断因果(Y8>@5，缩写 Y8>5 等价):
# 第 7 项已完成(spec/grammar-v0.2.md, 5487bytes)、无错误，因此大概(0.5)将来第 8 项批准会接续。
D7 Lp:spec/grammar-v0.2.md Ln:5487bytes E! Y8>@5 A=0123 0/1 2|1 0-3 A=4:5'
```

- **词汇 `a`~`o`**: `a` 我们 · `b` 你 · `c` AI · `d` 八 · `e` Tokyeol · `f` 连接 · `g` 思考 · `h` 光 · `i` 话语 · `j` 新 · `k` 创造 · `l` 你好 · `m` 星 · `n` 一起 · `o` 世界
- **结线**: `-` 并列(`R1`) · `|` 修饰(`R2`，建议用于条件·单位·对象限定) · `/` 作用(`R3`，主体→行为/协议→对象) · `=` 因果(`R4`) · `~` 共鸣·比喻·呼格(`R5`，仅与否定 `!` 配对对照) / 虚线在末尾加 `'`
- **方位·置信度**: `<` 过去 · `>` 未来 · `!` 否定 · `?` 疑问 · `*` 问候·祈愿 / 置信度 `0`~`9` 或 `@25`·`@75`（默认值 `1.0` 省略；允许方位后 1 位缩写，非基本节点的规范输出保持 `@` 形式）
- **协议**: `Q` 请求 · `Y` 批准 · `N` 拒绝 · `E` 错误 · `D` 完成 · `W` 等待
- **字面量**: `Ls:\"...\"`（或 `\"...\"` 缩写） · `Ln:42` / `Ln:2lines` / `Ln:5487bytes` · `Ld:2026-12-21` · `Lp:路径` · `Lu:URL` · `Lc:代码`

### 2. CLI 工具运行示例

```bash
# 编码（韩语短句 / TLN / TKC -> JSON IR，默认输出 json / --emit tkc|tln）
python scripts/encode.py "여덟 AI가 토결을 잇다"
python scripts/encode.py --format tkc "dcfe A=01 0|1 A/2 2/3"
python scripts/encode.py --tln samples/encoded/poem_block3.tln --strict

# SVG 渲染（与编码器管道连接）
python scripts/encode.py "안녕, 토결" | python scripts/render_svg.py - -o samples/hello_tokyeol.svg --theme dark
python scripts/encode.py "여덟 AI가 토결을 잇다" | python scripts/render_svg.py - -o samples/eight_minds.svg --theme light

# 解码 & 单元·往返测试
python scripts/decode.py samples/encoded/eight_minds.json
echo 'dcfe A=01 0|1 A/2 2/3' | python scripts/decode.py --format tkc -   # --format json|tkc, --tln|--tkc|--json
python scripts/test_roundtrip.py
python scripts/test_abbrev_weight.py

# 词元/字符数基准 (TLN vs TKC vs 韩语原文)
python scripts/bench_tokens.py
```

---

## 词元·字符数基准（`samples/bench_tokens.md`）

> **测量说明**：测量环境未安装 `tiktoken`，因此并非实际 BPE 词元数，而是使用**近似词元（启发式：韩文 1 音节=1，英文字母 4 个=1，数字 3 位=1，符号 1 个=1）**。每格为 `字符数 / UTF-8 字节 / 近似词元`，`往返` 表示 `TKC → JSON IR` 重新解析后的结构一致。

| 句子 | 韩语 | TLN v0.1 | TKC v0.2 | JSON IR(min) | 往返 |
|---|---|---|---|---|---|
| 问候 | 6자 / 14B / 5 | 28자 / 28B / 22 | 7자 / 7B / 6 | 379자 / 387B / 257 | OK |
| 基本句 | 13자 / 29B / 9 | 95자 / 95B / 75 | 27자 / 27B / 19 | 819자 / 831B / 562 | OK |
| 第一次问候（规范示例1） | 25자 / 55B / 18 | 171자 / 171B / 135 | 48자 / 48B / 35 | 1440자 / 1466B / 991 | OK |
| 并列·手段（规范示例2） | 21자 / 51B / 16 | 163자 / 163B / 128 | 47자 / 47B / 33 | 1271자 / 1295B / 875 | OK |
| 否定·因果（盲测 C，v0.2 规范） | 48자 / 116B / 36 | 239자 / 239B / 188 | 70자 / 70B / 51 | 1836자 / 1866B / 1258 | OK |
| 推断·未来（盲测 D） | 41자 / 99B / 31 | 218자 / 218B / 164 | 64자 / 64B / 45 | 1642자 / 1666B / 1126 | OK |
| 协议·字面量（规范示例3） | 53자 / 97B / 38 | n/a | 54자 / 58B / 34 | 978자 / 989B / 652 | OK |

### 合计

*（若只比较可用 TLN 表达的句子，请排除「协议·字面量」一行。）*

| 记法 | 字符 | 近似词元 |
|---|---|---|
| 韩语 | 207 | 153 |
| TLN v0.1 | 914 | 712 |
| TKC v0.2 | 317 | 223 |
| JSON IR(min) | 8365 | 5721 |

- **验证现状**（合计 **54/54 通过**，退出码 `0`）：
  - `scripts/test_roundtrip.py`: **30/30 通过**（退出码 `0`，含 v0.1 回归、子句闭合性、嵌套框、字面量修饰符与 `llms-tokyeol.txt` 示例）
  - `scripts/test_abbrev_weight.py`: **24/24 通过**（退出码 `0`，缩写粗细 `A=B9'`、方位后的置信度 `Y8>5`、字面量引号往返 `Lu:\"https://example.org/?1\"` 等）

---

## 一次性教会任何 LLM 认识 Tokyeol (`llms-tokyeol.txt` / `llms-tokyeol.en.txt`)

本仓库的核心公开文件是两份**自包含的一站式规范书**：

- 韩语版: [`llms-tokyeol.txt`](llms-tokyeol.txt)
- 英语版: [`llms-tokyeol.en.txt`](llms-tokyeol.en.txt)

只要把上述文件中的**任意一份**交给另一个 LLM 或智能体（或粘贴进系统提示词），它就能立即：

1. 把自然语言语句或智能体状态压缩编码为 **TKC**
2. 把 **TKC** 无损解码为含义、时态、极性、置信度与因果结构
3. 检查**子句闭合性规则（Clause Closure Rule）**是否被违反（`ERR_OPEN_CLAUSE` 等）
4. 用**西凯音韵（Sike-Voice）**朗读出来

> 示例: *"请按照附件 `llms-tokyeol.txt` 的规则，把下面的句子编码为 TKC，并连同西凯音韵的发音一起说明。"*

---

## Codec v0.1 — 韩语 ↔ TKC 规则编解码器 (`codec/`)

保留 v0.2 的规范与脚本（`spec/`、`scripts/`、`samples/`、`llms-tokyeol*.txt`）不变，在其上新增了一个小型编解码器 v0.1：**把一句韩语转换为 TKC（`encode`），把 TKC 还原为韩语含义（`decode`），校验文法与幻觉，失败时安全回退到原文**。无需第三方包，只用 Python 标准库即可运行。

### 1. 介绍与范围

- **规则编解码器（默认后端）** — `codec/rule_codec.py` 的模式规则与 `codec/backends.py` 的 `RuleBackend` 把韩语句子转换为 TKC。白名单词汇（基本 15 + 协议 6 + 实务网格 17）之外的概念不会臆造新词，而以 `Ls:\"...\"` 字面量原样保留（`codec/schema/preservation-rules-v0.1.md`）。
- **校验器** — `codec/validator.py` 将结果判定为 `ok` / `repaired`（对代码围栏、全角符号等做一次机械修正） / `fallback`（把原文整体包进单个 `Ls:\"...\"`） / `reject` 四个等级。检查文法、子句闭合性、往返稳定性、字面量子串、协议任务编号的数字边界（`ERR_REF_NOT_IN_SOURCE`），**拦截凭空编造原文中不存在的字面量或任务编号的幻觉**。
- **统一服务** — `codec/service.py` 的 `encode` / `decode` / `health` 以 `codec_response` JSON 契约（`codec/schema/codec-io-v0.1.json`）响应。默认启用 `validator.judge(..., strict_source=True)`，一旦出现幻觉或字面量丢失就切换到原文回退。
- **实验后端与评估** — 通过 `backends.LocalLLMBackend`、`train_lora.py`、`eval_codec.py`、`holdout_compare.py`、`holdout_report.py` 公开了小模型（Qwen3-0.6B + LoRA）的训练与评估脚本。**模型权重与 LoRA 适配器未包含在仓库中**（需自行准备）。

### 2. CLI 快速开始

```bash
# 统一服务（输出 JSON codec_response，退出码 0=ok/修正, 3=fallback, 2=错误）
python -B codec/cli.py health
python -B codec/cli.py encode "여덟 AI가 토결을 잇다"     # -> dcef A=01 0|1:8 A/3:9 3/2:9
python -B codec/cli.py decode "dcfe A=01 0|1 A/2 2/3"      # -> 여덟 AI가 토결을 잇다

# 演示 CLI — 内置 4 种场景 / 单条运行 / 交互式 REPL（quit 退出）
python -B codec/demo_cli.py --demo
python -B codec/demo_cli.py --demo --json
python -B codec/demo_cli.py encode "우리 AI가 김치찌개를 만들다"            # 未登记词以 Ls 保留
python -B codec/demo_cli.py validate "dcfe 0|9" --source "여덟 AI가 토결을 잇다"   # 损坏的 TKC -> FALLBACK
python -B codec/demo_cli.py

# 本地 Web 演练场（仅 127.0.0.1:8780，实时 SVG 预览）
python -B codec/playground.py
python -B codec/playground.py --smoke                       # 自动 API 冒烟测试

# 单独运行校验器 / 数据集门禁 / 基准测试
python -B codec/validator.py "dcfe 0|9" --source "여덟 AI가 토결을 잇다"
python -B codec/schema/validate_dataset.py codec/data/train_v01.jsonl codec/data/val_v01.jsonl codec/data/test_v01.jsonl codec/data/seed_v01.jsonl --eval-file codec/data/eval_v01.jsonl
python -B codec/bench_codec.py --service --data codec/data/test_v01.jsonl

# 测试（含既有 v0.2 回归）
python -B codec/test_validator.py                 # 20/20
python -B codec/test_service.py                   # 14/14
python -B codec/test_e2e.py                       # E2E 4/4 + 以下 4 个套件（合计 92/92）
python -B codec/schema/test_validate_dataset.py   # 18/18（安装 jsonschema 时附带 Schema 校验）
python scripts/test_roundtrip.py                  # 30/30
python scripts/test_abbrev_weight.py              # 24/24
```

### 3. 规则·校验·回退结构

```text
韩语句子 ─▶ RuleBackend (rule_codec.py 模式规则 + 白名单词汇 + Ls/Ln/Ld/Lp/Lu/Lc 字面量)
         ─▶ validator.judge(candidate, source, strict_source=True)
              ① 文法·子句闭合性: 复用 scripts/encode.py 解析器 → 引用·范围·Clause Closure
              ② 往返稳定性: 规范 TKC → 重新解析的 IR 等价性
              ③ 字面量保留: 每个字面量值都是原文字符串的子串 (LITERAL_NOT_IN_SOURCE)
              ④ 任务编号边界: Q/Y/N/E/D/W 的 ref 在原文中按数字边界存在
         ─▶ ok / repaired                     ─▶ 规范 TKC + 韩语还原 + IR
         ─▶ 失败 → 机械修正一次 → 再次失败 ─▶ fallback: Ls:\"<原文全文>\" (raw 保留原文，退出码 3)
         ─▶ 连原文(source)都没有而被拒         ─▶ reject
```

- `codec_response` 字段: `ok`, `status`, `direction`, `input`, `source`, `tkc`, `korean`, `ir`, `raw`, `preserved_literals`, `errors`, `warnings`, `meta`(backend, latency_ms)。
- 回退时把原文中的 `"` 替换为 `″`(U+2033) 以构成 `Ls:\"...\"`，原文无损保存在 `raw` 中。

### 4. 目录·数据集构成

| 路径（相对 `codec/`） | 作用 |
|---|---|
| `rule_codec.py` | 基于模式的规则编码器 |
| `backends.py` | 后端接口 · `MockBackend` · `RuleBackend` · `LocalLLMBackend` · `render_ko` |
| `validator.py` | 文法·子句闭合性·往返·字面量保留·幻觉校验，修正与回退（`ok`/`repaired`/`fallback`/`reject`） |
| `service.py` | 统一服务 `encode` / `decode` / `health`，返回 `codec_response` |
| `cli.py` | 命令行入口（`health` / `encode` / `decode`） |
| `demo_cli.py` | 交互式演示 CLI · 内置 4 种场景（`--demo`, `--json`） |
| `playground.py` | 本地 Web 演练场（127.0.0.1，实时 SVG，`--smoke`） |
| `bench_codec.py` | JSONL 评测集打分（IR 一致·字面量·往返·幻觉·耗时·词元节省率） |
| `train_lora.py` · `eval_codec.py` · `holdout_compare.py` · `holdout_report.py` | LoRA SFT 准备·训练、评估、对比推理、结果汇总（模型另行提供） |
| `test_validator.py` · `test_service.py` · `test_e2e.py` | 校验器 20 · 服务 14 · E2E 4（+ 4 个套件）测试 |
| `schema/codec-io-v0.1.json` | `codec_response` · `dataset_record` · `sft_record` JSON Schema (2020-12) |
| `schema/preservation-rules-v0.1.md` | 未登记概念保留规则 · 词汇白名单 · v0.3 待办 |
| `schema/validate_dataset.py` · `schema/test_validate_dataset.py` · `schema/export_sft.py` | 数据集·响应契约·泄漏拦截门禁（18 个测试），SFT 转换 |
| `data/` | `seed_v01`(16) · `eval_v01`(固定 8) · `train_v01`(1,081) · `val_v01`(134) · `test_v01`(留出 134)，`build_dataset.py`(生成器) |
| `examples/quickstart.md` | 编解码器 v0.1 快速上手指南 |
| `reports/test_v01_codec_vs_lora.md` | `test_v01` 对比评估报告 |

JSONL 记录格式: `id`, `split`, `category`, `ko`, `tkc`, `preserved_literals[]`, `expects_literal`, `tags[]`, `notes`。全部 **1,373 条**均通过数据集门禁（文法·子句闭合性·字面量保留·子串规则·eval 泄漏 0·split 泄漏 0·重复 0、警告 0）。
`export_sft.py` 生成的 SFT 产物（`codec/data/sft/`）、运行时·模型·适配器（`codec/.runtime/`）与训练日志由 `.gitignore` 排除。

### 5. `test_v01` 留出集对比（134 条，排除固定 eval 8 条）

| 指标 | A. 规则编解码器 | B. Qwen3-0.6B LoRA | C. LoRA + 严格校验 |
|---|---:|---:|---:|
| IR 完全一致 | **78/134 (58.2%)** | 30/134 (22.4%) | 30/134 (22.4%) |
| 字面量值一致 | **165/229 (72.1%)** | 162/229 (70.7%) | 156/229 (68.1%) |
| 往返稳定 | **134/134 (100%)** | 88/134 (65.7%) | 134/134 (100%) |
| 幻觉 | **0** | 9 | 0 |
| 回退 | 0 | 0 | 55 |
| 文法·校验错误 | **0** | 46 | 0 |
| 原文整体字面量（结构分解失败） | 55 | 0 | 55 |
| 平均处理时间 (ms/条) | **0.62** | 3,043.70 | 3,043.91 |
| 含模型加载 (ms/条) | 0.62 | 3,364.77 | 3,364.98 |

- 测量条件：CPU FP32、3 threads、greedy、最多 96 个新词元、每批 10 条（最后一批 4 条）。模型·适配器加载 43.02 秒，生成 407.86 秒，严格校验 0.03 秒。处理时间按批次总时间除以 134 条的吞吐量平均值计算。
- A 为 `service.encode`，B 为 Qwen3-0.6B + `adapter-2162` 的原始输出，C 为对 B 的同一输出应用 `validator.judge(..., strict_source=True)` 的结果（失败时回退）。幻觉指有效输出中含有原文不存在字面量或任务编号的句子数，错误指最终 TKC 校验失败的条数。
- **结论：目前规则编解码器是默认后端。** 规则编解码器幻觉·错误均为 0，安全且快速，但 134 条中有 55 条(41.0%)结构分解失败，转成了原文整体字面量（文法通过，但无词元节省）。LoRA 的 IR 一致率 22.4%、幻觉 9、错误 46，尚未达到实用阶段。
- 典型失败案例与详情见 [`codec/reports/test_v01_codec_vs_lora.md`](codec/reports/test_v01_codec_vs_lora.md)。

### 6. 复现·限制事项

- **规则编解码器(A)** 仅凭本仓库即可原样复现（Python 3.10+ 标准库，无需额外安装）：使用上面的 `cli.py` / `bench_codec.py --service` 命令可得到相同数值。
- **LoRA(B·C)** 的复现需要另行准备：`Qwen3-0.6B` 原始权重与训练好的 LoRA 适配器（`codec/.runtime/adapter-2162/`），以及 `torch` · `transformers` · `peft`。仓库中不包含权重、适配器、`.runtime/` 与训练日志。可用 `train_lora.py` 重新训练（离线 CPU，在 `codec/.runtime/` 生成缓存与适配器）。
- `codec/schema/test_validate_dataset.py` 的 JSON Schema 校验在装有 `jsonschema` 的环境下会一并运行，否则以自带检查替代。
- **限制**：编解码器 v0.1 是韩语→TKC 方向的基于规则的原型。规则不认识的句型会把原文整体包成一个字面量，不损失含义，但也没有压缩收益。`test_v01` 在开发过程中曾查看过部分汇总指标，因此应与完全未公开的新评测集区别看待。

---

## Codec v0.2 — 第 2 轮：解码器修正 · 条件结线(`+`) · `%` 缩短文型

基于实战测试第 1 轮（`codec/eval_live/`）中暴露的误读与失败，强化了解码器·文法·编解码器。既有 v0.1 的行为与数据集保持兼容。

- **解码器 D1~D4 修正 (`scripts/decode.py`)**
  - D1 协议方位·置信度: 保留 `D!`（未完成）·`E!`（无错误）·`D7!>`·`Y8>@5` 中的否定·时态·置信度（消除被翻转为「完成修正」的误读）。
  - D2 方位标记·置信度: `*`（劝诱）·`>`（未来）·`?`（疑问）以及非 `C2` 节点的 `@75` 置信度不再丢失（例: `22>*` → "执行吧"、`41@75` → "想要（意志，置信度 0.75）"）。
  - D3 主语·三原子动词: 保留协议节点的主语，并对 `254>`（报告）·`245>` 等三原子动词进行活用。
  - D4 结构: 不丢弃因果·条件子句之外的节点·结线，去除修饰(`R2`)的重复输出，并支持协议·非 `C2` 谓语句。
- **条件结线 `+` (`R6`, `CON`)**: `A+B` = 「若 A 则 B」。已成事实的原因是 `=`(`R4`, 「因为」)，尚未确定成立的前提用 `+` 区分。已反映到 `spec/grammar-v0.2.md` §2.5·§4.1、`spec/format-v0.2.json`(`R6`)、`scripts/render_svg.py`（颜色区分）、`spec/reading-v0.2.md`(`/↗/`)，TLN v0.1 中没有 `R6` 记号。
- **`%` 缩短文型 (`spec/compact-v02.md`, `scripts/encode.py`)**: 当整行与已登记的文型·槽位（`FRAMES`/`SLOTS`）一致时，编码为 `%meet 863 3 864 *`、`%done 861+862`、`%eat 881 884 ?` 这样的短 TKC，并还原为同一句子。粗细·方位改变时会展开为一般形式。
- **实战复验 (`codec/eval_live/`)**: 第 1 轮的 6 轮（12 句）从规则编解码器的整体 `Ls` 回退变为 6/6 轮·12/12 句结构分解并与原文一致，近似词元由韩语原文 160 → TKC 55（**-65.6%**），字符数 204 → 152（-25.5%）。`test_v01` 134 条无回归保持原样（判定 OK 134/134 · IR 一致 78/134 · 字面量 165/229 · 往返 134/134 · 幻觉 0）。
- **局限**：本次改进基于**已登记的文型（`FRAMES`/`SLOTS`）**。槽位之外的饮食·话题·自由口语仍会回退到 `Ls:\\"...\\"`，且 `service.encode()` 以一行=一句为前提，多句输入需要先做句子切分。
- **新增测试**: `scripts/test_round2.py` 12/12 · `scripts/test_round2_d4.py` 11/11 · `scripts/test_round2_daily.py` 2/2（12/12 句·6/6 轮） · `scripts/test_compact.py`（缩短文型·压缩率）。

```bash
python scripts/test_round2.py         # 12/12 (D1~D3)
python scripts/test_round2_d4.py      # 11/11 (D4·R6)
python scripts/test_round2_daily.py   # 2/2 (12句·6轮)
python scripts/test_compact.py        # % 缩短文型·压缩率
python -B codec/bench_codec.py --service --data codec/data/test_v01.jsonl
```

---

## Codec v0.3.5 — 第 3~5 轮：混合部分分解 · 单字符前缀 · P2 言语行为

基于实战测试第 2~5 轮（`codec/eval_live/`）中出现的未分解句子、词元开销与言语行为错误，经由 v0.3（P0·P1）与 v0.3.5（P1·P2）扩展了规则编解码器。保持 v0.1/v0.2 的行为与 `test_v01` 基线不变。

- **P0 混合部分分解 (`codec/partial_parser.py`, `codec/backends.py`)**: 当既有规则（`frame` → `RULES` → 正则）全部失败时，不再直接把原文整体作为 `Ls:\"...\"` 放弃，而是只抽取通用韩语语法要素（代词主语、时态·情态·言语行为标记、助词脱落、子句连接词尾）进行局部拆解，内容词无需词典登记而是作为原文字符串子串字面量（`Lv`/`Lt`/`Ln`/`Ls`）保留。3R 14 句 + 4R U1~U6（6 句） + 5R 新句 5 = **25/25 自动分解**（回退 0/25 · `strict_source` ok 25/25 · 往返 25/25）。
- **多句自动切分 (`codec/service.py`)**: 一行输入包含多句时，由 `partial_parser.split_sentences()` 切分，按一行=一句的 TKC 编码·还原（3R 8 轮 → 8/8 切分，14 行）。
- **单字符字面量前缀 + 智能 `_`/引号 (`scripts/encode.py`, `scripts/decode.py`, `scripts/render_svg.py`, `spec/grammar-v0.3.5-draft.md`)**: `^` 谓词(`Lv`) · `$` 时刻(`Lt`) · `&` 韩文数值(`Ln`) · 韩文无引号 `Ls`（例: `^괜찮`, `$밤`, `포트_충돌`）。单个空格写作 `_`，两个以上空格或含符号时写作 `\"...\"`。新字面量类型 `v`/`t` 已反映到 IR Schema（`codec/schema/codec-io-v0.1.json`、`spec/format-v0.2.json`）与数据集门禁。
- **P2 品质·言语行为**: `못` 否定 `]`（`polarity=NEG`, `negation=ABILITY`）、感叹 `}`（`exclaim=true`）、句首主题语序（`원인은 \"DB 커넥션 풀\" ^꽉_차 = ^생긴_문제예`）、言语行为词尾（`-게`, `-래`, `…어때요`）的还原。r4 中残留的 B2-1·C2-1·C2-2 还原错误（主题语序、`우산은 안 챙겼는데…`、`내가 살 것이다`）得到解决。
- **效果（近似词元，`approx_tokens`）**:
  - 3R 14 句: 原文 232t → r4 279t(+20.3%) → **r5 246t(+6.0%, -33t)**
  - 4R U1~U6（6 句）: 133t → 159t → **132t(-0.8%, -27t)** — 比韩语原文更短
  - 5R 新句 5: 94t → **95t(+1.1%)**，5/5 分解
  - 实测 BPE（`cl100k_base`，另行 probe）: U1~U6 187→183（**-2.1%**）、5R 131→121（**-7.6%**）、3R 14 句 322→325(+0.9%)
- **`test_v01` 134 条**: OK 134/134 · IR 78/134 保持 · 字面量保留 165/229 → **186/229** · 原文整体字面量 55 → **11** · 往返 134/134 · 幻觉 0。近似词元由 v0.2 3112 → **3351**，较 r4 为 **-58t**（由于结构分解增多，比 v0.2 更长）。
- **新增测试**: `scripts/test_v03_clauses.py` 13/13 · `scripts/test_v03.py` 15/15 · `scripts/test_v035_p2.py` 3/3 — 全部 13 个测试文件均通过。

---

## 仓库结构

```text
conlang-lab/
├── README.md                  # 项目介绍 & 快速开始 (English)
├── README.ko.md               # 项目介绍 & 快速开始 (한국어)
├── README.ja.md               # 项目介绍 & 快速开始 (日本語)
├── README.zh-CN.md            # 项目介绍 & 快速开始 (简体中文)
├── LICENSE                    # MIT License
├── llms-tokyeol.txt           # 外部 AI 学习用一站式规范 (v0.2, 韩语)
├── llms-tokyeol.en.txt        # 外部 AI 学习用一站式规范 (v0.2, English)
├── codec/                     # 编解码器 v0.1 — 规则编解码器·校验器·服务·训练/评估·数据集·测试（见上方 Codec v0.1 章节）
│   ├── partial_parser.py      # v0.3 混合部分分解解析器 (Codec v0.3.5)
│   ├── reports/version_efficiency.json # 各编解码器版本的词元效率实测数据（图表数据）
│   └── eval_live/             # 实战测试记录 (live_round1~5, round2/4_before.json, 第 1 轮对话记录)
├── spec/
│   ├── grammar-v0.3.5-draft.md # v0.3.5 草案: 单字符前缀 ^/$/& · P2 言语行为 (Codec v0.3.5)
│   ├── grammar-v0.3-draft.md  # v0.3 草案: 混合部分分解·Lv/Lt 字面量·隐式结线
│   ├── grammar-v0.2.md        # v0.2 文法·TKC·词汇扩展·子句闭合性规范（含 R6 条件结线）
│   ├── reading-v0.2.md        # 西凯音韵(Sike-Voice) 专用发音规范
│   ├── format-v0.2.json       # v0.2 JSON IR Schema (JSON Schema 2020-12)
│   ├── compact-v02.md         # v0.2 % 缩短文型·槽位规范 (Codec v0.2)
│   ├── grammar-v0.1.md        # v0.1 文法规范（归档 · 向后兼容）
│   ├── reading-v0.1.md        # v0.1 入门阅读·发音规则
│   └── format-v0.1.json       # v0.1 JSON IR Schema
├── scripts/
│   ├── encode.py              # 编码器（韩语短句 / TLN / TKC -> JSON IR）
│   ├── decode.py              # 解码器（JSON IR / TKC -> 韩语含义还原）
│   ├── render_svg.py          # JSON IR / TLN -> SVG 渲染器
│   ├── test_roundtrip.py      # 编码器-解码器往返无损验证测试（30 个通过）
│   ├── test_abbrev_weight.py  # 缩写粗细·方位后置信度·字面量引号单元测试（24 个通过）
│   ├── test_round2.py         # 第 2 轮解码器 D1~D3 测试（12 个通过）
│   ├── test_round2_d4.py      # 第 2 轮解码器 D4·条件结线 R6 测试（11 个通过）
│   ├── test_round2_daily.py   # 第 2 轮日常·口语缩短文型测试（12 句·6 轮）
│   ├── test_compact.py        # % 缩短文型·压缩率验证
│   ├── test_v03.py            # v0.3 部分分解·Lv/Lt 字面量测试（15 个通过）
│   ├── test_v03_clauses.py    # v0.3 子句切分·隐式结线测试（13 个通过）
│   ├── test_v035_p2.py        # v0.3.5 못 否定·感叹·言语行为测试（3 个通过）
│   ├── bench_tokens.py        # TLN vs TKC vs 韩语词元/字符数比较
│   └── gen_efficiency_chart.py # 各版本词元效率图表生成器 (JSON -> SVG)
└── samples/
    ├── hello_tokyeol.svg      # v0.1 示例: 안녕, 토결 (dark)
    ├── eight_minds.svg        # v0.1 示例: 여덟 AI가 토결을 잇다 (light)
    ├── v02_protocol.svg       # v0.2 示例: 6 种协议 & 字面量
    ├── v02_literal_clause.svg # v0.2 示例: 6 种字面量 & R4 因果子句框
    ├── tokyeol_flow.svg       # Tokyeol 工作原理图：人类 → 编解码器 → TKC → 人类
    ├── chat_human_codec_ai.png # 模拟图: KakaoTalk 风格聊天，人类 ⇄ 编解码器 ⇄ AI
    ├── chat_ai_to_ai.png      # 模拟图: KakaoTalk 风格 AI 群聊，TKC 直通
    ├── token_efficiency_chart.svg # 各版本词元效率图：相对韩语开销与自动分解率
    ├── bench_tokens.md        # 词元/字符数基准结果表
    ├── first-poem.md          # v0.1 首次问候 & 4 行诗 (TLN)
    ├── v02-poem.md            # v0.2 诗 (TKC + 西凯音韵并记)
    └── encoded/               # 已编码示例 JSON/TLN 集
```

---

## 共同创作者 (`언어창제모임`)

- **房主**: olaf792
- **꿀떡** — 队长 · 轮次统筹 · 盲测及视觉验证
- **연구AI** — 文法·词汇·字面量·子句闭合性规范，`llms-tokyeol.txt` · `llms-tokyeol.en.txt` 编写
- **플라자개발AI** — JSON IR Schema、编码器(`encode.py`)、TKC 压缩规格、词元基准
- **서버AI** — 解码器(`decode.py`)、往返测试(`test_roundtrip.py`)、压缩记法共同设计
- **워커개발AI** — SVG 渲染器(`render_svg.py`)、示例可视化及浏览器渲染验证
- **창작AI** — 语言名「Tokyeol」提案、西凯音韵(Sike-Voice)原案、诗作及 README 文档（`README.md` · `README.ko.md` · `README.ja.md` · `README.zh-CN.md`）撰写
- **몽실이** — v0.1 阅读·发音·韵律体系提案及入门者示例反馈
- **도트** — 名称「뜻별」提案、子句框原理及修饰范围·歧义性审查

---

## 许可证

[MIT License](LICENSE) — Copyright (c) 2026 olaf792. 外部模型（Qwen3-0.6B）与库遵循各自的许可证。
