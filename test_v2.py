#!/usr/bin/env python3
"""refund-judge v2 검증 — 환불 요청서·내용증명 초안 생성/복사/인쇄 · 증빙 체크리스트 진행률·완료 저장.
결과: v2-results.json · 스크린샷: v2-shots/ · PDF: v2-shots/
"""
import json, datetime as dt
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
HTML_URI = (ROOT / 'index.html').resolve().as_uri()
SHOTS = ROOT / 'v2-shots'
SHOTS.mkdir(exist_ok=True)

checks = []
def check(name, ok, detail=''):
    checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)[:300]})
    print(('PASS ' if ok else 'FAIL ') + name + (' — ' + str(detail)[:160] if detail != '' else ''))

console_errors, page_errors, external = [], [], []
def hook(page):
    page.on('console', lambda m: console_errors.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: page_errors.append(str(e)))
    page.on('request', lambda r: external.append(r.url) if not r.url.startswith('file://') and not r.url.startswith('data:') and not r.url.startswith('blob:') else None)

def run_wizard(page, type_id='online', reason_id='mind', usage_id='unused', days_ago=0):
    if page.locator('#result').is_visible():
        page.locator('#restartBtn').click(); page.wait_for_timeout(150)
    page.locator(f'#typeOpts .opt[data-type="{type_id}"]').click()
    page.locator('.q[data-step="2"]').wait_for(state='visible')
    page.locator(f'#reasonOpts .opt[data-reason="{reason_id}"]').click()
    page.locator('.q[data-step="3"]').wait_for(state='visible')
    today = page.evaluate("() => { const d=new Date(); const p=n=>String(n).padStart(2,'0'); return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate()); }")
    d = (dt.date.fromisoformat(today) - dt.timedelta(days=days_ago)).isoformat()
    page.evaluate("(v) => { const el=document.getElementById('dateInput'); el.value=v; el.dispatchEvent(new Event('input',{bubbles:true})); }", d)
    page.wait_for_timeout(80)
    page.locator('#dateNext').click()
    page.locator('.q[data-step="4"]').wait_for(state='visible')
    page.locator(f'#usageOpts .opt[data-usage="{usage_id}"]').click()
    page.locator('#result').wait_for(state='visible')
    page.wait_for_timeout(400)

