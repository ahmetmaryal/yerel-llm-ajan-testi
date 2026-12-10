#!/usr/bin/env python3
import json
import os
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))


def main():
    html_path = os.path.join(WS, "pagoda.html")
    if not os.path.exists(html_path):
        print(json.dumps({
            "score": None,
            "passed": False,
            "manual_review": True,
            "details": "pagoda.html olusturulmadi",
        }))
        sys.exit(1)

    size_kb = round(os.path.getsize(html_path) / 1024.0, 1)
    print(json.dumps({
        "score": None,
        "passed": True,
        "manual_review": True,
        "details": f"Manuel inceleme bekliyor (pagoda.html: {size_kb} KB)",
    }))
    sys.exit(0)


if __name__ == "__main__":
    main()
