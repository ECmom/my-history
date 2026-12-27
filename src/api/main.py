
import sqlite3
import json
import urllib.request
import os
import urllib.parse
from fastapi import FastAPI
from fastapi.responses import FileResponse


from fastapi import Query



# FastAPI 앱 생성 (반드시 @app.post 등보다 위에 있어야 합니다)
app = FastAPI(title="모두의 한국사 API")

from src.db.database import DB_PATH, BASE_DIR, get_connection
from src.model.schemas import StudyNoteCreate as NoteRequest, AskRequest, ExamScheduleRequest
from contextlib import closing
import re

@app.get("/items")
def get_items(era: str = Query(default="")):
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        rows = cur.execute(
            "SELECT * FROM history_items WHERE (? = '' OR era = ?) ORDER BY id",
            (era, era)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.get("/notes")
def get_notes(item_id: int):
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                note_content TEXT NOT NULL
            )
            """
        )
        rows = cur.execute(
            "SELECT id,item_id,note_content FROM notes WHERE item_id = ? UNION ALL SELECT id,item_id,note_content FROM study_notes WHERE item_id = ? ORDER BY id DESC", (item_id,item_id)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.post("/notes")
def create_note(req: NoteRequest):
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    try:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                note_content TEXT NOT NULL
            )
            """
        )
        cur.execute(
            "INSERT INTO notes (item_id, note_content) VALUES (?, ?)",
            (req.item_id, req.note_content),
        )
        conn.commit()
        return {"status": "ok"}
    finally:
        conn.close()

@app.get("/")
def root():
    return FileResponse(BASE_DIR / "src" / "app" / "index.html")


