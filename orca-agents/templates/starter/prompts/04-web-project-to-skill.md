# 04. Claude 앱·ChatGPT 프로젝트를 로컬 스킬로

(먼저 웹/앱의 프로젝트 지침을 복사해 inbox/web-instructions.md로 저장하고, 지식 파일은 inbox/에 내려받아 둔다)
inbox/web-instructions.md를 스킬로 옮겨 줘.
`python tools/skillkit.py new --name <영문-이름> --from inbox/web-instructions.md --knowledge inbox/<지식파일들>`
로 만든 뒤, 지침 문장 중 웹/앱에서만 통하던 표현(예: "업로드한 파일", "이 대화에서")을 로컬 경로(inbox/, work/) 기준으로 고쳐 줘.
마지막에 lint → sync 하고, 웹 앱에 다시 올릴 묶음이 필요하면 `python tools/skillkit.py bundle`로 만들어 줘.
