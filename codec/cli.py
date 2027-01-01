"""python -B codec/cli.py encode "안녕, 토결" """
import argparse
import json
import sys

if __package__:
    from . import service
else:
    import service


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("health")
    for name in ("encode", "decode"):
        sub = commands.add_parser(name)
        sub.add_argument("text", help="한 문장 또는 표준입력 -")
        if name == "decode":
            sub.add_argument("--source", help="실패 시 보존할 한국어 원문")
    args = parser.parse_args()
    if args.command == "health":
        result = service.health()
    else:
        text = sys.stdin.buffer.read().decode("utf-8-sig").rstrip("\r\n") if args.text == "-" else args.text
        result = service.convert(args.command, text, source=getattr(args, "source", None))
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 3 if result.get("status") == "fallback" else 2


if __name__ == "__main__":
    sys.exit(main())
