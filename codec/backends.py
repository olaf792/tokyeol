"""Local candidate generators. No model loading or network calls."""
import re
import importlib
import json
from functools import lru_cache
from collections import Counter
from pathlib import Path
from dataclasses import dataclass
from typing import Protocol

if __package__:
    from .validator import E
else:
    from validator import E


class Backend(Protocol):
    name: str

    def encode(self, text: str) -> str: ...


@dataclass
class MockBackend:
    candidate: str
    name = "mock"

    def encode(self, text):
        return self.candidate


class LocalLLMBackend:
    name = "local-llm"

    def __init__(self, adapter=None):
        self.predict = None
        if adapter:
            if __package__:
                from .eval_codec import generator
            else:
                from eval_codec import generator
            self.predict = generator(adapter)

    def encode(self, text):
        if self.predict is not None:
            return self.predict(text, "encode")
        raise NotImplementedError("로컬 모델 미연결")


@lru_cache(maxsize=1)
def training_patterns():
    """Induce copy slots from train only; never load val/test/eval labels."""
    path = Path(__file__).parent / "data/train_v01.jsonl"
    if not path.exists():
        return []
    counts = Counter()
    types = {"p":r"[^\s\"<>!?*@]+", "n":r"[0-9]+(?:\.[0-9]+)?[A-Za-z%]*",
             "u":r"https?://[^\s\"]+", "d":r"\d{4}-\d{2}-\d{2}", "c":r"[A-Za-z0-9_]+"}
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            row = json.loads(line)
            src, dst = row["ko"], row["tkc"]
            slots = []
            for item in row["preserved_literals"]:
                value, typ = item["value"], item["litType"]
                if not value or src.count(value)!=1 or dst.count(value)!=1:
                    continue
                pattern = types.get(typ, r"[^\s\"]{1,64}")
                if not re.fullmatch(pattern, value):
                    continue
                marker = chr(0xE000+len(slots))
                src, dst = src.replace(value,marker), dst.replace(value,marker)
                slots.append((marker,pattern))
            if not slots or len(src)-len(slots)<4:
                continue
            # Replace only explicit task numbers, never numeric edge endpoints.
            ref = re.search(r"(\d+)번", src)
            if ref and re.search(r"[QYNEDW]"+ref[1]+r"(?!\d)", dst):
                marker = chr(0xE000+len(slots))
                src = src.replace(ref[0],marker+"번")
                dst = re.sub(r"([QYNEDW])"+ref[1]+r"(?!\d)",lambda m:m[1]+marker,dst)
                slots.append((marker,r"\d+"))
            pattern = re.escape(src)
            for i,(marker,rule) in enumerate(slots):
                pattern = pattern.replace(marker,f"(?P<s{i}>{rule})")
            counts[pattern,dst] += 1
    return [(re.compile(k),v) for (k,v),n in counts.most_common() if n>=2]


def infer_template(text):
    if len(text)>512 or any(0xE000<=ord(c)<=0xF8FF for c in text):
        return None
    candidates = set()
    for pattern, output in training_patterns():
        m = pattern.fullmatch(text)
        if m:
            for i in range(len(m.groups())):
                output = output.replace(chr(0xE000+i), m[f"s{i}"])
            candidates.add(output)
    if len(candidates)==1:
        return candidates.pop()


