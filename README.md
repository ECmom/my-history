# 모두의 한국사

한국사능력검정시험을 준비하는 학습자가 시대별로 공부하고, 기출문제를 풀고, 기억나지 않는 용어를 질문할 수 있는 웹 앱입니다.

[배포 앱 열기](https://my-history-zs56.onrender.com/) · [프로젝트 요약서](PROJECT_SUMMARY.md) · [저장소](https://github.com/ECmom/my-history)

## 직접 사용해 보기

1. **AI 한국사 튜터**에서 키워드를 비우고 “고려 시대 몽골에 끝까지 저항한 군사 조직은?”이라고 질문합니다. 답변의 ‘삼별초’와 하단 참고자료를 함께 확인합니다.
2. 키워드에 **삼별초**를 넣고 같은 질문을 합니다. 검색된 자료의 제목과 답변이 달라지는지 비교합니다.
3. **기출 & 출제경향 → 81회 심화**에서 보기를 눌러 채점합니다. 6·18·25번에는 이미지 보기가 있습니다.
4. **시대별 출제 비율**은 한 회차 50문항의 분포이고, **AI 모델별 시대 분류 정확도 비교**는 그중 텍스트 47문항의 실험 결과입니다.

## 어떻게 작동하나요?

- **수집과 저장** — 한국민족문화대백과사전 자료를 수집하고 출처와 고유번호로 중복을 확인했습니다. 제출 시점의 Supabase 검색 자료는 직접 보완한 항목을 포함해 3,237건입니다.
- **검색 증강 생성(RAG)** — 키워드가 있으면 제목·요약·본문 순으로 부분 일치 검색을 합니다. 비어 있으면 OpenAI의 `text-embedding-3-small`로 질문을 1,536차원 벡터로 바꾸고 pgvector에서 코사인 거리가 가까운 자료를 찾습니다. 검색 후보 10건 중 앞의 3건을 사용합니다.
- **답변 생성** — 최대 3건의 시대·제목·설명·본문 일부를 질문과 함께 모델에 보냅니다. 프롬프트에 가상의 역사 사례와 사실 확인 규칙을 넣었습니다. 참고자료 목록은 모델에 제공된 자료이며 각 문장의 사실성을 보증하지 않습니다.
- **화면과 저장소** — HTML·CSS·JavaScript 화면이 FastAPI를 호출합니다. SQLite는 학습 카드·노트·시험 일정·기존 회차를, Supabase는 튜터 검색 자료와 제81회 심화 문항을 담당합니다.

## 시대 분류 실험

질문은 **이미 정답을 아는 기출문제를 어느 시대에 배치할 수 있는가**입니다. 문제와 정답 보기를 활용해 예측한 시대를 자체 기준표와 대조했습니다. 이미지 보기 3문항은 제외했습니다. 아래 수치는 시험 정답을 맞힌 비율과 구분합니다.

| 답변 모델 | 참고자료 없음 | 키워드 RAG | 벡터 RAG |
|---|---:|---:|---:|
| Ollama · gemma2:2b | 15/47 (31.91%) | 22/47 (46.81%) | 20/47 (42.55%) |
| OpenAI GPT | 43/47 (91.49%) | **45/47 (95.74%)** | 42/47 (89.36%) |

GPT에서 키워드 조건은 기본 조건보다 2문항 더 맞혔고, 벡터 조건은 1문항 덜 맞혔습니다. 키워드 조건에서는 25문항에만 참고자료를 적용했고 나머지는 기존 결과를 사용했습니다. 벡터 조건에서는 47문항 모두에 같은 문항별 자료를 두 모델에 제공했습니다. 단일 회차이고 자료 적용 범위도 달라 검색 방식의 일반적인 우열을 판단하기 어렵습니다.

## 설치와 설정

Windows PowerShell과 Python 3.12 기준입니다. 배포 앱만 사용한다면 설치할 필요가 없습니다.

```powershell
git clone https://github.com/ECmom/my-history.git
cd my-history
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

최상위 폴더에 `.env`를 만들고 사용하는 기능에 맞게 값을 채웁니다. 키는 공유하거나 커밋하지 않습니다.

```dotenv
SUPABASE_URL=
SUPABASE_KEY=
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
NL_API_KEY=
```

| 설정 | 용도 |
|---|---|
| SUPABASE_URL / SUPABASE_KEY | 검색 자료, 81회 문항과 통계에 접근할 서버 설정 |
| OPENAI_API_KEY | GPT 답변 및 질문 임베딩. Ollama를 선택해도 벡터 검색은 OpenAI를 호출합니다. |
| OPENAI_MODEL | GPT 답변용 모델. 생략하면 코드 기본값은 gpt-4.1-mini입니다. |
| NL_API_KEY | 국립중앙도서관 검색 연동에 선택적으로 사용합니다. |

로컬 답변 모델을 이용하려면 Ollama에서 `ollama pull gemma2:2b`를 실행하고 로컬 서비스가 11434번 포트에서 동작하는지 확인합니다.

## DB와 첫 데이터 준비

새 로컬 환경에서 저장소 최상위 폴더를 기준으로 실행합니다.

```powershell
.\.venv\Scripts\python.exe -c "from src.db.database import init_db; init_db()"
.\.venv\Scripts\python.exe -m src.db.seed_history
.\.venv\Scripts\python.exe -m src.db.seed_quiz
```

이 명령은 로컬 SQLite 파일과 예제 자료를 준비합니다. 별도 Supabase 프로젝트를 쓰려면 아래 데이터와 함수가 추가로 필요합니다.

| Supabase 구성 | 역할 |
|---|---|
| history_items | id, era, title, summary, content, embedding 등. 벡터 열은 vector(1536)입니다. |
| match_history(query_embedding, match_count) | pgvector로 검색해 id, era, title, summary, content, similarity를 반환합니다. |
| quiz_questions | 81회 심화 문항, 보기 1~5, 보기 형식, 정답, 시대 등을 저장합니다. |

앱 커밋 `adcde75`에는 운영 DB 덤프, Supabase 초기화 SQL 전체, 수집·평가 스크립트와 개별 분류 결과가 포함되지 않았습니다. 복제만으로 전체 실험을 재현할 수 없습니다. 모델 비교 그래프는 저장소의 집계 JSON을 사용합니다.

## 실행

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --reload --port 8000
```

[로컬 화면](http://127.0.0.1:8000/) · [API 문서](http://127.0.0.1:8000/docs) · [저장된 실험 결과](http://127.0.0.1:8000/model-comparison)

## 파일 역할

| 경로 | 역할 |
|---|---|
| src/app/index.html | 학습 화면, 튜터, 기출문제, 그래프 |
| src/api/main.py · src/model/schemas.py | API 경로와 요청값 검증 |
| src/api/llm_api.py · src/api/vector_search.py | 모델 호출, 프롬프트 구성, 임베딩 및 검색 |
| src/db/supabase_db.py | Supabase 연결과 키워드 검색 |
| src/db/database.py · src/db/schema.sql | SQLite 연결과 테이블 생성 |
| quiz_data/81_모델비교.json · quiz_data/choices/ | 6개 조건의 집계와 이미지 보기 15개 |

## 배포와 확인 기록

Render 웹 서비스 `my-history` · 브랜치 `main` · 앱 커밋 `adcde75` · 경로 기준은 저장소 루트입니다. 실제 Render 대시보드의 Root Directory 설정값은 별도로 확인하지 않았습니다.

- 루트 기준 설치 명령은 `pip install -r requirements.txt`, 서버 시작 명령은 `uvicorn src.api.main:app --host 0.0.0.0 --port $PORT`입니다. 새 환경에서는 SQLite 초기화와 서버 환경변수 설정도 필요합니다.
- 배포 시 81회 심화 50문항, 이미지 보기 응답, 6개 실험 결과, 빈 키워드 질문에 대한 삼별초 답변을 확인했습니다. onrender.com 화면은 GPT를 기본 선택하고 로컬 Ollama 선택을 막습니다.
- 키워드 입력이 강제되면 배포 커밋과 서버의 AskRequest 필수 필드를 확인합니다. 최신 버전은 question과 choice만 필수입니다. 이후 브라우저에서 Ctrl+F5로 새로고침합니다.
- 삼별초 검색에서 몽골에 협력한 홍복원도 상위에 나왔습니다. 답변에는 항쟁 시작 연도를 조직 시기로 혼동한 사례가 있었습니다. 학습 시 [삼별초 원문](https://encykorea.aks.ac.kr/Article/E0026604)처럼 출처와 대조합니다.

## 자료 출처

[한국민족문화대백과사전](https://encykorea.aks.ac.kr/) · [국사편찬위원회 한국사능력검정시험](https://www.historyexam.go.kr/) 제81회 심화 문제 및 정답. 시대 기준표와 모델별 비교 결과는 프로젝트에서 작성한 자체 분석입니다.
