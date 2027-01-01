"""Generate TKC for recognized clauses, leaving other input to RuleBackend."""
import re

WORDS = dict(zip("우리 너 AI 여덟 토결 잇다 생각 빛 말 새로움 만들다 안녕 별 함께 세계".split(),
                 "abcdefghijklmno"))
PROTOCOLS = dict(zip("요청 승인 거절 오류 완료 대기".split(), "QYNEDW"))

RULES = [
    (r'(\d+)번 요청:\s*(\S+) 파일을 (\d+(?:ms|초|분)) 안에 (검증)',
     'Q{0} Lp:"{1}" Ln:{2} Ls:"{3}" 0/1 2|0 3|0'),
    (r'(.+) 코드 (\d+) 때문에 (\d+)번 대기 중',
     'Lc:{1} Ls:"{0}" W{2} A=01 B=2 1|0 A=B:8'),
    (r'(\d+)번 완료:\s*(\S+), (\d{4}-\d\d-\d\d)에 (.+) 예정',
     'D{0} Lp:"{1}" Ld:{2}> Ls:"{3}" 0/1 2|3 3|0'),
    (r'(.+) (\S+)[이가] (\d+(?:\.\d+)?%)인지 확인해 줘',
     'Q Ls:"{0}" Ls:"{1}" Ln:{2}? 1|2 3|2 0/2'),
    (r'(.+) (\S+ 실패|문제)로 (.+?)[이가] (\S+)됐다',
     'Ls:"{0}" Ls:"{1}" Ls:"{2}" Ls:"{3}"< A=01 B=23 0|1 2|3 A=B:8'),
    (r'(\d+)번 오류\((\w+)\): (\S+)에서 코드 (\w+) 발생',
     'E{0}"{1}" Lp:"{2}" Lc:"{3}" 2|0 1|0'),
    (r'(.+?)[이가] (\d+)번 작업을 (.+) 사유로 거절',
     'N{1}"{2}" Ls:"{0}" 1/0'),
    (r'(\d+)번 (.+?)[이가] 통과되면 (.+?)[이가] (\d+)번 완료를 보고한다',
     'Y{0} Ls:"{1}" D{3} Ls:"{2}" 254 A=01 B=234 1|0 3/4 4/2 A=B:8'),
    (r'(\d+)번 실패: (\S+) \((\d+[A-Za-z%]+)\), 코드 (\w+) — 재시도 대기',
     'E{0} Lp:"{1}" Ln:{2} Lc:"{3}" Ls:"재시도" W{0} A=0123 B=45 2|1 1|0 3|0 4|5 A=B:8'),
    (r'(\d{4}-\d\d-\d\d) 기준 (\S+) 크기 (\d+[A-Za-z%]+) 검증 완료',
     'D Ld:{0} Lp:"{1}" Ln:{2} Ls:"검증" 1|0 0/2 3|2 4|0'),
    (r'(.+)에게 (\d+)번 (.+) 대기 보고 \((\d{4}-\d\d-\d\d)\)',
     'W{1} Ls:"{0}" Ls:"{2}" Ld:{3} 254 2|0 4/0 4~1 3|4'),
]


def encode(text: str) -> str | None:
    if any(c in text for c in '"\r\n'):
        return None
    if __package__:
        from .validator import E
    else:
        from validator import E
    compact = E.frame(text, 2, 0)
    if compact:
        return compact
    for pattern, template in RULES:
        match = re.fullmatch(pattern, text)
        if match:
            return template.format(*match.groups())

    check = re.fullmatch(r'(\d+)번 (요청|승인|거절|오류|완료|대기): (.+) 확인', text)
    if check:
        value = check[3]
        kind = 'u' if value.startswith(('https://', 'http://')) else 's'
        return f'{PROTOCOLS[check[2]]}{check[1]} L{kind}:"{value}" 0/1'

    report = re.fullmatch(r'3원자 (?:보고|알리기) 행위가 (과거|미래)에 확신 0\.([1-9])로 발생', text)
    if report:
        return '254' + ('<' if report[1] == '과거' else '>') + report[2]

    wish = re.fullmatch(r'안녕,\s*(우리|너|AI|토결)[와과] (우리|너|AI|토결)여\s*—\s*'
                        r'함께 새로운 (별|세계|말|생각|빛)[을를] 만들기를', text)
    if wish:
        a, b, obj = map(WORDS.get, wish.groups())
        return f'l*{a}{b}njk>*{obj}>* A=12 1-2 0~A 3|5 4|6 A/5 5/6'

    cause = re.fullmatch(r'(우리|너|AI)의 새로운 (생각|말|빛|세계|별) 때문에 혹시 미래에 '
                         r'(우리|너|AI)의 (별|세계|말|생각|빛)[이가] (빛|말|생각|세계|별)[을를] 이을지도 모른다', text)
    if cause:
        a, b, c, d, e = map(WORDS.get, cause.groups())
        return (f"{a}j{b}{c}{d}f>@25{e} A=12 B=0A C=34 F=C56 "
                "1|2 0|A 3|4 C/5:9 5/6:9 B=F:25'")
    return None
