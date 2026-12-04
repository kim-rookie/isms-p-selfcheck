# -*- coding: utf-8 -*-
"""
ISMS-P 인증기준 안내서(2023.11) PDF에서 101개 인증기준을 구조화된 JSON으로 뽑아낸다.
"""
import json
import re
from pypdf import PdfReader

SRC_PDF = "isms-p-guide-2023-11.pdf"
BULLET = ""   # 주요 확인사항 / 증거자료 예시 / 결함사례 글머리
SUB_BULLET = ""  # 세부 설명 1단계 글머리
SUB_SUB_BULLET = "▶"   # 세부 설명 2단계 글머리


LAST_CONTENT_PAGE = 259  # 0-indexed. 260페이지부터 부록(참고자료 목록·발행정보)이라 101개 항목과 무관.
# 마지막 항목(3.5.3)은 다음 "항  목"이 없어서 블록이 안 끝나고 부록까지 다 삼켜버리는
# 버그가 있었음 -> 애초에 부록 페이지를 읽지 않도록 자른다.


def extract_raw_pages(pdf_path):
    reader = PdfReader(pdf_path)
    pages = reader.pages[:LAST_CONTENT_PAGE + 1]
    return [page.extract_text() for page in pages]


NOISE_LINE_PATTERNS = [
    r"^정보보호 및 개인정보보호 관리체계 인증제도 안내서$",
    r"^제\d장",
    r"^Ⅰ$", r"^Ⅱ$", r"^Ⅲ$",
    r"^\d+$",
]


def strip_vertical_sidebar_and_noise(lines):
    out = []
    i, n = 0, len(lines)
    while i < n:
        j = i
        short_run = []
        while j < n and lines[j].strip() != "" and len(lines[j].strip()) <= 3:
            short_run.append(lines[j])
            j += 1
        if len(short_run) >= 4:
            i = j
            continue
        line = lines[i]
        stripped = line.strip()
        if stripped == "":
            i += 1
            continue
        if any(re.match(p, stripped) for p in NOISE_LINE_PATTERNS):
            i += 1
            continue
        out.append(line)
        i += 1
    return out


def clean_full_text(pages):
    all_lines = []
    for page_text in pages:
        if not page_text:
            continue
        all_lines.extend(strip_vertical_sidebar_and_noise(page_text.split("\n")))
    return all_lines


ITEM_CODE_RE = re.compile(r"^\s*(\d\.\d+\.\d+)\s+(.+?)\s*$")
HEADERS = ["주요 확인사항", "세부 설명", "증거자료", "결함사례"]  # '인증기준'은 인라인이라 따로 처리


def parse_items(lines):
    blocks = []
    i, n = 0, len(lines)
    while i < n:
        if lines[i].strip() == "항  목":
            j = i + 1
            while j < n and lines[j].strip() == "":
                j += 1
            m = ITEM_CODE_RE.match(lines[j]) if j < n else None
            if m:
                code, title = m.group(1), m.group(2)
                k = j + 1
                while k < n and lines[k].strip() != "항  목":
                    k += 1
                blocks.append((code, title, lines[j + 1:k]))
                i = k
                continue
        i += 1
    return blocks


def split_sections(block_lines):
    sections = {"인증기준": [], "주요 확인사항": [], "세부 설명": [], "증거자료 예시": [], "결함사례": []}
    current = None
    i, n = 0, len(block_lines)
    while i < n:
        line = block_lines[i]
        s = line.strip()
        if current is None and s.startswith("인증기준"):
            # current가 None일 때(블록 맨 처음)만 헤더로 인정.
            # 본문 중간에 "인증기준과의 연계성 고려"처럼 우연히 이 단어로 시작하는
            # 문장이 있으면 여기 걸려서 뒤 내용을 다 삼켜버리는 버그가 있었음.
            current = "인증기준"
            rest = s[len("인증기준"):].strip()
            if rest:
                sections[current].append(rest)
            i += 1
            continue
        if s == "주요 확인사항":
            current = "주요 확인사항"; i += 1; continue
        if s == "세부 설명":
            current = "세부 설명"; i += 1; continue
        if s == "증거자료":
            if i + 1 < n and block_lines[i + 1].strip() == "예시":
                i += 1
            current = "증거자료 예시"; i += 1; continue
        if s == "결함사례":
            current = "결함사례"; i += 1; continue
        if current:
            sections[current].append(line)
        i += 1
    return sections


def join_lines(lines):
    return " ".join(l.strip() for l in lines if l.strip() != "")


def split_by_marker(lines, marker):
    """marker 문자로 시작하는 지점마다 새 항목을 시작. 줄바꿈으로 쪼개진 건 합친다."""
    text = "\n".join(lines)
    # marker가 줄 중간이 아니라 항상 항목 시작에만 나오므로, marker를 기준으로 split
    parts = text.split(marker)
    items = [p.strip().replace("\n", " ") for p in parts if p.strip()]
    # 연속 공백 정리
    items = [re.sub(r"\s+", " ", it) for it in items]
    return items


def _clean(s):
    return re.sub(r"\s+", " ", s).strip()


