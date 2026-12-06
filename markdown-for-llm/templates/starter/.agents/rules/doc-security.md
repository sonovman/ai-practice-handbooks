---
trigger: model_decision
description: 회사·고객 문서를 변환하거나 AI에 넘길 때, 또는 OCR·클라우드 변환을 고를 때 적용
---

# 문서 반출 규칙

- 변환 전에 "이 문서를 AI에 넣어도 되는지 사내 규칙을 확인했나요?"를 한 번 묻는다. 답이 없으면 진행하지 않는다.
- 기본 경로는 로컬: MarkItDown 기본 변환 → (스캔본) 내 PC 비전 모델 또는 OCRmyPDF.
- 클라우드 경로(외부 비전 모델 API, Azure Document Intelligence·Content Understanding)는 회사가 계약한 계정이고 사용자가 승인했을 때만. 개인 계정·무료 웹 도구·개인이 운영하는 중계 서버는 쓰지 않는다.
- MCP 서버(markitdown-mcp)는 STDIO 또는 127.0.0.1 에서만 띄운다. `--host 0.0.0.0` 같은 바깥 주소는 쓰지 않는다.
- 결과 .md에도 원본과 같은 보안 등급을 매긴다. 공개 저장소·공유 링크에 올리지 않는다.