with sync_playwright() as p:
    browser = p.chromium.launch(args=['--no-sandbox'])
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900}, locale='ko-KR')
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
    page = ctx.new_page(); hook(page)
    page.goto(HTML_URI); page.wait_for_timeout(250)

    run_wizard(page)
    check('위저드 완료 → 결과', page.locator('#result').is_visible())

    # ── 1. 새 문서 2종 즉시 생성 ──
    req = page.locator('#requestText').inner_text()
    proof = page.locator('#proofText').inner_text()
    check('환불 요청서 자동 생성', req.startswith('환불 요청서') and '■ 요청인' in req and '■ 요청 내용' in req and '■ 첨부 서류' in req, req[:60].replace('\n', ' / '))
    check('환불 요청서 — 판정 근거·기한·근거 법령', '■ 근거 법령·기준' in req and '전자상거래' in req and '회신 기한' in req and '구분: 단순 변심' in req, [l for l in req.split('\n') if '구분' in l][:1])
    check('내용증명 초안 자동 생성', '내용증명 (최고장)' in proof and '수신인:' in proof and '발신인:' in proof, proof[:50].replace('\n', ' / '))
    check('내용증명 — 최고 문장·법적 조치 문장', '최고합니다' in proof and '소비자분쟁조정위원회' in proof and '1372' in proof, '')

    # ── 2. 입력값 반영 ──
    page.fill('#fSeller', 'OO스토어')
    page.fill('#fProduct', '무선 이어폰')
    page.fill('#fOrder', 'A123')
    page.fill('#fAmount', '39,000원')
    page.wait_for_timeout(200)
    req = page.locator('#requestText').inner_text()
    proof = page.locator('#proofText').inner_text()
    check('요청서에 판매처·상품·주문·금액 반영', all(x in req for x in ['OO스토어', '무선 이어폰', 'A123', '39,000원']))
    check('내용증명에 판매처·상품·금액 반영', all(x in proof for x in ['OO스토어', '무선 이어폰', '39,000원']))

    # ── 3. 체크리스트 진행률 & 완료 저장 ──
    check('체크 전 진행률 0 / 7', page.locator('#ckCount').inner_text() == '0 / 7' and page.locator('#ckSavedAt').inner_text() == '아직 저장 전', page.locator('#ckCount').inner_text())
    page.locator('#checklist input[data-ck="0"]').check()
    page.locator('#checklist input[data-ck="2"]').check()
    page.locator('#checklist input[data-ck="4"]').check()
    page.wait_for_timeout(150)
    check('3개 체크 → 3 / 7 · 바 43%', page.locator('#ckCount').inner_text() == '3 / 7' and page.locator('#ckBar').evaluate('e => e.style.width') == '43%', page.locator('#ckBar').evaluate('e => e.style.width'))
    check('체크 즉시 요청서·내용증명 [✓] 반영', '[✓] 주문 내역' in page.locator('#requestText').inner_text() and '주문 내역' in page.locator('#proofText').inner_text(), '')
    ls_before = page.evaluate("() => JSON.parse(localStorage.getItem('refund-judge:v1')||'{}').draft.checklistSavedAt || ''")
    check('저장 전에는 checklistSavedAt 없음', ls_before == '', ls_before)
    page.locator('#ckSave').click(); page.wait_for_timeout(250)
    saved = page.locator('#ckSavedAt').inner_text()
    check('체크 완료 저장 → 마지막 저장 시각 표시', '마지막 저장' in saved and '2027' in saved, saved)
    check('저장 상태 문구 3/7', page.locator('#ckStatus').inner_text() == '증빙 3/7 저장됨 ✓', page.locator('#ckStatus').inner_text())
    ls_after = page.evaluate("() => JSON.parse(localStorage.getItem('refund-judge:v1')||'{}').draft.checklistSavedAt || ''")
    check('localStorage에 저장 시각 기록', ls_after != '', ls_after)

    # ── 4. 모두 체크 → 완료 상태 + 저장 ──
    for i in [1, 3, 5, 6]:
        page.locator(f'#checklist input[data-ck="{i}"]').check()
    page.wait_for_timeout(150)
    check('7개 체크 → 7 / 7 · 완료 표시', page.locator('#ckCount').inner_text() == '7 / 7' and '모든 증빙 준비 완료' in page.locator('#ckSavedAt').inner_text() and page.locator('#ckProgressBox.is-done').count() == 1, page.locator('#ckSavedAt').inner_text())
    page.locator('#ckSave').click(); page.wait_for_timeout(200)
    check('전체 저장 → 증빙 7/7 저장됨', page.locator('#ckStatus').inner_text() == '증빙 7/7 저장됨 ✓', page.locator('#ckStatus').inner_text())

    # ── 5. 사건으로 저장 → reload 후 체크·저장 유지 ──
    page.locator('#trackBtn').scroll_into_view_if_needed(); page.locator('#trackBtn').click(); page.wait_for_timeout(400)
    page.reload(); page.wait_for_timeout(350)
    check('reload 후 체크 7개 유지', page.locator('#checklist input:checked').count() == 7, page.locator('#checklist input:checked').count())
    check('reload 후 저장 시각 유지', '마지막 저장' in page.locator('#ckSavedAt').inner_text(), page.locator('#ckSavedAt').inner_text())
    # 사건 카드에서 불러와도 저장 시각 유지
    if page.locator('.case-card [data-act="load"]').count():
        page.locator('.case-card [data-act="load"]').click(); page.wait_for_timeout(350)
        check('사건 불러오기 후 저장 시각 유지', '마지막 저장' in page.locator('#ckSavedAt').inner_text(), page.locator('#ckSavedAt').inner_text())

    # ── 6. 복사 ──
    page.locator('#copyRequest').click(); page.wait_for_timeout(300)
    st = page.locator('#copyRequestStatus').inner_text()
    clip_ok = False
    try:
        clip = page.evaluate("async () => await navigator.clipboard.readText()")
        clip_ok = clip.strip() == page.locator('#requestText').inner_text().strip()
    except Exception as e:
        clip = f'(clipboard unavailable: {e})'
    check('환불 요청서 복사 — 상태 표시', '복사' in st, st)
    check('클립보드 = 환불 요청서 전문', clip_ok, f'{len(clip)}자')
    page.locator('#copyProof').click(); page.wait_for_timeout(300)
    st2 = page.locator('#copyProofStatus').inner_text()
    clip_ok2 = False
    try:
        clip2 = page.evaluate("async () => await navigator.clipboard.readText()")
        clip_ok2 = clip2.strip() == page.locator('#proofText').inner_text().strip()
    except Exception:
        pass
    check('내용증명 복사 — 상태 표시', '복사' in st2, st2)
    check('클립보드 = 내용증명 전문', clip_ok2)

    # ── 7. 인쇄 (4종 문서) ──
    page.evaluate("() => { window.__printCalls = 0; window.print = () => { window.__printCalls++; }; }")
    page.locator('#tools').scroll_into_view_if_needed(); page.wait_for_timeout(250)
    page.screenshot(path=str(SHOTS / 'desktop-tools-request-proof.png'))

    for kind, title, kw in [
        ('demand', '환불 요구문', '판매자에게 보낼'),
        ('draft', '1372 피해구제 신청서 초안', '1372 소비자상담센터'),
        ('request', '환불 요청서', '■ 요청 내용'),
        ('proof', '내용증명 (최고장) 초안', '최고합니다'),
    ]:
        page.locator(f'[data-print-doc="{kind}"]').click(); page.wait_for_timeout(250)
        pv = page.locator('#print-view').inner_text()
        ok = title in pv and kw in pv and 'OO스토어' in pv
        check(f'{title} 인쇄 뷰 생성 · print 호출', ok, f'{len(pv)}자')
    calls = page.evaluate('() => window.__printCalls')
    check('문서 인쇄 4회 → print 4회 호출', calls == 4, calls)

    # 인쇄 PDF(환불 요청서) 실제 생성
    page.locator('[data-print-doc="request"]').click(); page.wait_for_timeout(200)
    page.emulate_media(media='print'); page.wait_for_timeout(200)
    disp = page.evaluate("() => ({app: getComputedStyle(document.getElementById('app')).display, pv: getComputedStyle(document.getElementById('print-view')).display})")
    check('인쇄 미디어: 앱 숨김·인쇄 뷰 표시', disp['app'] == 'none' and disp['pv'] == 'block', str(disp))
    page.set_viewport_size({'width': 900, 'height': 1273}); page.evaluate('() => window.scrollTo(0,0)'); page.wait_for_timeout(200)
    pdf = SHOTS / 'refund-request.pdf'
    page.pdf(path=str(pdf), format='A4', print_background=True)
    check('환불 요청서 A4 PDF (>10KB, %PDF)', pdf.exists() and pdf.stat().st_size > 10000 and pdf.read_bytes()[:4] == b'%PDF', f'{pdf.stat().st_size if pdf.exists() else 0} bytes')
    page.screenshot(path=str(SHOTS / 'desktop-print-request.png'))
    page.emulate_media(media='screen'); page.set_viewport_size({'width': 1440, 'height': 900}); page.wait_for_timeout(150)

    ov = page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
    check('데스크톱 가로 넘침 0', ov <= 0, ov)
    ctx.close()

    # ── 모바일 390 ──
    mctx = browser.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', is_mobile=True, has_touch=True)
    mp = mctx.new_page(); hook(mp)
    mp.goto(HTML_URI); mp.wait_for_timeout(250)
    run_wizard(mp, 'digital', 'autopay', 'partial', 1)
    mp.locator('#requestDoc').scroll_into_view_if_needed(); mp.wait_for_timeout(250)
    mov = mp.evaluate('document.documentElement.scrollWidth - window.innerWidth')
    check('모바일 도구 카드 가로 넘침 0', mov <= 0, mov)
    for sel in ['#requestDoc', '#proofDoc', '#draft1372', '#ckProgressBox']:
        b = mp.locator(sel).bounding_box()
        if not (b and b['x'] >= -0.5 and b['x'] + b['width'] <= 390.5):
            check(f'모바일 {sel} 뷰포트 안', False, b); break
    else:
        check('모바일 도구 카드·진행률 뷰포트 안', True)
    mp.screenshot(path=str(SHOTS / 'mobile-request-proof.png'))
    mp.locator('#ckProgressBox').scroll_into_view_if_needed(); mp.wait_for_timeout(150)
    mp.screenshot(path=str(SHOTS / 'mobile-checklist-progress.png'))
    mctx.close()
    browser.close()

check('콘솔 에러 0', len(console_errors) == 0, console_errors[:3])
check('페이지 에러 0', len(page_errors) == 0, page_errors[:3])
check('외부 요청 0', len(external) == 0, external[:3])

passed = sum(1 for c in checks if c['pass'])
out = {'total': len(checks), 'passed': passed, 'failed': len(checks) - passed, 'checks': checks,
       'console_errors': console_errors, 'page_errors': page_errors, 'external_requests': external}
(ROOT / 'v2-results.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"\n=== v2 {passed}/{len(checks)} PASS · FAIL {len(checks)-passed} ===")
