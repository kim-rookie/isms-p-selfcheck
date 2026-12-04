# -*- coding: utf-8 -*-
import json

AREA_NAMES = {
    "1.1": "관리체계 기반 마련", "1.2": "위험 관리", "1.3": "관리체계 운영", "1.4": "관리체계 점검 및 개선",
    "2.1": "정책, 조직, 자산 관리", "2.2": "인적 보안", "2.3": "외부자 보안", "2.4": "물리 보안",
    "2.5": "인증 및 권한관리", "2.6": "접근통제", "2.7": "암호화 적용", "2.8": "정보시스템 도입 및 개발 보안",
    "2.9": "시스템 및 서비스 운영관리", "2.10": "시스템 및 서비스 보안관리", "2.11": "사고 예방 및 대응", "2.12": "재해 복구",
    "3.1": "개인정보 수집 시 보호조치", "3.2": "개인정보 보유 및 이용 시 보호조치",
    "3.3": "개인정보 제공 시 보호조치", "3.4": "개인정보 파기 시 보호조치", "3.5": "정보주체 권리보호",
}
DOMAIN_NAMES = {
    "1": "관리체계 수립 및 운영",
    "2": "보호대책 요구사항",
    "3": "개인정보 처리 단계별 요구사항",
}

def area_of(code):
    parts = code.split(".")
    return f"{parts[0]}.{parts[1]}"

def domain_of(code):
    return code.split(".")[0]

def main():
    items = json.load(open("parsed_items.json", encoding="utf-8"))
    items.sort(key=lambda it: tuple(int(x) for x in it["code"].split(".")))

    for it in items:
        area = area_of(it["code"])
        domain = domain_of(it["code"])
        it["area"] = area
        it["areaName"] = AREA_NAMES[area]
        it["domain"] = domain
        it["domainName"] = DOMAIN_NAMES[domain]
        it["ismsApplicable"] = domain in ("1", "2")  # ISMS(80개)는 1,2영역만. ISMS-P(101개)는 전체.

    domains = []
    for d in ["1", "2", "3"]:
        areas = []
        for a in sorted({area_of(it["code"]) for it in items if domain_of(it["code"]) == d},
                         key=lambda x: tuple(int(p) for p in x.split("."))):
            cnt = sum(1 for it in items if it["area"] == a)
            areas.append({"id": a, "name": AREA_NAMES[a], "count": cnt})
        domains.append({"id": d, "name": DOMAIN_NAMES[d], "areas": areas,
                         "count": sum(a["count"] for a in areas)})

    out = {
        "meta": {
            "source": "개인정보보호위원회·과학기술정보통신부, 「정보보호 및 개인정보보호 관리체계(ISMS-P) 인증기준 안내서」",
            "sourceDate": "2023.11 (고시 제2023-8호 기준 개정)",
            "retrievedUrl": "https://www.privacy.go.kr",
            "retrievedDate": "2026-12-03",
            "disclaimer": "이 도구는 공식 인증 심사를 대체하지 않는 비공식 자가점검용입니다. 법령·고시는 수시로 개정되므로 실제 심사 전 최신 공식 안내서를 반드시 확인하세요.",
        },
        "domains": domains,
        "items": items,
    }
    with open("../site/data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("items:", len(items), "domains:", [d["count"] for d in domains])

if __name__ == "__main__":
    main()
