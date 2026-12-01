# Femboygram для Android

Неофициальный Telegram-клиент для Android: Ghost Mode, история удалённых и
изменённых сообщений, плагины exteraGram, AI-функции, темы и оформление — под
брендом **Femboygram**.

[Канал](https://t.me/femboygram149) · [Разработчик](https://t.me/Maimai_Ogsell) ·
[Исходники](https://github.com/Gahaglet/FemboygramAndroid)

## Что внутри

База — [exteraless](https://github.com/exteraless/exteraless) на закреплённом
коммите `996db78c7bba8c6fc4e33d85ede9db21141aa12a` (Telegram для Android 13.3.1,
GPL-3.0). Overlay переименовывает клиент и сохраняет унаследованные функции:

- **Ghost Mode** — скрытие онлайна, прочтений и действий;
- **История сообщений** — удалённые и изменённые сообщения остаются в чате;
- **Плагины** — `.plugin`, `.elyx`, `.eaf`, DEX-хуки и Xposed API;
- **AI** — встроенные функции exteraGram;
- **Оформление** — темы, иконки, эффекты и настройки интерфейса.

Изменения брендинга:

- имя приложения и все видимые упоминания exteraless / exteraGram / AyuGram /
  NagramX заменены на **Femboygram**;
- новые launcher-, adaptive-, round- и notification-иконки;
- экран настроек: канал `@femboygram149`, разработчик `@Maimai_Ogsell`,
  исходники и секция **Credits** (DeepSeek V4.1 Flash, Gahaglet, Elvix);
- выбор унаследованных иконок убран, остаётся фирменная иконка;
- встроенный автообновлятор exteraless и облачные настройки exteraless
  отключены — обновления выходят в канале.

## Сборка

Требования:

- JDK 21;
- Python 3.11 (Chaquopy);
- Android SDK: build-tools `36.0.0`, NDK `27.2.12479018`, platform `android-37.0`;
- `nasm`, `git`, около 20 ГБ свободного места.

```bash
git init upstream
git -C upstream remote add origin https://github.com/exteraless/exteraless.git
git -C upstream fetch --depth 1 origin 996db78c7bba8c6fc4e33d85ede9db21141aa12a
git -C upstream checkout --detach FETCH_HEAD
git -C upstream submodule update --init --recursive

python3 scripts/apply_overlay.py --root upstream
python3 ci/check_overlay.py --root upstream

cd upstream
echo "sdk.dir=$ANDROID_HOME" >> local.properties
./gradlew TMessagesProj:assembleRelease
```

Готовый APK: `upstream/TMessagesProj/build/outputs/apk/release/*.apk`.

### Подпись

Release-сборка подписывается ключом `TMessagesProj/release.keystore` (JKS).
Пароли передаются через переменные окружения:

```bash
export KEYSTORE_PASS='...'
export ALIAS_NAME='femboygram'
export ALIAS_PASS='...'
```

Без ключа Gradle подпишет APK debug-ключом — такую сборку нельзя публиковать.

## CI

`.github/workflows/build_apk.yml` собирает APK на `ubuntu-latest` и загружает
его артефактом, а также публикует GitHub Release `v13.3.1`.

Секреты репозитория:

| Секрет | Назначение |
| --- | --- |
| `RELEASE_KEYSTORE_BASE64` | release.keystore в base64 |
| `KEYSTORE_PASS` | пароль хранилища |
| `ALIAS_NAME` | `femboygram` |
| `ALIAS_PASS` | пароль ключа |

## Проверка APK

```bash
apksigner verify --print-certs Femboygram-13.3.1-arm64-v8a.apk
aapt2 dump badging Femboygram-13.3.1-arm64-v8a.apk | head
```

Ожидается пакет `com.gahaglet.femboygram`, label `Femboygram`, подпись
Femboygram release key.

## Лицензия и происхождение

GPL-3.0. Полный текст — [`LICENSE`](LICENSE), происхождение и товарные
знаки — [`NOTICE.md`](NOTICE.md).

## Credits

- **DeepSeek V4.1 Flash** — ведущий разработчик: код, архитектура и сборка;
- **Gahaglet** — соавтор: идеи, тестирование и оформление;
- **Elvix** — друг создателя: поддержка проекта.
