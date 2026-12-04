# Instagram для новых людей (05.12.2026): окно Instagram — заявка с ником (сигнал Нурулло), выключатель «Ассистент в Instagram»,
# честная полоска «выключен» в переписке Instagram; у кабинетов со своим ассистентом (Лола и др.) выключателя нет; окно по-таджикски.
# Сервер n8n подменён заглушкой. Запуск из корня репозитория: python3 test/ig_new_e2e.py
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(['python3', '-m', 'http.server', '8134'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
CAB = 'kcabinetignewtest00000000000'
S = {}
def reset(**kw):
    S.clear(); S.update(ig='off', on=False, own=False, fail=False, req=[], ai=[], nick='', hint='my.shop', when='', connect=[])
    S.update(kw)
def check(c, m):
    print(('ok - ' if c else 'FAIL - ') + m)
    if not c: raise SystemExit(1)
def n8n(route):
    path = route.request.url.split('/webhook/')[-1].split('?')[0]
    try: body = json.loads(route.request.post_data or '{}')
    except Exception: body = {}
    st, res = 200, {'ok': True}
    if path == 'cabinet': res = {'ok': True, 'channels': {'instagram': S['ig']}, 'bot': '', 'paidUntil': '2099-12-31', 'tarif': 'paid'}
    elif path == 'cabinet-ig-pause': res = {'ok': True, 'paused': False, 'list': [], 'seen': {}}
    elif path == 'cabinet-ig-request':
        S['req'].append(body)
        if body.get('code') != CAB: st, res = 401, {'ok': False, 'error': 'cabinet'}
        elif S['ig'] == 'on': res = {'ok': True, 'connected': True, 'requested': False, 'nick': '', 'when': '', 'hint': S['hint'], 'bad': False, 'saved': False}
        elif body.get('nick'):
            n = str(body['nick']).strip().lstrip('@').lower()
            if ' ' in n or not n: res = {'ok': True, 'connected': False, 'requested': bool(S['nick']), 'nick': S['nick'], 'when': S['when'], 'hint': S['hint'], 'bad': True, 'saved': False}
            else:
                S['nick'] = n; S['when'] = '2026-12-05T00:00:00.000Z'
                res = {'ok': True, 'connected': False, 'requested': True, 'nick': n, 'when': S['when'], 'hint': S['hint'], 'bad': False, 'saved': True}
        else: res = {'ok': True, 'connected': False, 'requested': bool(S['nick']), 'nick': S['nick'], 'when': S['when'], 'hint': S['hint'], 'bad': False, 'saved': False}
    elif path == 'cabinet-ig-ai':
        S['ai'].append(body)
        if body.get('code') != CAB: st, res = 401, {'ok': False, 'error': 'cabinet'}
        elif S['own']: res = {'ok': True, 'own': True, 'on': None}
        elif 'on' in body and S['fail']: st, res = 500, {'message': 'boom'}
        elif 'on' in body: S['on'] = bool(body['on']); res = {'ok': True, 'own': False, 'on': S['on'], 'saved': True}
        else: res = {'ok': True, 'own': False, 'on': S['on']}
    elif path == 'cabinet-ig-connect':
        S['connect'].append(body); res = {'ok': True, 'url': 'https://www.instagram.com/oauth/authorize?client_id=test'}
    route.fulfill(status=st, content_type='application/json', body=json.dumps(res))
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        for lang in ('tg', 'ru'):
            # 1) Instagram ещё не подключён: заявка с ником
            reset(ig='off')
            ctx = b.new_context(viewport={'width': 390, 'height': 844})
            ctx.add_init_script("try{localStorage.setItem('ew_cab','%s');localStorage.setItem('ew_lang','%s');localStorage.setItem('ew_addx','1');}catch(e){}" % (CAB, lang))
            ctx.route('**/webhook/**', n8n)
            ctx.route('https://www.instagram.com/**', lambda r: r.fulfill(status=200, content_type='text/html', body='<p>instagram</p>'))
            pg = ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
            pg.goto('http://localhost:8134/window.html'); pg.wait_for_timeout(1500)
            check(pg.evaluate('IG_AI') is None and not S['ai'], lang + ': пока Instagram не подключён, выключатель не спрашивается')
            pg.evaluate('open_ig()'); pg.wait_for_timeout(700)
            check(pg.locator('#ig-off').is_visible() and pg.locator('#ig-nick').is_visible() and pg.locator('#ig-go').is_visible(), lang + ': видны шаги: ник, приглашение, «Подключить Instagram»')
            check(pg.locator('#ig-nick').input_value() == 'my.shop' and len(S['req']) == 1 and 'nick' not in S['req'][0], lang + ': ник подставлен из регистрации, заявка ещё не отправлена')
            check(pg.locator('#ig-inv').get_attribute('href') == 'https://www.instagram.com/accounts/manage_access/', lang + ': ссылка на приглашения Instagram')
            if lang == 'tg':
                check(pg.locator('#ig-req').inner_text() == 'Фиристодан' and pg.locator('#ig-go').inner_text() == 'Instagram-ро пайваст кардан', 'tg: кнопки по-таджикски')
                check(pg.locator('#ig-inv').inner_text() == 'Кушодани даъватномаҳо дар Instagram' and pg.locator('#ig-nick').get_attribute('placeholder') == 'масалан: my_shop.tj', 'tg: ссылка и подсказка по-таджикски')
                check('Никнейми Instagram' in pg.locator('#ig-off').inner_text(), 'tg: шаг 1 по-таджикски')
            pg.fill('#ig-nick', 'плохой ник'); pg.click('#ig-req'); pg.wait_for_timeout(400)
            check(pg.locator('#ig-err').is_visible() and S['req'][-1].get('nick') == 'плохой ник' and not S['nick'], lang + ': неверный ник — понятная ошибка, заявка не записана')
            pg.fill('#ig-nick', '@Best.Shop'); pg.click('#ig-req'); pg.wait_for_timeout(400)
            t = pg.locator('#ig-req-t').inner_text()
            check(S['nick'] == 'best.shop' and pg.locator('#ig-req-t').is_visible() and '@best.shop' in t and not pg.locator('#ig-err').is_visible(), lang + ': заявка отправлена и видна: ' + t)
            if lang == 'tg': check(t.startswith('Дархост фиристода шуд: @best.shop'), 'tg: «заявка отправлена» по-таджикски')
            pg.evaluate("$('m-ig').close()"); pg.evaluate('IG_REQ = null; open_ig()'); pg.wait_for_timeout(600)
            check(pg.locator('#ig-req-t').is_visible() and '@best.shop' in pg.locator('#ig-req-t').inner_text(), lang + ': при новом открытии окно помнит заявку')
            check(not errs, lang + ': нет ошибок страницы (не подключён) ' + str(errs))
            ctx.close()

            # 2) Instagram подключён: выключатель общего ассистента
            reset(ig='on', on=False)
            ctx = b.new_context(viewport={'width': 390, 'height': 844})
            ctx.add_init_script("try{localStorage.setItem('ew_cab','%s');localStorage.setItem('ew_lang','%s');localStorage.setItem('ew_addx','1');}catch(e){}" % (CAB, lang))
            ctx.route('**/webhook/**', n8n)
            pg = ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
            pg.goto('http://localhost:8134/window.html'); pg.wait_for_timeout(1500)
            check(pg.evaluate('IG_AI') is False and len([c for c in S['ai'] if 'on' not in c]) == 1, lang + ': состояние спрошено один раз при открытии кабинета')
            pg.evaluate('open_ig()'); pg.wait_for_timeout(700)
            sw = pg.locator('#ig-ai-sw')
            check(pg.locator('#ig-on').is_visible() and pg.locator('#ig-ai').is_visible() and sw.get_attribute('aria-checked') == 'false' and sw.is_enabled(), lang + ': в окне Instagram выключатель в положении «выкл»')
            if lang == 'tg': check(pg.locator('#ig-ai-l').inner_text() == 'Ассистент дар Instagram' and pg.locator('#ig-ai-t').inner_text().startswith('Хомӯш:'), 'tg: выключатель по-таджикски')
            sw.click(); pg.wait_for_timeout(400)
            check(S['on'] is True and sw.get_attribute('aria-checked') == 'true', lang + ': нажатие включает (на сервер ушло on: true)')
            S['fail'] = True; sw.click(); pg.wait_for_timeout(400)
            check(S['on'] is True and sw.get_attribute('aria-checked') == 'true', lang + ': ошибка сервера — положение не меняется')
            S['fail'] = False; sw.click(); pg.wait_for_timeout(400)
            check(S['on'] is False and sw.get_attribute('aria-checked') == 'false', lang + ': повторное нажатие выключает')
            pg.evaluate("$('m-ig').close()")
            pg.evaluate("(function(){ var c = { kanal: 'instagram', id: '17841400000000001', name: 'Тест', messages: [] }; CUR = c; pz_show(c); })()"); pg.wait_for_timeout(400)
            check(pg.evaluate("$('pz-bar').dataset.p") == 'ig' and pg.evaluate("lola_state({kanal:'instagram', id:'17841400000000001'})") == 'off', lang + ': в переписке Instagram честно «ассистент выключен»')
            if lang == 'tg': check(pg.locator('#pz-t').inner_text().startswith('⏸ Ассистент дар Instagram хомӯш аст'), 'tg: полоска по-таджикски')
            pg.evaluate("$('pz-b').click()"); pg.wait_for_timeout(500)
            check(S['on'] is True and pg.evaluate("$('pz-bar').dataset.p") in ('0', '1'), lang + ': «Включить ассистента» из переписки включает и возвращает обычную паузу')
            check(pg.evaluate("lola_state({kanal:'whatsapp', id:'992900000001'})") != 'off' or pg.evaluate('WA_AI') is False, lang + ': WhatsApp не задет')
            S['own'] = True; pg.evaluate('IG_AI = null; IG_AI_OWN = false; open_ig()'); pg.wait_for_timeout(700)
            check(not pg.locator('#ig-ai').is_visible() and pg.evaluate('IG_AI') is None, lang + ': у кабинета со своим ассистентом выключателя нет')
            pg.evaluate("$('m-ig').close(); IG_AI = false; logout(true)")
            check(pg.evaluate('IG_AI') is None and pg.evaluate('IG_REQ') is None, lang + ': после выхода состояние забыто')
            check(not errs, lang + ': нет ошибок страницы (подключён) ' + str(errs))
            ctx.close()
        b.close()
finally: srv.terminate()
print('IG NEW E2E PASSED')
