"""Offline holdout only. No fitting, sampling or prompt selection."""
import json, hashlib, time, os
from pathlib import Path
import train_lora as T
import validator as V
import service
clock=time.perf_counter
base=T.ROOT/'reports/test_v01_codec_vs_lora'
data=T.ROOT/'data/test_v01.jsonl'
rows=list(T.records(data))
assert len(rows)==len({r['id'] for r in rows})==134
def run():
    t=clock()
    a=[service.encode(r["ko"]) for r in rows]
    a_time=clock()-t
    print('rule',a_time,flush=True)
    t=clock()
    model,tok=T.load_model()
    import torch
    from peft import PeftModel
    model=PeftModel.from_pretrained(model,str(T.RUNTIME/'adapter-2162'),is_trainable=False)
    model.eval()
    load=clock()-t
    print('load',load,flush=True)
    order=sorted(range(len(rows)),key=lambda i:len(rows[i]['ko']))
    results=[None]*len(rows)
    batches=[]
    for start in range(0,len(order),10):
        idx=order[start:start+10]
        t=clock()
        seqs=[T.prefix(tok,T.prompt('encode',rows[i]['ko'])) for i in idx]
        width=max(map(len,seqs))
        ids=torch.tensor([[tok.pad_token_id]*(width-len(s))+s for s in seqs])
        mask=torch.tensor([[0]*(width-len(s))+[1]*len(s) for s in seqs])
        with torch.inference_mode():
            out=model.generate(ids,attention_mask=mask,max_new_tokens=96,do_sample=False,pad_token_id=tok.eos_token_id)
        texts=tok.batch_decode(out[:,width:],skip_special_tokens=True)
        elapsed=clock()-t
        for i,text in zip(idx,texts):
            results[i]=text.strip()
        batches.append(dict(seconds=elapsed,n=len(idx),width=width,generated=out.shape[1]-width))
        print(start+len(idx),batches[-1],flush=True)
        base.with_suffix('.raw.json').write_text(json.dumps(dict(sha256=hashlib.sha256(data.read_bytes()).hexdigest(),load=load,batches=batches,rule_time=a_time,rule=[{k:v for k,v in x.items() if k in ('tkc','status','warnings','errors')} for x in a],pred=results,ids=[r['id'] for r in rows]),ensure_ascii=False),encoding='utf8')
if __name__=='__main__':
    run()
