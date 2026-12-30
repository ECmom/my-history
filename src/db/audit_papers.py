"""PDF 정답표와 웹에서 사용하는 문항 데이터를 비교한다."""
import json
import re
import sys
from pathlib import Path

def read_key(f):
    from pypdf import PdfReader
    text=PdfReader(f).pages[0].extract_text()
    pairs=re.findall(r'(\d+)\s*([①②③④⑤])\s*([123])',text)
    key={int(n):('①②③④⑤'.index(a)+1,int(s)) for n,a,s in pairs}
    if len(pairs)!=50 or sorted(key)!=list(range(1,51)) or sum(s for a,s in key.values())!=100:
        raise ValueError(f"정답표 형식 확인: {f.name}")
    return key

def audit(folder):
    source = Path(__file__).resolve().parents[2] / "quiz_data" / "papers.json"
    papers = json.loads(source.read_text(encoding="utf8"))
    for code, rows in papers.items():
        level = "기본" if code.endswith("b") else "심화"
        label = code[:2] + "회"
        files = [p for p in folder.glob("*.pdf")
                 if label in p.name and level in p.name and "문제" not in p.name]
        if len(files) != 1:
            raise ValueError(f"{label} {level} 정답표 파일 수 확인")
        key = read_key(files[0])
        if [q["question_no"] for q in rows] != list(range(1, 51)):
            raise ValueError(f"{label} {level} 문항 번호 확인")
        for q in rows:
            n = q["question_no"]
            if (q["answer"], q["score"]) != key[n]:
                raise ValueError(f"{label} {level} {n}번 정답 또는 배점 불일치")
            if not (0 <= q["top"] < q["bottom"] <= 2100 and 1 <= q["page"] <= 12):
                raise ValueError(f"{label} {level} {n}번 문항 위치 확인")
        print(label, level, "50문항 정답·배점 일치")
    print("검사 완료", len(papers), "회분", sum(map(len,papers.values())), "문항")


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
