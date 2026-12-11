/*
  ┌──────────────────────────────────────────────────────────┐
  │  핸드북 목록 — 새 글을 올릴 때는 이 파일만 고치면 됩니다.   │
  │  아래 { ... } 묶음 하나가 표지의 카드 하나가 됩니다.        │
  │  맨 위에 넣은 것이 맨 위에 보입니다.                        │
  └──────────────────────────────────────────────────────────┘

  항목 설명
    id        : 폴더 이름과 같게 (영문 소문자·하이픈)
    no        : 번호 (표지에 "01"처럼 표시)
    category  : 분류. 같은 이름끼리 필터 버튼으로 묶입니다.
    title     : 제목
    subtitle  : 부제 (한 줄)
    summary   : 소개 (두세 문장)
    reader    : 대상 독자
    version   : 판 번호
    date      : 공개·수정일 (YYYY-MM-DD)
    length    : 분량 안내
    status    : "published" (공개) 또는 "draft" (준비 중, 흐리게 표시)
    links     : 버튼 목록. label 은 버튼 글자, href 는 연결할 주소
                primary: true 를 넣으면 검은 버튼
*/
window.CATALOG = [
  {
    id: "agent-guide",
    no: "01",
    category: "에이전트",
    title: "에이전트는 한 명이면 충분하다",
    subtitle: "단독 에이전트와 멀티 에이전트 팀, 구축과 활용",
    summary: "실제 테스트 결과로 두 방식을 비교하고, 일반 업무와 IP 업무에 맞게 단독 에이전트 + 리뷰어 + 사람 승인 체계를 구축하는 방법을 정리했습니다. CLAUDE.md와 리뷰어 프롬프트 템플릿을 함께 제공합니다.",
    reader: "AI 에이전트를 업무에 들이려는 기업 실무자, IP 부서 담당자",
    version: "1.0",
    date: "2026-11-06",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "agent-guide/", primary: true },
      { label: "템플릿 내려받기", href: "agent-guide/templates/" }
    ]
  },
  {
    id: "prompt-basics",
    no: "02",
    category: "프롬프트",
    title: "보고서 초안을 AI에게 맡기는 프롬프트 5원칙",
    subtitle: "역할 · 맥락 · 형식 · 예시 · 검증",
    summary: "“요약해 줘” 한 줄 대신 다섯 가지만 넣으면 결과물이 달라집니다. 회의록 요약을 예로 완성형 프롬프트까지 만들어 봅니다.",
    reader: "보고서·기획서를 자주 쓰는 실무자 (AI 경험 없어도 됨)",
    version: "1.0",
    date: "2026-11-06",
    length: "읽기 약 10분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "prompt-basics/", primary: true },
      { label: "템플릿(CSV)", href: "data/prompt-templates.csv" }
    ]
  },
  {
    id: "engineering-evolution",
    no: "03",
    category: "에이전트",
    title: "AI에게 일을 시키는 5가지 방법의 진화",
    subtitle: "프롬프트 엔지니어링에서 하네스·루프·그래프 엔지니어링까지",
    summary: "AI 활용법이 프롬프트 → 컨텍스트 → 하네스 → 루프 → 그래프로 어떻게 발전했는지 비개발자 눈높이로 정리하고, 청구항 대비 분석 업무에 다섯 단계를 적용한 워크플로우와 템플릿 8종을 제공합니다.",
    reader: "“하네스 엔지니어링”이 궁금한 비개발 실무자, IP 분석 담당자",
    version: "1.0",
    date: "2026-11-06",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "engineering-evolution/", primary: true },
      { label: "템플릿 내려받기", href: "engineering-evolution/templates/" }
    ]
  },
  {
    id: "personal-agent",
    no: "04",
    category: "에이전트",
    title: "개인 AI 에이전트, 챗봇과 무엇이 다른가",
    subtitle: "개념부터 구축 5단계까지 — 자체 서버(Hermes)와 플랫폼 에이전트",
    summary: "챗봇과 에이전트의 네 가지 차이, 자체 서버 에이전트와 플랫폼 에이전트 비교, Hermes Agent로 24시간 텔레그램 알림 에이전트를 만드는 5단계를 공식 문서로 확인한 명령어로 안내합니다. 바뀌었을 때만 알리는 감시 스킬과 실행 검증한 스크립트를 제공합니다.",
    reader: "코딩 경험 없이 에이전트를 처음 만들어 보려는 실무자",
    version: "1.0",
    date: "2026-11-06",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "personal-agent/", primary: true },
      { label: "템플릿 내려받기", href: "personal-agent/templates/" }
    ]
  },
  {
    id: "ssr-plus",
    no: "05",
    category: "Claude 활용",
    title: "AI를 손발처럼 쓰는 SSR Plus 4단계",
    subtitle: "스킬 · 세컨드 브레인 · 루틴 · 익스텐션으로 Claude 실행 환경 세팅하기",
    summary: "AI 성능보다 실행 환경이 업무 부담을 줄입니다. 네 단계를 초급·중급·고급으로 나눠 설명하고, IP팀 업무 시스템을 실제 폴더로 만든 구축 키트(공보 브리프 스킬·대문 파일·루틴·링크 점검기)를 공식 검증 도구로 확인해 제공합니다.",
    reader: "Claude를 매일 쓰지만 매번 같은 설명을 반복하고 있는 실무자",
    version: "1.0",
    date: "2026-11-06",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "ssr-plus/", primary: true },
      { label: "구축 키트 받기", href: "ssr-plus/kit/" }
    ]
  },
  {
    id: "claim-analyzer",
    no: "06",
    category: "IP 실무",
    title: "특허 구성특징 분석 도우미",
    subtitle: "도면이 읽히는 청구항 분석 — Claude·ChatGPT·Gemini·Copilot 4개 버전",
    summary: "급하게 청구항을 해석하고 FTO·침해 검토를 준비할 때, 독립항 구성요소와 공보 도면부호를 짝지어 도면이 바로 읽히게 하는 분석 스킬·에이전트입니다. 문헌 잠금·부호 점검·회피설계·중단 조건을 갖췄고, 4개 플랫폼 버전의 일치를 점검 스크립트로 확인했습니다.",
    reader: "청구항 해석·FTO·침해 검토를 준비하는 IP 담당자, 변리사, 개발 엔지니어",
    version: "1.0",
    date: "2026-11-06",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "claim-analyzer/", primary: true },
      { label: "배포 키트 받기", href: "claim-analyzer/kit/" }
    ]
  },
  {
    id: "cite-check",
    no: "07",
    category: "IP 실무",
    title: "AI 리서치, 인용은 사람이 확인한다",
    subtitle: "판례·심결·선행문헌 리서치와 인용 검증 5단계",
    summary: "AI는 없는 판례 번호와 원문에 없는 문장도 그럴듯하게 만듭니다. 쟁점 정리부터 미검증 표, 원문·효력 확인, 확인된 근거만으로 쓰는 메모까지 5단계를 국내 IP 실무에 맞게 정리하고, 인용 점검 스크립트와 프롬프트·지침·Claude 스킬을 함께 제공합니다.",
    reader: "심판·소송·의견서 준비에 AI를 쓰는 변리사, IP 담당자, 사내 법무",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "cite-check/", primary: true },
      { label: "템플릿 내려받기", href: "cite-check/templates/" }
    ]
  },
  {
    id: "korean-law-mcp",
    no: "08",
    category: "Claude 활용",
    title: "법제처에 직접 연결해 Claude로 법령·판례 리서치하기",
    subtitle: "Korean Law MCP 로컬 설치 — 공개 서버 없이, 내 인증키로, 버전 고정",
    summary: "오픈소스 Korean Law MCP를 내 컴퓨터에 버전 고정 설치해 중간 서버 없이 법제처 Open API에 직접 연결하는 방법을 소스 코드와 실행 시험으로 확인했습니다. 설치·Claude Desktop/Code 연결·사용법·검증 범위와 설정 점검기를 제공하고, 처음 설정하고 쓸 때 헷갈리기 쉬운 14가지 주의할 점도 정리했습니다.",
    reader: "Claude에 법령·판례 조회를 붙이려는 사내 법무·IP 담당자, 실무자",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "korean-law-mcp/", primary: true },
      { label: "템플릿 내려받기", href: "korean-law-mcp/templates/" }
    ]
  },
  {
    id: "case-study",
    no: "09",
    category: "IP 실무",
    title: "판례 심층 해설 도우미",
    subtitle: "원문·법원 논증·소송 경과 검증 — Claude·ChatGPT·Gemini·Copilot 4개 버전",
    summary: "교재·논문·서면에 인용된 판례의 공식 원문을 먼저 찾아 당사자 주장과 인정 사실을 나누고, 법원의 논증과 심급 이력, 교재 설명을 11개 항목으로 해설하는 스킬·에이전트입니다. 근거마다 출처 등급과 쪽수를 붙이고, Alice 판결로 실제 사용 예제를 보이며, 형식 점검기와 4개 버전 일치 점검을 제공합니다.",
    reader: "판례를 공부하거나 서면·강의에 인용하는 변리사, IP·법무 담당자, 수험생",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "case-study/", primary: true },
      { label: "배포 키트 받기", href: "case-study/kit/" }
    ]
  },
  {
    id: "kipris-plus",
    no: "10",
    category: "데이터",
    title: "KIPRIS Plus 특허 API 활용과 Python 연동",
    subtitle: "개요 · 구성 · 요금 · 신청 · Python 호출 — 특허기술거래·국유특허 데이터까지",
    summary: "KIPRIS Plus와 공공데이터포털의 특허·기술거래 Open API를 공식 이용 가이드 기준으로 정리했습니다. 무료 한도(월 1,000건)와 속도 제한, 신청부터 인증키·브라우저 시험까지 안내하고, 키 노출·한도 초과를 막는 표준 라이브러리 Python 클라이언트와 오프라인 시험을 제공합니다.",
    reader: "특허 데이터를 직접 받아 분석하려는 IP·기술이전 담당자, 중소기업 실무자, 연구자",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "kipris-plus/", primary: true },
      { label: "템플릿 내려받기", href: "kipris-plus/templates/" }
    ]
  },
  {
    id: "council",
    no: "11",
    category: "에이전트",
    title: "AI 합의 협의체",
    subtitle: "관점이 다른 에이전트들이 토론해 결론을 내게 하기 — Claude·ChatGPT·Gemini·Copilot 4개 버전",
    summary: "LLM Council 계열 저장소 6곳을 보안·비용·구축·사용 기준으로 비교하고, 추가 키·중계 서버 없이 위원 5인이 독립 의견·익명 검토·반박을 거쳐 합의 수준을 밝힌 결론을 내는 스킬·에이전트를 만들었습니다. 이 추천 자체를 협의체에 올려 검증한 실 사용 예제와 형식 점검기를 제공합니다.",
    reader: "중요한 결정·계획·문안을 다각도로 검증하고 싶은 실무자, IP·법무 담당자, 팀 리더",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "council/", primary: true },
      { label: "배포 키트 받기", href: "council/kit/" }
    ]
  },
  {
    id: "prompt-symbols",
    no: "12",
    category: "프롬프트",
    title: "정밀한 지시를 위한 AI 프롬프트 기호 사용법",
    subtitle: "#, -, *, {}, [], <>, \"\" 7가지 기호와 XML 태그 — 원리·약속·템플릿·점검 도구",
    summary: "기호가 AI 지시를 정밀하게 만드는 이유를 토크나이저·Self-Attention·사전 학습 데이터·임베딩의 네 가지 원리와 근거 수준으로 설명하고, 7가지 기호와 XML 태그의 활용법을 처음 접근과 개선 방식으로 정리했습니다. 팀 공통 기호 약속표, 업무 템플릿 4종, 점검·변수 채우기 도구를 제공합니다.",
    reader: "보고서·메일·분석을 AI에게 맡기는 실무자, 팀 공용 프롬프트를 관리하는 담당자",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "prompt-symbols/", primary: true },
      { label: "템플릿 내려받기", href: "prompt-symbols/templates/" }
    ]
  },
  {
    id: "video-pipeline",
    no: "13",
    category: "콘텐츠",
    title: "지식 노트 6개와 Gemini 스킬 2개로 만드는 지속 가능한 AI 영상 제작 파이프라인",
    subtitle: "조사는 한 번, 계산은 코드로, 생성은 도구가 바뀌어도",
    summary: "NotebookLM 노트북 6개에 니치 조사를 쌓고, 그 보고서를 넣은 Gemini 스킬 2개(스토리 엔진·에셋 생성기)로 대본과 장면 프롬프트를 계속 만들어 냅니다. Gems → Skills 전환과 2026년 영상 도구 생태계, 장면 계산·스킬 묶음 도구를 함께 담았습니다.",
    reader: "유튜브·쇼츠 운영자, 홍보 영상을 직접 만드는 실무자",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "video-pipeline/", primary: true },
      { label: "템플릿 내려받기", href: "video-pipeline/templates/" }
    ]
  },
  {
    id: "smart-money",
    no: "14",
    category: "투자",
    title: "스마트 머니 관점으로 차트를 읽는 AI 스킬 — 시장의 큰 물결을 감지하기",
    subtitle: "숫자는 데이터에서, 판단은 시나리오로, 실력은 기록으로",
    summary: "차트를 넣으면 다우 이론·와이코프·SMC 관점에서 추세와 시장 단계, 큰 자금의 흔적(오더 블록·FVG·유동성 스윕·거래량)을 정리하고 무효 조건이 있는 조건부 매매 시나리오를 만듭니다. 사실 추출·수량 계산·매매 기록 검증 도구와 가상 데이터 시범을 함께 담았습니다. 투자 권유가 아닙니다.",
    reader: "주식·코인 개인 투자자, 차트 분석을 공부하는 사람",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "smart-money/", primary: true },
      { label: "템플릿 내려받기", href: "smart-money/templates/" }
    ]
  },
  {
    id: "patent-pair",
    no: "15",
    category: "특허",
    title: "텍스트 쌍 특허 분석을 범용 LLM에서 — 유사 특허 판별과 FTO",
    subtitle: "청구항 × 발명의 설명, 구성요소별 근거 인용, 모든 구성요소 원칙",
    summary: "청구항과 발명의 설명을 짝지은 텍스트 쌍으로 특허를 판단하는 출원발명(공개 10-2025-0013094)의 아이디어를 Claude·ChatGPT·Gemini·Microsoft 365 Copilot에서 유사 특허 판별과 FTO에 쓰는 방법. 전처리·클레임 차트·인용 점검 도구, 자동 레이블 평가 세트, 소형 모델 미세 조정 경로를 담았습니다.",
    reader: "변리사·특허 담당자, 특허 분석 도구 개발자",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "patent-pair/", primary: true },
      { label: "템플릿 내려받기", href: "patent-pair/templates/" }
    ]
  },
  {
    id: "antigravity",
    no: "16",
    category: "개발 도구",
    title: "Google Antigravity 입문 — 에이전트에게 일을 맡기는 개발 환경",
    subtitle: "규칙은 파일로, 반복 작업은 스킬로, 외부 도구는 MCP로, 실행 범위는 권한으로",
    summary: "Google Antigravity를 처음 쓰는 사람을 위한 따라 하기 안내. 2.0 앱·IDE·CLI·SDK 구조, 규칙·스킬·워크플로·MCP·아티팩트·권한 설정, 스네이크 게임과 MCP 일정 서버 실습, 2026년 11월 기준 요금제와 모델을 담았습니다.",
    reader: "Antigravity를 처음 쓰는 사람, 에이전트로 업무를 자동화하려는 실무자",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "antigravity/", primary: true },
      { label: "템플릿 내려받기", href: "antigravity/templates/" }
    ]
  },
  {
    id: "whiteboard-video",
    no: "17",
    category: "콘텐츠",
    title: "AI 화이트보드 애니메이션 영상 자동 제작 — 대본에서 완성 영상까지",
    subtitle: "목소리를 먼저 만들고, 그 실제 길이에 손그림을 맞춘다",
    summary: "오픈소스 srt-whiteboard-animation과 HyperFrames, Gemini TTS를 Google Antigravity에서 엮어 대본 한 장으로 손그림 화이트보드 설명 영상을 만드는 방법. API 키를 키체인에 보관하는 법, 자막·그리기 시간 자동 맞춤 도구(wbkit.py), 실제 렌더 시범을 담았습니다.",
    reader: "설명·강의 영상을 직접 만드는 사람, 16편으로 Antigravity를 설치한 초보자",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "whiteboard-video/", primary: true },
      { label: "템플릿 내려받기", href: "whiteboard-video/templates/" }
    ]
  },
  {
    id: "ai-polish",
    no: "18",
    category: "글쓰기",
    title: "AI 티 지우는 윤문 스킬 — 만들고, 설치하고, 점검까지",
    subtitle: "적게 고치고, 무엇이 바뀌었는지 확인할 수 있는 윤문 절차",
    summary: "한국어 im-not-ai, 영어 humanizer, 한국어 AI 문체 연구 KatFishNet을 바탕으로 의미를 지키며 AI 티를 덜어 내는 윤문 스킬을 Google Antigravity에서 구축하는 방법. Claude·ChatGPT·Gemini·Microsoft 365 Copilot 설정, 비밀 문서용 로컬 Ollama 구성, 인용·수치·한정 표현을 대조하는 점검 도구를 담았습니다.",
    reader: "AI 초안을 보고서·의견서·칼럼으로 다듬는 실무자, 특허·법률 문서를 다루는 사람",
    version: "1.0",
    date: "2026-11-07",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "ai-polish/", primary: true },
      { label: "템플릿 내려받기", href: "ai-polish/templates/" }
    ]
  },
  {
    id: "slow-think",
    no: "19",
    category: "프롬프트",
    title: "Slow Think와 AI 회의 — 정확도를 올리는 생각 설계",
    subtitle: "마법의 문구 대신 생각 설정과 점검 항목, 연기 대신 독립 의견과 보류 사유",
    summary: "Slow Think 기법과 AI 회의 모듈화 전략을 2026년 추론 모델 기준으로 다시 설계했습니다. 전제 점검·질문 다듬기·독립 의견→반론→의장 종합·원문 근거 대조형 논문 요약을 스킬과 도구로 만들어 Antigravity·Claude·ChatGPT·Gemini·Microsoft 365 Copilot에서 쓰는 방법을 담았습니다.",
    reader: "기획안·전략·논문 검토에 AI를 쓰는 실무자와 관리자",
    version: "1.0",
    date: "2026-11-08",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "slow-think/", primary: true },
      { label: "템플릿 내려받기", href: "slow-think/templates/" }
    ]
  },
  {
    id: "exec-brief",
    no: "20",
    category: "리서치",
    title: "경영진용 논문·보고서·판례 요약 — 추출, 점검, 결론, 검증",
    subtitle: "원문 사실을 먼저 뽑고, 증거의 한계를 따지고, 결론부터 1쪽에, 인용·판례번호·용어는 기계로 대조",
    summary: "학술 논문·연구 보고서·전 세계 판례를 경영진과 전문가가 바로 의사결정에 쓰는 1쪽 브리핑으로 만드는 방법. 분야별 틀과 관할별 판례 구조, Slow Think 기반 증거 한계 점검, 인용·판례번호·전문 용어 대조 도구를 스킬로 구현해 Antigravity·Claude·ChatGPT·Gemini·Microsoft 365 Copilot에서 씁니다.",
    reader: "논문·보고서·판례를 경영진에게 보고하는 연구·기획·법무·IP 담당자",
    version: "1.0",
    date: "2026-11-08",
    length: "읽기 약 35분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "exec-brief/", primary: true },
      { label: "템플릿 내려받기", href: "exec-brief/templates/" }
    ]
  },
  {
    id: "rea-reverse-engineering",
    no: "21",
    category: "개발 도구",
    title: "REA로 역공학 하기 — 근거로 이해하고, 적법 범위에서 재구현",
    subtitle: "오픈소스 MCP 도구 REA를 Claude Code에 연결해, 권한 있는 대상만 근거 기반으로 분석",
    summary: "소스 코드가 없는 프로그램의 동작 원리를 디컴파일러(Ghidra·IDA·Hopper)를 연결하는 오픈소스 MCP 도구 REA로 파악하는 방법. 내가 만든·오픈소스·분석 권한이 있는 대상에 한정하고, 저작권법 역분석 요건과 적법 범위 점검 도구, 근거 규율, 자작 바이너리 시범을 담았습니다. Antigravity 연계.",
    reader: "레거시·독자 포맷에서 내 데이터를 꺼내거나 호환성·보안 연구·교육 목적으로 바이너리를 분석하려는 개발자, IP 실무자",
    version: "1.0",
    date: "2026-11-08",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "rea-reverse-engineering/", primary: true },
      { label: "템플릿 내려받기", href: "rea-reverse-engineering/templates/" }
    ]
  },
  {
    id: "git-github",
    no: "22",
    category: "개발 도구",
    title: "바이브 코딩을 위한 Git·GitHub — 안전하게 공유하고 함께 고치기",
    subtitle: "올리기 전에 비밀을 막고, 커밋·브랜치·PR로 함께 고도화",
    summary: "비개발자가 바이브 코딩으로 만든 스킬·에이전트를 Git·GitHub로 안전하게 공유·협업하는 법. 커밋·브랜치의 내부 동작, 올리기 전 비밀정보 사전 차단(점검 도구·.gitignore·pre-commit), 충돌·PR·브랜치 보호, 유출 시 응급 조치까지 초보자용 단계별로 담았습니다.",
    reader: "바이브 코딩·에이전트·스킬을 만들어 공유하려는 비개발자, Git을 처음 쓰는 사람",
    version: "1.0",
    date: "2026-11-08",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "git-github/", primary: true },
      { label: "템플릿 내려받기", href: "git-github/templates/" }
    ]
  },
  {
    id: "claude-master",
    no: "23",
    category: "Claude 활용",
    title: "초보자를 위한 Claude 마스터 가이드 — 개념 정리부터 AI 업무 시스템까지",
    subtitle: "다 깔지 말고 작게 시작해 나만의 AI 업무 시스템으로",
    summary: "Claude를 업무에 처음 붙이는 사람을 위한 완전 가이드. 쓰는 3가지 방법(모드 통합)·모델 고르기·꼭 아는 7가지 기능·SSR Plus로 AI 업무 시스템 만들기·책상(컨텍스트) 관리·예스맨 방지 검증까지. CLAUDE.md·스킬 자동 초안 도구를 포함해 초보자용 단계별로 담았습니다.",
    reader: "Claude를 제대로 활용하고 싶은 초보자, 개념이 뒤섞여 어디서 시작할지 막막한 사람",
    version: "1.0",
    date: "2026-11-08",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "claude-master/", primary: true },
      { label: "템플릿 내려받기", href: "claude-master/templates/" }
    ]
  },
  {
    id: "ai-slides",
    no: "24",
    category: "콘텐츠",
    title: "AI 디자인 에이전트로 PPT 슬라이드 만들기 — 취향 명세서와 워크플로우",
    subtitle: "단발성 프롬프트 대신 디자인.md와 품질/취향 분리로",
    summary: "AI로 수준 높은 슬라이드를 꾸준히 만드는 법. 우수 레퍼런스에서 취향 명세서(디자인.md)를 뽑고, 본문을 슬라이드 개요로 만들고, 품질 게이트(Pass/Fail)와 비주얼 QA 루프로 검수합니다. 품질과 취향의 분리, 순차·병렬·루프 워크플로우, Antigravity·Claude Code 비교까지 실사례로 담았습니다.",
    reader: "AI로 보고용·발표용 슬라이드를 자주 만들고 싶은 사람, 'AI 티'가 고민인 사람",
    version: "1.0",
    date: "2026-11-08",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "ai-slides/", primary: true },
      { label: "템플릿 내려받기", href: "ai-slides/templates/" }
    ]
  },
  {
    id: "local-llm",
    no: "25",
    category: "개발 도구",
    title: "로컬 LLM 추론 장비 구축·운영 — VRAM부터 전력 안전까지",
    subtitle: "돈은 VRAM에, 안전은 전기에 — 사기 전에 숫자로 확인",
    summary: "클라우드 대신 내 하드웨어에서 LLM을 직접 서빙하는 법. VRAM 최우선 부품 선정, 전력·회로 안전 계산, PCIe Gen4 스위치 P2P, BIOS·커널 튜닝, Docker/vLLM 서빙, 검증·문제해결까지. 특허분석 실작업 예시와 전력 예산·VRAM 적합성 계산 도구를 담아 초보자용 단계별로 안내합니다.",
    reader: "클라우드 비용·프라이버시 때문에 로컬 LLM 추론 장비를 처음 구축하려는 사람",
    version: "1.0",
    date: "2026-11-08",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "local-llm/", primary: true },
      { label: "템플릿 내려받기", href: "local-llm/templates/" }
    ]
  },
  {
    id: "llm-context",
    no: "26",
    category: "개발 도구",
    title: "LLM은 어떻게 작동하고, 왜 길어지면 맥락을 잃는가 — 원리와 하네스",
    subtitle: "지침은 짧고 기계적으로, 중요한 규칙은 부탁이 아니라 훅으로",
    summary: "LLM의 동작 원리(토큰화·임베딩·셀프어텐션·다음 토큰 예측·추론 모델)를 초보자용으로 풀고, 지침·데이터가 커질 때 맥락을 잃는 이유와 이를 통제하는 하네스(훅·CLAUDE.md 슬림화·스킬/서브에이전트·/clear) 전략을 담았습니다. 훅 형식은 공식 이벤트로 교정하고, CLAUDE.md 린터·컨텍스트 예산 도구를 포함합니다.",
    reader: "AI가 왜 그렇게 동작하는지 이해하고, 긴 작업에서도 규칙을 지키게 만들고 싶은 사람",
    version: "1.0",
    date: "2026-11-08",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "llm-context/", primary: true },
      { label: "템플릿 내려받기", href: "llm-context/templates/" }
    ]
  },
  {
    id: "token-saving",
    no: "27",
    category: "개발 도구",
    title: "클로드 코드 토큰·비용 절약 — 어디서 돈이 나가는지부터 숫자로",
    subtitle: "세션은 짧게·캐시는 고정·출력은 간결하게",
    summary: "클로드 코드의 토큰(비용)이 급격히 소모되는 원인과 통제법. 매 턴 전체 재전송·출력/사고 토큰·프롬프트 캐시·세션 관리(/clear·/context·/rewind·/usage)·슬림 CLAUDE.md·하네스까지. 토큰 비용 계산기와 세션 누적비용 시뮬레이터로 숫자를 보며 초보자용 단계별로 담았습니다.",
    reader: "클로드 코드를 쓰며 토큰 비용이 부담스러운 사람, 비용을 통제하고 싶은 초보자",
    version: "1.0",
    date: "2026-11-08",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "token-saving/", primary: true },
      { label: "템플릿 내려받기", href: "token-saving/templates/" }
    ]
  },
  {
    id: "prior-art-search",
    no: "28",
    category: "IP 실무",
    title: "선행기술조사 — 검색식 제안에서 최근접 선행문헌 추출까지",
    subtitle: "개념 조사식 하나로 DB별 변환, 판단과 집계를 분리",
    summary: "청구항에서 개념 조사식을 설계해 KIPRIS·Google·Espacenet·PATENTSCOPE 검색식으로 자동 변환하고, 구성대비 결과를 공개 규칙으로 산정해 최근접 선행문헌(신규성 부정·주인용·보조·기준일 이후)을 추립니다. 공식 API는 자동·웹 DB는 약관상 사람 실행, 날짜 기준과 법 조문까지 초보자용 단계별로 담았습니다.",
    reader: "선행기술·무효자료 조사를 AI로 체계화하려는 변리사·특허 실무자, 조사 입문자",
    version: "1.1",
    date: "2026-11-09",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "prior-art-search/", primary: true },
      { label: "템플릿 내려받기", href: "prior-art-search/templates/" }
    ]
  },
  {
    id: "ai-dev-director",
    no: "29",
    category: "개발 도구",
    title: "AI 세 개를 한 팀으로 — AI DEV DIRECTOR 점검·설치·운용",
    subtitle: "Claude Code·Codex·Antigravity를 지휘·구현·검수로 나눠 서로 검수하게",
    summary: "세 구독 CLI를 HEAD·BUILDER·REVIEWER로 나누는 로컬 오케스트레이터를 직접 받아 보안을 점검하고 시험을 돌렸습니다. 격리 작업본·스코프 가드·fail-closed 검수의 장점과, 자동 반영 기본값·AI 설정 파일 통과·AI가 쓴 코드 실행 같은 주의점을 점검 도구와 함께 정리하고, 설치·LLM 연동·네 AI 앱 스킬 운용·Antigravity 구축까지 초보자용 단계별로 담았습니다.",
    reader: "구독 AI 두 개 이상으로 AI 코딩을 더 믿을 수 있게 돌리고 싶은 실무자, 코딩 입문자",
    version: "1.0",
    date: "2026-11-10",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "ai-dev-director/", primary: true },
      { label: "템플릿 내려받기", href: "ai-dev-director/templates/" }
    ]
  },
  {
    id: "claim-chart",
    no: "30",
    category: "IP 실무",
    title: "청구항 구성요소 분해와 Claim Chart 작성 — 절차와 규칙",
    subtitle: "원자적 한정 명제로 쪼개고, 주장·사실·설명으로 맞대고, 점검기로 확인 (미국 실무 기준·한국 대비표 공통)",
    summary: "청구항을 판단 가능한 최소 단위로 나눠 한정 원장을 만들고, 행마다 주장–사실(핀포인트·고유 명칭)–설명으로 침해·무효 Claim Chart를 쓰는 절차와 규칙을 정리했습니다. or 같은 관계어 처리, 기능식·균등론·결합 동기, 날짜와 대칭성 점검을 분해 도구·차트 점검기(시험 20개)와 함께, 4개 AI 앱·Antigravity 설치까지 초보자용 단계별로 담았습니다. 청구범위 해석·회피설계 편으로 이어집니다.",
    reader: "청구항 대비표·Claim Chart를 AI로 체계화하려는 변리사·특허 실무자, 기업 IP 담당자, 입문자",
    version: "1.0",
    date: "2026-11-10",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "claim-chart/", primary: true },
      { label: "템플릿 내려받기", href: "claim-chart/templates/" }
    ]
  },
  {
    id: "claim-construction",
    no: "31",
    category: "IP 실무",
    title: "청구범위 해석 — 절차와 규칙",
    subtitle: "미국 실무 기준(Phillips·BRI·증거 위계·특수 형식·명확성)에 한국 법리 비교, 30편 한정 원장에 반영까지",
    summary: "절차별 해석 기준, 청구항→명세서→출원경과 증거 순서, 실시예 한정 금지와 두 예외, 기능식·전제부·제법한정물건, 해석과 명확성의 순서, 항소 실권을 정리하고 한국 대법원 법리와 같은 점·다른 점을 나란히 적었습니다. 해석 점검기와 30편 원장 반영 도구(시험 16개)로 해석이 바뀌면 어느 행을 다시 봐야 하는지까지, 4개 AI 앱·Antigravity 설치와 함께 초보자용 단계별로 담았습니다.",
    reader: "청구범위 해석을 근거와 함께 정리하려는 변리사·특허 실무자, 기업 IP 담당자, 입문자",
    version: "1.0",
    date: "2026-11-10",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "claim-construction/", primary: true },
      { label: "템플릿 내려받기", href: "claim-construction/templates/" }
    ]
  },
  {
    id: "design-around",
    no: "32",
    category: "IP 실무",
    title: "회피설계 판단 — 절차와 규칙",
    subtitle: "30편 원장·31편 해석 위에서 모든 독립항을 대상으로, 문언→균등 제한 법리→균등 판단 순 미국·한국 위험 평가",
    summary: "회피설계를 정당한 경쟁으로 보고, 포기 영역·결여·대체·기능식 미개시 구조·한국 자유실시기술의 네 접근법과 판단 순서를 정리했습니다. 한국 균등 5요건·의식적 제외·자유실시기술과 미국 Festo·공중헌납·기능식 법리를 나란히 두고, 위험 평가 도구(시험 13개)로 30·31편 시범 특허의 회피안 6개를 평가했습니다. 4개 AI 앱·Antigravity 설치까지 초보자용 단계별로 담았습니다. 1.1판에서 네 스킬을 한 프로젝트에서 순서대로 부르는 통합 오케스트레이터(claim-suite·프로젝트 지침·사건 상태 점검기)를 더했습니다.",
    reader: "제품 개발 단계에서 특허 위험을 줄이려는 변리사·특허 실무자, 기업 IP·R&D 담당자, 입문자",
    version: "1.1",
    date: "2026-11-10",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "design-around/", primary: true },
      { label: "템플릿 내려받기", href: "design-around/templates/" },
      { label: "통합 오케스트레이터", href: "design-around/#s10" }
    ]
  },
  {
    id: "obviousness",
    no: "33",
    category: "IP 실무",
    title: "진보성(비자명성) 판단 — 절차·심리 기준·판단 방법",
    subtitle: "기준일 기술상식을 먼저, 선행문헌은 A·B·C로 — 최근접 문헌과의 차이점 중심 판단",
    summary: "미국 §103 실무를 기준으로 한국 제29조 제2항 법리를 함께 적었습니다. 선행문헌을 신규성 부정(A)·최근접(B)·보조(C)로 나누고, B와의 차이점마다 기준일 당시 기술상식을 증거로 조사한 뒤 결합 동기·성공 기대·저해·2차적 고려사항을 점검합니다. 점검 도구와 30편 진보성 차트 변환, 30~33편 통합 오케스트레이터 v2를 함께 담았습니다.",
    reader: "거절이유 대응·무효심판·IPR을 준비하는 변리사·특허 실무자, 기업 IP 담당자, 입문자",
    version: "1.0",
    date: "2026-11-10",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "obviousness/", primary: true },
      { label: "템플릿 내려받기", href: "obviousness/templates/" },
      { label: "통합 오케스트레이터 v2", href: "obviousness/#s10" }
    ]
  },
  {
    id: "patent-intelligence",
    no: "34",
    category: "IP 실무",
    title: "공개특허로 읽는 경쟁기술 동향과 C레벨 보고서",
    subtitle: "WIPSON 엑셀·공보로 한·미·일·중·유럽 기술개발동향과 시장 흐름을 — 숫자는 도구로, 판단은 관문을 거쳐",
    summary: "정기·수시로 받은 공개 출원군을 검증·집계·분석해 승인 관문(분석→보고서→후보)을 거친 경영진 보고서를 만드는 방법입니다. 처음 구상한 스킬 패키지를 점검해 뼈대는 살리고, 공개 지연 착시·패밀리·중국 병행출원·계열사 중복·시장 신호의 한계·승인 상태 기록·보고서 점검을 도구 7종(시험 33개)으로 보완했습니다. Claude·ChatGPT·Gemini와 SharePoint 경로 기반 Microsoft 365 Copilot, Antigravity 구축까지 초보자용 단계별로 담았고, 처음 쓰는 분을 위한 구축·운영 가이드(경로 고르기·용어·30분 첫 실행)를 함께 붙였습니다.",
    reader: "경쟁사 특허 동향을 경영진에게 정기 보고하는 기업 IP·R&D 기획 담당자, 변리사, 입문자",
    version: "1.1",
    date: "2026-11-11",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "patent-intelligence/", primary: true },
      { label: "구축·운영 가이드", href: "patent-intelligence/guide/" },
      { label: "템플릿 내려받기", href: "patent-intelligence/templates/" },
      { label: "Copilot · SharePoint 방식", href: "patent-intelligence/#s8" }
    ]
  }
  ,{
    id: "patent-spec-agent",
    no: "35",
    category: "IP 실무",
    title: "발명신고서에서 특허명세서 초안까지 — 대화형 작성 에이전트",
    subtitle: "청구항 먼저 설계하고, 한정 원장으로 관리하고, 기재불비는 기계로 검칙",
    summary: "발명자에게 질문을 1~2개씩 던지며 청구항부터 설계하는 6단계 인터뷰 에이전트를 만듭니다. 원자적 한정 원장과 회피설계 대응 실시예, 선행사·다중인용 등 8종 기재불비를 잡는 검칙기(시험 11건)를 함께 제공하고, 같은 지침 1벌로 Claude 프로젝트·ChatGPT·Gemini·Copilot 설치와 Antigravity 구축까지 초보자용으로 담았습니다.",
    reader: "발명신고서를 받아 명세서 초안을 만드는 기업 IP 담당자·연구자, 처음 출원을 준비하는 발명자",
    version: "1.1",
    date: "2026-11-15",
    length: "읽기 약 20분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "patent-spec-agent/", primary: true },
      { label: "템플릿 내려받기", href: "patent-spec-agent/templates/" },
      { label: "키트 ZIP", href: "patent-spec-agent/downloads/patent-spec-agent-kit.zip" }
    ]
  }
  ,{
    id: "git-repo-setup",
    no: "37",
    category: "개발 도구",
    title: "Git과 GitHub — 로컬 저장소 만들고 연결하기",
    subtitle: "새 폴더·기존 폴더·clone 세 갈래, GitHub 연동, 경로·여러 PC·오류 해결",
    summary: "Git과 GitHub의 차이부터 로컬 저장소를 새로 만들거나 기존 폴더를 전환하고, 빈 GitHub 저장소에 연결하거나 clone하는 법까지 PowerShell·GitHub Desktop 기준 단계별로 정리했습니다. 실제로 재현한 오류 6가지의 해결법, 그림 21종, 명령어 생성기·저장소 진단 도구와, 여러 PC에서 .gitignore를 확인하고 없으면 대화하며 만들어 공유하는 도구를 함께 제공합니다.",
    reader: "Git·GitHub를 처음 쓰거나 폴더·연결 구조가 헷갈리는 실무자",
    version: "1.1",
    date: "2026-11-29",
    length: "읽기 약 35분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "git-repo-setup/", primary: true },
      { label: "템플릿 내려받기", href: "git-repo-setup/templates/" },
      { label: "키트 ZIP", href: "git-repo-setup/downloads/git-repo-setup-kit.zip" }
    ]
  }
  ,{
    id: "orca-agents",
    no: "38",
    category: "에이전트",
    title: "Orca로 AI 에이전트 여럿 지휘하기 — 설치부터 특허분석 오케스트라까지",
    subtitle: "워크트리로 책상을 나누고, 코디네이터가 워커를 지휘하고, 스킬은 프로젝트별로 격리",
    summary: "Orca 설치·화면·워크트리 원리·의존성 공유·Design Mode·멀티 에이전트 오케스트레이션을 초보자용 단계별로 정리하고, 웹/앱 지침을 SKILL.md로 옮겨 Claude Code·Codex·Antigravity가 함께 쓰게 하는 법과 특허분석 오케스트라(청구항 분해·선행조사·차트·교차검토·승인 관문)를 실습합니다. 사전 점검·스킬 관리·워크트리 실습 도구를 함께 제공합니다.",
    reader: "Claude Code·Codex·Antigravity를 쓰며 여러 에이전트를 안전하게 동시에 돌리려는 실무자, IP 실무자",
    version: "1.0",
    date: "2026-11-29",
    length: "읽기 약 40분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "orca-agents/", primary: true },
      { label: "템플릿 내려받기", href: "orca-agents/templates/" },
      { label: "키트 ZIP", href: "orca-agents/downloads/orca-agents-kit.zip" }
    ]
  },
  {
    id: "skill-shelf",
    no: "39",
    category: "에이전트",
    title: "AI가 자꾸 까먹고 딴소리하는 이유 — 컨텍스트 작업대와 스킬 서랍 정리법",
    subtitle: "작업대(컨텍스트) 비우기와 스킬 저장 경로·중복 정리·프로젝트 격리·Claude↔Codex 이사",
    summary: "컨텍스트 윈도우를 '에이전트와 함께 쓰는 작업대'로 이해하고 /clear·/compact로 비우는 요령을 익힙니다. 스킬 저장 경로와 전역·프로젝트 구분, 수십 개 스킬의 중복·충돌 정리, 프로젝트별 격리, 클라우드와 로컬 스킬의 차이, ~/.claude/skills ↔ Codex 스킬 이사까지 점검·격리·이사 도구로 따라 합니다.",
    reader: "Claude Code·Codex·Antigravity나 Claude 앱·ChatGPT에서 스킬을 여러 개 만들어 쓰며 정리가 필요해진 실무자",
    version: "1.0",
    date: "2026-11-29",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "skill-shelf/", primary: true },
      { label: "템플릿 내려받기", href: "skill-shelf/templates/" },
      { label: "키트 ZIP", href: "skill-shelf/downloads/skill-shelf-kit.zip" }
    ]
  },
  {
    id: "jev-system-one",
    no: "40",
    category: "개발 도구",
    title: "글을 쓰지 않는 AI, Jev — 빠른 판단 모델 설치·설정·사용 가이드",
    subtitle: "TypeSafe System One 모델로 분류·선별·라우팅, 공개특허 1차 스크리닝까지",
    summary: "글 대신 확률·선택지·점수만 돌려주는 판단 전용 모델 Jev가 무엇이고 어디에 맞는지, 가입·API 키·질문 4종(Noul·Choice·Score·Box)·SDK·코딩 에이전트 연동을 익힙니다. 신뢰도로 자동 처리·사람 확인·전문가 검토를 나누는 설계와, 공개특허 목록을 1차 스크리닝·기술분류하는 실습을 표준 라이브러리 도구로 따라 합니다.",
    reader: "분류·선별을 대량으로 반복하는 실무자, 공개특허 스크리닝·기술분류를 하는 IP 실무자",
    version: "1.0",
    date: "2026-11-29",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "jev-system-one/", primary: true },
      { label: "템플릿 내려받기", href: "jev-system-one/templates/" },
      { label: "키트 ZIP", href: "jev-system-one/downloads/jev-system-one-kit.zip" }
    ]
  },
  {
    id: "agent-skill-standard",
    no: "41",
    category: "에이전트",
    title: "에이전트와 스킬 관리 표준 — 빈칸 하네스·스킬 패키지·세 가지 기억·딥트윈",
    subtitle: "규칙은 늘리지 말고 빈칸으로, 지침은 단계 옆에, 검수는 다른 눈으로 — 초보 5단계부터 특허 분석 실전까지",
    summary: "실수할 때마다 규칙을 덧붙이는 대신 결과 직전의 빈칸 체크포인트와 기계 대조로 에이전트를 통제하는 방법을 정리했습니다. Agent Skills 표준 스킬 패키지, 단계별 가이드 배치, 교차 검수, 원본 한 곳 동기화, 세 가지 기억, 전문가 피드백 원장(딥트윈 라이트), 작업 기록·헬스 체크를 표준 라이브러리 도구로 따라 하고, Claude·ChatGPT·Gemini·Microsoft 365 Copilot 설정법을 함께 담았습니다.",
    reader: "반복 업무를 AI 에이전트에 맡기기 시작해 근거와 일관성을 관리하려는 실무자, 특허 분석 실무자",
    version: "1.0",
    date: "2026-11-29",
    length: "읽기 약 35분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "agent-skill-standard/", primary: true },
      { label: "템플릿 내려받기", href: "agent-skill-standard/templates/" },
      { label: "키트 ZIP", href: "agent-skill-standard/downloads/agent-skill-standard-kit.zip" }
    ]
  },
  {
    id: "claude-code-handson",
    no: "42",
    category: "Claude 활용",
    title: "Claude Code 입문에서 실무까지 — 0~4단계 따라 하기와 오케스트라",
    subtitle: "전용 폴더에서 시작하고, 부탁과 강제를 나누고, 되돌릴 길을 먼저 — 설치부터 Orca·Codex·Gemini·Copilot 협업까지",
    summary: "Claude Code를 처음 설치하는 사람이 화면을 보며 따라 하는 0~4단계 실습서입니다. 네이티브 설치와 작업 폴더, 멈춤·되감기·권한 모드, 마크다운 보고서를 Word·Marp 슬라이드로, CLAUDE.md·settings.json·스킬 분리, Git 안전벨트·Stop 훅·샌드박스·모드, 서브에이전트·에이전트 팀과 Orca·Codex·Gemini·Microsoft 365 Copilot을 묶는 오케스트라까지 점검·변환 도구와 함께 담았습니다.",
    reader: "Claude Code를 처음 써 보는 비전공자·실무자, 채팅형 AI에서 로컬 에이전트로 넘어가려는 분",
    version: "1.0",
    date: "2026-11-29",
    length: "읽기 약 35분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "claude-code-handson/", primary: true },
      { label: "템플릿 내려받기", href: "claude-code-handson/templates/" },
      { label: "키트 ZIP", href: "claude-code-handson/downloads/claude-code-handson-kit.zip" }
    ]
  },
  {
    id: "antigravity-handson",
    no: "43",
    category: "개발 도구",
    title: "안티그래비티 종합 실전 — 개발을 몰라도 말로 앱 만들기",
    subtitle: "앱·IDE·CLI 고르기부터 /grill-me 인터뷰·계획 검토·실행, 개인정보는 가명으로 API 연결까지",
    summary: "Google Antigravity 2.0으로 코드를 몰라도 업무용 앱을 만드는 과정을 생활기록부 초안 도우미 예로 따라 합니다. 설치와 로그인, 전용 폴더·권한 프리셋·생각 수준, 인터뷰와 구현 계획 검토, 실행·오류 수정·커밋, 학생 이름을 가명 처리해 OpenAI API에 붙이는 법, 디자인·문장 품질, Claude·ChatGPT·Gemini·Microsoft 365 Copilot 연동을 점검·가명 처리·API 미리보기 도구와 함께 담았습니다.",
    reader: "개발 경험 없이 업무용 작은 프로그램을 직접 만들어 보려는 교사·실무자, 안티그래비티를 처음 설치하는 분",
    version: "1.0",
    date: "2026-11-29",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "antigravity-handson/", primary: true },
      { label: "템플릿 내려받기", href: "antigravity-handson/templates/" },
      { label: "키트 ZIP", href: "antigravity-handson/downloads/antigravity-handson-kit.zip" }
    ]
  },
  {
    id: "codex-cli-handson",
    no: "44",
    category: "개발 도구",
    title: "초보자도 따라 하는 Codex CLI — 설치·설정·AGENTS.md·스킬·바이브 코딩",
    subtitle: "공식 스크립트로 설치하고, 권한은 기본으로, 약속은 AGENTS.md에, 절차는 스킬에 — 여러 세션·MCP·ChatGPT 앱까지",
    summary: "OpenAI Codex CLI를 처음 쓰는 사람을 위한 단계별 가이드입니다. ChatGPT 데스크톱 앱(Chat·Work·Codex)과의 관계, Windows·macOS 설치와 샌드박스, /model·/statusline·/permissions 설정, 명령과 단축키, AGENTS.md와 스킬로 에이전트를 다루는 하네스, 미니 서바이버 게임 바이브 코딩, 화면 나누기·워크트리·Orca, MCP와 메일 초안, ChatGPT에서 쓰는 방법을 점검 도구·스프라이트 도구·예제 게임과 함께 담았습니다.",
    reader: "ChatGPT는 써 봤지만 터미널·코딩 에이전트는 처음인 실무자, Codex 앱에서 CLI로 넘어가려는 분",
    version: "1.0",
    date: "2026-11-29",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "codex-cli-handson/", primary: true },
      { label: "템플릿 내려받기", href: "codex-cli-handson/templates/" },
      { label: "키트 ZIP", href: "codex-cli-handson/downloads/codex-cli-handson-kit.zip" }
    ]
  },
  {
    id: "gemini-notebook-claude",
    no: "45",
    category: "IP 실무",
    title: "노트북LM(Gemini Notebook)과 Claude 연결하기 — 지식재산팀 실전 응용",
    subtitle: "공식 API·MCP로만 잇고, 파일은 공식 REST로, 노트북에는 점검을 통과한 공개 자료만 — Claude·ChatGPT·Gemini·Copilot·Antigravity",
    summary: "NotebookLM(현재 Gemini Notebook)을 Google 공식 API와 MCP 서버로 Claude에 연결하는 단계별 가이드입니다. Claude 웹·데스크톱·Claude Code 설정, 공식 REST로 PDF·HWP 업로드, 선행조사·경쟁사 공보 모니터링·심사기준 학습·OA 대응 공부 사례를 비밀 자료를 거르는 점검 도구·공식 API 도구와 함께 담고, ChatGPT·Gemini·Microsoft 365 Copilot·Antigravity 연결법을 덧붙였습니다.",
    reader: "NotebookLM과 Claude를 함께 쓰려는 실무자, 공개 특허문헌·심사기준을 다루는 지식재산팀·변리사",
    version: "1.0",
    date: "2026-11-30",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "gemini-notebook-claude/", primary: true },
      { label: "템플릿 내려받기", href: "gemini-notebook-claude/templates/" },
      { label: "키트 ZIP", href: "gemini-notebook-claude/downloads/gemini-notebook-claude-kit.zip" }
    ]
  },
  {
    id: "ztd-charts",
    no: "46",
    category: "데이터",
    title: "ztd-charts — 보고서처럼 읽히는 차트를 Claude Desktop·Claude Code에 붙여 쓰기",
    subtitle: "카드 하나에 하나 — 버전 고정 MCP로 붙이고, 차트별 채널 이름으로 spec을 쓰고, 검사 뒤에도 그려서 본다",
    summary: "보고서형 차트 라이브러리 ztd-charts의 네 부품(React 라이브러리·HTML 번들·CLI·MCP 서버)을 설명하고, Claude Desktop·Claude Code(Windows 포함)에 설치·등록하는 법, 엑셀 표를 차트 카드와 HTML 대시보드로 만드는 순서를 직접 실행해 찾은 함정(막대·라인 채널 이름, 폭포 합계, @main CDN)과 함께 담았습니다. 표 변환·점검·대시보드 도구와 ChatGPT·Gemini·Microsoft 365 Copilot·Antigravity 사용법을 덧붙였습니다.",
    reader: "엑셀 표로 보고서 차트를 자주 만드는 실무자, Claude에 MCP 도구를 처음 붙여 보는 분",
    version: "1.0",
    date: "2026-11-30",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "ztd-charts/", primary: true },
      { label: "템플릿 내려받기", href: "ztd-charts/templates/" },
      { label: "키트 ZIP", href: "ztd-charts/downloads/ztd-charts-kit.zip" }
    ]
  },
  {
    id: "ax-talent",
    no: "47",
    category: "AX 인재",
    title: "AX 시대, 사람은 무엇으로 뽑고 어떻게 기르나 — AI의 강점·약점에서 출발한 역량 평가와 훈련",
    subtitle: "AI가 낸 것을 판독하고 끝까지 책임지고 AI 없이도 설명하는 사람 — 함정 초안 판독·구술 방어·구조화 면접과 \"먼저 내 답, 그다음 AI\" 루틴",
    summary: "2026년 연구를 원문으로 확인해 AI가 잘하는 것(정답형·텍스트형 과제)과 약한 것(요구사항을 끝까지 추적·검증, 자기 확신 보정)을 가르고, 사람이 갖출 판독·자율과 책임·지식 기반 3영역 8항목을 정리했습니다. 선발에서 무엇을 어떻게 시험할지(AI 허용 판독 과제와 AI 없는 구술 방어를 같은 결과물로 잇기, 평가자 2명·사람의 결정), 개인의 학습·훈련 루틴, 평가표·면접 질문지·주간 루틴·체크리스트·엑셀 양식과 채점·점검 도구, 인공지능기본법 등 법적 주의, Claude·ChatGPT·Gemini·Microsoft 365 Copilot 학습 모드와 Antigravity 구축법을 담았습니다.",
    reader: "채용·인사·교육 담당자, 팀장, AI를 쓰면서 실력을 지키고 싶은 실무자와 취업 준비생",
    version: "1.0",
    date: "2026-12-03",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "ax-talent/", primary: true },
      { label: "템플릿 내려받기", href: "ax-talent/templates/" },
      { label: "키트 ZIP", href: "ax-talent/downloads/ax-talent-kit.zip" }
    ]
  },
  {
    id: "patent-matter-orchestra",
    no: "48",
    category: "IP 실무",
    title: "특허 분쟁 사내 대응 오케스트라 — 스킬·프로젝트를 만드는 요청 지침부터 Claude·Codex·Orca 협업까지",
    subtitle: "청구항 분해·도면 이해 → 예비 쟁점 → 엔지니어 질문지 → 대리인 전달 요지서 → 대리인 서면 검수 → 논리 검증, 인터뷰하며 한 단계씩",
    summary: "사내 변리사·사내 변호사가 특허 심사·심판·소송에서 하는 일을 S1~S7 단계로 나누고, AI가 인터뷰하며 진행하도록 스킬과 프로젝트를 만들게 하는 요청 지침을 먼저 제시합니다. 그 지침으로 만든 키트(스킬·AGENTS.md·작업지시서·사람 관문·표준 라이브러리 도구 13종과 시험 20개)로 Claude Code와 Codex를 쓰는 모델·공격하는 모델로 나눠 쓰는 법, Orca로 코디네이터가 워커를 지휘하는 법과 처음 쓰는 분을 위한 Orca 등록·설정·지침·오케스트라 따라하기(1.1판), Claude·ChatGPT·Microsoft 365 Copilot 데스크톱 앱에서 인계 카드로 같은 일을 하는 법을 가상 사건 시범과 함께 담았습니다.",
    reader: "사내 변리사·사내 변호사·지식재산팀, Claude Code·Codex·Orca를 업무에 들이려는 실무자",
    version: "1.1",
    date: "2026-12-10",
    length: "읽기 약 40분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "patent-matter-orchestra/", primary: true },
      { label: "템플릿 내려받기", href: "patent-matter-orchestra/templates/" },
      { label: "키트 ZIP", href: "patent-matter-orchestra/downloads/patent-matter-orchestra-kit.zip" }
    ]
  },
  {
    id: "markdown-for-llm",
    no: "49",
    category: "데이터",
    title: "AI에 넣기 전에 Markdown으로 — MarkItDown 설치부터 스캔 PDF·Claude Code MCP·스킬까지",
    subtitle: "변환 → 기계 점검 → 숫자 대조 → 넘기기, Windows uv 명령과 Claude·ChatGPT·Gemini·Copilot 스킬 템플릿까지 직접 돌려 본 순서대로",
    summary: "문서를 LLM에 넣기 전에 Markdown으로 바꾸면 왜 구조와 토큰에서 유리한지, Microsoft MarkItDown을 Windows에서 uv로 설치하는 정확한 명령(기본 설치와 [all]의 차이), 폴더 일괄 변환과 점검·보정, 스캔 PDF를 로컬 우선으로 OCR하는 경로, Claude Code에 MCP로 붙이는 방법을 작성자 PC에서 실행한 결과와 함께 안내합니다. 같은 스킬 템플릿(md-convert)을 Claude·ChatGPT·Gemini·Microsoft 365 Copilot에 만들고 올리는 방법, 초보자 요청 틀과 개발자용 Python·MCP 가이드, 실무 체크리스트, 표준 라이브러리 도구 4종과 시험 23개를 담았습니다.",
    reader: "AI에 문서를 자주 넣는 실무자, 표와 숫자가 많은 문서를 다루는 지식재산팀·법무팀",
    version: "1.0",
    date: "2026-12-06",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "markdown-for-llm/", primary: true },
      { label: "템플릿 내려받기", href: "markdown-for-llm/templates/" },
      { label: "키트 ZIP", href: "markdown-for-llm/downloads/markdown-for-llm-kit.zip" }
    ]
  },
  {
    id: "feynman-learning",
    no: "50",
    category: "프롬프트",
    title: "파인만 학습법 마스터 가이드 — AI를 설명하는 선생님이 아니라 질문하는 코치로",
    subtitle: "내가 먼저 설명하고 AI는 “왜?”를 묻는다 — 마스터 프롬프트·feynman-coach 스킬·파인만 노트·간격 복습, 4개 앱 설정과 Antigravity 구축까지",
    summary: "파인만 학습법을 AI와 함께 쓰는 순서를 다시 설계했습니다. AI가 먼저 쉽게 설명하는 대신 내가 먼저 백지 설명을 하고, AI는 “왜?”와 힌트로 빈틈을 드러내며, 막힌 곳은 원래 자료로 돌아가 메웁니다. 파남 스트리트·요크 대학교·나무위키 자료를 대조해 정리한 개선판 마스터 프롬프트와 변형 6종, feynman-coach 스킬, 8칸 파인만 노트, 설명 점검·노트 점검·복습 일정(.ics) 도구와 시험 28개, ChatGPT 공부 모드·Gemini Guided Learning·Claude Learning·Microsoft 365 Copilot 에이전트 설정과 Google Antigravity 구축법을 담았습니다.",
    reader: "새 기술·법리·제도를 빨리 제대로 익혀야 하는 실무자와 학생, AI에게 물어보면 이해한 것 같은데 남는 게 없던 사람",
    version: "1.0",
    date: "2026-12-08",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "feynman-learning/", primary: true },
      { label: "템플릿 내려받기", href: "feynman-learning/templates/" },
      { label: "키트 ZIP", href: "feynman-learning/downloads/feynman-learning-kit.zip" }
    ]
  },
  {
    id: "profile-seo-geo",
    no: "51",
    category: "콘텐츠",
    title: "프로필 SEO·GEO — 검색엔진과 AI 검색이 믿고 인용하는 인물 페이지 만들기",
    subtitle: "본문 정적화 · JSON-LD 인물 표지 · hreflang·사이트맵 · Search Console·Bing·네이버 등록과 AI 노출 측정, 작성자 프로필 실제 적용까지",
    summary: "GitHub Pages 프로필이 검색과 생성형 AI 답변에서 믿을 만한 인물 출처로 쓰이게 하는 방법을 공식 문서로 확인해 정리했습니다. SEO와 GEO의 정의와 차이(학술 출처·Google 입장)를 먼저 정리한 뒤 GEO를 SEO 기본기 위의 인용 측정 층으로 보고, 자바스크립트로 불러오던 본문을 HTML에 미리 굽기, ProfilePage→Person JSON-LD, 전체 주소 canonical·hreflang·사이트맵, 웹마스터 도구 등록과 생성형 AI 보고서 측정 순서로 안내하며, 등록·측정 장은 처음 하는 사람도 따라 하도록 Search Console·Bing·네이버 화면 순서대로 풀어 썼습니다. 작성자 프로필에 적용해 크롤러가 보는 본문을 73자에서 7,702자로, 점검 ❌를 5개에서 0개로 바꾼 기록과 build_profile·profile_audit 도구와 시험 24개, profile-geo 스킬, Claude·ChatGPT·Gemini·Microsoft 365 Copilot 사용법과 Google Antigravity 구축법을 담았습니다.",
    reader: "GitHub Pages·블로그·회사 소개 페이지에 자기 프로필을 둔 전문직·임원·연구자",
    version: "1.2",
    date: "2026-12-11",
    length: "읽기 약 25분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "profile-seo-geo/", primary: true },
      { label: "템플릿 내려받기", href: "profile-seo-geo/templates/" },
      { label: "키트 ZIP", href: "profile-seo-geo/downloads/profile-seo-geo-kit.zip" }
    ]
  },
  {
    id: "inventorship",
    no: "52",
    category: "IP 실무",
    title: "진정한 발명자 가려내기 — 발명신고 단계부터 공동발명자·디자인 공동창작자 판별까지",
    subtitle: "청구항 전에는 본질 요소로, 청구항 뒤에는 구성요소로 — 한국 대법원·미국 CAFC 판례로 본 인정·불인정 사례, 질문으로 기여자를 추적하는 스킬과 기여 장부 도구, 4개 앱 설정과 Antigravity 구축까지",
    summary: "발명자는 “얼마나 일했나”가 아니라 “무엇을 처음 구체적으로 냈나”로 정합니다. 특허·실용신안·디자인의 성립 요건을 현행 법조문으로, 판별 기준을 대법원 판결 8건(2026년 디자인 공동창작 판결 포함)과 CAFC 판결 17건, USPTO 2025 AI 지침으로 정리하고, 청구항이 없는 발명신고 단계의 개발자 5분 자가 진단, 발명신고서를 받아 요소마다 착상자를 묻는 inventorship-interview 스킬, 신고서를 질문지로 바꾸고 기여 장부로 잠정 판별하는 도구와 시험 30개, 가상 발명 시범, Claude·ChatGPT·Gemini·Microsoft 365 Copilot 설정과 Google Antigravity 구축법을 담았습니다.",
    reader: "발명신고서를 쓰는 개발자·디자이너와 프로젝트 리더, 발명자 기재를 검토하는 지식재산 부서 담당자와 변리사",
    version: "1.0",
    date: "2026-12-10",
    length: "읽기 약 30분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "inventorship/", primary: true },
      { label: "템플릿 내려받기", href: "inventorship/templates/" },
      { label: "키트 ZIP", href: "inventorship/downloads/inventorship-kit.zip" }
    ]
  },
  {
    id: "patent-practice-orchestra",
    no: "53",
    category: "IP 실무",
    title: "특허 실무 통합 오케스트라 — 사건 관리·심판 반박·선행조사를 하나의 업무 흐름으로 잇기",
    subtitle: "patent-matter-orchestra·tribunal-rebuttal·patent-orchestra·Orca를 네 계층으로 — 작업지시서와 결과 보고서, 공통 사건 데이터, 의미 기반 승인 8종, 기밀 반출·반입 관문, 필요할 때 묻고 진행하는 청구범위 정밀 해석·발명의 본질 분석",
    summary: "48편·38편 키트와 비공개 심판 반박 키트를 한 폴더로 합치지 않고, 상위 업무가 전문 모듈에 작업지시서로 일을 맡기고 결과 보고서를 근거·검증 상태·사람 승인에 묶는 통합 패키지를 설계하고 최소 구현했습니다. 관문 번호 대신 의미 기반 승인, 해시로 승인 뒤 변경과 기준 청구항 변경의 영향을 찾는 도구, 공개 조사 반출·반입 관문, 비식별화 점검, Orca 공식 문서 기준 명령안 어댑터, 사건 작업장을 만들며 스킬·도구를 설치하는 new_matter와 단계별 작업지시서를 만드는 new_task를 담았습니다. 1.2판은 처음 읽는 분을 위한 사무실 비유와 특허·AI 용어 풀이, 장마다 쉽게 말하면을 더하고, 기술 이해와 쟁점 분석 중 사용자에게 먼저 물어 필요하다는 답이 있을 때만 31편 청구범위 해석·32편 회피설계 판단 절차와 템플릿으로 청구범위 정밀 해석과 발명의 본질 심층 분석을 진행하는 단계(deep_analysis, 프롬프트 15~17, 시나리오 E)를 넣었습니다. 도구 13종과 시험 74개(31·32편 키트 시험 29개 별도), 프롬프트 18종(1.2).",
    reader: "심사·심판·소송을 AI 에이전트와 함께 대응하는 사내 변리사·사내 변호사, 48편·38편 키트를 쓰는 분, 특허 업무용 에이전트 체계를 설계하는 담당자",
    version: "1.2",
    date: "2026-12-10",
    length: "읽기 약 45분",
    status: "published",
    links: [
      { label: "화면으로 읽기", href: "patent-practice-orchestra/", primary: true },
      { label: "템플릿 내려받기", href: "patent-practice-orchestra/templates/" },
      { label: "키트 ZIP", href: "patent-practice-orchestra/downloads/patent-practice-orchestra-kit.zip" }
    ]
  }
];
