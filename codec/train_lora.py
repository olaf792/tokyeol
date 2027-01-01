"""Prepare bidirectional SFT splits and run bounded, offline CPU LoRA steps."""
import argparse
import json
import os
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / ".runtime"
os.environ["HF_HOME"] = str(RUNTIME / "hf")
os.environ["HF_HUB_OFFLINE"] = "1"


def records(path):
    with path.open(encoding="utf-8-sig") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def prompt(direction, text):
    task = "한국어를 TKC로. 미등록어는 원문 리터럴로 보존." if direction == "encode" else "TKC를 한국어로."
    return [{"role":"system","content":task+" 결과만 출력."},{"role":"user","content":text}]


def prepare():
    if __package__:
        from . import validator
    else:
        import validator
    out = ROOT / "sft"
    out.mkdir(exist_ok=True)
    seen_ko, seen_ir = set(), set()
    for split in ("eval","test","val","train"):
        rows = []
        removed = 0
        for r in records(ROOT / "data" / (split+"_v01.jsonl")):
            ko = r["ko"]
            result = validator.judge(r["tkc"], ko)
            if result["status"] != "ok" or result["warnings"]:
                raise ValueError((r["id"], result["errors"], result["warnings"]))
            tkc = result["tkc"]
            key = repr(validator.E.canonical(result["ir"]))
            if ko.strip() in seen_ko or key in seen_ir:
                removed += 1
                continue
            seen_ko.add(ko.strip())
            seen_ir.add(key)
            if split == "eval":
                continue
            for direction, x, y in (("encode",ko,tkc), ("decode",tkc,ko)):
                rows.append(dict(id=r["id"]+"-"+direction, split=split, direction=direction,
                                 messages=prompt(direction,x)+[{"role":"assistant","content":y}]))
        if split != "eval":
            if not rows:
                raise ValueError(split)
            (out/(split+".jsonl")).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf8")
            print(split, len(rows), "excluded pairs", removed)


def load_model():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(3)
    path = RUNTIME / "qwen06"
    model = AutoModelForCausalLM.from_pretrained(path, local_files_only=True, torch_dtype=torch.float32)
    tok = AutoTokenizer.from_pretrained(path,local_files_only=True)
    return model, tok


def prefix(tok, messages):
    return tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, enable_thinking=False)


def train(args):
    import random
    import torch
    from peft import LoraConfig, get_peft_model
    torch.manual_seed(42)
    base, tok = load_model()
    config = LoraConfig(task_type="CAUSAL_LM", r=4, lora_alpha=8, target_modules=["q_proj","v_proj"])
    if args.resume:
        from peft import PeftModel
        model = PeftModel.from_pretrained(base,str(RUNTIME/f"adapter-{args.resume}"),is_trainable=True)
    else:
        model = get_peft_model(base, config)
    model.train()
    model.print_trainable_parameters()
    deadline = datetime.fromisoformat(args.until) if args.until else None
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-4)
    rows = list(records(ROOT/"sft/train.jsonl"))
    random.Random(42).shuffle(rows)
    def loss_for(row):
        messages = row["messages"]
        src = prefix(tok,messages[:-1])
        dst = tok.encode(messages[-1]["content"],add_special_tokens=False)+[tok.eos_token_id]
        if len(src)+len(dst)>512:
            raise ValueError(row["id"])
        return model(input_ids=torch.tensor([src+dst]),labels=torch.tensor([[-100]*len(src)+dst]),use_cache=False).loss
    holdout = list(records(ROOT/"sft/val.jsonl"))[:6]
    @torch.no_grad()
    def assess(step):
        model.eval()
        scores = [loss_for(row).item() for row in holdout]
        print("validation",step, sum(scores)/len(scores),flush=True)
        model.train()
        return sum(scores)/len(scores)
    best = assess(args.resume)
    stale = 0
    end = args.resume + args.steps
    for i in range(args.resume,end):
        row = rows[i % len(rows)]
        optimizer.zero_grad(set_to_none=True)
        loss = loss_for(row)
        if not torch.isfinite(loss):
            raise ValueError("nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        optimizer.step()
        print(i+1,row["id"],round(loss.item(),5),flush=True)
        stop = (deadline and datetime.now() >= deadline) or (RUNTIME/"STOP").exists()
        if (i+1)%args.interval == 0 or i+1 == end or stop:
            model.save_pretrained(RUNTIME/("adapter-"+str(i+1)),safe_serialization=True)
            if stop:
                print("Stopped at deadline or STOP marker",flush=True)
                break
            score = assess(i+1)
            stale = 0 if score < best else stale + 1
            best = min(best, score)
            if stale:
                for group in optimizer.param_groups:
                    group["lr"] *= .5
            progress = dict(step=i+1, validation_loss=score, best_loss=best, stale=stale,
                            lr=optimizer.param_groups[0]["lr"], timestamp=datetime.now().isoformat())
            with (ROOT/"reports/server_progress.jsonl").open("a", encoding="utf8") as out:
                out.write(json.dumps(progress)+"\n")
            if stale >= 3:
                print("Early stopping",flush=True)
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps",type=int,default=0)
    parser.add_argument("--resume",type=int,default=0,help="Warm start from saved weights; reset optimizer")
    parser.add_argument("--until", help="local ISO datetime, stop after current step")
    parser.add_argument("--interval", type=int, default=100)
    args = parser.parse_args()
    if not args.resume:
        prepare()
    if args.steps>0:
        train(args)


