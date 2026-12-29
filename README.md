# 모두의 한국사

한국사능력검정시험을 준비하는 학습자가 시대별로 공부하고, 기출문제를 풀고, 기억나지 않는 용어를 질문할 수 있는 웹 앱입니다.

[배포 앱 열기](https://my-history-zs56.onrender.com/) · [프로젝트 요약서](PROJECT_SUMMARY.md) · [저장소](https://github.com/ECmom/my-history)

## 사용 흐름

1. AI 튜터에서 키워드에 ‘고려와 몽골’을 넣고 “고려는 왜 몽골과 강화했으며 삼별초는 왜 항쟁했나요?”라고 질문합니다. 답변 아래에서 참고 자료를 확인합니다.
2. 내 대화 기록에서 같은 브라우저 세션의 최근 20건을 조회합니다. ‘그럼’ 등으로 시작하는 후속 질문에는 직전 질문을 모델에 함께 전달합니다. 이전 답변 전체를 자동으로 이어 붙이지는 않습니다.
3. 기출 & 출제경향에서 제81회 심화 50문항을 풉니다. 6·18·25번은 이미지 보기입니다. 시대별 출제 비율, 시대 분류 실험, GPT 튜터 평가를 각각 확인할 수 있습니다.
4. 시험 정보 탭에서 2027년 회차별 일정과 지도를 확인합니다. 화면에 입력된 일정과 개인이 등록하는 일정을 구분합니다. 변경 사항은 [공식 공지](https://www.historyexam.go.kr/pst/view.do?bbs=noti&pst_sno=1000030163)에서 확인합니다.

## 검색과 답변 생성

1. **수집과 보강** — 백과사전 자료를 수집하고 출처 고유번호와 제목을 확인합니다. 보완 자료는 미리보기 후 저장합니다. 별도 스크립트가 벡터가 없는 자료의 제목·요약·본문을 1,536차원 임베딩으로 변환합니다.
2. **하이브리드 검색** — 현재 질문 속 자료 제목을 찾습니다. 입력한 키워드가 있으면 제목·요약·본문을 부분 일치로 검색합니다. 키워드 입력 여부와 관계없이 질문을 `text-embedding-3-small`로 변환해 pgvector에서 최대 10건을 요청합니다.
3. **재정렬** — 제목과 요약이 같은 후보를 합칩니다. 질문에서 발견한 제목, ‘와/과’로 분리한 검색어의 일치 개수, 제목과 키워드의 완전 일치 여부 순으로 우선순위를 정합니다.
4. **생성** — 상위 3건까지 시대·제목·요약과 본문 앞 2,000자를 모델에 전달합니다. 프롬프트에는 사실 확인 규칙과 예시를 포함합니다. 같은 세션에서 도움이 됐다고 표시한 최근 답변 최대 2건도 예시로 사용합니다. 답변 아래 참고 자료는 모델에 제공한 후보 목록입니다.

**개선 사례** — ‘고려와 몽골’ 검색에서 ‘삼별초’가 빠져 강화도 천도와 화친을 혼동한 답변이 나왔습니다. 검색 후보를 통합하고 [고려의 대몽항쟁](https://encykorea.aks.ac.kr/Article/E0049619)을 바탕으로 ‘고려와 몽골의 강화’ 자료를 추가했습니다. 이후 두 자료가 함께 선택됐고, 해당 GPT 답변에서 1259년 강화와 1270년 개경 환도를 구분했습니다.

## 시대 분류 실험

질문은 **이미 정답을 아는 기출문제를 어느 시대에 배치할 수 있는가**입니다. 문제와 정답 보기를 활용해 예측한 시대를 자체 기준표와 대조했습니다. 이미지 보기 3문항은 제외했습니다. 아래 수치는 시험 정답을 맞힌 비율과 구분합니다.

| 답변 모델 | 참고자료 없음 | 키워드 RAG | 벡터 RAG |
|---|---:|---:|---:|
| Ollama · gemma2:2b | 15/47 (31.91%) | 22/47 (46.81%) | 20/47 (42.55%) |
| OpenAI GPT | 43/47 (91.49%) | **45/47 (95.74%)** | 42/47 (89.36%) |

GPT에서 키워드 조건은 기본 조건보다 2문항 더 맞혔고, 벡터 조건은 1문항 덜 맞혔습니다. 키워드 조건에서는 25문항에만 참고자료를 적용했고 나머지는 기존 결과를 사용했습니다. 벡터 조건에서는 47문항 모두에 같은 문항별 자료를 두 모델에 제공했습니다. 단일 회차이고 자료 적용 범위도 달라 검색 방식의 일반적인 우열을 판단하기 어렵습니다.

## GPT 튜터 답변과 검색 평가

자체 검증 질문 5개에 GPT가 답한 결과입니다. 각 문항에서 백분율을 구한 뒤 문항별로 같은 가중치를 주어 평균을 냈습니다.

| 질문 주제 | 키워드 포함률 | 연도·사건 일치율 | 필수 자료 재현율@3 |
|---|---:|---:|---:|
| 고려는 왜 몽골과 강화했으며 삼별초는 왜 항쟁했나요? | 88.89% | 75% | 100% |
| 광개토대왕은 신라의 왕이었나요? 신라와의 관계를 설명해주세요. | 100% | 100% | 100% |
| 신라와 백제는 언제 왜 나제동맹을 맺었나요? | 100% | 100% | 100% |
| 김춘추는 누구이며 나당동맹에 어떤 역할을 했나요? | 100% | 100% | 100% |
| 신라가 삼국을 통일하는 과정을 연도순으로 설명해주세요. | 100% | 100% | 50% |
| **문항 평균** | **97.78%** | **95.00%** | **90.00%** |

- **키워드 포함률**은 미리 정한 단어와 숫자 중 답변에서 찾은 비율입니다.
- **연도·사건 일치율**은 마침표로 나눈 한 구간에서 연도와 지정 표현이 함께 등장한 비율입니다. 부정문이나 인과관계 오류도 통과할 수 있습니다.
- **필수 자료 재현율@3**은 지정한 자료 제목 중 상위 3건에 포함된 비율입니다. 함께 검색된 나머지 자료가 모두 적절하다는 뜻은 아닙니다.

1번은 1232년이 빠졌습니다. 5번은 필수 자료 2개 중 ‘신라의 삼국 통일’만 찾았고 ‘나당전쟁’은 놓쳤습니다. 대신 ‘후삼국 통일’과 ‘유금필’이 포함됐습니다. 이 결과는 소규모 점검용입니다. 답변 전체의 사실성은 별도로 검토해야 합니다.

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
SESSION_SECRET=
SUPABASE_URL=
SUPABASE_KEY=
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
NL_API_KEY=
```

| 설정 | 용도 |
|---|---|
| SESSION_SECRET | 서버 시작에 필요한 세션 서명용 비밀값. 로컬과 Render에 각각 별도의 임의 값을 설정합니다. |
| SUPABASE_URL / SUPABASE_KEY | 검색 자료, 세션별 대화 기록, 81회 문항과 통계에 접근할 서버 설정 |
| OPENAI_API_KEY | GPT 답변 및 질문 임베딩. Ollama를 선택해도 벡터 검색은 OpenAI를 호출합니다. |
| OPENAI_MODEL | GPT 답변용 모델. 생략하면 코드 기본값은 gpt-4.1-mini입니다. |
| NL_API_KEY | 국립중앙도서관 검색 연동에 선택적으로 사용합니다. |

가상환경에서 `python -c "import secrets; print(secrets.token_hex(32))"`로 서명용 값을 생성할 수 있습니다. 서버를 다시 켤 때도 같은 환경에서는 기존 값을 유지합니다. 임베딩 일괄 생성 스크립트에는 `python -m pip install tiktoken`이 추가로 필요합니다.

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

| history_chat_logs | id, session_id, question, answer, keyword, provider, model, evidence, helpful, created_at. 대화와 평가를 세션별로 조회합니다. |

SQLite 초기화만으로 Supabase 데이터는 생성되지 않습니다. 별도 DB 스키마, 함수 및 자료를 준비해야 전체 기능을 재현할 수 있습니다.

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

| src/api/title_search.py · src/api/hybrid_search.py | 질문 속 제목 탐색, 후보 통합 및 순위 결정 |
| src/db/chat_store.py | 세션별 기록 저장, 조회, 평가 및 예시 선택 |
| src/db/enrich_history.py · src/api/embedding_history.py | 학습 자료 추가 전 중복 확인 및 누락된 임베딩 생성 |
| src/api/evaluation_cases.py · src/api/evaluate_tutor.py · src/api/evaluate_summary.py | 검증 기준, 자동 채점, 웹 그래프용 집계 |
| tutor_summary.json | GPT 검증 5문항의 평균 및 문항별 지표 |

## 평가 재실행

저장소 루트에서 가상환경을 활성화한 뒤 실행합니다. 웹 그래프는 집계 파일만 읽습니다. 그래프를 확인하기 위해 유료 평가를 다시 실행할 필요는 없습니다.

```powershell
python -m src.api.evaluation_cases
python -m src.api.evaluate_tutor --gpt
python -m src.api.evaluate_summary
```

두 번째 명령은 GPT와 임베딩 API를 호출하며 기존 `tutor_gpt_results.json`을 덮어씁니다. 기존 결과를 보존하려면 먼저 복사합니다. 세 번째 명령은 저장된 결과를 집계해 `tutor_summary.json`을 만듭니다. [집계 API](http://127.0.0.1:8000/tutor-evaluation)에서 확인합니다.

## 배포와 데이터 관리

- Render의 저장소 루트 기준 빌드 명령은 `pip install -r requirements.txt`, 시작 명령은 `uvicorn src.api.main:app --host 0.0.0.0 --port $PORT`입니다. 서버 시작 전 환경변수와 DB를 준비합니다.
- 화면과 API는 로컬에서 확인했습니다. 배포 버전은 Render의 최신 커밋과 응답을 별도로 확인합니다. Render에서 로컬 Ollama 서버를 직접 사용할 수 없습니다.
- SQLite에는 학습 카드, 노트, 개인 일정과 기존 회차를 저장합니다. 원격 배포에서는 파일의 영속성을 별도로 확인합니다.
- 질문과 답변, 근거는 Supabase에 기록됩니다. 세션 단위로 구분하며 로그인 계정으로 사용자를 식별하지 않습니다. 최근 20건은 화면 조회 한도입니다. 개인정보를 질문에 입력하지 마세요.
- `.env`, 비밀키, 개인 대화와 운영 DB 덤프는 저장소에서 제외합니다.

## 자료 출처

[한국민족문화대백과사전](https://encykorea.aks.ac.kr/) · [국사편찬위원회 한국사능력검정시험](https://www.historyexam.go.kr/) 제81회 심화 문제 및 정답. 시대 기준표와 모델별 비교 결과는 프로젝트에서 작성한 자체 분석입니다.
