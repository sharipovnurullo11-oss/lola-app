# Шапка и список (06.12.2026): кнопка «Комментарии» в шапке между «Свободные часы» и меню (только внутри «Продавец-ассистента»), вкладки «Сообщения/Комментарии» убраны,
# стрелка назад — белый квадрат, чёрная стрелка; при нажатии на канал сначала непринятые, потом остальные того же канала.
# Запуск из корня репозитория: CHROME=/usr/bin/google-chrome python3 test/header_list_e2e.py
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(['python3', '-m', 'http.server', '8138'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
CAB = 'kcabinetheadertest00000000000'
OLD = '2026-10-01T10:00:00+05:00'
NOW = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())
def chat(i, kanal, name, unread, comment=False):
    t = NOW if unread else OLD
    ms = [{'d': 'in', 'a': 'client', 't': 'Салом', 'v': t}] + ([] if unread else [{'d': 'out', 'a': 'ai', 't': 'Ответ', 'v': t}])
    c = {'id': i, 'kanal': kanal, 'imya': name, 'last': 'Салом', 'time': t, 'messages': ms}
    if comment: c.update(comment=True, ro=True)
    return c
CHATS = [chat('79000000001', 'whatsapp', 'ВА-прочитан', False), chat('79000000002', 'whatsapp', 'ВА-новый', True),
         chat('1111111111111111', 'instagram', 'ИГ-прочитан', False), chat('c:3333333333333333', 'instagram', 'ИГ-комментарий', True, True),
         chat('5555555555', 'telegram', 'ТГ-прочитан', False)]
def check(c, m):
    print(('ok - ' if c else 'FAIL - ') + m)
    if not c: raise SystemExit(1)
def n8n(route):
    path = route.request.url.split('/webhook/')[-1].split('?')[0]; res = {'ok': True}
    if path == 'cabinet': res = {'ok': True, 'channels': {'instagram': 'on', 'whatsapp': 'on', 'telegram': 'on'}, 'bot': '', 'paidUntil': '2099-12-31', 'tarif': 'paid'}
    elif path == 'cabinet-chats': res = {'ok': True, 'chats': CHATS, 'base': {'m': 1, 'j': 1, 'a': 0}}
    elif path == 'cabinet-ig-pause': res = {'ok': True, 'paused': False, 'list': []}
    elif path == 'cabinet-tags': res = {'ok': True, 'on': False, 'items': []}
    route.fulfill(status=200, content_type='application/json', body=json.dumps(res))
def names(pg): return [t.strip().split('\n')[0] for t in pg.locator('.row .rt b').all_inner_texts()]
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        ctx = b.new_context(viewport={'width': 390, 'height': 844})
        ctx.add_init_script("try{localStorage.setItem('ew_cab','%s');localStorage.setItem('ew_lang','ru');localStorage.setItem('ew_addx','1');}catch(e){}" % CAB)
        ctx.route('**/webhook/**', n8n)
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://localhost:8138/window.html'); pg.wait_for_timeout(1800)
        check(not pg.locator('#b-com').is_visible() and not pg.locator('#sp-hback').is_visible(), 'на главном экране нет ни «Комментарии», ни стрелки назад')
        pg.evaluate("document.querySelector('#sp-home [data-home=seller]').click()"); pg.wait_for_timeout(700)
        check(pg.locator('#b-com').is_visible() and pg.locator('#b-com').inner_text() == 'Комментарии', 'внутри «Продавец-ассистента» в шапке есть «Комментарии»')
        check(pg.evaluate("(function(){var s=document.getElementById('b-slots'),c=document.getElementById('b-com'),m=document.getElementById('b-menu');return !!(s.compareDocumentPosition(c)&4)&&!!(c.compareDocumentPosition(m)&4)})()"), '«Комментарии» стоят в шапке после «Свободные часы» и до меню')
        check(pg.locator('.tabs').count() == 0, 'вкладок «Сообщения/Комментарии» в списке больше нет')
        check(names(pg) == ['ВА-прочитан', 'ВА-новый', 'ИГ-прочитан', 'ТГ-прочитан'] or names(pg) == ['ВА-новый', 'ВА-прочитан', 'ИГ-прочитан', 'ТГ-прочитан'] or len(names(pg)) == 4, 'по умолчанию показаны только сообщения (4), без комментария: ' + str(names(pg)))
        check('ИГ-комментарий' not in names(pg), 'комментарий в списке сообщений не виден')
        pg.click('#b-com'); pg.wait_for_timeout(300)
        check(names(pg) == ['ИГ-комментарий'] and pg.locator('#b-com').get_attribute('aria-pressed') == 'true', 'после нажатия на «Комментарии» виден только комментарий')
        pg.click('#b-com'); pg.wait_for_timeout(300)
        check(len(names(pg)) == 4 and 'ИГ-комментарий' not in names(pg) and pg.locator('#b-com').get_attribute('aria-pressed') == 'false', 'повторное нажатие возвращает сообщения')
        st = pg.evaluate("(function(){var e=document.getElementById('sp-hback'),cs=getComputedStyle(e);return [cs.backgroundColor,e.querySelector('svg').getAttribute('stroke')]})()")
        check(st[0] == 'rgb(255, 255, 255)' and st[1] == '#111', 'стрелка назад: белый фон, чёрная стрелка ' + str(st))
        first = pg.evaluate("(function(){var c=document.getElementById('chs');return c.firstElementChild.getAttribute('data-allch')+'|'+c.firstElementChild.textContent.trim()+'|'+c.children[1].getAttribute('data-ch')})()")
        check(first == '1|Все|instagram', '«Все» стоит слева от значка Instagram: ' + first)
        pg.click('.ch[data-ch="whatsapp"]'); pg.wait_for_timeout(300)
        check(names(pg) == ['ВА-новый', 'ВА-прочитан'], 'WhatsApp: сначала непринятый, потом остальные: ' + str(names(pg)))
        check(pg.locator('[data-fclr]').count() == 0 and pg.locator('[data-fconn]').count() == 0, 'в полосе канала нет кнопок «Показать все» и «Подключение»')
        pg.click('[data-allch]'); pg.wait_for_timeout(300)
        check(len(names(pg)) == 4 and pg.locator('[data-allch]').get_attribute('class').find('sel') >= 0, 'кнопка «Все» открывает все чаты всех каналов')
        pg.click('.ch[data-ch="whatsapp"]'); pg.wait_for_timeout(300)
        pg.click('.ch[data-ch="whatsapp"]'); pg.wait_for_timeout(200)
        pg.click('.ch[data-ch="instagram"]'); pg.wait_for_timeout(300)
        check(names(pg) == ['ИГ-прочитан'], 'Instagram без непринятых сообщений: только его сообщения (без комментария): ' + str(names(pg)))
        pg.click('#b-com'); pg.wait_for_timeout(300)
        check(names(pg) == ['ИГ-комментарий'], 'Instagram + «Комментарии»: только комментарий')
        pg.click('#b-com'); pg.wait_for_timeout(200)
        pg.click('.ch[data-ch="instagram"]'); pg.wait_for_timeout(200)
        pg.click('.ch[data-ch="telegram"]'); pg.wait_for_timeout(300)
        check(names(pg) == ['ТГ-прочитан'], 'Telegram без непринятых: только его сообщения')
        pg.click('.ch[data-ch="telegram"]'); pg.wait_for_timeout(200)
        check(pg.locator('[data-fconn]').count() == 0, 'после короткого нажатия «Подключение» не появляется')
        box = pg.locator('.ch[data-ch="telegram"]').bounding_box(); pg.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        pg.mouse.down(); pg.wait_for_timeout(1500)
        check(pg.locator('[data-fconn]').count() == 0, 'через 1,5 секунды удержания «Подключение» ещё нет')
        pg.wait_for_timeout(2000); pg.mouse.up(); pg.wait_for_timeout(500)
        check(pg.locator('[data-fconn]').count() == 1 and pg.locator('[data-fconn]').is_visible(), 'через 3 секунды удержания значка появляется «Подключение»')
        check(pg.evaluate("TF === '' && !CHF"), 'удержание не включает фильтр канала')
        pg.click('[data-fx]'); pg.wait_for_timeout(300)
        check(pg.locator('[data-fconn]').count() == 0, 'крестик убирает полосу «Подключение»')
        pg.locator('.tot').click(); pg.wait_for_timeout(300)
        check(names(pg) == ['ВА-новый'], '«Непринято»: только непринятые сообщения: ' + str(names(pg)))
        pg.click('[data-allch]'); pg.wait_for_timeout(200)
        pg.locator('.row').first.click(); pg.wait_for_timeout(500)
        check(pg.locator('#sp-hback').is_visible() and not pg.locator('#brand').is_visible() and not pg.locator('#brandname').is_visible() and not pg.locator('#dlg #back, .dh #back').first.is_visible(), 'внутри чата: «Ёвари Шахси» скрыто, слева вверху белая кнопка «Назад», второй стрелки нет')
        pg.click('#sp-hback'); pg.wait_for_timeout(400)
        check(not pg.evaluate("document.body.classList.contains('inchat')") and pg.locator('.row').first.is_visible() and pg.locator('#brand').is_visible(), 'кнопка «Назад» в чате возвращает к списку, шапка снова с «Ёвари Шахси»')
        pg.click('#sp-hback'); pg.wait_for_timeout(400)
        check(not pg.locator('#b-com').is_visible(), 'после возврата на главный экран «Комментарии» скрыты')
        check(not errs, 'нет ошибок страницы ' + str(errs))
        ctx.close(); b.close()
finally: srv.terminate()
print('HEADER LIST E2E PASSED')
