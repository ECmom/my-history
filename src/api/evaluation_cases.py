# AI 한국사 튜터 검증용 질문 목록

evaluation_cases = [
    {
        "id": 1,
        "keyword": "고려와 몽골",
        "question": "고려는 왜 몽골과 강화했으며 삼별초는 왜 항쟁했나요?",
        "required_terms": [
            "1232", "1259", "1270", "1273",
            "강화도", "삼별초", "개경", "진도", "제주"
        ],
        "required_sources": [
            "삼별초", "고려와 몽골의 강화"
        ],
        "events": {
            "1232": "강화도",
            "1259": "강화",
            "1270": "개경",
            "1273": "진압"
        }
    },
    {
        "id": 2,
        "keyword": "광개토대왕",
        "question": "광개토대왕은 신라의 왕이었나요? 신라와의 관계를 설명해주세요.",
        "required_terms": [
            "고구려", "신라", "왜", "400"
        ],
        "required_sources": [
            "광개토대왕"
        ],
        "events": {
            "400": "신라"
        }
    },
    {
        "id": 3,
        "keyword": "나제동맹",
        "question": "신라와 백제는 언제 왜 나제동맹을 맺었나요?",
        "required_terms": [
            "신라", "백제", "고구려", "433", "남진"
        ],
        "required_sources": [
            "나제동맹"
        ],
        "events": {
            "433": "동맹"
        }
    },
    {
        "id": 4,
        "keyword": "김춘추",
        "question": "김춘추는 누구이며 나당동맹에 어떤 역할을 했나요?",
        "required_terms": [
            "신라", "김춘추", "태종무열왕", "648", "당"
        ],
        "required_sources": [
            "태종무열왕"
        ],
        "events": {
            "648": "당"
        }
    },
    {
        "id": 5,
        "keyword": "삼국 통일",
        "question": "신라가 삼국을 통일하는 과정을 연도순으로 설명해주세요.",
        "required_terms": [
            "백제", "고구려", "당", "660",
            "668", "676", "나당전쟁"
        ],
        "required_sources": [
            "신라의 삼국 통일", "나당전쟁"
        ],
        "events": {
            "660": "백제",
            "668": "고구려",
            "676": "통일"
        }
    }
]


# 단독 실행할 때만 출력
if __name__ == "__main__":

    print("===== AI 평가 문항 확인 =====")

    for case in evaluation_cases:
        print(case["id"], "번:", case["question"])

    print("전체 평가 문항:", len(evaluation_cases))