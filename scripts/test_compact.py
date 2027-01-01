import json,re,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from codec import service
from scripts.bench_tokens import approx_tokens as cost
from scripts import encode as E

def test_live():
    for row in map(json.loads,(root/'codec/eval_live/live_round1.jsonl').read_text('utf8').splitlines()):
        ko,old=row['ko_intended'],row['tkc_sent']
        literals=re.findall(r'(?:L\w:)?"[^"]*"|Ld:\S+',old)
        links=re.findall(r'(?<!\S)(?:[A-Z]=\d+|[A-Z0-9][/|=][A-Z0-9])(?=\s|$)',old)
        lines=re.split(r'(?<=[.!?])\s+',ko)
        out=[]
        for line in lines:
            result=service.encode(line)
            code=result['tkc']
            print(code,service.decode(code)['korean'])
            if row['turn']<=4:
                assert code.startswith('%') and service.decode(code)['korean']==line
                full=E.frame(code,0,1)
                assert E.emit_tkc(E.parse_tkc(full))==code
            out.append(code)
        print(row['turn'],cost(ko),cost(old),sum(map(cost,literals)),sum(map(cost,links)),sum(map(cost,out)))
    for line in ['배포하면 보고를 보내겠습니다.','오늘 오후 12시에 회의 하자.']:
        code=service.encode(line)['tkc']
        assert code.startswith('%') and service.decode(code)['korean']==line
if __name__=='__main__':
    test_live()
