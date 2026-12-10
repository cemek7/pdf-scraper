import argparse
import csv
import json
import sys
from pathlib import Path
from .engine import extract

def main(argv=None):
    parser = argparse.ArgumentParser(description="Extract local PDF documents")
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--ocr", choices=["auto", "always", "never"], default="auto")
    parser.add_argument("--lang", default="eng")
    args = parser.parse_args(argv)
    failed = False
    args.output.mkdir(parents=True, exist_ok=True)
    for index, source in enumerate(args.inputs, 1):
        target = args.output / f"{index:04d}-{source.stem}"
        try:
            result = extract(source, target, ocr=args.ocr, lang=args.lang)
            (target / "document.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            (target / "document.md").write_text("\n\n".join(
                f"## Page {p['page']}\n\n{p['text']}" for p in result["pages"]), encoding="utf-8")
            for page in result["pages"]:
                for i, table in enumerate(page["tables"], 1):
                    with (target / f"page-{page['page']}-table-{i}.csv").open("w", encoding="utf-8", newline="") as handle:
                        csv.writer(handle).writerows(table)
            print(f"{source}: {result['status']}", file=sys.stderr)
            failed |= result["status"] != "complete"
        except Exception as exc:
            print(f"{source}: {type(exc).__name__}: {exc}", file=sys.stderr)
            failed = True
    return int(failed)

if __name__ == "__main__":
    raise SystemExit(main())