class RuleBackend:
    name = "rule"
    protocols = dict(zip("요청 승인 거절 오류 완료 대기".split(), "QYNEDW"))

    def encode(self, text):
        if '"' in text:
            raise ValueError("큰따옴표 포함 원문")
        module = f"{__package__}.rule_codec" if __package__ else "rule_codec"
        try:
            rules = importlib.import_module(module)
        except ModuleNotFoundError as exc:
            if exc.name != module:
                raise
        else:
            fn = getattr(rules, "encode", None) or getattr(rules, "encode_ko", None)
            if fn:
                candidate = fn(text)
                if isinstance(candidate, dict):
                    candidate = candidate.get("tkc")
                if candidate:
                    return candidate
        relation = re.fullmatch(r"(\S+) → (\S+) \((수식|병렬|행위|공명) 강도 0\.([1-9])( 점선)?\)", text)
        if relation:
            words = dict(zip("우리 너 AI 여덟 토결 잇다 생각 빛 말 새로움 만들다 안녕 별 함께 세계".split(),"abcdefghijklmno"))
            a,b,r,w,dash = relation.groups()
            if a in words and b in words:
                sym = {"수식":"|","병렬":"-","행위":"/","공명":"~"}[r]
                return f"{words[a]}{words[b]} 0{sym}1:{w}" + ("'" if dash else "")
        qualifier = re.fullmatch(r"(.+?) \((과거|미래|부정|의문|기원|과거·부정|미래·의문), 확신 0\.(\d{1,2})\)", text)
        if qualifier:
            value, label, conf = qualifier.groups()
            mark = {"과거":"<","미래":">","부정":"!","의문":"?","기원":"*","과거·부정":"<!","미래·의문":">?"}[label]
            atom = {"보고하다":"254","추론하다":"24","실행하다":"22","기억":"48"}.get(value)
            if not atom:
                task = re.fullmatch(r"(\d+)번 (요청|승인|거절|오류|완료|대기)",value)
                if task:
                    atom = self.protocols[task[2]] + task[1]
                elif re.fullmatch(r"\d{4}-\d\d-\d\d",value):
                    atom = "Ld:" + value
                elif re.fullmatch(r"\d+[a-zA-Z%]*",value):
                    atom = "Ln:" + value
                else:
                    atom = f'Ls:"{value}"'
            return atom + mark + "@" + conf
        url = re.fullmatch(r"(\d+)번 (요청|완료|대기): (https?://\S+) 확인",text)
        if url:
            return f'{self.protocols[url[2]]}{url[1]} Lu:"{url[3]}" 0/1'
        check = re.fullmatch(r"(.+?) (\S+)[이가] (\d+(?:\.\d+)?[a-zA-Z%]*)인지 확인해 줘", text)
        if check:
            return f'Q Ls:"{check[1]}" Ls:"{check[2]}" Ln:{check[3]}? 1|2 3|2 0/2'
        reason = re.fullmatch(r"(.+?)[이가] (\d+)번 작업을 (.+) 사유로 거절", text)
        if reason:
            return f'N{reason[2]}"{reason[3]}" Ls:"{reason[1]}" 1/0'
        deadline = re.fullmatch(r"(\d{4}-\d\d-\d\d) 기준 (\S+) 크기 (\d+\w*) 검증 완료",text)
        if deadline:
            return f'D Ld:{deadline[1]} Lp:"{deadline[2]}" Ln:{deadline[3]} Ls:"검증" 1|0 0/2 3|2 4|0'
        team = re.fullmatch(r"(.+?)[이가] (방|광장|저장소)에서 팀에 정보를 (보고했다|전송한다|수집할 예정이다|계획한다)",text)
        if team:
            place = {"방":"81","광장":"86","저장소":"87"}[team[2]]
            act = {"보고했다":"254<","전송한다":"25","수집할 예정이다":"27>","계획한다":"42"}[team[3]]
            return f'Ls:"{team[1]}" {place} 16 45 {act} 1|4 2|4 0/4 4/3'
        cause = re.fullmatch(r"(.+?) 문제로 (.+?)[이가] (지연|실패|재시도|중단|보류|확인)(됐다|된다|될 수 있다)", text)
        if cause:
            flag = {"됐다":"<","된다":"","될 수 있다":">5"}[cause[4]]
            return f'Ls:"{cause[1]}" Ls:"문제" Ls:"{cause[2]}" Ls:"{cause[3]}"{flag} A=01 B=23 0|1 2|3 A=B:8'
        learned = infer_template(text)
        if learned:
            return learned
        task = re.fullmatch(r"(?:작업\s*)?(\d+)번\s*(요청|승인|거절|오류|완료|대기)", text)
        if task:
            return self.protocols[task[2]] + task[1]
        # Conservative task templates while the external rules are unavailable.
        req = re.fullmatch(r"(\d+)번 요청: (\S+) 파일을 (\d+[a-zA-Z%]+) (?:조건으로|안에) (.+)", text)
        if req:
            ref, path, unit, action = req.groups()
            code = {"분석":"24","실행":"22","수집":"27","보고":"254","전송":"25"}.get(action, f'Ls:"{action}"')
            return f'Q{ref} Lp:"{path}" Ln:{unit} {code} 0/1 2|0 3|0'
        done = re.fullmatch(r"(\d+)번 완료: (\S+) \((\d+[a-zA-Z%]+)\), 오류 없음", text)
        if done:
            ref, path, unit = done.groups()
            return f'D{ref} Lp:"{path}" Ln:{unit} E! 0/1 2|1 0-3'
        wait = re.fullmatch(r"(.+?) 담당 (\d+)번 (.+), (\d{4}-\d{2}-\d{2})까지 대기", text)
        if wait:
            who, ref, task_name, date = wait.groups()
            return f'W{ref} Ls:"{who}" Ls:"{task_name}" Ld:{date}> 1|0 2|0 3|0'
        error = re.fullmatch(r"(\d+)번 오류\(([^)]+)\): (\S+)에서 코드 (\w+) 발생", text)
        if error:
            ref, msg, path, code = error.groups()
            return f'E{ref}"{msg}" Lp:"{path}" Lc:{code} 2|0 1|0'
        if text in self.protocols:
            return self.protocols[text]
        if re.fullmatch(r"https?://\S+", text):
            return f'Lu:"{text}"'
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return "Ld:" + text
        if re.fullmatch(r"\d+(?:\.\d+)?[a-zA-Z%]*", text):
            return "Ln:" + text
        if re.fullmatch(r"(?:[A-Za-z]:[\\/]|/|\.{1,2}/|[\w.-]+/).+", text):
            return f'Lp:"{text}"'
        try:
            doc = E.parse_korean(text)
            if doc["nodes"]:
                return E.emit_tkc(doc)
        except E.EncodeError:
            pass
        greeting = re.fullmatch(r"안녕,\s*(.+)", text)
        if greeting:
            return f'l* Ls:"{greeting[1]}" 0~1'
        # P0 hybrid partial decomposition before whole-sentence Ls fallback.
        pmod = f"{__package__}.partial_parser" if __package__ else "partial_parser"
        try:
            pp = importlib.import_module(pmod)
        except ModuleNotFoundError as exc:
            if exc.name != pmod:
                raise
        else:
            partial = pp.encode_partial(text)
            if partial:
                return partial
        # Unknown boundaries: retain the entire phrase rather than guessing a stem.
        return f'Ls:"{text}"'


def render_ko(ir, default):
    """Render reversible task forms only when their complete TKC shape matches."""
    compact = E.emit_tkc(ir)
    if compact.startswith("%"):
        return E.frame(compact, 0, 2)
    nodes = ir["nodes"]
    if len(nodes) == 1 and not ir["edges"] and not ir["groups"]:
        n = nodes[0]
        marks = E._mods_of(n)
        label = {"<":"과거",">":"미래","!":"부정","?":"의문","*":"기원","<!":"과거·부정",">?":"미래·의문"}.get(marks)
        if label and n["confidence"] != 1:
            if n["kind"] == "protocol" and n.get("ref") and not n.get("payload"):
                labels = {v:k for k,v in RuleBackend.protocols.items()}
                name = n["ref"]+"번 "+labels[n["proto"]]
            elif n["kind"] == "literal":
                name = n["value"]
            else:
                name = {"C2+C5+C4":"보고하다","C2+C4":"추론하다","C2+C2":"실행하다","C4+C8":"기억"}.get(n.get("word"))
            if name:
                return f"{name} ({label}, 확신 {n['confidence']:.1f})" if n["confidence"] == 0 else f"{name} ({label}, 확신 {n['confidence']})"
    return default
