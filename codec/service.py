"""One sentence per call. Return codec_response dictionaries."""
from time import perf_counter

if __package__:
    from . import partial_parser, validator
    from .backends import RuleBackend, render_ko
else:
    import partial_parser
    import validator
    from backends import RuleBackend, render_ko


def failure(source, reason):
    keep = bool(source and source.strip() and not any(c in source for c in "\r\n"))
    result = dict(ok=False, status="fallback" if keep else "reject", source=source,
                  tkc=None, korean=None, raw=source, preserved_literals=[],
                  errors=[reason], warnings=[])
    if keep:
        result.update(tkc=validator.fallback_tkc(source), korean=source,
                      preserved_literals=[dict(surface=source, litType="s",
                                               value=source.replace('"', "″"), reason="fallback")])
    return result


def convert(direction, text, *, backend=None, source=None):
    if direction not in ("encode", "decode"):
        raise ValueError("direction must be encode or decode")
    start = perf_counter()
    engine = backend or RuleBackend()
    if direction == "encode":
        source = text
    try:
        if not text.strip() or any(c in text for c in "\r\n"):
            raise ValueError("한 줄에 한 문장을 입력하세요")
        candidate = engine.encode(text) if direction == "encode" else text
        result = validator.judge(candidate, source, strict_source=True)
        if result["ok"]:
            if not result.get("tkc") or not result.get("korean"):
                raise ValueError("한국어 복원 실패")
            if source is not None and any(p["value"] not in source for p in result["preserved_literals"]):
                result = failure(source, "ERR_LITERAL_LOST")
            elif direction == "encode" and result["preserved_literals"]:
                # Keep explicit Ls tags for clients that display preserved spans.
                if result["status"] == "ok" and candidate.startswith('Ls:"') and candidate.count('"') == 2 and candidate.endswith('"'):
                    result["tkc"] = candidate
    except (ValueError, KeyError, IndexError, RecursionError, NotImplementedError) as exc:
        result = failure(source, str(exc))
    if result["ok"] and result.get("ir"):
        result["korean"] = render_ko(result["ir"], result["korean"])
    if result["status"] == "fallback":
        result["korean"] = source
    result.setdefault("raw", None)
    result.setdefault("korean", None)
    result.update(direction=direction, input=text,
                  meta=dict(backend=engine.name if direction == "encode" else "rule",
                            latency_ms=round((perf_counter()-start)*1000, 3)))
    return result


def encode(text, backend=None):
    if isinstance(text, str) and not any(c in text for c in "\r\n"):
        sents = partial_parser.split_sentences(text)
        if len(sents) > 1:
            start = perf_counter()
            engine = backend or RuleBackend()
            parts = [convert("encode", s, backend=engine) for s in sents]
            ok_all = all(p["ok"] for p in parts)
            tkc = "\n".join(p["tkc"] for p in parts if p.get("tkc"))
            korean = "\n".join(p["korean"] for p in parts if p.get("korean"))
            return dict(
                ok=ok_all,
                status="ok" if ok_all else "fallback",
                direction="encode",
                input=text,
                source=text,
                tkc=tkc,
                korean=korean,
                ir=None,
                raw=None,
                preserved_literals=[lit for p in parts for lit in p.get("preserved_literals", [])],
                errors=[err for p in parts for err in p.get("errors", [])],
                warnings=[w for p in parts for w in p.get("warnings", [])],
                sentences=parts,
                meta=dict(backend=engine.name, latency_ms=round((perf_counter() - start) * 1000, 3)),
            )
    return convert("encode", text, backend=backend)


def decode(tkc, source=None):
    return convert("decode", tkc, source=source)


def health():
    probe = encode("안녕, 토결")
    return {"ok": probe["ok"] and probe["korean"] == "안녕, 토결",
            "backend": "rule", "local_llm": "not_configured"}

