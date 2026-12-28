import argparse
import json
import sys


def count(text):
    return {"lines": len(text.splitlines()), "words": len(text.split()), "chars": len(text)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Count lines, words and characters.")
    parser.add_argument("path", nargs="?", default=None)
    parser.add_argument("--json", action="store_true", help="print the counts as JSON")
    args = parser.parse_args(argv)

    if args.path:
        with open(args.path, encoding="utf-8") as handle:
            text = handle.read()
    else:
        text = sys.stdin.read()

    counts = count(text)
    if args.json:
        print(json.dumps(counts))
    else:
        print(counts["lines"], counts["words"], counts["chars"])


if __name__ == "__main__":
    main()
