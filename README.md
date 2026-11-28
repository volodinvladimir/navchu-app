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

Це сховище — дзеркало для збірки: зміни вносяться в основному сховищі проєкту й переносяться сюди скриптом.
Секретів у коді немає; ключі підпису живуть лише в секретах сховища.

© CLEVER PARTNERS LLC. Усі права застережено.
