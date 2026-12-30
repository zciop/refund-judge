# 환불 판정소 v0.1.0 — Playwright E2E 결과

- 실행: 2026-12-30T15:04:55
- 결과: **94 / 94 PASS** · failed=0
- 콘솔 에러: 0 · 페이지 에러: 0 · 외부 요청: 0

| # | 검증 항목 | 결과 | 비고 |
|---:|---|---|---|
| 1 | 제목: 환불 판정소 | PASS | 환불 판정소 — 이거, 환불 될까요? |
| 2 | 히어로 h1 노출 | PASS | 이거, 환불 될까요? |
| 3 | 위저드 1단계 노출·구매 유형 6개 | PASS | 6개 |
| 4 | 사건함 빈 상태 노출 | PASS |  |
| 5 | 결과·도구 영역은 처음엔 숨김 | PASS |  |
| 6 | 구매 유형 선택 → 2단계(사유) 자동 이동·4개 | PASS | 4개 |
| 7 | 사유 선택 → 3단계(날짜) 이동·빠른 칩 8개 | PASS | next disabled=True |
| 8 | 날짜 칩 '3일 전' → 오늘-3일 반영 | PASS | 2026-12-27 |
| 9 | 날짜 피드백: 3일 경과·4일 남음 | PASS | 받은 날로부터 3일 지났어요. 7일 기한까지 4일 남았어요. |
| 10 | 4단계(개봉·사용) 이동·3개 선택지 | PASS |  |
| 11 | 판정: 유력 · 7일 문구 | PASS | 유력 / 7일 안이고 아직 안 열었으니 청약철회할 수 있어요 |
| 12 | 기한: 오늘+4일 · D-4 | PASS | 2027-01-03 (일) / D-4 |
| 13 | 판정 근거 3개+ · 다음 할 일 3개 | PASS | basis=4 |
| 14 | 면책 문구: 법률 자문이 아닙니다 | PASS |  |
| 15 | 선택 요약 문구 | PASS | 온라인 쇼핑몰 · 단순 변심 · 2026-12-27 (일) · 아직 안 열었어요 |
| 16 | 결과와 함께 도구 패널 노출 | PASS |  |
| 17 | 요구문에 제17조·청약철회·환불 문구 | PASS | 399자 |
| 18 | 1372 초안에 1372·신청인·첨부 증빙 | PASS | 881자 |
| 19 | 증빙 체크리스트 7개 | PASS | 7 |
| 20 | 입력 반영: 요구문에 판매처·상품·주문·금액 | PASS |  |
| 21 | 입력 반영: 1372 초안에 판매처·상품·금액 | PASS |  |
| 22 | 체크리스트 체크 → 초안 [✓] 반영 | PASS |  |
| 23 | 요구문 복사 버튼 → 복사 상태 표시 | PASS | 복사했어요 ✓ |
| 24 | 클립보드 내용 = 요구문 전문 | PASS | 403자 |
| 25 | 1372 초안 복사 버튼 → 복사 상태 표시 | PASS | 복사했어요 ✓ |
| 26 | 사건 등록 → 사건함 카운트 1 | PASS | 1 |
| 27 | 사건 카드: 제목·기한 D-4·단계 5개 | PASS |  |
| 28 | 사건 카드: 상품·금액 반영 | PASS |  |
| 29 | trackBtn 저장됨 상태 전환 | PASS | 사건함에 저장됨 ✓ |
| 30 | 진행 단계 클릭 → '요구 발송' 활성 | PASS | 요구 발송 |
| 31 | localStorage에 사건 저장 | PASS | ['refund-judge:v1'] |
| 32 | reload 후 사건 유지: 카운트 1·카드 존재 | PASS | 1 |
| 33 | reload 후: 제목·D-4·단계 '요구 발송' 유지 | PASS |  |
| 34 | reload 후: 입력값 유지 | PASS | OO스토어 |
| 35 | reload 후: 체크리스트 체크 유지 | PASS |  |
| 36 | 증거 요약 인쇄 버튼 → print 호출 1회 | PASS | 1 |
| 37 | 인쇄 뷰: 제목·판정·요구문·1372·체크리스트 포함 | PASS | 2321자 |
| 38 | 인쇄 뷰: 체크된 증빙 ☑ 표시 | PASS |  |
| 39 | 인쇄 미디어: 앱 숨김·인쇄 뷰 표시 | PASS | {'app': 'none', 'pv': 'block'} |
| 40 | A4 PDF 생성 (> 10KB) | PASS | 727452 bytes |
| 41 | 판정 불러오기 → 결과·입력 복원 | PASS | 유력 |
| 42 | 삭제 1차 클릭 → 확인 문구로 전환 | PASS | 한 번 더 누르면 삭제 |
| 43 | 삭제 2차 클릭 → 사건함 비움·빈 상태 표시 | PASS |  |
| 44 | 시나리오: 온라인·단순변심·미개봉·3일 → 유력 | PASS | verdict=유력 dday=D-4 deadline=2027-01-03 (일) |
| 45 | 시나리오: 온라인·단순변심·7일 초과 → 어려움 | PASS | verdict=어려움 dday=D+3 deadline=2026-12-27 (일) |
| 46 | 시나리오: 온라인·단순변심·개봉·2일 → 어려움 | PASS | verdict=어려움 dday=D-5 deadline=2027-01-04 (월) |
| 47 | 시나리오: 온라인·단순변심·시착·2일 → 조건부 | PASS | verdict=조건부 dday=D-5 deadline=2027-01-04 (월) |
| 48 | 시나리오: 온라인·하자·개봉·5일 → 유력 | PASS | verdict=유력 dday=D-85 deadline=2027-03-25 (목) |
| 49 | 시나리오: 온라인·광고와다름·3일 → 유력 | PASS | verdict=유력 dday=D-87 deadline=2027-03-27 (토) |
| 50 | 시나리오: 온라인·미사용 자동결제·2일 → 유력 | PASS | verdict=유력 dday=D-5 deadline=2027-01-04 (월) |
| 51 | 시나리오: 온라인·미사용 자동결제·12일 → 조건부 | PASS | verdict=조건부 dday=D+5 deadline=2026-12-25 (금) |
| 52 | 시나리오: 디지털·단순변심·미이용·3일 → 유력 | PASS | verdict=유력 dday=D-4 deadline=2027-01-03 (일) |
| 53 | 시나리오: 디지털·단순변심·이용완료 → 어려움 | PASS | verdict=어려움 dday=D-4 deadline=2027-01-03 (일) |
| 54 | 시나리오: 헬스장·단순변심·시작 전 → 유력 | PASS | verdict=유력 dday=기한 없음 deadline=법정 기한 없음 |
| 55 | 시나리오: 헬스장·단순변심·일부 이용 → 조건부 | PASS | verdict=조건부 dday=기한 없음 deadline=법정 기한 없음 |
| 56 | 시나리오: 헬스장·하자 → 유력 | PASS | verdict=유력 dday=기한 없음 deadline=법정 기한 없음 |
| 57 | 시나리오: 중고·단순변심 → 어려움 | PASS | verdict=어려움 dday=기한 없음 deadline=법정 기한 없음 |
| 58 | 시나리오: 중고·하자 → 조건부 | PASS | verdict=조건부 dday=기한 없음 deadline=법정 기한 없음 |
| 59 | 시나리오: 해외직구·단순변심·미개봉·3일 → 조건부 | PASS | verdict=조건부 dday=D-4 deadline=2027-01-03 (일) |
| 60 | 시나리오: 해외직구·하자 → 유력 | PASS | verdict=유력 dday=D-87 deadline=2027-03-27 (토) |
| 61 | 시나리오: 해외직구·단순변심·개봉 → 어려움 | PASS | verdict=어려움 dday=D-4 deadline=2027-01-03 (일) |
| 62 | 시나리오: 항공숙박·단순변심 → 조건부 | PASS | verdict=조건부 dday=기한 없음 deadline=법정 기한 없음 |
| 63 | 시나리오: 항공숙박·하자 → 유력 | PASS | verdict=유력 dday=기한 없음 deadline=법정 기한 없음 |
| 64 | 오늘 수령·단순변심 → 기한 오늘+7일·D-7 | PASS | 2027-01-06 (수) / D-7 |
| 65 | 10일 전 수령·단순변심 → D+3 표시 | PASS | D+3 / 기한이 3일 지났어요 |
| 66 | 하자·오배송 → 기한 3개월 뒤·D-day 표시 | PASS | 2027-03-30 (화) / D-90 |
| 67 | 헬스장 → 법정 기한 없음·기한 없음 표시 | PASS | 법정 기한 없음 / 기한 없음 |
| 68 | 중고거래 → 개인 간 거래 근거 포함 | PASS | 참고개인 간 거래에는 전자상거래법이 적용되지 않아요전자상거래법의 청약철회·자동결제 철회 규정은 사업자와 소비자 사이 거래에 적용돼요. 개인 간  |
| 69 | 항공·숙박: 출발·입실일로 D-day 계산 | PASS | 2027-01-08 (금) / D-9 |
| 70 | 하자 요구문: 3개월·판매자 부담 문구 | PASS |  |
| 71 | 하자 1372 초안: 손해배상·증빙 체크리스트 | PASS |  |
| 72 | 중고거래 요구문: 1372 압박 문구 없이 정중한 양해 | PASS |  |
| 73 | 데스크톱: 가로 오버플로 없음 | PASS | {'sw': 1440, 'iw': 1440} |
| 74 | 디자인 가드: 카드 좌·상단 강조선 0 | PASS | [] |
| 75 | 디자인 가드: 본문 17px·주요 버튼 17px | PASS | 17 / 17 |
| 76 | 데스크톱: 외부 요청 0 (index.html만) | PASS | 2건 |
| 77 | 데스크톱: 콘솔 에러 0 | PASS | [] |
| 78 | 데스크톱: 페이지 에러 0 | PASS | [] |
| 79 | 모바일: 히어로·위저드 노출 | PASS |  |
| 80 | 모바일: 초기 가로 오버플로 없음 | PASS | {'sw': 390, 'iw': 390} |
| 81 | 모바일: 선택지 1열 | PASS | 1 |
| 82 | 모바일: 선택지 터치 높이 72px+ | PASS | 78.0px |
| 83 | 모바일: 온라인·하자 → 유력 | PASS | 유력 / 하자·오배송은 개봉·사용과 상관없이 환불받을 수 있어요 |
| 84 | 모바일: 결과 후 가로 오버플로 없음 | PASS |  |
| 85 | 모바일: 주요 버튼 높이 48px+ | PASS | 54.1px |
| 86 | 모바일: 요구문에 입력 반영·3개월 문구 | PASS |  |
| 87 | 모바일: 요구문 복사 상태 표시 | PASS | 복사했어요 ✓ |
| 88 | 모바일: 도구 카드가 뷰포트를 넘지 않음 | PASS | max right=376.0 |
| 89 | 모바일: 사건 등록 → 카운트 1·카드 1 | PASS | 1 |
| 90 | 모바일: 사건 카드가 뷰포트를 넘지 않음·내부 가로 넘침 0 | PASS | right=376, innerOverflow=0 |
| 91 | 모바일: reload 후 사건 유지 | PASS |  |
| 92 | 모바일: 외부 요청 0 | PASS | 2건 |
| 93 | 모바일: 콘솔 에러 0 | PASS | [] |
| 94 | 모바일: 페이지 에러 0 | PASS | [] |