ORDINAL_CHARS = "가나다라마바사아"
# 법령 조문이 평문으로 쭉 이어질 때(표가 깨진 경우 등) "※", "1.", "가.", "· " 같은
# 목록/주석 표시 앞에서 강제로 줄을 바꿔 가독성을 높인다.
_BREAK_RE = re.compile(
    r"(?<=\S)\s(?=※\s)"  # ※ 주석
    r"|(?<=\S)\s(?=★\s)"  # ★ 강조 주석
    r"|(?<=\S)\s(?=\d{1,2}\.\s[가-힣(])"  # "1. 내용" / "1. (조건)" 같은 번호 목록
    r"|(?<=\S)\s(?=[" + ORDINAL_CHARS + r"]\.\s[가-힣｢])"  # "가. 내용" 같은 가나다 목록
    r"|(?<=\S)\s(?=·\s[가-힣])"  # " · 내용" 같은 중간점 목록 (단어 안의 '수립·이행'과는 공백 여부로 구분됨)
)


def _break_inline_lists(s):
    return _BREAK_RE.sub("\n      ", s)


def format_detail(lines):
    """세부 설명을 1단계()/2단계(▶) 글머리를 살려 문단으로 재조립.
    원문에는 2단계(▶) 안에 또 3단계 글머리( 또는 ' · ')가 숨어 있는 경우가 있어서,
    이것까지 한 단계 더 쪼개야 "표가 깨진 것처럼" 한 줄로 쭉 이어붙는 문제가 없어진다."""
    text = "\n".join(lines)
    top_blocks = [b for b in text.split(SUB_BULLET) if b.strip()]
    paragraphs = []
    for block in top_blocks:
        sub_parts = block.split(SUB_SUB_BULLET)
        head = _break_inline_lists(_clean(sub_parts[0]))
        para = "• " + head
        for sub in sub_parts[1:]:
            # 2단계(▶) 안에 3단계()가 숨어 있을 수 있으므로 한 번 더 쪼갠다
            sub3_parts = sub.split(BULLET)
            sub_head = _break_inline_lists(_clean(sub3_parts[0]))
            if sub_head:
                para += "\n  - " + sub_head
            for sub3 in sub3_parts[1:]:
                sub3 = _break_inline_lists(_clean(sub3))
                if sub3:
                    para += "\n    · " + sub3
        paragraphs.append(para)
    return "\n\n".join(paragraphs).strip()


def main():
    pages = extract_raw_pages(SRC_PDF)
    lines = clean_full_text(pages)
    blocks = parse_items(lines)

    items = []
    for code, title, block_lines in blocks:
        sec = split_sections(block_lines)
        criteria = join_lines(sec["인증기준"])

        # '주요 확인사항' 섹션 안에 '관련 법규'가 인라인으로 섞여 들어오는 경우가 있어 분리
        raw_checks_text = "\n".join(sec["주요 확인사항"])
        law_refs = []
        if "관련 법규" in raw_checks_text:
            before, after = raw_checks_text.split("관련 법규", 1)
            before = before.rstrip()
            if before.endswith("?"):
                pass  # 정상: 질문이 물음표로 끝나고 그 뒤에 '관련 법규'가 붙음
            checks = split_by_marker(before.split("\n"), BULLET)
            law_refs = split_by_marker(after.split("\n"), BULLET)
        else:
            checks = split_by_marker(sec["주요 확인사항"], BULLET)

        detail = format_detail(sec["세부 설명"])
        evidence = split_by_marker(sec["증거자료 예시"], BULLET)
        defects = split_by_marker(sec["결함사례"], BULLET)
        items.append({
            "code": code,
            "title": title,
            "criteria": criteria,
            "checks": checks,
            "law_refs": law_refs,
            "detail": detail,
            "evidence": evidence,
            "defects": defects,
        })

    with open("parsed_items.json", "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    with open("parse_report.txt", "w", encoding="utf-8") as f:
        f.write(f"찾은 항목 수: {len(items)} (기대: 101)\n\n")
        empty_checks = [it["code"] for it in items if not it["checks"]]
        empty_criteria = [it["code"] for it in items if not it["criteria"]]
        leaked = [it["code"] for it in items if "관련 법규" in " ".join(it["checks"])]
        f.write(f"확인사항이 빈 항목: {empty_checks}\n")
        f.write(f"인증기준이 빈 항목: {empty_criteria}\n")
        f.write(f"'관련 법규'가 확인사항에 남아있는 항목(버그 의심): {leaked}\n\n")
        for it in items[:3]:
            f.write(f"==== {it['code']} {it['title']} ====\n")
            f.write(f"인증기준: {it['criteria']}\n")
            f.write(f"확인사항({len(it['checks'])}개):\n")
            for c in it["checks"]:
                f.write(f"  - {c}\n")
            f.write(f"관련법규({len(it['law_refs'])}개): {it['law_refs']}\n")
            f.write(f"증거자료({len(it['evidence'])}개): {it['evidence']}\n")
            f.write(f"결함사례({len(it['defects'])}개):\n")
            for d in it["defects"]:
                f.write(f"  - {d}\n")
            f.write(f"세부설명:\n{it['detail']}\n\n")


if __name__ == "__main__":
    main()
