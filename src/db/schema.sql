-- 한국사 핵심 학습 항목 테이블
CREATE TABLE IF NOT EXISTS history_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    era TEXT NOT NULL,                 -- 시대 (예: 삼국, 고려, 조선)
    category TEXT NOT NULL,            -- 분류 (예: 정치, 경제, 사회, 문화·사상)
    title TEXT NOT NULL,               -- 핵심 주제 (예: 불국사 창건, 경국대전)
    summary TEXT NOT NULL,             -- 객관적 사실 위주의 핵심 요약
    source_url TEXT,                   -- 우리역사넷 등 공식 자료 링크
    exam_url TEXT,                     -- 한국사능력검정시험 관련 링크
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 개인 학습 노트 테이블
CREATE TABLE IF NOT EXISTS study_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL,
    note_content TEXT NOT NULL,        -- 개인 정리 및 암기 팁
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (item_id) REFERENCES history_items(id) ON DELETE CASCADE
);

-- 초기 샘플 데이터 (시대별 한능검 핵심 사건·인물 10선)
INSERT OR IGNORE INTO history_items (id, era, category, title, summary, source_url, exam_url)
VALUES
(1, '통일신라', '문화·사상', '불국사와 석굴암', '신라 경덕왕 때 김대성이 창건을 시작하여 완성된 불교 건축물과 석굴 사원.', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/'),
(2, '삼국', '정치', '광개토대왕의 정복 활동', '고구려의 영토를 만주와 한반도 중부까지 넓히고 신라에 침입한 왜구를 격퇴함. (연호: 영락)', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/'),
(3, '삼국', '정치', '근초고왕과 백제의 전성기', '마한을 병합하고 고구려의 평양성을 공격해 고국원왕을 전사시킴. 동진·가야·왜와 교류함.', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/'),
(4, '고려', '정치', '서희의 외교 담판', '거란(요)의 1차 침입 때 소손녕과 담판하여 강동 6주를 획득하고 영토를 확장함.', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/'),
(5, '고려', '문화·사상', '팔만대장경 조판', '몽골의 침입을 불교의 힘으로 극복하고자 강화도에서 제작한 목판 대장경.', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/'),
(6, '조선', '정치', '경국대전 완성', '세조 때 편찬을 시작해 성종 때 반포·완성된 조선의 기본 법전. 유교적 법치 국가의 기틀 마련.', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/'),
(7, '조선', '문화·사상', '훈민정음 창제 (세종)', '백성이 쉽게 글을 읽고 쓸 수 있도록 세종이 창제하여 1446년에 반포한 문자.', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/'),
(8, '조선', '경제', '대동법 시행', '공납의 폐단을 시정하기 위해 토지 결수에 따라 쌀·베·동전으로 납부하게 한 제도. (공인 등장)', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/'),
(9, '근대', '정치', '갑오개혁 (1894)', '군국기무처를 중심으로 과거제 폐지, 신분제 폐지, 조혼 금지, 과부 재가 허용 등을 추진함.', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/'),
(10, '현대', '정치', '5·10 총선거 (1948)', '유엔의 결의에 따라 남한에서 실시된 최초의 보통·평등·직접·비밀 선거. 제헌 국회 구성.', 'https://contents.history.go.kr/', 'https://www.historyexam.go.kr/');
-- 한능검 기출문제 테이블
CREATE TABLE IF NOT EXISTS quiz_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_round INTEGER NOT NULL,       -- 회차 (예: 79)
    exam_level TEXT NOT NULL,          -- 급수/유형 (예: 기본, 심화)
    question_no INTEGER NOT NULL,      -- 문항 번호 (예: 1~50)
    question_text TEXT NOT NULL,       -- 문제 지문
    choice_1 TEXT NOT NULL,            -- 보기 1
    choice_2 TEXT NOT NULL,            -- 보기 2
    choice_3 TEXT NOT NULL,            -- 보기 3
    choice_4 TEXT NOT NULL,            -- 보기 4
    answer INTEGER NOT NULL,           -- 정답 번호 (1~4)
    explanation TEXT,                  -- 해설
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 초기 기출문제 데이터 (제79회 기본 1~5번)
INSERT OR IGNORE INTO quiz_questions
(id, exam_round, exam_level, question_no, question_text, choice_1, choice_2, choice_3, choice_4, answer, explanation)
VALUES
(1, 79, '기본', 1, '(청동 방울, 청동검, 민무늬 토기) 사유 재산과 계급이 발생한 이 시대의 생활 모습으로 가장 적절한 것은? [1점]', '덩이쇠를 화폐처럼 사용하였다.', '불을 처음으로 사용하기 시작하였다.', '주로 동굴이나 바위 그늘에서 살았다.', '반달돌칼을 사용하여 곡식을 수확하였다.', 4, '제시된 유물은 청동기 시대 유물입니다. 청동기 시대에는 반달돌칼로 벼 등의 곡식을 수확하였습니다.'),
(2, 79, '기본', 2, '''범금 8조''로 사회 질서를 유지하였던 나라에 대한 설명으로 옳은 것은? [1점]', '졸본에 도읍을 정하였다.', '서옥제라는 풍습이 있었다.', '한의 침략으로 멸망하였다.', '낙랑과 왜에 철을 수출하였다.', 3, '범금 8조는 고조선의 법입니다. 고조선은 기원전 108년 한 무제의 침략으로 멸망하였습니다.'),
(3, 79, '기본', 3, '백제 사람들이 한강 근처에 여러 종류의 흙과 재료를 번갈아 다져가며 층층이 쌓아 올린 문화유산은? [3점]', '공산성', '풍납동 토성', '삼년산성', '용장성', 2, '백제 한성 시기에 흙을 층층이 다져(판축 기법) 한강 근처에 쌓은 성은 풍납동 토성입니다.'),
(4, 79, '기본', 4, '신라 제24대 왕으로 황룡사를 짓고 한강 유역을 차지하며 순수비를 세운 왕의 업적으로 옳은 것은? [2점]', '금관가야를 복속함', '천리장성을 축조함', '교육 기관인 국학을 설립함', '화랑도를 국가적인 조직으로 개편함', 4, '제시된 왕은 신라 진흥왕입니다. 진흥왕은 화랑도를 국가적인 조직으로 개편하였습니다.'),
(5, 79, '기본', 5, '다음 중 고구려의 고분 벽화로 적절하지 않은 것은? [2점]', '안악 3호분 벽화', '정효 공주 무덤 벽화', '무용총 벽화', '수산리 고분 벽화', 2, '정효 공주 무덤 벽화는 발해의 고분 벽화입니다.');