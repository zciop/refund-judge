#!/usr/bin/env python3
"""환불 판정소 v0.1.0 E2E 검증 (Playwright)

실행:
    python3 work/refund-judge/test_e2e.py

산출물:
    work/refund-judge/test-results.json    (검증 결과)
    work/refund-judge/test-results.md      (사람이 읽는 요약)
    downloads/refund-judge-shots/*.png     (데스크톱 1440×900 · 모바일 390×844 등)
    downloads/refund-judge-shots/evidence-summary.pdf (A4 인쇄용 증거 요약)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
HTML_PATH = HERE / "index.html"
HTML_URI = HTML_PATH.resolve().as_uri()
SHOTS_DIR = pathlib.Path(os.environ.get("RJ_SHOTS_DIR", str(ROOT / "downloads" / "refund-judge-shots")))
ART_DIR = HERE / "test-artifacts"

# 이 실행 환경에는 Chromium 런타임 라이브러리가 따로 풀려 있다. 일반 PC에는 없어도 된다.
_LOCAL_LIBS = ROOT / ".browser-libs"
if _LOCAL_LIBS.exists():
    _lib_paths = [
        str(_LOCAL_LIBS / "usr" / "lib" / "x86_64-linux-gnu"),
        str(_LOCAL_LIBS / "lib" / "x86_64-linux-gnu"),
    ]
    _cur = os.environ.get("LD_LIBRARY_PATH", "")
    os.environ["LD_LIBRARY_PATH"] = ":".join(_lib_paths + ([_cur] if _cur else []))

from playwright.sync_api import sync_playwright  # noqa: E402

WEEK = ["월", "화", "수", "목", "금", "토", "일"]

results: list[dict] = []
console_errors: list[str] = []
page_errors: list[str] = []
external_requests: list[str] = []
screenshots: dict[str, str] = {}


def check(name: str, ok: bool, detail: str = "") -> bool:
    ok = bool(ok)
    results.append({"name": name, "pass": ok, "detail": str(detail)})
    print(("  PASS  " if ok else "  FAIL  ") + name + (f" — {detail}" if detail else ""))
    return ok


def attach_diagnostics(page, label: str, record_requests: list[str] | None = None):
    page.on("pageerror", lambda exc: page_errors.append(f"[{label}] {exc}"))
    page.on("console", lambda msg: console_errors.append(f"[{label}] {msg.text}") if msg.type == "error" else None)

    def _on_request(req):
        url = req.url
        if record_requests is not None:
            record_requests.append(url)
        if not (url == HTML_URI or url.startswith("data:") or url.startswith("blob:")):
            external_requests.append(f"[{label}] {url}")

    page.on("request", _on_request)


def goto(page, url: str | None = None):
    page.goto(url or HTML_URI)
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(420)


def iso(d: dt.date) -> str:
    return d.isoformat()


def fmt_kr(d: dt.date) -> str:
    return f"{iso(d)} ({WEEK[d.weekday()]})"


def add_months(d: dt.date, n: int) -> dt.date:
    y = d.year + (d.month - 1 + n) // 12
    m = (d.month - 1 + n) % 12 + 1
    day = d.day
    while True:
        try:
            return dt.date(y, m, day)
        except ValueError:
            day -= 1


def js_today(page) -> dt.date:
    return dt.date.fromisoformat(page.evaluate(
        "() => { const d=new Date(); return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'); }"
    ))


def shot(page, name: str, full: bool = False) -> pathlib.Path:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    p = SHOTS_DIR / f"{name}.png"
    page.screenshot(path=str(p), full_page=full)
    screenshots[name] = str(p)
    return p


def visible(page, sel: str) -> bool:
    return page.locator(sel).first.is_visible()


def click_chip(page, label: str):
    page.locator("#dateChips .chip").filter(has_text=label).first.click()
    page.wait_for_timeout(60)


def fill_flow(page, type_id: str, reason_id: str, chip: str | None, days_ago: int | None, usage_id: str, use_date: str | None = None, from_restart: bool = True):
    """위저드 4단계를 클릭으로 통과해 판정 결과를 띄운다."""
    if from_restart and visible(page, "#result"):
        page.locator("#restartBtn").click()
        page.wait_for_timeout(200)
    page.locator(f'#typeOpts .opt[data-type="{type_id}"]').click()
    page.locator('.q[data-step="2"]').wait_for(state="visible")
    page.locator(f'#reasonOpts .opt[data-reason="{reason_id}"]').click()
    page.locator('.q[data-step="3"]').wait_for(state="visible")
    if chip:
        click_chip(page, chip)
    elif days_ago is not None:
        today = js_today(page)
        target = iso(today - dt.timedelta(days=days_ago))
        page.evaluate("(v) => { const el=document.getElementById('dateInput'); el.value=v; el.dispatchEvent(new Event('input',{bubbles:true})); }", target)
        page.wait_for_timeout(60)
    if use_date:
        page.fill("#useDateInput", use_date)
        page.evaluate("() => document.getElementById('useDateInput').dispatchEvent(new Event('input',{bubbles:true}))")
    page.locator("#dateNext").click()
    page.locator('.q[data-step="4"]').wait_for(state="visible")
    page.locator(f'#usageOpts .opt[data-usage="{usage_id}"]').click()
    page.locator("#result").wait_for(state="visible")
    page.wait_for_timeout(450)


def read_result(page) -> dict:
    return page.evaluate("""() => ({
        verdict: document.getElementById('verdictWord').textContent.trim(),
        cardClass: document.getElementById('verdictCard').className,
        headline: document.getElementById('verdictHeadline').textContent.trim(),
        summary: document.getElementById('verdictSummary').textContent.trim(),
        picked: document.getElementById('pickedLine').textContent.trim(),
        deadlineDate: document.getElementById('deadlineDate').textContent.trim(),
        deadlineLabel: document.getElementById('deadlineLabel').textContent.trim(),
        dday: document.getElementById('ddayValue').textContent.trim(),
        ddaySub: document.getElementById('ddaySub').textContent.trim(),
        basisCount: document.querySelectorAll('#basisList .basis').length,
        basisText: Array.from(document.querySelectorAll('#basisList .basis')).map(x => x.textContent).join(' '),
        nextCount: document.querySelectorAll('#nextList li').length,
        disclaimer: document.getElementById('resultDisclaimer').textContent.trim(),
        demand: document.getElementById('demandText').textContent,
        draft: document.getElementById('draftText').textContent,
        checklistCount: document.querySelectorAll('#checklist input[type=checkbox]').length,
        toolVisible: !document.getElementById('tools').hidden
    })""")


def run_scenarios_desktop(page, today: dt.date):
    print("\n[2] 판정 엔진 시나리오 (클릭 경로)")
    # (이름, type, reason, days_ago, usage, 기대 verdict, 추가 검증)
    cases = [
        ("온라인·단순변심·미개봉·3일 → 유력", "online", "mind", 3, "unused", "유력"),
        ("온라인·단순변심·7일 초과 → 어려움", "online", "mind", 10, "unused", "어려움"),
        ("온라인·단순변심·개봉·2일 → 어려움", "online", "mind", 2, "used", "어려움"),
        ("온라인·단순변심·시착·2일 → 조건부", "online", "mind", 2, "partial", "조건부"),
        ("온라인·하자·개봉·5일 → 유력", "online", "defect", 5, "used", "유력"),
        ("온라인·광고와다름·3일 → 유력", "online", "mismatch", 3, "unused", "유력"),
        ("온라인·미사용 자동결제·2일 → 유력", "online", "autopay", 2, "unused", "유력"),
        ("온라인·미사용 자동결제·12일 → 조건부", "online", "autopay", 12, "unused", "조건부"),
        ("디지털·단순변심·미이용·3일 → 유력", "digital", "mind", 3, "unused", "유력"),
        ("디지털·단순변심·이용완료 → 어려움", "digital", "mind", 3, "used", "어려움"),
        ("헬스장·단순변심·시작 전 → 유력", "membership", "mind", 5, "unused", "유력"),
        ("헬스장·단순변심·일부 이용 → 조건부", "membership", "mind", 5, "partial", "조건부"),
        ("헬스장·하자 → 유력", "membership", "defect", 5, "partial", "유력"),
        ("중고·단순변심 → 어려움", "secondhand", "mind", 2, "unused", "어려움"),
        ("중고·하자 → 조건부", "secondhand", "defect", 2, "used", "조건부"),
        ("해외직구·단순변심·미개봉·3일 → 조건부", "overseas", "mind", 3, "unused", "조건부"),
        ("해외직구·하자 → 유력", "overseas", "defect", 3, "used", "유력"),
        ("해외직구·단순변심·개봉 → 어려움", "overseas", "mind", 3, "used", "어려움"),
        ("항공숙박·단순변심 → 조건부", "travel", "mind", 2, "unused", "조건부"),
        ("항공숙박·하자 → 유력", "travel", "defect", 2, "used", "유력"),
    ]
    for label, t, r, days, u, expect in cases:
        fill_flow(page, t, r, None, days, u)
        res = read_result(page)
        ok = res["verdict"] == expect and res["basisCount"] >= 2 and res["nextCount"] == 3
        check(f"시나리오: {label}", ok, f"verdict={res['verdict']} dday={res['dday']} deadline={res['deadlineDate']}")

    # 날짜·기한 정밀 확인 (온라인·단순변심·오늘)
    fill_flow(page, "online", "mind", "오늘", None, "unused")
    res = read_result(page)
    expect_dl = fmt_kr(today + dt.timedelta(days=7))
    check("오늘 수령·단순변심 → 기한 오늘+7일·D-7", res["deadlineDate"] == expect_dl and res["dday"] == "D-7", f"{res['deadlineDate']} / {res['dday']}")

    # 기한 지남 D+ 표시
    fill_flow(page, "online", "mind", "10일 전", None, "unused")
    res = read_result(page)
    check("10일 전 수령·단순변심 → D+3 표시", res["dday"] == "D+3" and "기한이 3일 지났어요" in res["ddaySub"], f"{res['dday']} / {res['ddaySub']}")

    # 하자 3개월 기한
    fill_flow(page, "online", "defect", None, 0, "unused")
    res = read_result(page)
    expect_3m = fmt_kr(add_months(today, 3))
    check("하자·오배송 → 기한 3개월 뒤·D-day 표시", res["deadlineDate"] == expect_3m and res["dday"].startswith("D-") and "3개월" in res["deadlineLabel"], f"{res['deadlineDate']} / {res['dday']}")

    # 기한 없는 유형
    fill_flow(page, "membership", "mind", None, 5, "unused")
    res = read_result(page)
    check("헬스장 → 법정 기한 없음·기한 없음 표시", res["deadlineDate"] == "법정 기한 없음" and res["dday"] == "기한 없음", f"{res['deadlineDate']} / {res['dday']}")

    fill_flow(page, "secondhand", "mind", None, 2, "unused")
    res = read_result(page)
    check("중고거래 → 개인 간 거래 근거 포함", "전자상거래법이 적용되지 않아요" in res["basisText"], res["basisText"][:80])

    # 여행: 출발·입실일 입력 시 D-day 기준
    use_d = today + dt.timedelta(days=9)
    fill_flow(page, "travel", "mind", None, 2, "unused", use_date=iso(use_d))
    res = read_result(page)
    check("항공·숙박: 출발·입실일로 D-day 계산", res["deadlineDate"] == fmt_kr(use_d) and res["dday"] == "D-9", f"{res['deadlineDate']} / {res['dday']}")

    # 요구문·1372 문구의 사유별 차이
    fill_flow(page, "online", "defect", None, 5, "used")
    res = read_result(page)
    check("하자 요구문: 3개월·판매자 부담 문구", "제17조 제3항" in res["demand"] and "판매자 부담" in res["demand"], "")
    check("하자 1372 초안: 손해배상·증빙 체크리스트", "손해배상" in res["draft"] and "첨부 증빙 체크리스트" in res["draft"], "")

    fill_flow(page, "secondhand", "mind", None, 2, "unused")
    res = read_result(page)
    check("중고거래 요구문: 1372 압박 문구 없이 정중한 양해", "1372" not in res["demand"] and "양해" in res["demand"], "")


def test_desktop(browser):
    print("\n[1] 데스크톱 1440×900 · 위저드 → 판정 → 요구문 → 1372 → 사건함 → reload → 인쇄")
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    try:
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    except Exception:
        pass
    page = ctx.new_page()
    reqs: list[str] = []
    attach_diagnostics(page, "desktop", reqs)
    goto(page)

    # ── 초기 렌더링
    check("제목: 환불 판정소", "환불 판정소" in page.title(), page.title())
    check("히어로 h1 노출", "환불" in page.locator(".hero h1").inner_text(), page.locator(".hero h1").inner_text())
    check("위저드 1단계 노출·구매 유형 6개", visible(page, '.q[data-step="1"]') and page.locator("#typeOpts .opt").count() == 6, f"{page.locator('#typeOpts .opt').count()}개")
    check("사건함 빈 상태 노출", visible(page, "#caseEmpty") and page.locator("#caseCount").inner_text() == "0", "")
    check("결과·도구 영역은 처음엔 숨김", not visible(page, "#result") and not visible(page, "#tools"), "")
    shot(page, "desktop-wizard-1440x900")

    # ── 위저드 통과 (온라인 · 단순 변심 · 3일 전 · 미개봉)
    page.locator('#typeOpts .opt[data-type="online"]').click()
    page.locator('.q[data-step="2"]').wait_for(state="visible")
    check("구매 유형 선택 → 2단계(사유) 자동 이동·4개", page.locator("#reasonOpts .opt").count() == 4, f"{page.locator('#reasonOpts .opt').count()}개")
    page.locator('#reasonOpts .opt[data-reason="mind"]').click()
    page.locator('.q[data-step="3"]').wait_for(state="visible")
    check("사유 선택 → 3단계(날짜) 이동·빠른 칩 8개", page.locator("#dateChips .chip").count() == 8 and page.locator("#dateNext").is_disabled(), f"next disabled={page.locator('#dateNext').is_disabled()}")
    click_chip(page, "3일 전")
    today = js_today(page)
    dv = page.input_value("#dateInput")
    check("날짜 칩 '3일 전' → 오늘-3일 반영", dv == iso(today - dt.timedelta(days=3)), dv)
    fb = page.locator("#dateFeedback").inner_text()
    check("날짜 피드백: 3일 경과·4일 남음", "3일 지났어요" in fb and "4일 남았어요" in fb, fb)
    page.locator("#dateNext").click()
    page.locator('.q[data-step="4"]').wait_for(state="visible")
    check("4단계(개봉·사용) 이동·3개 선택지", visible(page, '.q[data-step="4"]') and page.locator("#usageOpts .opt").count() == 3, "")
    page.locator('#usageOpts .opt[data-usage="unused"]').click()
    page.locator("#result").wait_for(state="visible")
    page.wait_for_timeout(500)

    res = read_result(page)
    exp_dl = fmt_kr(today - dt.timedelta(days=3) + dt.timedelta(days=7))
    check("판정: 유력 · 7일 문구", res["verdict"] == "유력" and "7일" in res["headline"], f"{res['verdict']} / {res['headline']}")
    check("기한: 오늘+4일 · D-4", res["deadlineDate"] == exp_dl and res["dday"] == "D-4", f"{res['deadlineDate']} / {res['dday']}")
    check("판정 근거 3개+ · 다음 할 일 3개", res["basisCount"] >= 3 and res["nextCount"] == 3, f"basis={res['basisCount']}")
    check("면책 문구: 법률 자문이 아닙니다", "법률 자문이 아닙니다" in res["disclaimer"], "")
    check("선택 요약 문구", "온라인 쇼핑몰 · 단순 변심" in res["picked"], res["picked"])
    check("결과와 함께 도구 패널 노출", res["toolVisible"] and visible(page, "#demand") and visible(page, "#draft1372"), "")
    shot(page, "desktop-result-1440x900")

    # ── 요구문 · 1372 초안
    check("요구문에 제17조·청약철회·환불 문구", "제17조" in res["demand"] and "청약철회" in res["demand"] and "환불" in res["demand"], f"{len(res['demand'])}자")
    check("1372 초안에 1372·신청인·첨부 증빙", "1372" in res["draft"] and "신청인" in res["draft"] and "첨부 증빙 체크리스트" in res["draft"], f"{len(res['draft'])}자")
    check("증빙 체크리스트 7개", res["checklistCount"] == 7, str(res["checklistCount"]))

    page.fill("#fSeller", "OO스토어")
    page.fill("#fProduct", "무선 이어폰")
    page.fill("#fOrder", "A123")
    page.fill("#fAmount", "39,000원")
    page.wait_for_timeout(120)
    res = read_result(page)
    check("입력 반영: 요구문에 판매처·상품·주문·금액", all(x in res["demand"] for x in ["OO스토어", "무선 이어폰", "A123", "39,000원"]), "")
    check("입력 반영: 1372 초안에 판매처·상품·금액", all(x in res["draft"] for x in ["OO스토어", "무선 이어폰", "39,000원"]), "")

    # 증빙 체크
    page.locator('#checklist input[data-ck="0"]').check()
    page.locator('#checklist input[data-ck="2"]').check()
    page.wait_for_timeout(80)
    draft_now = page.locator("#draftText").inner_text()
    check("체크리스트 체크 → 초안 [✓] 반영", "[✓] 주문 내역" in draft_now and "[✓] 상품 상세페이지" in draft_now, "")

    # 복사
    page.locator("#copyDemand").click()
    page.wait_for_timeout(300)
    st = page.locator("#copyDemandStatus").inner_text()
    check("요구문 복사 버튼 → 복사 상태 표시", "복사" in st, st)
    clip_ok = False
    clip_text = ""
    try:
        clip_text = page.evaluate("async () => await navigator.clipboard.readText()")
        clip_ok = clip_text.strip() == page.locator("#demandText").inner_text().strip()
    except Exception as e:
        clip_text = f"(clipboard read unavailable: {e})"
    check("클립보드 내용 = 요구문 전문", clip_ok, f"{len(clip_text)}자")
    page.locator("#copyDraft").click()
    page.wait_for_timeout(200)
    check("1372 초안 복사 버튼 → 복사 상태 표시", "복사" in page.locator("#copyDraftStatus").inner_text(), page.locator("#copyDraftStatus").inner_text())

    # 도구 스크린샷
    page.locator("#tools").scroll_into_view_if_needed()
    page.wait_for_timeout(350)
    shot(page, "desktop-tools-1440x900")

    # ── 사건 추적 등록
    page.locator("#trackBtn").scroll_into_view_if_needed()
    page.locator("#trackBtn").click()
    page.wait_for_timeout(500)
    check("사건 등록 → 사건함 카운트 1", page.locator("#caseCount").inner_text() == "1" and page.locator(".case-card").count() == 1, page.locator("#caseCount").inner_text())
    card_text = page.locator(".case-card").first.inner_text()
    check("사건 카드: 제목·기한 D-4·단계 5개", "온라인 쇼핑몰 · 단순 변심" in card_text and "D-4" in card_text and page.locator(".case-card .stage").count() == 5, "")
    check("사건 카드: 상품·금액 반영", "무선 이어폰" in card_text and "39,000원" in card_text, "")
    check("trackBtn 저장됨 상태 전환", "저장됨" in page.locator("#trackBtn").inner_text(), page.locator("#trackBtn").inner_text())
    page.locator("#cases").scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    shot(page, "desktop-case-1440x900")

    # 단계 변경
    page.locator('.case-card .stage[data-stage="1"]').click()
    page.wait_for_timeout(200)
    st_on = page.locator('.case-card .stage.is-on').inner_text()
    check("진행 단계 클릭 → '요구 발송' 활성", st_on.strip() == "요구 발송" and "답변" in page.locator(".case-card .case-hint").inner_text(), st_on)

    # ── reload 후 영속 확인
    ls_before = page.evaluate("() => Object.keys(localStorage)")
    check("localStorage에 사건 저장", any("refund-judge" in k for k in ls_before), str(ls_before))
    page.reload()
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(500)
    check("reload 후 사건 유지: 카운트 1·카드 존재", page.locator("#caseCount").inner_text() == "1" and page.locator(".case-card").count() == 1, page.locator("#caseCount").inner_text())
    card_text = page.locator(".case-card").first.inner_text()
    check("reload 후: 제목·D-4·단계 '요구 발송' 유지", "온라인 쇼핑몰 · 단순 변심" in card_text and "D-4" in card_text and page.locator(".case-card .stage.is-on").inner_text().strip() == "요구 발송", "")
    check("reload 후: 입력값 유지", page.input_value("#fSeller") == "OO스토어" and page.input_value("#fAmount") == "39,000원", page.input_value("#fSeller"))
    check("reload 후: 체크리스트 체크 유지", page.locator('#checklist input[data-ck="0"]').is_checked() and page.locator('#checklist input[data-ck="2"]').is_checked(), "")
    shot(page, "desktop-reload-case-1440x900")

    # ── A4 인쇄용 증거 요약
    page.evaluate("() => { window.__printCalls = 0; window.print = () => { window.__printCalls++; }; }")
    page.locator('.case-card [data-act="print"]').click()
    page.wait_for_timeout(400)
    calls = page.evaluate("() => window.__printCalls")
    pv = page.locator("#print-view").inner_text()
    check("증거 요약 인쇄 버튼 → print 호출 1회", calls == 1, str(calls))
    check("인쇄 뷰: 제목·판정·요구문·1372·체크리스트 포함", all(x in pv for x in ["환불 분쟁 증거 요약", "온라인 쇼핑몰 · 단순 변심", "판매자에게 보낸 요구문", "1372 소비자상담센터 피해구제 신청서 초안", "증빙 체크리스트", "무선 이어폰", "39,000원", "법률 자문이 아닙니다"]), f"{len(pv)}자")
    check("인쇄 뷰: 체크된 증빙 ☑ 표시", "☑ 주문 내역" in pv and "☐ 상품 사진" in pv, "")
    # 인쇄 미디어에서 앱 숨김 + 인쇄 뷰 표시
    page.emulate_media(media="print")
    page.wait_for_timeout(200)
    disp = page.evaluate("() => ({app: getComputedStyle(document.getElementById('app')).display, pv: getComputedStyle(document.getElementById('print-view')).display})")
    check("인쇄 미디어: 앱 숨김·인쇄 뷰 표시", disp["app"] == "none" and disp["pv"] == "block", str(disp))
    page.set_viewport_size({"width": 900, "height": 1273})
    page.evaluate("() => window.scrollTo(0, 0)")
    page.wait_for_timeout(250)
    shot(page, "desktop-print-preview-1440x900")
    pdf_path = SHOTS_DIR / "evidence-summary.pdf"
    page.pdf(path=str(pdf_path), format="A4", print_background=True)
    check("A4 PDF 생성 (> 10KB)", pdf_path.exists() and pdf_path.stat().st_size > 10_000, f"{pdf_path.stat().st_size if pdf_path.exists() else 0} bytes")
    page.emulate_media(media="screen")
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(200)

    # ── 판정 불러오기
    page.locator('.case-card [data-act="load"]').click()
    page.wait_for_timeout(500)
    res = read_result(page)
    check("판정 불러오기 → 결과·입력 복원", visible(page, "#result") and res["verdict"] == "유력" and page.input_value("#fProduct") == "무선 이어폰", res["verdict"])

    # ── 삭제 (2단계 확인)
    page.locator('.case-card [data-act="delete"]').scroll_into_view_if_needed()
    page.locator('.case-card [data-act="delete"]').click()
    page.wait_for_timeout(120)
    armed = page.locator('.case-card [data-act="delete"]').inner_text()
    check("삭제 1차 클릭 → 확인 문구로 전환", "한 번 더" in armed, armed)
    page.locator('.case-card [data-act="delete"]').click()
    page.wait_for_timeout(250)
    check("삭제 2차 클릭 → 사건함 비움·빈 상태 표시", page.locator("#caseCount").inner_text() == "0" and page.locator(".case-card").count() == 0 and visible(page, "#caseEmpty"), "")

    # ── 시나리오 스위트
    run_scenarios_desktop(page, today)

    # ── 레이아웃·디자인 가드 (데스크톱)
    page.locator("#restartBtn").click()
    page.wait_for_timeout(300)
    over = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check("데스크톱: 가로 오버플로 없음", over["sw"] <= over["iw"] + 1, str(over))
    style = page.evaluate("""() => {
        const names = ['.opt','.tool-card','.case-card','.verdict-card','.basis','.panel','.meta-item'];
        const bad = [];
        for (const n of names) for (const el of document.querySelectorAll(n)) {
            const cs = getComputedStyle(el);
            if (parseFloat(cs.borderLeftWidth) > 0 || parseFloat(cs.borderTopWidth) > 0) bad.push(n + ':' + cs.borderLeftWidth + '/' + cs.borderTopWidth);
        }
        const bodyFs = parseFloat(getComputedStyle(document.body).fontSize);
        const btnFs = parseFloat(getComputedStyle(document.getElementById('trackBtn')).fontSize);
        return {bad, bodyFs, btnFs};
    }""")
    check("디자인 가드: 카드 좌·상단 강조선 0", len(style["bad"]) == 0, str(style["bad"]))
    check("디자인 가드: 본문 17px·주요 버튼 17px", style["bodyFs"] >= 16.5 and style["btnFs"] >= 16, f"{style['bodyFs']} / {style['btnFs']}")

    check("데스크톱: 외부 요청 0 (index.html만)", len(reqs) >= 1 and all(u == HTML_URI for u in reqs), f"{len(reqs)}건")
    check("데스크톱: 콘솔 에러 0", len([e for e in console_errors if e.startswith('[desktop]')]) == 0, str(console_errors[:3]))
    check("데스크톱: 페이지 에러 0", len([e for e in page_errors if e.startswith('[desktop]')]) == 0, str(page_errors[:3]))
    ctx.close()


def test_mobile(browser):
    print("\n[3] 모바일 390×844 · 위저드 → 판정 → 복사 → 추적 → 스크린샷")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    try:
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    except Exception:
        pass
    page = ctx.new_page()
    reqs: list[str] = []
    attach_diagnostics(page, "mobile", reqs)
    goto(page)

    check("모바일: 히어로·위저드 노출", visible(page, ".hero h1") and visible(page, '.q[data-step="1"]'), "")
    over = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check("모바일: 초기 가로 오버플로 없음", over["sw"] <= over["iw"] + 1, str(over))
    # 선택지 1열 배치
    cols = page.evaluate("() => getComputedStyle(document.getElementById('typeOpts')).gridTemplateColumns.split(' ').length")
    check("모바일: 선택지 1열", cols == 1, str(cols))
    opt_h = page.locator("#typeOpts .opt").first.bounding_box()["height"]
    check("모바일: 선택지 터치 높이 72px+", opt_h >= 72, f"{opt_h:.1f}px")
    shot(page, "mobile-wizard-390x844")

    # 위저드 통과: 온라인 · 하자·오배송 · 7일 전 · 일부 사용
    page.locator('#typeOpts .opt[data-type="online"]').click()
    page.locator('.q[data-step="2"]').wait_for(state="visible")
    page.locator('#reasonOpts .opt[data-reason="defect"]').click()
    page.locator('.q[data-step="3"]').wait_for(state="visible")
    click_chip(page, "7일 전")
    shot(page, "mobile-date-390x844")
    page.locator("#dateNext").click()
    page.locator('.q[data-step="4"]').wait_for(state="visible")
    page.locator('#usageOpts .opt[data-usage="partial"]').click()
    page.locator("#result").wait_for(state="visible")
    page.wait_for_timeout(500)

    res = read_result(page)
    check("모바일: 온라인·하자 → 유력", res["verdict"] == "유력" and "하자" in res["headline"], f"{res['verdict']} / {res['headline']}")
    check("모바일: 결과 후 가로 오버플로 없음", page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1"), "")
    h = page.evaluate("() => { const b=document.getElementById('trackBtn').getBoundingClientRect(); return b.height; }")
    check("모바일: 주요 버튼 높이 48px+", h >= 48, f"{h:.1f}px")
    shot(page, "mobile-result-390x844")

    # 도구: 입력·복사
    page.locator("#demand").scroll_into_view_if_needed()
    page.wait_for_timeout(350)
    page.fill("#fSeller", "모바일스토어")
    page.fill("#fProduct", "운동화")
    page.fill("#fAmount", "59,000원")
    page.wait_for_timeout(150)
    res = read_result(page)
    check("모바일: 요구문에 입력 반영·3개월 문구", "모바일스토어" in res["demand"] and "운동화" in res["demand"] and "제17조 제3항" in res["demand"], "")
    page.locator("#copyDemand").scroll_into_view_if_needed()
    page.locator("#copyDemand").click()
    page.wait_for_timeout(300)
    check("모바일: 요구문 복사 상태 표시", "복사" in page.locator("#copyDemandStatus").inner_text(), page.locator("#copyDemandStatus").inner_text())
    tool_edges = page.evaluate("() => Math.max(...Array.from(document.querySelectorAll('.tool-card')).filter(e => e.offsetParent !== null).map(e => e.getBoundingClientRect().right))")
    check("모바일: 도구 카드가 뷰포트를 넘지 않음", tool_edges <= 390.5, f"max right={tool_edges:.1f}")
    shot(page, "mobile-tools-390x844")

    # 사건 등록
    page.locator("#trackBtn").scroll_into_view_if_needed()
    page.locator("#trackBtn").tap()
    page.wait_for_timeout(600)
    check("모바일: 사건 등록 → 카운트 1·카드 1", page.locator("#caseCount").inner_text() == "1" and page.locator(".case-card").count() == 1, page.locator("#caseCount").inner_text())
    case_edges = page.evaluate("() => Math.round(Math.max(...Array.from(document.querySelectorAll('.case-card')).map(e => e.getBoundingClientRect().right)))")
    inner_overflow = page.evaluate("() => { const c=document.querySelector('.case-card'); return c.scrollWidth - c.clientWidth; }")
    check("모바일: 사건 카드가 뷰포트를 넘지 않음·내부 가로 넘침 0", case_edges <= 390 and inner_overflow <= 1, f"right={case_edges}, innerOverflow={inner_overflow}")
    page.locator("#cases").scroll_into_view_if_needed()
    page.wait_for_timeout(350)
    shot(page, "mobile-case-390x844")

    # reload 후 유지
    page.reload()
    page.wait_for_timeout(500)
    check("모바일: reload 후 사건 유지", page.locator("#caseCount").inner_text() == "1" and "온라인 쇼핑몰 · 하자·오배송" in page.locator(".case-card").first.inner_text(), "")

    check("모바일: 외부 요청 0", len(reqs) >= 1 and all(u == HTML_URI for u in reqs), f"{len(reqs)}건")
    check("모바일: 콘솔 에러 0", len([e for e in console_errors if e.startswith('[mobile]')]) == 0, str(console_errors[:3]))
    check("모바일: 페이지 에러 0", len([e for e in page_errors if e.startswith('[mobile]')]) == 0, str(page_errors[:3]))
    ctx.close()


def write_reports():
    passed = sum(1 for r in results if r["pass"])
    failed = len(results) - passed
    out = {
        "generatedAt": dt.datetime.now().isoformat(timespec="seconds"),
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "consoleErrors": console_errors,
        "pageErrors": page_errors,
        "externalRequests": external_requests,
        "screenshots": screenshots,
        "checks": results,
    }
    (HERE / "test-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# 환불 판정소 v0.1.0 — Playwright E2E 결과",
        "",
        f"- 실행: {out['generatedAt']}",
        f"- 결과: **{passed} / {len(results)} PASS** · failed={failed}",
        f"- 콘솔 에러: {len(console_errors)} · 페이지 에러: {len(page_errors)} · 외부 요청: {len(external_requests)}",
        "",
        "| # | 검증 항목 | 결과 | 비고 |",
        "|---:|---|---|---|",
    ]
    for i, r in enumerate(results, 1):
        detail = str(r["detail"]).replace("|", "\\|").replace("\n", " ")[:120]
        lines.append(f"| {i} | {r['name']} | {'PASS' if r['pass'] else 'FAIL'} | {detail} |")
    lines += ["", "## 스크린샷", ""]
    for k, v in screenshots.items():
        lines.append(f"- `{k}` — `{v}`")
    (HERE / "test-results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return passed, failed


def main():
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    if not HTML_PATH.exists():
        print("index.html 없음:", HTML_PATH)
        sys.exit(1)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--font-render-hinting=none"])
        try:
            test_desktop(browser)
            test_mobile(browser)
        finally:
            browser.close()
    passed, failed = write_reports()
    print(f"\n=== {passed}/{len(results)} PASS · failed={failed} ===")
    print(f"콘솔 에러 {len(console_errors)} · 페이지 에러 {len(page_errors)} · 외부 요청 {len(external_requests)}")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
