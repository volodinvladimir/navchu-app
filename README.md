# Navchu.Online — застосунок для iOS та Android

Нативна оболонка (Capacitor 8) навколо кабінету `https://my.navchu.online`. Власних екранів немає: усе, що бачить
людина, — кабінет; оновлення кабінету доходять у застосунок без нової збірки.

- `capacitor.config.json` — адреса кабінету, ідентифікатор `online.navchu.app`, назва під іконкою «Navchu»,
  позначка `NavchuApp/1` у User-Agent.
- `www/offline.html` — екран «Немає зв'язку» (єдина сторінка, що живе в самому застосунку).
- `assets/` — вихідники іконки й заставки; після зміни — `npx capacitor-assets generate --ios --android`.
- `android/`, `ios/` — проєкти платформ, згенеровані Capacitor.
- `smoke/smoke.mjs` — перевірка на емуляторі Android: запускає збірку й знімає екрани.

## Збірка

У GitHub Actions (`.github/workflows/build.yml`): Android — на кожну зміну, iOS і емулятор — вручну
(`gh workflow run build.yml -f ios=true`, `-f smoke=true`). Готовий APK — артефакт `navchu-android-debug`.

## Push-сповіщення (01.12.2026, `kabinet/docs/push.md`)

- Плагін `@capacitor-firebase/messaging` (FCM і для iOS, і для Android). Сторінка кабінету кличе його сама
  (`public/js/push.js`): дозвіл — лише після «Так» на «Нагадувати про заняття?», не на старті.
- Автоініціалізацію FCM і аналітику Firebase вимкнено (Android — `meta-data` в `AndroidManifest.xml`, iOS — `Info.plist`):
  пристрій не реєструється в Google, доки людина не дала згоду (юрист 01.12.2026). Плагін у `getToken` вмикає її назавжди,
  тому `patches/@capacitor-firebase+messaging+8.6.0.patch` (patch-package, `postinstall`) у `deleteToken` вимикає її знову:
  кабінет кличе його при виході. Оновили плагін — патч не накладеться, і `npm ci` зупиниться: перенесіть зміну в новий патч.
- Конфіги Firebase у сховищі не лежать (`.gitignore`): workflow кладе їх із секретів `GOOGLE_SERVICES_JSON` і `GOOGLE_SERVICE_INFO_PLIST`
  (`scripts/firebase_config.sh`). Секрету немає — збірка йде без push, у лозі попередження «Push вимкнено».
- iOS: права `App/App.entitlements` (aps-environment = production; Debug — `App-Debug.entitlements`, development), фоновий режим
  remote-notification; `GoogleService-Info.plist` у збірку копіює крок «Firebase config». Архів для TestFlight підписується
  локально («-»), щоб права не загубились; крок «Права архіву» зупиняє відправку, якщо aps-environment у архіві немає.
- Android: `POST_NOTIFICATIONS` (13+), плагін google-services — лише коли є `google-services.json`; versionCode ≥ 20.
- Значка сповіщень для Android (біла сова на прозорому) ще немає — система показує іконку застосунку.

## Оплата й «Поділитися»

- `@capacitor/browser` — оплата WayForPay у системному браузері (SFSafariViewController / Chrome Custom Tabs), не в оболонці.
- `@capacitor/share` + `@capacitor/filesystem` — «Поділитися» картинкою чи файлом (у WebView Android немає `navigator.share`).

Це сховище — дзеркало для збірки: зміни вносяться в основному сховищі проєкту й переносяться сюди скриптом.
Секретів у коді немає; ключі підпису живуть лише в секретах сховища.

© CLEVER PARTNERS LLC. Усі права застережено.
