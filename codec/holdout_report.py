"""Score saved predictions. No inference or training."""
from holdout_compare import base,data,rows,V,clock,json,hashlib
E=V.E
raw=json.loads(base.with_suffix('.raw.json').read_text(encoding='utf8'))
assert raw['sha256']==hashlib.sha256(data.read_bytes()).hexdigest()
assert raw['ids']==[r['id'] for r in rows] and all(p is not None for p in raw['pred'])
gen=sum(b['seconds'] for b in raw['batches'])
t=clock()
hybrid=[V.judge(p,r['ko'],strict_source=True) for p,r in zip(raw['pred'],rows)]
strict=clock()-t
def score(r,text,status):
    errors=[]
    try:
        irs,_,errors=V._check(text or '')
        if len(irs)!=1: errors.append('expected one sentence')
        if not errors and not irs[0]['nodes']: errors.append('empty graph')
    except (ValueError,KeyError,IndexError,RecursionError) as e:
        errors=[str(e)]
    valid=not errors
    ir=irs[0] if valid else None
    gold=E.parse_tkc(r['tkc'])
    vals={p['value'] for p in V.preserved([ir])} if valid else set()
    wanted=[p['value'] for p in V.preserved([gold])]
    missing=[v for v in wanted if v not in vals]
    warn=V.literal_warnings([ir],r['ko']) if valid else []
    return dict(id=r['id'],category=r['category'],output=text,status=status,errors=errors,
        warnings=warn,stable=valid,exact=valid and E.canonical(ir)==E.canonical(gold),
        expected=len(wanted),kept=len(wanted)-len(missing),missing=missing,
        whole=valid and len(ir['nodes'])==1 and r['ko'] in vals)
stats={}
details={}
for key,items,duration in [('A',raw['rule'],raw['rule_time']),('B',[dict(tkc=p,status='raw') for p in raw['pred']],gen),('C',hybrid,gen+strict)]:
    details[key]=ds=[score(r,item['tkc'],item['status']) for r,item in zip(rows,items)]
    metrics={k:sum(x[k] for x in ds) for k in ['stable','exact','expected','kept','whole']}
    metrics.update(hallucination=sum(bool(x['warnings']) for x in ds),
                   fallback=sum(x['status']=='fallback' for x in ds),
                   repaired=sum(x['status']=='repaired' for x in ds),
                   errors=sum(bool(x['errors']) for x in ds),
                   ms=duration*1000/len(ds),loaded_ms=(duration+(raw['load'] if key!='A' else 0))*1000/len(ds))
    stats[key]=metrics
print(stats)
report=dict(test_sha256=raw['sha256'],model='Qwen3-0.6B + adapter-2162',n=len(rows),
            load_seconds=raw['load'],generation_seconds=gen,strict_seconds=strict,
            batches=raw['batches'],metrics=stats,details=details)
base.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
def ratio(a,b=134):
    return f"{a}/{b} ({100*a/b:.1f}%)"
md=['# test_v01 규칙 코덱과 LoRA 비교','',
'한국어 134문장을 TKC로 변환했다. A는 service.encode, B는 Qwen3-0.6B + adapter-2162 원출력, C는 B의 동일 출력에 strict_source=True를 적용한 결과다. 고정 eval 8건은 사용하지 않았다.',
'','| 방식 | IR 완전 일치 | 리터럴 값 일치 | 왕복 안정 | 환각 | 폴백 | 오류 | 전체 리터럴 | ms/건 | 로드 포함 ms/건 |',
'|---|---|---|---|---|---|---|---|---|---|']
for k,m in stats.items():
    md.append(f"|{k}|{ratio(m['exact'])}|{ratio(m['kept'],m['expected'])}|{ratio(m['stable'])}|{m['hallucination']}|{m['fallback']}|{m['errors']}|{m['whole']}|{m['ms']:.2f}|{m['loaded_ms']:.2f}|")
md.extend(['','## 측정 기준','',
f"CPU FP32, 3 threads, greedy, 최대 96 신규 토큰. 길이순 10건씩(마지막 4건). 모델·어댑터 로드 {raw['load']:.3f}초, 생성 {gen:.3f}초, C 추가 검증 {strict:.3f}초. 총 소요 시간을 134로 나눈 처리량 기준 평균이며 단일 요청 지연과 다르다. 공통 채점 시간 제외.",
'세 방식의 최종 문자열에 같은 validator 검사와 canonical IR 비교를 적용했다. 리터럴은 정답 값이 독립된 출력 리터럴 값으로 존재해야 인정했다. 왕복은 단일 TKC의 문법·절 검사와 재파싱 IR 동치다.',
'환각은 유효한 출력 중 원문에 없는 리터럴 또는 작업 번호가 있는 문장 수로 한정했다. 오류는 최종 TKC 검증 실패 건수다. C에서 폴백으로 대체된 원출력 오류는 B에 집계했다. 원문 전체 리터럴도 문법 왕복은 가능하다.',
f"C 보정 {stats['C']['repaired']}건. 기존 개발 과정에서 test_v01의 일부 집계 지표를 확인했으므로 완전히 미공개인 신규 평가셋과는 구분해야 한다.",'','## 실패 사례',''])
seen=set()
for k,predicate in [('A',lambda x:x['whole']),('B',lambda x:x['warnings']),('B',lambda x:x['errors']),('B',lambda x:x['missing']),('A',lambda x:not x['exact'])]:
    if len(seen)>=3: break
    for r,x in zip(rows,details[k]):
        if x['id'] not in seen and predicate(x):
            seen.add(x['id'])
            md.extend([f"### {k} {x['id']}",r['ko'],f"- 정답 `{r['tkc']}`",f"- 출력 `{x['output']}`",f"- 누락 {x['missing']} / 경고 {x['warnings']} / 오류 {x['errors']}",''])
            break
base.with_suffix('.md').write_text('\n'.join(md)+'\n',encoding='utf8')
