import json
from pathlib import Path

# 프로젝트 폴더에서 평가 결과 읽기
root = Path(__file__).resolve().parents[2]

with (root / "tutor_gpt_results.json").open(
    encoding="utf-8-sig"
) as f:
    rows = json.load(f)

if not rows:
    raise ValueError("평가 결과가 비어 있습니다.")

# 평가 지표 설정
metrics = {
    "keyword_pct": "키워드 포함률",
    "event_pct": "연도·사건 일치율",
    "recall_at_3_pct": "검색 재현율@3"
}

print("평가 문항 수:", len(rows))

# 지표별 평균 계산
for key, label in metrics.items():

    total = 0
    review = []

    for row in rows:
        total += row[key]

        if row[key] < 100:
            review.append(row["id"])

    average = total / len(rows)

    # 막대그래프 생성
    blocks = round(average / 5)
    bar = "█" * blocks + "░" * (20 - blocks)

    print(f"\n{label} {average:.2f}%")
    print(bar)
    print("100% 미만 문항:", review)
    # 문항별 상세 평가
print("\n===== 문항별 상세 평가 =====")

details = []

for row in rows:

    print("\n문항번호:", row["id"])
    print("질문:", row["question"])

    for key, label in metrics.items():

        score = row[key]

        blocks = round(score / 5)
        bar = "█" * blocks + "░" * (20 - blocks)

        print(f"{label}: {score}%")
        print(bar)

    details.append({
        "id": row["id"],
        "question": row["question"],
        "keyword_pct": row["keyword_pct"],
        "event_pct": row["event_pct"],
        "recall_at_3_pct": row["recall_at_3_pct"]
    })


# 전체 평균 집계
averages = {}

for key in metrics:

    total = sum(row[key] for row in rows)
    averages[key] = round(total / len(rows), 2)


# 웹 화면용 데이터 구성
summary = {
    "total": len(rows),
    "averages": averages,
    "details": details
}


# JSON 파일 저장
with (root / "tutor_summary.json").open(
    "w", encoding="utf-8"
) as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

print("\n===== 평가 결과 저장 완료 =====")
