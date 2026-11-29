# 스프라이트 시트와 좌우 반전

- 시트: 프레임 폭 × 4칸(가로). 예) 64×64 프레임 → 256×64 PNG.
- 그리기: `ctx.drawImage(img, frame*FW, 0, FW, FH, -FW/2, -FH/2, FW, FH)` — 그 전에 `ctx.translate(화면x, 화면y); ctx.scale(facing, 1);`
- facing: 오른쪽 1, 왼쪽 -1. 위·아래만 움직일 때는 마지막 방향 유지.
- 프레임 넘김: 0.1~0.15초마다 `frame = (frame+1) % 4`. 멈추면 0.
- 그림 바꾸기: scripts/sprite_sheet.py의 BASE(몸), LEGS(다리 4프레임) 문자 그림을 고친다.
  `.` 투명 · K 윤곽 · S 피부 · C 옷 · E 눈 · B 신발. 옷 색은 `--color 2f80ed`.
