# Выключатель «Ассистент в WhatsApp» в окне WhatsApp (05.12.2026): показывает состояние, переключает, при ошибке не врёт,
# в переписке WhatsApp честно пишет «выключен» и даёт «Включить ассистента»; у кабинетов со своим ассистентом выключателя нет; окно по-таджикски.
# Сервер n8n подменён заглушкой. Запуск из корня репозитория: python3 test/wa_ai_e2e.py
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(['python3', '-m', 'http.server', '8133'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
CAB = 'kcabinetwaaitest000000000000'
S = {'on': False, 'own': False, 'fail': False, 'calls': []}
def check(c, m):
    print(('ok - ' if c else 'FAIL - ') + m)
    if not c: raise SystemExit(1)
def n8n(route):
    path = route.request.url.split('/webhook/')[-1].split('?')[0]
    try: body = json.loads(route.request.post_data or '{}')
    except Exception: body = {}
    st, res = 200, {'ok': True}
    if path == 'cabinet': res = {'ok': True, 'channels': {'whatsapp': 'on'}, 'bot': '', 'paidUntil': '2099-12-31', 'tarif': 'paid'}
    elif path == 'cabinet-wa-status': res = {'ok': True, 'state': 'open', 'number': '992900000001'}
    elif path == 'cabinet-ig-pause': res = {'ok': True, 'paused': False}
    elif path == 'cabinet-wa-ai':
        S['calls'].append(body)
        if body.get('code') != CAB: st, res = 401, {'ok': False, 'error': 'cabinet'}
        elif S['own']: res = {'ok': True, 'own': True, 'on': None}
        elif 'on' in body and S['fail']: st, res = 500, {'message': 'boom'}
        elif 'on' in body: S['on'] = bool(body['on']); res = {'ok': True, 'own': False, 'on': S['on'], 'saved': True}
        else: res = {'ok': True, 'own': False, 'on': S['on']}
    route.fulfill(status=st, content_type='application/json', body=json.dumps(res))
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        for lang in ('tg', 'ru'):
            S.update(on=False, own=False, fail=False, calls=[])
            ctx = b.new_context(viewport={'width': 390, 'height': 844})
            ctx.add_init_script("try{localStorage.setItem('ew_cab','%s');localStorage.setItem('ew_lang','%s');localStorage.setItem('ew_addx','1');}catch(e){}" % (CAB, lang))
            ctx.route('**/webhook/**', n8n)
            pg = ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
            pg.goto('http://localhost:8133/window.html'); pg.wait_for_timeout(1500)
            check(pg.evaluate('WA_AI') is False and len([c for c in S['calls'] if 'on' not in c]) == 1, lang + ': состояние спрошено один раз при открытии кабинета')
            pg.evaluate('open_wa()'); pg.wait_for_timeout(700)
            sw = pg.locator('#wa-ai-sw')
            check(pg.locator('#wa-ai').is_visible() and sw.get_attribute('aria-checked') == 'false' and sw.is_enabled(), lang + ': в окне WhatsApp выключатель в положении «выкл»')
            if lang == 'tg':
                check(pg.locator('#wa-ai-l').inner_text() == 'Ассистент дар WhatsApp' and pg.locator('#wa-ai-t').inner_text().startswith('Хомӯш:'), 'tg: выключатель по-таджикски')
                check(pg.locator('#wa-off-btn').inner_text() == 'WhatsApp-ро ҷудо кардан' and pg.locator('#wa-re').inner_text() == 'WhatsApp-ро аз нав пайваст кардан', 'tg: кнопки окна WhatsApp по-таджикски')
            sw.click(); pg.wait_for_timeout(400)
            check(S['on'] is True and sw.get_attribute('aria-checked') == 'true', lang + ': нажатие включает (на сервер ушло on: true)')
            S['fail'] = True; sw.click(); pg.wait_for_timeout(400)
            check(S['on'] is True and sw.get_attribute('aria-checked') == 'true', lang + ': ошибка сервера — положение не меняется')
            S['fail'] = False; sw.click(); pg.wait_for_timeout(400)
            check(S['on'] is False and sw.get_attribute('aria-checked') == 'false', lang + ': повторное нажатие выключает')
            pg.evaluate("$('m-wa').close()")
            pg.evaluate("(function(){ var c = { kanal: 'whatsapp', id: '992900000001', name: 'Тест', messages: [] }; CUR = c; pz_show(c); })()"); pg.wait_for_timeout(400)
            check(pg.evaluate("$('pz-bar').dataset.p") == 'wa' and pg.evaluate("lola_state({kanal:'whatsapp', id:'992900000001'})") == 'off', lang + ': в переписке WhatsApp честно «ассистент выключен»')
            pg.evaluate("$('pz-b').click()"); pg.wait_for_timeout(500)
            check(S['on'] is True and pg.evaluate("$('pz-bar').dataset.p") in ('0', '1'), lang + ': «Включить ассистента» из переписки включает и возвращает обычную паузу')
            S['own'] = True; pg.evaluate('WA_AI = null; WA_AI_OWN = false; open_wa()'); pg.wait_for_timeout(700)
            check(not pg.locator('#wa-ai').is_visible() and pg.evaluate('WA_AI') is None, lang + ': у кабинета со своим ассистентом выключателя нет')
            pg.evaluate("$('m-wa').close(); WA_AI = false; logout(true)")
            check(pg.evaluate('WA_AI') is None, lang + ': после выхода состояние забыто')
            check(not errs, lang + ': нет ошибок страницы ' + str(errs))
            ctx.close()
        b.close()
finally: srv.terminate()
print('WA AI E2E PASSED')
