# -*- coding: utf-8 -*-
"""site/data.json(전체)에서 공개 저장소용 site/data.public.json 을 만든다.

안내서는 무단전재를 금하므로, 공개용에는 고시에 해당하는
항목 번호·이름·인증기준만 남기고 안내서 해설(확인사항·세부설명·증거자료·결함사례)은 뺀다.
"""
import json
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"
KEEP = ("code", "title", "criteria", "area", "areaName", "domain", "domainName", "ismsApplicable")


def main():
    data = json.loads((SITE / "data.json").read_text(encoding="utf-8"))
    data["items"] = [{k: it[k] for k in KEEP} for it in data["items"]]
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (SITE / "data.public.json").write_text(text, encoding="utf-8")
    print("items:", len(data["items"]), "bytes:", len(text.encode("utf-8")))


if __name__ == "__main__":
    main()
