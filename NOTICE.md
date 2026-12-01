# NOTICE

Femboygram для Android — неофициальный форк Telegram-клиента.

## Происхождение

- База: [exteraless](https://github.com/exteraless/exteraless), закреплённый
  коммит `996db78c7bba8c6fc4e33d85ede9db21141aa12a`.
- exteraless — форк [NagramX](https://github.com/risin42/NagramX), в котором
  возможности [exteraGram](https://github.com/exteraSquad/exteraGram) реализованы
  с открытым исходным кодом. Основа — Telegram для Android 13.3.1.
- В exteraless также включены функции
  [AyuGram](https://github.com/AyuGram/AyuGram4A): Ghost Mode, история
  удалённых и изменённых сообщений.
- Исходники базового клиента не входят в этот репозиторий. CI клонирует
  закреплённый коммит отдельно и применяет overlay из `overlay/`.
- В интерфейсе приложения унаследованные функции представлены под именем
  Femboygram. Названия exteraless, NagramX, exteraGram и AyuGram используются
  только в документации для описания происхождения кода.

## Лицензия

Код Femboygram распространяется по лицензии **GNU General Public License
version 3.0** (GPL-3.0), как и база exteraless. Полный текст — в файле
[`LICENSE`](LICENSE).

Это означает, что производные сборки должны оставаться под GPL-3.0, а исходный
код изменений должен быть доступен получателям бинарников. Репозиторий
`FemboygramAndroid` содержит overlay, скрипты сборки и CI, которые вместе с
закреплённым коммитом exteraless позволяют воспроизвести APK.

## Товарные знаки

Telegram — товарный знак Telegram FZ-LLC. exteraless, NagramX, exteraGram и
AyuGram — проекты их авторов. Femboygram не связан с Telegram, exteraless,
NagramX, exteraGram, AyuGram или GitHub. Названия и логотипы используются
только для описания происхождения кода.

## Иконки и графика

`icon-source.jpg` и производные иконки добавлены владельцем этого репозитория.
Если вы форкаете проект, замените `icon-source.jpg` на изображение, права на
которое у вас есть, и запустите:

```bash
python3 scripts/generate_android_icons.py
```

Скрипт перегенерирует `icon.png`, adaptive-иконки, round-иконки, картинки для
экрана «О программе» и монохромный слой.

## Конфиденциальность и безопасность

- `api_id`/`api_hash`, API-ключи AI, пароли и keystore не должны попадать в
  репозиторий.
- Плагины exteraGram выполняются внутри приложения и не являются полноценной
  песочницей. Устанавливайте только доверенный код.
- APK подписывается отдельным release-ключом Femboygram. Ключ хранится в
  секретах GitHub Actions и не публикуется.
- Встроенный автообновлятор exteraless отключён. Обновления публикуются в
  канале [@femboygram149](https://t.me/femboygram149).

## Гарантии

Программа предоставляется «как есть», без каких-либо гарантий. Авторы не несут
ответственности за блокировки аккаунта, потерю данных, нарушение условий
использования Telegram или иные последствия.