## 스크린샷

- `desktop-wizard-1440x900` — `/workspace/downloads/refund-judge-shots/desktop-wizard-1440x900.png`
- `desktop-result-1440x900` — `/workspace/downloads/refund-judge-shots/desktop-result-1440x900.png`
- `desktop-tools-1440x900` — `/workspace/downloads/refund-judge-shots/desktop-tools-1440x900.png`
- `desktop-case-1440x900` — `/workspace/downloads/refund-judge-shots/desktop-case-1440x900.png`
- `desktop-reload-case-1440x900` — `/workspace/downloads/refund-judge-shots/desktop-reload-case-1440x900.png`
- `desktop-print-preview-1440x900` — `/workspace/downloads/refund-judge-shots/desktop-print-preview-1440x900.png`
- `mobile-wizard-390x844` — `/workspace/downloads/refund-judge-shots/mobile-wizard-390x844.png`
- `mobile-date-390x844` — `/workspace/downloads/refund-judge-shots/mobile-date-390x844.png`
- `mobile-result-390x844` — `/workspace/downloads/refund-judge-shots/mobile-result-390x844.png`
- `mobile-tools-390x844` — `/workspace/downloads/refund-judge-shots/mobile-tools-390x844.png`
- `mobile-case-390x844` — `/workspace/downloads/refund-judge-shots/mobile-case-390x844.png`
