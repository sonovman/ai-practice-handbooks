# 소스 점검표 (source_gate)

- 전체 14 · 정상 4 · 경고 4 · 실패 6 (실패는 올리지 않음)

| # | 판정 | 종류 | 제목 | 내용 | 메모 |
|---|---|---|---|---|---|
| 1 | 정상 | web |  | https://www.uspto.gov/web/offices/pac/mpep/s2141.html |  |
| 2 | 정상 | web |  | https://www.epo.org/en/legal/guidelines-epc |  |
| 3 | 경고 | web | US6285999B1 | https://patents.google.com/patent/US6285999B1/en | 공보 웹페이지는 자동 접근이 막히면 FAILED가 됩니다. 확실히 하려면 공보 PDF를 파일로 올리세요. |
| 4 | 경고 | web |  | https://www.wipo.int/patentscope/en/ | HTTPS가 아닙니다. 공식 규칙은 HTTPS 공개 페이지이므로 https:// 로 바꿔 시도합니다. |
| 5 | **실패** | web |  | https://docs.google.com/document/d/EXAMPLE-ONLY/edit | Google Drive·Docs 주소는 API로 추가할 수 없습니다(400). Gemini Notebook 화면의 Drive 추가를 쓰거나 내용을 텍스트로 붙이세요. |
| 6 | 경고 | youtube |  | https://www.youtube.com/shorts/EXAMPLE-ONLY | 공식 문서가 안내하는 형식은 watch?v= 주소와 youtu.be 짧은 주소입니다(쇼츠·재생목록은 실패할 수 있음). / 공개 또는 일부 공개이고 자막이 있어야 합니다. 등록 뒤 상태(ACTIVE)를 확인하세요. |
| 7 | **실패** | web |  | https://www.uspto.gov/web/offices/pac/mpep/s2141.html | 앞 항목과 중복입니다. |
| 8 | **실패** | web |  | https://intranet/ip-wiki/claims | 사내망·내 PC 주소는 Google 서버가 열 수 없습니다. / HTTPS가 아닙니다. 공식 규칙은 HTTPS 공개 페이지이므로 https:// 로 바꿔 시도합니다. |
| 9 | 정상 | file | 공개자료-메모.md | 공개자료-메모.md |  |
| 10 | 경고 | file | public-note.pdf | public-note.pdf | 이 형식(.pdf)은 도구가 본문을 읽지 못합니다. 비밀 표지가 없는지 사람이 열어 확인하세요. |
| 11 | **실패** | file | 발명신고서-초안.md | 발명신고서-초안.md | 비밀 표지 발견: 대외비, 발명신고서, 외부 반출 금지, 출원 전 — 개인 계정 노트북에 올리지 않습니다. |
| 12 | **실패** | file | 청구항-대비표.xlsx | 청구항-대비표.xlsx | 엑셀은 지원 목록에 없습니다. CSV로 저장하거나 필요한 표를 텍스트로 옮기세요. |
| 13 | 정상 | text | 주간 IP 회의(공개 정보만): 경쟁사 A의 공개특허 3건 검토, 다음  | (텍스트 54자) |  |
| 14 | **실패** | text | [대외비] 미공개 개량 발명 아이디어 — 출원 전 검토 필요 | (텍스트 33자) | 비밀 표지 발견: 대외비, 미공개, 출원 전 — 개인 계정 노트북에 올리지 않습니다. |

다음 단계: 실패 항목을 고치거나 빼고, 경고는 읽어 본 뒤 `gn_api.py add` 또는 Claude 커넥터로 등록합니다.
