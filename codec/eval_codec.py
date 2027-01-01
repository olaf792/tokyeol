"""Evaluate held-out records without using targets to generate predictions."""
import argparse
from collections import Counter
import json
from pathlib import Path

if __package__:
    from . import service, validator, train_lora
else:
    import service, validator, train_lora


def generator(adapter):
    import torch
    model, tok = train_lora.load_model()
    if adapter != "base":
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, str(train_lora.RUNTIME/adapter))
    model.eval()
    def predict(text, direction):
        ids = torch.tensor([train_lora.prefix(tok,train_lora.prompt(direction,text))])
        with torch.inference_mode():
            out = model.generate(ids, attention_mask=torch.ones_like(ids), max_new_tokens=96,
                                 do_sample=False, pad_token_id=tok.eos_token_id)
        return tok.decode(out[0,ids.shape[1]:],skip_special_tokens=True).strip()
    return predict


def evaluate(rows, predict=None):
    counts = Counter(dict(total=0, ir_exact=0, stable=0, expected_literals=0, retained=0,
                          invented=0, fallback=0, opaque=0, korean_exact=0))
    failures = []
    for row in rows:
        ko = row["ko"]
        if predict:
            raw = predict(ko, "encode")
            result = validator.judge(raw,ko)
        else:
            result = service.encode(ko)
        gold = validator.judge(row["tkc"],ko)
        actual = result.get("ir")
        match = bool(actual and validator.E.canonical(actual) == validator.E.canonical(gold["ir"]))
        values = Counter((p["litType"],p["value"]) for p in result["preserved_literals"])
        expected = Counter((p["litType"],p["value"]) for p in gold["preserved_literals"])
        counts["total"] += 1
        counts["ir_exact"] += match
        counts["stable"] += bool(result["ok"] and actual and actual["nodes"])
        counts["opaque"] += bool(values["s",ko])
        counts["expected_literals"] += expected.total()
        counts["retained"] += (values & expected).total()
        counts["invented"] += sum(v not in ko for t,v in values)
        counts["fallback"] += result["status"] == "fallback"
        restored = predict(gold["tkc"],"decode") if predict else service.decode(gold["tkc"])["korean"]
        counts["korean_exact"] += restored == ko
        if not match:
            failures.append(dict(id=row["id"],status=result["status"],missing=list((expected-values).elements())))
    return dict(metrics=dict(counts),failures=failures)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--split",choices=["eval","val","test"],default="eval")
    p.add_argument("--model", help="base or adapter-N (offline)")
    p.add_argument("--limit",type=int)
    p.add_argument("--report",required=True)
    args=p.parse_args()
    rows=list(train_lora.records(train_lora.ROOT/"data"/(args.split+"_v01.jsonl")))[:args.limit]
    report=evaluate(rows,generator(args.model) if args.model else None)
    report.update(split=args.split,model=args.model or "rule")
    output=train_lora.ROOT/"reports"/(Path(args.report).name+".json")
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(report["metrics"])
