# Отметки клиентов в окне (06.12.2026): статус одной кнопкой, метки, «+1 консультация» (после 3 — «Повторный клиент»), заметка,
# значки в списке и фильтры со счётчиками; блока нет, если сервер не включил отметки; при ошибке сервера показывается правда; окно по-таджикски.
# Сервер n8n подменён заглушкой. Запуск из корня репозитория: CHROME=/usr/bin/google-chrome python3 test/tags_e2e.py
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(['python3', '-m', 'http.server', '8134'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
CAB = 'kcabinettagstest0000000000000'
ST = ['novyj', 'interes', 'zapisan', 'zhdet_oplatu', 'oplatil', 'byl', 'povtornyj', 'otkaz']
MT = ['srochno', 'konsultaciya', 'kurs', 'rekomendaciya', 'bez_deneg', 'malo_deneg']
NOW = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())
CHATS = [
    {'id': '1111111111111111', 'kanal': 'instagram', 'imya': 'Алия', 'last': 'Салом', 'time': NOW, 'messages': [{'d': 'in', 'a': 'client', 't': 'Салом', 'v': NOW}, {'d': 'out', 'a': 'ai', 't': 'Салом, Алия', 'v': NOW}]},
    {'id': '992900000002', 'kanal': 'whatsapp', 'imya': 'Бахтиёр', 'last': 'Привет', 'time': NOW, 'messages': [{'d': 'in', 'a': 'client', 't': 'Привет', 'v': NOW}, {'d': 'out', 'a': 'ai', 't': 'Здравствуйте', 'v': NOW}]},
    {'id': 'c:3333333333333333', 'kanal': 'instagram', 'comment': True, 'ro': True, 'imya': 'Комментатор', 'last': 'Ура', 'time': NOW, 'messages': [{'d': 'in', 'a': 'client', 't': 'Ура', 'v': NOW}]},
]
S = {'on': True, 'fail': False, 'calls': [], 'items': {}}
def check(c, m):
    print(('ok - ' if c else 'FAIL - ') + m)
    if not c: raise SystemExit(1)
def short(r): return {'k': r['k'], 's': r['s'], 'm': r['m'], 'n': r['n'], 'z': r['z']}
def n8n(route):
    path = route.request.url.split('/webhook/')[-1].split('?')[0]
    try: body = json.loads(route.request.post_data or '{}')
    except Exception: body = {}
    st, res = 200, {'ok': True}
    if path == 'cabinet': res = {'ok': True, 'channels': {'instagram': 'on', 'whatsapp': 'on'}, 'bot': '', 'paidUntil': '2099-12-31', 'tarif': 'paid'}
    elif path == 'cabinet-chats': res = {'ok': True, 'chats': CHATS, 'base': {'m': 1, 'j': 1, 'a': 0}}
    elif path == 'cabinet-ig-pause': res = {'ok': True, 'paused': False, 'list': []}
    elif path == 'cabinet-wa-ai': res = {'ok': True, 'own': True, 'on': None}
    elif path == 'cabinet-tags':
        S['calls'].append(body)
        if body.get('code') != CAB: st, res = 401, {'ok': False, 'error': 'cabinet'}
        elif not S['on']: res = {'ok': True, 'on': False, 'items': []}
        elif body.get('op') != 'set': res = {'ok': True, 'on': True, 'items': [short(r) for r in S['items'].values()]}
        elif S['fail']: st, res = 500, {'message': 'boom'}
        else:
            key = body['kanal'] + '|' + body['id']
            r = S['items'].get(key) or {'k': key, 's': '', 'm': [], 'n': 0, 'z': ''}
            if isinstance(body.get('status'), str) and (body['status'] == '' or body['status'] in ST): r['s'] = body['status']
            if isinstance(body.get('metki'), list): r['m'] = [x for x in MT if x in body['metki']]
            if isinstance(body.get('zametka'), str): r['z'] = body['zametka'][:500]
            if body.get('plus') is True:
                r['n'] += 1; r['s'] = 'povtornyj' if (r['n'] >= 3 or r['s'] == 'povtornyj') else 'byl'
            if body.get('minus') is True and r['n'] > 0: r['n'] -= 1
            S['items'][key] = r; res = {'ok': True, 'on': True, 'item': short(r)}
    route.fulfill(status=st, content_type='application/json', body=json.dumps(res))
def sets(): return [c for c in S['calls'] if c.get('op') == 'set']
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        for lang in ('ru', 'tg'):
            S.update(on=True, fail=False, calls=[], items={})
            ctx = b.new_context(viewport={'width': 390, 'height': 844})
            ctx.add_init_script("try{localStorage.setItem('ew_cab','%s');localStorage.setItem('ew_lang','%s');localStorage.setItem('ew_addx','1');}catch(e){}" % (CAB, lang))
            ctx.route('**/webhook/**', n8n)
            pg = ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
            pg.goto('http://localhost:8134/window.html'); pg.wait_for_timeout(1800)
            pg.evaluate("document.querySelector('#sp-home [data-home=seller]').click()"); pg.wait_for_timeout(600)
            check(pg.evaluate('TG_ON') is True and pg.locator('.row').count() == 2, lang + ': кабинет открылся, отметки включены, две переписки (комментарии на своей вкладке)')
            check(pg.locator('.tfbar').count() == 0 and pg.locator('#b-filter').is_visible() and not pg.locator('#b-menu').is_visible(), lang + ': вместо меню в шапке кнопка «Фильтр», фильтры свёрнуты')
            pg.click('#b-filter'); pg.wait_for_timeout(300)
            check(pg.locator('.tfbar').count() == 1 and pg.locator('#b-filter').get_attribute('aria-expanded') == 'true', lang + ': по нажатию на кнопку открываются фильтры')
            g = pg.evaluate("(function(){var p=document.querySelector('.tfpanel').getBoundingClientRect();return [Math.round(p.right),innerWidth,Math.round(p.width)]})()")
            check(g[1] - g[0] <= 12 and g[2] < g[1] - 40, lang + ': шторка фильтра опускается у правого края экрана ' + str(g))
            a = pg.evaluate("(function(){var a=document.querySelector('.allch').getBoundingClientRect(),c=document.querySelector('.chs .ch').getBoundingClientRect();return [Math.round(a.width),Math.round(a.height),Math.round(c.width),Math.round(c.height)]})()")
            check(a[0] == a[1] and a[0] >= a[2] - 4 and a[0] <= a[2] + 8, lang + ': «Все» квадратная, как значки ' + str(a))
            pg.locator('.row').first.click(position={'x': 20, 'y': 10}); pg.wait_for_timeout(500)
            check(pg.locator('#tg-bar').is_visible() and pg.locator('#tg-s').is_visible(), lang + ': под именем клиента есть меню статуса')
            opts = pg.locator('#tg-s option').all_inner_texts()
            check(len(opts) == 9, lang + ': в меню «без статуса» и 8 статусов')
            if lang == 'ru': check('⏳ Ждёт оплату' in opts and '⭐ Повторный клиент' in opts, 'ru: «Ждёт оплату» и «Повторный клиент» в меню')
            else: check('⏳ Пардохтро интизор аст' in opts and '⭐ Муштарии такрорӣ' in opts and not any('Ждёт' in o for o in opts), 'tg: меню по-таджикски')
            pg.select_option('#tg-s', 'zhdet_oplatu'); pg.wait_for_timeout(500)
            check(sets()[-1]['status'] == 'zhdet_oplatu' and sets()[-1]['kanal'] == 'instagram' and sets()[-1]['id'] == '1111111111111111' and sets()[-1]['code'] == CAB, lang + ': выбор статуса ушёл на сервер с каналом и номером клиента')
            check('tgb st-zhdet_oplatu' in pg.locator('.row').first.inner_html(), lang + ': в списке у клиента значок статуса')
            check(pg.locator('.tfbar').count() == 1 and pg.locator('.tfbar [data-tf="zhdet_oplatu"] b').inner_text() == '1', lang + ': вверху фильтр «Ждут оплату» со счётчиком 1')
            check(not pg.locator('#tg-box').is_visible(), lang + ': метки и заметка свёрнуты, пока не нажали')
            pg.click('#tg-more'); pg.wait_for_timeout(200)
            check(pg.locator('#tg-box').is_visible() and pg.locator('#tg-chips button').count() == 4, lang + ': «Метки и заметка» раскрываются, четыре метки')
            pg.click('#tg-chips [data-m="kurs"]'); pg.click('#tg-chips [data-m="srochno"]'); pg.wait_for_timeout(500)
            check(sets()[-1]['metki'] == ['kurs', 'srochno'] or sorted(sets()[-1]['metki']) == ['kurs', 'srochno'], lang + ': две метки ушли на сервер')
            check(pg.locator('#tg-chips [data-m="kurs"]').get_attribute('aria-pressed') == 'true' and '🎓' in pg.locator('.row').first.inner_html() and '🔴' in pg.locator('.row').first.inner_html(), lang + ': метки нажаты и видны значками в списке')
            pg.click('#tg-chips [data-m="kurs"]'); pg.wait_for_timeout(400)
            check(sets()[-1]['metki'] == ['srochno'] and '🎓' not in pg.locator('.row').first.inner_html(), lang + ': повторное нажатие снимает метку')
            for i in range(3):
                pg.click('#tg-plus'); pg.wait_for_timeout(350)
                if i == 0: check(pg.locator('#tg-s').input_value() == 'byl', lang + ': первая консультация — статус «Был на консультации»')
            check(pg.locator('#tg-s').input_value() == 'povtornyj' and S['items']['instagram|1111111111111111']['n'] == 3, lang + ': после 3 консультаций статус сам стал «Повторный клиент»')
            check(pg.locator('#tg-n').inner_text().endswith('3'), lang + ': счётчик консультаций показывает 3')
            pg.fill('#tg-z', 'Пришёл по таргету, любит вечер'); pg.locator('#tg-z').blur(); pg.wait_for_timeout(500)
            check(sets()[-1]['zametka'] == 'Пришёл по таргету, любит вечер' and S['items']['instagram|1111111111111111']['z'] != '', lang + ': заметка сохраняется, когда убрали курсор')
            pg.click('#sp-hback'); pg.wait_for_timeout(300)
            pg.locator('.row').nth(1).click(position={'x': 20, 'y': 10}); pg.wait_for_timeout(400)
            check(pg.locator('#tg-s').input_value() == '' and pg.locator('#tg-z').input_value() == '' and pg.locator('#tg-n').inner_text().endswith('0'), lang + ': у другого клиента всё пусто — отметки не перепутались')
            pg.select_option('#tg-s', 'oplatil'); pg.wait_for_timeout(400)
            check(sets()[-1]['kanal'] == 'whatsapp' and sets()[-1]['id'] == '992900000002', lang + ': отметка WhatsApp-клиента ушла со своим каналом и номером')
            check(pg.evaluate("tg_key(CHATS[2])") == '', lang + ': у комментария ключа отметок нет')
            pg.click('#sp-hback'); pg.wait_for_timeout(300)
            pg.locator('[data-tf="oplatil"]').click(); pg.wait_for_timeout(500)
            check(pg.locator('.row').count() == 1 and 'Бахтиёр' in pg.locator('.row').first.inner_text(), lang + ': фильтр «Оплатили» оставляет только оплативших')
            check(pg.locator('.tfbar').count() == 0 and pg.locator('.tfpanel').count() == 0 and pg.locator('#b-filter').get_attribute('aria-expanded') == 'false', lang + ': после выбора статуса список-«занавеска» закрылся')
            check(pg.locator('.tfact').count() == 1 and pg.locator('.tfact b').nth(1).inner_text() == '1' and pg.locator('#b-filter .fdot').is_visible(), lang + ': вместо занавески тонкая плашка «Оплатили: всего 1» и точка на кнопке')
            pg.click('#b-filter'); pg.wait_for_timeout(300)
            check(pg.locator('.tfbar [data-tf]').count() == 8 + 4 and pg.locator('.tfbar [data-tf=""]').count() == 0 and pg.locator('.tfbar [data-tf="interes"] b').inner_text() == '0' and pg.locator('.row').count() == 1, lang + ': по кнопке список снова открывается, отбор сохранён, все 8 статусов и 4 метки со счётчиками')
            pg.evaluate("(function(){var a=[];for(var i=0;i<30;i++){a.push({id:'99'+i,kanal:'whatsapp',imya:'Клиент '+i,time:'12:00',messages:[{d:'in',t:'x',v:'2026-10-01T10:00:00+05:00'},{d:'out',a:'ai',t:'y',v:'2026-10-01T10:00:00+05:00'}]})}CHATS=CHATS.concat(a);render_list();})()")
            pg.locator('[data-tf="oplatil"]').click(); pg.wait_for_timeout(500); pg.click('#b-filter'); pg.wait_for_timeout(300)
            pg.evaluate("$('list').scrollTop = 900"); pg.wait_for_timeout(200)
            d = pg.evaluate("(function(){var w=document.querySelector('.tfwrap').getBoundingClientRect(),l=$('list').getBoundingClientRect();return [Math.round(w.top-l.top),$('list').scrollTop>100]})()")
            check(d[1] and abs(d[0]) <= 2, lang + ': фильтр остаётся вверху при прокрутке списка ' + str(d))
            pg.evaluate("$('list').scrollTop = 0; CHATS = CHATS.slice(0, 3); render_list()")
            check(pg.locator('.row').count() == 2 and pg.locator('.tfact').count() == 0, lang + ': без выбранного пункта виден весь список (повторное нажатие на выбранный пункт снимает отбор и закрывает занавеску)')
            pg.locator('[data-tf="oplatil"]').click(); pg.wait_for_timeout(500)
            pg.locator('.tfact [data-tfx]').click(); pg.wait_for_timeout(200)
            check(pg.locator('#b-filter .fdot').is_hidden() and pg.locator('.row').count() == 2 and pg.locator('.tfact').count() == 0, lang + ': «Сбросить» на плашке снимает отбор')
            pg.locator('.row').first.click(position={'x': 20, 'y': 10}); pg.wait_for_timeout(300)
            S['fail'] = True; pg.select_option('#tg-s', 'otkaz'); pg.wait_for_timeout(700)
            check(pg.locator('#tg-s').input_value() == 'povtornyj', lang + ': ошибка сервера — статус возвращается к настоящему, а не врёт')
            S['fail'] = False
            check(not errs, lang + ': нет ошибок страницы ' + str(errs))
            ctx.close()
        # сервер не включил отметки для кабинета: ни меню, ни фильтров, ни значков
        S.update(on=False, fail=False, calls=[], items={'instagram|1111111111111111': {'k': 'instagram|1111111111111111', 's': 'oplatil', 'm': [], 'n': 0, 'z': ''}})
        ctx = b.new_context(viewport={'width': 390, 'height': 844})
        ctx.add_init_script("try{localStorage.setItem('ew_cab','%s');localStorage.setItem('ew_lang','ru');localStorage.setItem('ew_addx','1');}catch(e){}" % CAB)
        ctx.route('**/webhook/**', n8n)
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://localhost:8134/window.html'); pg.wait_for_timeout(1800)
        pg.evaluate("document.querySelector('#sp-home [data-home=seller]').click()"); pg.wait_for_timeout(600)
        pg.locator('.row').first.click(position={'x': 20, 'y': 10}); pg.wait_for_timeout(400)
        check(pg.evaluate('TG_ON') is False and not pg.locator('#tg-bar').is_visible() and pg.locator('.tfbar').count() == 0 and not pg.locator('#b-filter').is_visible() and pg.locator('.tgb').count() == 0, 'выключено: блока отметок нет')
        pg.evaluate("logout(true)")
        check(pg.evaluate('TG_ON') is False and pg.evaluate('Object.keys(TG).length') == 0, 'после выхода отметки забыты')
        check(not errs, 'выключено: нет ошибок страницы ' + str(errs))
        ctx.close(); b.close()
finally: srv.terminate()
print('TAGS E2E PASSED')
