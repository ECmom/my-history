"""한국사 주제별 제목 점검. DB는 조회만 하고 결과는 JSON으로 저장합니다."""
import json
import re
from pathlib import Path

from src.db.supabase_db import get_client


# 시대별 첫 점검 목록입니다. 원하는 주제를 따옴표 안에 추가할 수 있습니다.
topics = {
    "선사·고조선": ["구석기시대", "신석기시대", "청동기시대", "고조선"],
    "삼국": ["광개토대왕", "진흥왕", "근초고왕", "김유신"],
    "통일신라·발해": ["신문왕", "장보고", "대조영", "발해"],
    "고려": ["서희", "최충헌", "삼별초", "공민왕"],
    "조선": ["세종대왕", "훈민정음", "임진왜란", "병자호란"],
    "근대": ["강화도조약", "동학농민운동", "3·1운동", "국채보상운동"],
    "현대": ["광복", "6·25전쟁", "4·19혁명", "12·12군사반란",
             "5·18민주화운동", "6월항쟁"],
}

# 같은 주제의 다른 제목
aliases = {
    "광개토대왕": ["광개토왕"],
    "세종대왕": ["세종"],
    "강화도조약": ["조일수호조규"],
    "6·25전쟁": ["한국전쟁"],
    "5·18민주화운동": ["5·18광주민주화운동", "광주민주화운동"],
    "6월항쟁": ["6월민주항쟁"],
}


def normalize(text):
    # 비교할 때만 공백과 구분 기호를 지웁니다.
    return re.sub(r"[\s·ㆍ.・]", "", text or "")


def read_titles():
    db = get_client()
    rows = []
    while True:
        start = len(rows)
        result = (
            db.table("history_items")
            .select("id,title,era", count="exact")
            .order("id")
            .range(start, start + 499)
            .execute()
        )
        rows.extend(result.data)
        print("조회:", len(rows), "/", result.count)
        if result.count is None or result.count == 0:
            raise ValueError("조회 건수와 DB 읽기 권한을 확인하세요.")
        if len(rows) == result.count:
            break
        if not result.data or len(rows) > result.count:
            raise ValueError("자료 수가 달라졌습니다. 다시 실행하세요.")
    return rows


def main():
    rows = read_titles()
    report = []
    counts = {"제목 일치": 0, "관련 제목만": 0, "제목 미확인": 0}

    for era, names in topics.items():
        for name in names:
            keys = [normalize(s) for s in [name] + aliases.get(name, [])]
            exact = []
            related = []
            for row in rows:
                title = normalize(row["title"])
                if title in keys:
                    exact.append(row)
                elif any(key in title for key in keys):
                    related.append(row)

            if exact:
                status = "제목 일치"
            elif related:
                status = "관련 제목만"
            else:
                status = "제목 미확인"

            counts[status] += 1
            print(era, "|", name, "|", status)
            report.append({"시대": era, "주제": name, "결과": status,
                           "일치": exact, "관련 후보": related})

    output = Path("history_check.json")
    data = {"DB 자료 수": len(rows), "점검 주제 수": len(report),
            "집계": counts, "상세": report}
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("===== 제목 점검 완료 =====")
    print("점검 주제 수:", len(report))
    for label, number in counts.items():
        print(label, number, "건")
    print("저장 위치:", output.resolve())


if __name__ == "__main__":
    main()