@app.post("/ask")
def ask_llm(req: AskRequest):
    # 학습 자료만 검색한다. 개인 메모와 일정은 프롬프트에 넣지 않는다.
    words = re.findall(r"[가-힣0-9]+", req.question)
    terms = {re.sub(r"(에서는|에서|에게|으로|은|는|을|를|이|가|의|와|과)$", "", w)
             if len(w) >= 3 else w for w in words}
    terms -= {"알려줘", "대해", "설명해줘", "정리해줘", "어떤", "무엇인가요"}
    with closing(get_connection()) as conn:
        rows = conn.execute("SELECT title,era,summary FROM history_items").fetchall()
    def score(row):
        return sum(5 * (w in row["title"]) + 2 * (w == row["era"]) +
                   (w in row["summary"]) for w in terms if len(w) >= 2)
    matches = sorted([r for r in rows if score(r)], key=score, reverse=True)[:3]
    sources = [r["title"] + " (" + r["era"] + ")" for r in matches]
    context = "\n".join(r["title"] + " — " + r["summary"] for r in matches)
    instruction = ("다음 학습 자료만 근거로 사용하고 자료에 없는 내용은 없다고 말해." if matches
                   else "이 질문은 학습 자료에 없어. 일반 지식으로 답하되 불확실한 내용은 명시해.")
    prompt = f"너는 한국사 시험 튜터야. 한국어로 중복 없이 핵심 한 문장만 답해. {instruction}\n{context}\n질문 {req.question}"
    payload = {"model": os.getenv("OLLAMA_MODEL", "gemma2:2b"), "prompt": prompt,
               "stream": False, "options": {"temperature": 0.1, "num_predict": 300}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/generate",
        data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            answer = json.load(response)["response"].strip()
            if not answer:
                raise ValueError()
        return {"answer": answer, "sources": sources or ["AI 일반 지식 · 학습 자료 미수록"]}
    except (OSError, ValueError, KeyError):
        return {"answer": "Ollama 응답을 받지 못했습니다. 아래는 학습 DB 검색 결과입니다.\n" +
                (context or "일치하는 자료가 없습니다."), "sources": sources}

# 발급받은 국립중앙도서관 API 키 (환경변수 또는 직접 입력)
NL_API_KEY = os.getenv("NL_API_KEY", "")


@app.get("/library")
def search_library(query: str = Query(..., min_length=1)):
    """국립중앙도서관 OpenAPI 연동 (키가 없으면 안내용 샘플/검색 링크 반환)"""
    encoded_q = urllib.parse.quote(query)

    # 아직 API 키가 없을 때 테스트용 응답
    if not NL_API_KEY:
        return {
            "source": "국립중앙도서관 (키 미설정 - 안내 모드)",
            "query": query,
            "items": [
                {
                    "title": f"'{query}' 관련 도서 검색 결과 보기",
                    "author": "국립중앙도서관",
                    "pub_year": "-",
                    "url": f"https://www.nl.go.kr/NL/contents/search.do?kwd={encoded_q}",
                }
            ],
        }

    # 실제 OpenAPI 호출
    api_url = (
        f"https://www.nl.go.kr/NL/search/openApi/search.do"
        f"?key={NL_API_KEY}&apiType=json&srchTarget=total&kwd={encoded_q}&pageSize=5"
    )
    try:
        with urllib.request.urlopen(api_url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        raw_items = data.get("result", [])
        items = [
            {
                "title": r.get("titleInfo", "").replace("<b>", "").replace("</b>", ""),
                "author": r.get("authorInfo", "저자 미상"),
                "pub_year": r.get("pubYearInfo", ""),
                "url": r.get("detailLink", f"https://www.nl.go.kr/NL/contents/search.do?kwd={encoded_q}"),
            }
            for r in raw_items
        ]
        return {"source": "국립중앙도서관 OpenAPI", "query": query, "items": items}
    except Exception as e:
        return {"source": "국립중앙도서관 (오류)", "query": query, "items": [], "error": str(e)}


@app.get("/papers")
def search_papers(query: str = Query(..., min_length=1)):
    """논문 검색 연동 (RISS 등 API 키 연결 전 기본 구조)"""
    encoded_q = urllib.parse.quote(query)
    return {
        "source": "RISS 학술연구정보서비스 (연동 준비)",
        "query": query,
        "items": [
            {
                "title": f"'{query}' 관련 학술논문 검색 결과 보기",
                "author": "RISS",
                "pub_year": "-",
                "url": f"https://www.riss.kr/search/Search.do?query={encoded_q}",
            }
        ],
    }

@app.get("/quiz")
def get_quiz(exam_round: int = 79, exam_level: str = "기본"):
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        rows = cur.execute(
            """
            SELECT * FROM quiz_questions
            WHERE exam_round = ? AND exam_level = ?
            ORDER BY question_no ASC
            """,
            (exam_round, exam_level),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close() 
def init_exam_schedules_table(cur):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS exam_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_round TEXT NOT NULL,
            apply_period TEXT NOT NULL,
            exam_date TEXT NOT NULL,
            result_date TEXT NOT NULL,
            grade TEXT NOT NULL
        )
        """
    )


@app.get("/exam-schedules")
def get_exam_schedules():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        init_exam_schedules_table(cur)
        rows = cur.execute(
            "SELECT * FROM exam_schedules ORDER BY id ASC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.post("/exam-schedules")
def create_exam_schedule(req: ExamScheduleRequest):
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    try:
        init_exam_schedules_table(cur)
        cur.execute(
            """
            INSERT INTO exam_schedules (exam_round, apply_period, exam_date, result_date, grade)
            VALUES (?, ?, ?, ?, ?)
            """,
            (req.exam_round, req.apply_period, req.exam_date, req.result_date, req.grade),
        )
        conn.commit()
        return {"status": "ok"}
    finally:
        conn.close()


@app.put("/exam-schedules/{schedule_id}")
def update_exam_schedule(schedule_id: int, req: ExamScheduleRequest):
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    try:
        init_exam_schedules_table(cur)
        cur.execute(
            """
            UPDATE exam_schedules
            SET exam_round = ?, apply_period = ?, exam_date = ?, result_date = ?, grade = ?
            WHERE id = ?
            """,
            (req.exam_round, req.apply_period, req.exam_date, req.result_date, req.grade, schedule_id),
        )
        conn.commit()
        return {"status": "ok"}
    finally:
        conn.close()


@app.delete("/exam-schedules/{schedule_id}")
def delete_exam_schedule(schedule_id: int):
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    try:
        init_exam_schedules_table(cur)
        cur.execute("DELETE FROM exam_schedules WHERE id = ?", (schedule_id,))
        conn.commit()
        return {"status": "ok"}
    finally:
        conn.close()        
