// Перевірка оболонки на емуляторі Android у хмарі (на Маку власника емулятора немає). Запускає застосунок, чекає кабінет
// у вбудованому браузері й знімає екрани: вхід, демо-кабінет мами й учня, лист оплати, «Немає зв'язку».
// Керує вбудованим браузером через Playwright (налагоджувальна збірка дозволяє це). Знімки — у smoke/out/.
import { mkdirSync, writeFileSync } from 'node:fs';
import { _android as android } from 'playwright-core';

const OUT = new URL('./out/', import.meta.url).pathname, PKG = 'online.navchu.app', HOST = 'https://my.navchu.online';
mkdirSync(OUT, { recursive: true });
const notes = [], note = (s) => { notes.push(s); console.log(s); };
const [device] = await android.devices();
if (!device) { console.error('Емулятор не знайдено.'); process.exit(2); }
note(`Пристрій: ${device.model()} · Android ${(await device.shell('getprop ro.build.version.release')).toString().trim()}`);
await device.shell(`am start -n ${PKG}/.MainActivity`);
let page = null;
// Сторінку беремо наново після кожного переходу: перехід через Playwright у вбудованому браузері закриває стару сторінку.
const attach = async () => { const view = await device.webView({ pkg: PKG }, { timeout: 60000 }); page = await view.page(); return page; };
await attach();
// Емулятор у хмарі час від часу вбиває застосунок разом зі службами Google (у журналі — «app died» поруч із падінням
// com.google.android.gms): тоді запускаємо його знову й повторюємо перехід, до трьох спроб.
const alive = async () => { try { await page.evaluate(() => 1); return true; } catch (e) { return false; } };
const go = async (url) => {
  for (let i = 0; i < 3; i++) {
    if (!(await alive())) { note('… застосунок закрився — запускаю знову'); await device.shell(`am start -n ${PKG}/.MainActivity`); await attach(); await page.waitForLoadState('domcontentloaded', { timeout: 60000 }).catch(() => {}); }
    await page.evaluate((u) => { location.href = u; }, url).catch(() => {});
    await new Promise((r) => setTimeout(r, 3000));
    if (page.isClosed()) { try { await attach(); } catch (e) { continue; } }
    await page.waitForLoadState('domcontentloaded', { timeout: 30000 }).catch(() => {});
    if (await alive() && page.url().startsWith(url.split('?')[0])) return;
  }
  throw new Error('не вдалося відкрити ' + url);
};
const shot = async (name) => { await new Promise((r) => setTimeout(r, 1500)); writeFileSync(`${OUT}${name}.png`, await device.screenshot()); note(`✓ знімок ${name}: ${page.isClosed() ? '(сторінку закрито)' : page.url()}`); };
let bad = 0;
const step = async (name, fn) => { try { await fn(); } catch (e) { bad++; note(`✗ ${name}: ${String(e.message || e).split('\n')[0]}`); try { writeFileSync(`${OUT}${name}-збій.png`, await device.screenshot()); writeFileSync(`${OUT}${name}-logcat.txt`, (await device.shell('logcat -d -t 400 *:W')).toString()); } catch (x) { /* без знімка */ } } };

await step('01-вхід', async () => {
  await page.waitForURL(/my\.navchu\.online/, { timeout: 60000 }); await page.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  note('User-Agent: ' + await page.evaluate(() => navigator.userAgent));
  note('Міст Capacitor: ' + await page.evaluate(() => !!(window.Capacitor && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform())));
  note('Web Share: ' + await page.evaluate(() => typeof navigator.share) + ' · сервіс-воркер: ' + await page.evaluate(() => 'serviceWorker' in navigator));
  await shot('01-вхід');
});
await step('02-мама', async () => { await go(`${HOST}/?demo=parent`); await page.waitForSelector('.act', { timeout: 30000 }); await shot('02-мама'); });
await step('03-оплата', async () => { await page.locator('.act', { hasText: 'Оплатити' }).first().click(); await page.waitForSelector('.scrim .sheet', { timeout: 15000 }); await shot('03-оплата'); });
await step('04-учень', async () => { await go(`${HOST}/?demo=student`); await page.waitForSelector('[role=tablist], .tab', { timeout: 30000 }); await shot('04-учень'); });
await step('05-викладач-вхід', async () => { await go(`${HOST}/v`); await page.waitForLoadState('networkidle', { timeout: 30000 }).catch(() => {}); await shot('05-викладач-вхід'); });
await step('06-немає-звʼязку', async () => {
  await device.shell('svc wifi disable'); await device.shell('svc data disable'); await new Promise((r) => setTimeout(r, 2000));
  await device.shell(`am force-stop ${PKG}`); await device.shell(`am start -n ${PKG}/.MainActivity`); await new Promise((r) => setTimeout(r, 8000));
  writeFileSync(`${OUT}06-немає-звʼязку.png`, await device.screenshot()); note('✓ знімок 06-немає-звʼязку');
  await device.shell('svc wifi enable'); await device.shell('svc data enable');
});
writeFileSync(`${OUT}notes.txt`, notes.join('\n') + '\n');
await device.close();
process.exit(bad ? 1 : 0);
