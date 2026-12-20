"""Noor Kids - automated test suite.
Usage: python3 test_noor.py <url> [report.md]
Runs in headless Chrome. Each check is recorded with an ID, area and result."""
import sys, json, re, time
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8765/'
REPORT = sys.argv[2] if len(sys.argv) > 2 else None
results = []

def check(area, name, ok, detail=''):
    results.append((area, name, bool(ok), str(detail)[:160]))
    print(('PASS ' if ok else 'FAIL ') + f'[{area}] {name}' + (f' :: {detail}' if not ok and detail != '' else ''))

def new_page(b, w=390, h=844, scheme='light'):
    ctx = b.new_context(viewport={'width': w, 'height': h}, color_scheme=scheme)
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
    return ctx, pg, errs

def store(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('noorKids.v2'))")

def kid(pg):
    s = store(pg)
    return next(k for k in s['kids'] if k['id'] == s['cur'])

def setup_kid(pg, name='Yusuf', level='Senior'):
    pg.fill('#kidName', name)
    pg.click(f'.lvl button:has-text("{level}")')
    pg.click('text=Start learning')

def tab(pg, t):
    pg.click(f'nav button[data-tab={t}]')

with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])

    # ---------------- DATA INTEGRITY ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL)
    src = pg.content()
    data = pg.evaluate("""(()=>{
      const s=[...document.scripts].map(x=>x.textContent).join('\\n');
      return s.length})()""")
    # pull data arrays by evaluating the script text in an isolated function
    d = pg.evaluate("""(()=>{
      const t=[...document.scripts].map(x=>x.textContent).find(x=>x.includes('const DUAS='));
      const body=t.slice(t.indexOf('const DUAS='), t.indexOf('const KEY='));
      const f=new Function('now', body+';return {DUAS,SURAHS,LESSONS,LETTERS,DEEDS,LEVELS,LV,BADGES,ADHKAR:typeof ADHKAR!=="undefined"?ADHKAR:null}');
      return f(new Date());
    })()""")
    d2 = pg.evaluate("""(()=>{
      const t=[...document.scripts].map(x=>x.textContent).find(x=>x.includes('const NAMES='));
      const a=t.indexOf('const NAMES='), b=t.indexOf('const mine=');
      const f=new Function(t.slice(a,b)+';return {NAMES,NAMES_ML,ADHKAR}'.replace('ADHKAR','ADHKAR:typeof ADHKAR!=="undefined"?ADHKAR:[]'));
      try{return f()}catch(e){return {err:String(e)}}
    })()""")
    if 'err' in d2:
        d2 = pg.evaluate("""(()=>{const t=[...document.scripts].map(x=>x.textContent).find(x=>x.includes('const NAMES='));
          const m=t.match(/const NAMES=(\\[[\\s\\S]*?\\]);\\nconst NAMES_ML=/);const n=t.match(/const NAMES_ML=(\\[.*?\\]);/);
          return {NAMES:eval(m[1]),NAMES_ML:JSON.parse(n[1])}})()""")
    D, S, L = d['DUAS'], d['SURAHS'], d['LESSONS']
    check('Data', '13+ duas, all fields filled', len(D) >= 13 and all(x['ar'] and x['tr'] and x['en'] and x['src'] and x['tip'] for x in D), len(D))
    check('Data', 'Dua ids are unique', len({x['id'] for x in D}) == len(D))
    expected = {'fatiha': 7, 'ikhlas': 4, 'falaq': 5, 'nas': 6, 'kawthar': 3, 'asr': 3, 'nasr': 3, 'kafirun': 6, 'quraysh': 4}
    check('Data', '9 surahs with correct ayah counts', {s['id']: len(s['a']) for s in S} == expected, {s['id']: len(s['a']) for s in S})
    check('Data', 'Every ayah has Arabic and English', all(a[0] and a[1] for s in S for a in s['a']))
    check('Data', 'Arabic text has harakat (tashkeel)', all(re.search('[\u064B-\u0652]', a[0]) for s in S for a in s['a']))
    check('Data', '13 lessons with source and mission', len(L) == 13 and all(x['src'] and x['job'] for x in L))
    check('Data', '28 Arabic letters, unique', len(d['LETTERS']) == 28 and len({x[0] for x in d['LETTERS']}) == 28)
    check('Data', 'Every age-level key points to a real dua or surah', all(k in {x['id'] for x in D} | {x['id'] for x in S} for k in d['LV']), [k for k in d['LV'] if k not in {x['id'] for x in D} | {x['id'] for x in S}])
    check('Data', '99 Names of Allah, all unique', len(d2['NAMES']) == 99 and len({n[0] for n in d2['NAMES']}) == 99)
    check('Data', '99 Malayalam meanings, one per name', len(d2['NAMES_ML']) == 99 and all(re.search('[\u0D00-\u0D7F]', m) for m in d2['NAMES_ML']))
    check('Data', 'Badges in rising order', [x[0] for x in d['BADGES']] == sorted(x[0] for x in d['BADGES']))
    aud = pg.evaluate("Object.keys(window.AUD||{})")
    check('Data', 'All 36 audio clips present, none broken', sorted(aud) == sorted(['clothes','wc','wcout','ate','out','eat','sneeze','good','kursi','s_fatiha','s_ikhlas','s_falaq','s_nas','s_kawthar','s_asr','s_nasr','s_kafirun','s_quraysh','salam','astg','bism','fatimah','h33','s33','a33','hasbi','kalimat','radi','sayyid','sleep','subhan','tahlil','tahlil_s','wake','learn','parents']), sorted(aud))
    import base64, os
    same = [k for k in aud if os.path.exists(f'audio/{k}.mp3') and pg.evaluate(f"AUD['{k}'].startsWith('data:')") and base64.b64decode(pg.evaluate(f"AUD['{k}'].split(',')[1]")) != open(f'audio/{k}.mp3','rb').read()]
    check('Data', 'Each built-in clip is the exact trimmed file', not same, same)
    ctx.close()

    # ---------------- AUDIO DECODE ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL)
    res = pg.evaluate("""Promise.all(Object.keys(AUD).map(k=>new Promise(r=>{
        const a=new Audio();a.preload='auto';
        const src=AUD[k];
        if(src.startsWith('data:')){const b=atob(src.split(',')[1]),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);a.src=URL.createObjectURL(new Blob([u],{type:'audio/mpeg'}))}else a.src=src;
        const t=setTimeout(()=>r([k,-1]),8000);
        a.onloadedmetadata=()=>{clearTimeout(t);r([k,a.duration])};a.onerror=()=>{clearTimeout(t);r([k,-2])}})))""")
    bad = [r for r in res if r[1] <= 0.5]
    check('Audio', f'All {len(res)} clips load and decode', not bad, bad)
    long_ = [r for r in res if r[1] > 70]
    check('Audio', 'No clip longer than 70 s (nothing extra left in)', not long_, long_)
    ctx.close()

    # ---------------- ONBOARDING & PROFILES ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL)
    check('Onboarding', 'First visit shows the setup form', pg.locator('#kidForm').count() == 1)
    check('Onboarding', 'Bottom tabs hidden during setup', not pg.locator('nav').is_visible())
    pg.click('text=Start learning')
    check('Onboarding', 'Empty name is not accepted', pg.locator('#kidForm').count() == 1)
    pg.fill('#kidName', 'Yusuf'); pg.click('.lvl button:has-text("Little")')
    check('Onboarding', 'Choosing age group keeps typed name', pg.input_value('#kidName') == 'Yusuf')
    pg.click('text=Start learning')
    check('Onboarding', 'Greeting shows child name', 'Yusuf' in pg.inner_text('#greet'))
    check('Onboarding', 'Child saved with level 1', kid(pg)['lvl'] == 1 and kid(pg)['name'] == 'Yusuf')
    # XSS-safe name
    tab(pg, 'me'); pg.click('text=Add another child')
    pg.fill('#kidName', '<b>Ali</b>'); pg.click('text=Start learning')
    check('Security', 'Name with HTML is shown as text, not run', '<b>Ali</b>' in pg.inner_text('#greet'))
    check('Profiles', 'Second child becomes active', kid(pg)['name'] == '<b>Ali</b>')
    check('Profiles', '"Switch child" button appears with 2 children', pg.locator('#who').is_visible())
    tab(pg, 'me')
    pg.click('.kid button:has-text("Switch")')
    check('Profiles', 'Switching back to first child', kid(pg)['name'] == 'Yusuf')
    ctx.close()

    # ---------------- LEVELS ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL); setup_kid(pg, 'Little', 'Little')
    tab(pg, 'duas')
    main_ids = pg.eval_on_selector_all('.sec .list:first-of-type button[data-open]', 'e=>e.map(x=>x.dataset.open)')
    lv = d['LV']
    check('Levels', 'Little sees only level-1 duas first', all(lv.get(i, 1) == 1 for i in main_ids), main_ids)
    check('Levels', 'Harder duas listed under "when ready"', 'For bigger kids' in pg.inner_text('#view'))
    tab(pg, 'me'); pg.click('.lvl button:has-text("Senior")')
    check('Levels', 'Changing level saves', kid(pg)['lvl'] == 3)
    ctx.close()

    # ---------------- TODAY & STARS ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL); setup_kid(pg)
    view = pg.inner_text('#view')
    for t in ['Dua of the day', 'My good deeds today', 'Name of Allah for today', 'Today’s little lesson']:
        check('Today', f'Shows "{t}"', t in view)
    check('Today', 'Shows morning or evening adhkar card', 'Morning adhkar' in view or 'Evening adhkar' in view)
    pg.click('button[data-act=said]'); pg.click('button[data-act=said]')
    check('Stars', 'Saying today’s dua gives 3 stars only once', kid(pg)['stars'] == 3, kid(pg)['stars'])
    pg.click('button[data-act=deed][data-id=fajr]'); pg.click('button[data-act=deed][data-id=fajr]')
    check('Stars', 'Good deed gives 1 star only once a day', kid(pg)['stars'] == 4)
    pg.click('#view button[data-act=mission]'); pg.click('#view button[data-act=mission]')
    check('Stars', 'Mission gives 2 stars only once a day', kid(pg)['stars'] == 6)
    pg.click('#view button[data-act=name]')
    check('Stars', 'Name of the day gives 2 stars', kid(pg)['stars'] == 8)
    check('Stars', 'Header star count matches saved stars', pg.inner_text('#starCount') == str(kid(pg)['stars']))
    check('Streak', 'Today is recorded for the streak', len(kid(pg)['days']) == 1)
    ctx.close()

    # ---------------- DUAS + AUDIO BUTTONS ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL); setup_kid(pg)
    tab(pg, 'duas')
    ids = pg.eval_on_selector_all('#view .list button[data-open]', 'e=>e.map(x=>x.dataset.open)')
    no_audio, credit_missing = [], []
    for i in ids:
        pg.click(f'#view .list button[data-open="{i}"]')
        if pg.locator('button[data-act=play]').count() != 2: no_audio.append(i)
        elif not re.search('Recitation:|Audio:', pg.inner_text('#view')): credit_missing.append(i)
        pg.click('button.back')
    check('Duas', f'Dua book lists all {len(D)} duas', len(ids) == len(D), len(ids))
    check('Audio', 'Every dua except "Entering the masjid" has Listen + Repeat', no_audio == ['masjid'], no_audio)
    check('Audio', 'Every audio button shows a credit', not credit_missing, credit_missing)
    pg.click('#view .list button[data-open="clothes"]')
    pg.click('button[data-act=play][data-n="1"]'); pg.wait_for_timeout(400)
    check('Audio', 'Listen turns into Stop while playing', pg.locator('.aud button.on').inner_text().strip() == '■ Stop')
    pg.click('button[data-act=play][data-n="1"]')
    check('Audio', 'Tapping Stop stops it', pg.locator('.aud button.on').count() == 0)
    pg.click('button[data-act=play][data-n="3"]'); pg.wait_for_timeout(300)
    tab(pg, 'today')
    check('Audio', 'Changing tab stops the audio', pg.locator('.aud button.on').count() == 0)
    tab(pg, 'duas'); pg.click('#view .list button[data-open="clothes"]')
    pg.click('button[data-act=known]'); pg.click('button[data-act=known]')
    check('Stars', '"Know it by heart" gives 5 stars once', kid(pg)['stars'] == 5)
    ctx.close()

    # ---------------- ADHKAR ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL); setup_kid(pg)
    for code, title in [('am', 'Morning adhkar'), ('ae', 'Evening adhkar'), ('as', 'After salah adhkar')]:
        tab(pg, 'duas'); pg.click(f'button[data-open={code}]')
        check('Adhkar', f'{title} opens', title in pg.inner_text('#view'))
        before = kid(pg)['stars']
        n = 0
        while True:
            bs = pg.locator('button[data-act=dhikr]:not(.done)')
            if bs.count() == 0 or n > 400: break
            bs.first.click(); n += 1
        check('Adhkar', f'{title}: every counter can be completed', pg.locator('button[data-act=dhikr]:not(.done)').count() == 0, n)
        check('Stars', f'{title}: completing all gives +5 once', kid(pg)['stars'] - before == 5, kid(pg)['stars'] - before)
        pg.locator('button[data-act=dhikr]').first.click()
        check('Adhkar', f'{title}: extra taps after done give nothing', kid(pg)['stars'] - before == 5)
    tab(pg, 'duas'); pg.click('button[data-open=as]')
    order = pg.eval_on_selector_all('button[data-act=dhikr]', 'e=>e.map(x=>x.dataset.id)')
    check('Adhkar', 'After-salah order: Astaghfirullah first, Ayat al-Kursi last', order[0] == 'astg' and order[-1] == 'kursi', order)
    tab(pg, 'duas'); pg.click('button[data-open=am]')
    check('Adhkar', 'Morning set excludes after-salah items', 's33' not in pg.eval_on_selector_all('button[data-act=dhikr]', 'e=>e.map(x=>x.dataset.id)'))
    ctx.close()

    # ---------------- QURAN ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL); setup_kid(pg)
    for sid, cnt in expected.items():
        tab(pg, 'quran'); pg.click(f'.list button[data-open={sid}]')
        ok = pg.locator('button.ayah').count() == cnt and pg.locator('button[data-act=play]').count() == 2 and 'Sa‘ad Al-Ghamdi' in pg.inner_text('#view')
        check('Quran', f'{sid}: {cnt} ayahs, audio and reciter credit', ok)
    tab(pg, 'quran'); pg.click('.list button[data-open=ikhlas]')
    s0 = kid(pg)['stars']
    for i in range(4): pg.click(f'button.ayah[data-i="{i}"]')
    pg.click('button.ayah[data-i="0"]')
    check('Quran', 'Each ayah gives 1 star once (4 for Al-Ikhlas)', kid(pg)['stars'] - s0 == 4)
    check('Quran', 'Progress bar full after all ayahs', '100%' in pg.locator('.card .bar i').last.get_attribute('style'))
    pg.click('button[data-act=hifz]'); pg.click('button[data-act=hifz]')
    check('Quran', 'Memorised gives 10 stars once', kid(pg)['stars'] - s0 == 14)
    tab(pg, 'quran'); pg.click('.list button[data-open=alifba]')
    pg.click('.letters button >> nth=0'); pg.click('.letters button >> nth=0')
    check('Quran', 'Alif Ba: 28 letters, a letter gives 1 star once', pg.locator('.letters button').count() == 28 and kid(pg)['stars'] - s0 == 15)
    ctx.close()

    # ---------------- LESSONS & NAMES ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL); setup_kid(pg)
    tab(pg, 'lessons')
    check('Lessons', 'Today’s lesson + 12 others', pg.locator('details.card').count() == 12)
    pg.click('.list button[data-open=names]')
    check('Names', '99 names shown', pg.locator('.names button').count() == 99)
    pg.click('button[data-act=lang][data-v=ml]')
    check('Names', 'Malayalam only hides English meanings', pg.locator('.names small.ml').count() == 99 and pg.locator('.names small:not(.ml)').count() == 0)
    pg.click('button[data-act=lang][data-v=both]')
    check('Names', 'Both shows English and Malayalam', pg.locator('.names small').count() == 198)
    pg.reload()
    tab(pg, 'lessons'); pg.click('.list button[data-open=names]')
    check('Names', 'Language choice remembered after reload', pg.locator('.names small.ml').count() == 99)
    s0 = kid(pg)['stars']; pg.click('.names button >> nth=10'); pg.click('.names button >> nth=10')
    check('Names', 'Learning a name gives a star once', kid(pg)['stars'] - s0 == 1)
    ctx.close()

    # ---------------- QUIZ ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL); setup_kid(pg)
    for g in ['dua', 'ayah', 'letter', 'manners', 'names', 'mix']:
        tab(pg, 'play'); pg.click(f'button[data-act=quiz][data-id={g}]')
        good = True
        for q in range(5):
            opts = pg.eval_on_selector_all('.opts button', 'e=>e.map(x=>x.innerText.trim())')
            if len(opts) != 3 or len(set(opts)) != 3: good = False
            pg.click('.opts button >> nth=0')
            if pg.locator('.opts button.right').count() != 1: good = False
            pg.click('button[data-act=qnext]')
        check('Quiz', f'{g}: 5 questions, 3 different options, one right answer', good and 'Round finished' in pg.inner_text('#view'))
    tab(pg, 'play')
    for r in range(4):
        pg.click('button[data-act=quiz][data-id=letter]')
        for q in range(5):
            right = pg.evaluate("""(()=>{const b=[...document.querySelectorAll('.opts button')];return 0})()""")
            pg.click('.opts button >> nth=0'); pg.click('button[data-act=qnext]')
        pg.click('button[data-act=qexit]')
    check('Quiz', f'Quiz stars capped at 15 a day', kid(pg)['quiz'][list(kid(pg)['quiz'])[0]] <= 15, kid(pg)['quiz'])
    ctx.close()

    # ---------------- PERSISTENCE / MIGRATION / RESET ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL)
    pg.evaluate("localStorage.setItem('noorKids.v1',JSON.stringify({name:'Old',stars:12,said:{},known:{clothes:1},ayah:{},hifz:{},mission:{},days:[]}))")
    pg.reload()
    check('Upgrade', 'Progress from the first version is kept', kid(pg)['name'] == 'Old' and kid(pg)['stars'] == 12)
    tab(pg, 'me'); pg.click('button[data-act=reset]')
    check('Reset', 'Remove asks for a second tap', kid(pg)['name'] == 'Old')
    pg.click('button[data-act=reset]')
    check('Reset', 'Second tap removes the child and returns to setup', pg.locator('#kidForm').count() == 1)
    ctx.close()

    # ---------------- LAYOUT / THEMES / OFFLINE ----------------
    for w in (360, 768, 1280):
        ctx, pg, errs = new_page(b, w=w)
        pg.goto(URL); setup_kid(pg)
        wide = []
        for t in ['today', 'duas', 'quran', 'lessons', 'play', 'me']:
            tab(pg, t)
            if pg.evaluate('document.documentElement.scrollWidth') > w + 1: wide.append(t)
        check('Layout', f'No sideways scrolling at {w}px', not wide, wide)
        small = pg.evaluate("[...document.querySelectorAll('nav button,#view button')].filter(b=>b.offsetParent&&b.getBoundingClientRect().height<38).length")
        check('Layout', f'Buttons big enough to tap at {w}px', small == 0, small)
        ctx.close()
    ctx, pg, errs = new_page(b, scheme='dark')
    pg.goto(URL); setup_kid(pg)
    bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
    check('Theme', 'Dark mode uses a dark background', bg in ('rgb(23, 18, 58)',), bg)
    ctx.close()
    ctx, pg, errs = new_page(b)
    ctx.route(re.compile(r'^https?://(?!localhost|127\.0\.0\.1).*'), lambda r: r.abort())
    pg.goto(URL); setup_kid(pg)
    for t in ['today', 'duas', 'quran', 'lessons', 'play', 'me']: tab(pg, t)
    check('Offline', 'Whole app works with internet blocked', not errs, errs)
    ctx.close()

    # ---------------- ACCESSIBILITY ----------------
    ctx, pg, errs = new_page(b)
    pg.goto(URL); setup_kid(pg)
    check('Access', 'Page language and title set', pg.evaluate("document.documentElement.lang") == 'en' and pg.title() == 'Noor Kids')
    check('Access', 'Arabic text marked right-to-left', pg.evaluate("[...document.querySelectorAll('.ar')].every(e=>getComputedStyle(e).direction==='rtl')"))
    check('Access', 'Current tab is announced (aria-current)', pg.locator('nav button[aria-current=page]').count() == 1)
    check('Access', 'Star pop-ups are announced (role=status)', pg.locator('#toast[role=status]').count() == 1)
    ctx.close()

    # ---------------- INSTALLED APP (GitHub Pages version) ----------------
    if URL.startswith('http'):
        ctx, pg, errs = new_page(b)
        pg.goto(URL); setup_kid(pg)
        ok = pg.evaluate("navigator.serviceWorker.ready.then(r=>!!r.active)")
        check('Install', 'Offline helper (service worker) installs', ok)
        pg.wait_for_timeout(2500)
        n = pg.evaluate("caches.keys().then(k=>caches.open(k[0])).then(c=>c.keys()).then(x=>x.length)")
        check('Install', 'App and all 36 audio files saved for offline', n >= 41, n)
        ctx.set_offline(True)
        pg.reload()
        check('Install', 'App opens with no internet after first visit', 'Yusuf' in pg.inner_text('#greet'))
        r = pg.evaluate("new Promise(r=>{const a=new Audio('audio/sayyid.mp3');a.onloadedmetadata=()=>r(a.duration);a.onerror=()=>r(-1)})")
        check('Install', 'Audio plays with no internet (from saved copy)', r > 1, r)
        man = pg.evaluate("fetch('manifest.webmanifest').then(r=>r.json())")
        check('Install', 'App manifest has name and icons (Add to Home Screen)', man['name'] == 'Noor Kids' and len(man['icons']) == 2)
        ctx.close()
    b.close()

passed = sum(r[2] for r in results)
print(f'\n{passed}/{len(results)} passed')
if REPORT:
    with open(REPORT, 'w') as f:
        f.write(f'# Noor Kids test report\n\nRun: {time.strftime("%Y-%m-%d %H:%M")}, headless Chrome, phone size 390×844 unless stated.\n\n**{passed} of {len(results)} checks passed.**\n\n| # | Area | Check | Result | Note |\n|---|---|---|---|---|\n')
        for i, (a, n, ok, dt) in enumerate(results, 1):
            f.write(f'| {i} | {a} | {n} | {"✅ Pass" if ok else "❌ Fail"} | {"" if ok else dt.replace("|", "/")} |\n')
