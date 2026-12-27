# Android: Emulator, Wi-Fi и USB в одном debug APK

## Статус

**Физическая приёмка: НЕ ВЫПОЛНЕНА.** Доступен Android-эмулятор, но не физический
Android. iPhone не устанавливает APK. Итоговые результаты текущего прогона —
в [android-device-evidence.md](android-device-evidence.md). Сборка и эмулятор
не закрывают исходный acceptance criterion физического устройства.

## Backend и сеть

Из корня репозитория настройте `.env` по `.env.example`, в том числе случайный
`DALASU_JWT_SECRET_KEY` длиной не менее 32 символов. Не публикуйте его и не
встраивайте в APK. Не меняйте **БД и DALASU_JWT_SECRET_KEY между каналами**.
Не выводите полный `docker compose config`: он содержит секреты.

Обычный режим (localhost по умолчанию, подходит Emulator и USB):

```sh
docker compose up -d --build
curl --fail http://127.0.0.1:8000/health/ready
```

Для физического телефона по Wi-Fi — публикация на всех интерфейсах, включая
localhost. Не заменяйте bind только на LAN-IP: localhost нужен USB reverse.

```sh
DALASU_API_BIND_HOST=0.0.0.0 docker compose up -d --build
ipconfig getifaddr en0
curl --fail http://127.0.0.1:8000/health/ready
curl --fail http://192.168.10.3:8000/health/ready
```

Замените пример LAN-IP на текущий адрес Mac; интерфейс может отличаться от en0.
При нестандартном порте согласуйте URL сборки и оба порта reverse. Встроенные
Emulator/USB профили рассчитаны на 8000. PostgreSQL остаётся опубликованным
**строго на 127.0.0.1**. API в LAN доступен другим устройствам этой сети —
используйте доверенную сеть. Возврат к localhost: запустите compose с
`DALASU_API_BIND_HOST=127.0.0.1`.

`/health/ready` проверяет подключение к БД и наличие users, но не всю схему.
Экран «Подключение» намеренно использует только `/health/live`: это не проверка
БД, авторизации или рекомендаций. Успешный вход отдельно вызывает `/users/me`.

## Один APK

```sh
cd src/frontend
flutter gen-l10n
flutter analyze
flutter test
flutter build apk --debug --dart-define=DEV_LAN_API_BASE_URL=http://192.168.10.3:8000
```

Результат: `src/frontend/build/app/outputs/flutter-apk/app-debug.apk` относительно
корня репозитория. Установите **этот же APK** для всех трёх профилей:

```sh
export PATH="$HOME/Library/Android/sdk/platform-tools:$PATH"
adb devices -l
adb -s <serial> install -r src/frontend/build/app/outputs/flutter-apk/app-debug.apk
```

| Профиль | Origin | Условия |
|---|---|---|
| Эмулятор | `http://10.0.2.2:8000` | стандартный Android Emulator на этом Mac |
| Wi-Fi | `DEV_LAN_API_BASE_URL` | телефон и Mac в одной LAN, API bind `0.0.0.0` |
| USB | `http://127.0.0.1:8000` | USB debugging + adb reverse |

Переключатель есть на входе/регистрации, SessionScreen (включая сетевую ошибку)
и экране «Подключение». Произвольный URL вводить нельзя. Если LAN не передан
при сборке, Wi-Fi не предлагается, UI объясняет причину. При изменении LAN-IP
пересоберите APK. Для Web и явного `API_BASE_URL` сохраняется профиль заданного
адреса. `API_BASE_URL` — origin **без `/api/v1`**. Profile/release не читают
debug-профиль и используют фиксированный `API_BASE_URL` с прежним fallback;
переключателя нет. HTTP разрешён только debug-манифестом; release использует HTTPS.

## USB и настоящий перезапуск

На физическом Android включите Developer options / USB debugging и подтвердите
ключ Mac. **Выключите Wi-Fi и мобильные данные**, чтобы доказать USB-маршрут.
Убедитесь, что выбранный USB-режим телефона не отключает USB debugging.

```sh
adb -s <serial> reverse tcp:8000 tcp:8000
adb -s <serial> reverse --list
adb -s <serial> shell pidof kz.dalasu.dalasu
adb -s <serial> shell am force-stop kz.dalasu.dalasu
adb -s <serial> shell pidof kz.dalasu.dalasu
```

После force-stop процесс должен отсутствовать. **Нажмите иконку DalaSu** в
launcher; проверьте другой PID, восстановление без пароля и `/users/me` 200.
Не удаляйте приложение/его данные при проверке сохранности сессии. Hot restart
и пересоздание ProviderContainer не заменяют force-stop.

После **каждого переподключения кабеля** снова выполните reverse и проверьте
`reverse --list`. После reboot телефона **сначала восстановите USB reverse**,
затем запускайте приложение. Reverse может исчезнуть после перезапуска ADB.

## Сессии и ошибки

- JWT действует **3600 секунд**, refresh/revocation отсутствуют. После истечения
  TTL потребуется вход заново; это не дефект восстановления.
- Выбор хранится в FlutterSecureStorage под `dalasu.connection_profile`.
  Токены раздельны: `dalasu.access_token.<origin>`. Одна учётная запись может
  иметь независимые сессии Emulator/Wi-Fi/USB. Выход очищает текущий origin.
- Профиль загружается до первого restore. Смена очищает память, отвязывает
  старый callback, закрывает транспорт, сохраняет профиль, создаёт новые
  зависимости и восстанавливает соответствующий токен. Контроллер/роутер стабильны.
- Смена разрешена при ожидающем login/restore; одновременно сохранять два профиля
  нельзя. Старые ответы не могут вернуть прежнего пользователя или очистить новую сессию.
- Сетевой сбой не удаляет сохранённый токен. SessionScreen предлагает retry и
  смену подключения. При ошибке secure storage retry повторяет чтение или
  сохранение выбранного профиля. Начальный допустимый deep link сохраняется;
  ручная смена ведёт на home при restore либо login без токена.

## Матрица ручной приёмки

Выполните каждую строку отдельно для Emulator, физического Wi-Fi и физического
USB без Wi-Fi/mobile data. Фиксируйте устройство, время, APK SHA-256 и результат.

| Шаг | Ожидаемый результат |
|---|---|
| Выбрать профиль, войти | home, login 200, users/me 200 |
| Force-stop, проверить отсутствие PID, открыть иконку | новый PID, home без пароля в пределах TTL |
| Прервать связь, force-stop и открыть | SessionScreen, ошибка, retry и выбор профиля |
| Восстановить связь, retry | home без повторного ввода пароля |
| Выйти, force-stop и открыть | login, прежний токен не восстанавливается |
| Сменить профиль во время ожидания | новая сессия, нет позднего старого пользователя |
| USB: переподключить кабель / reboot | повторить reverse перед проверкой |

## Интеграционный тест — отдельно от ручной сессии

Тест очищает токен выбранного origin и создаёт аккаунт, который остаётся в БД.
Используйте **отдельную тестовую БД**, не рабочую. Например отдельный Compose
project `dalasu-android-test`, `DALASU_DB_PORT=55432`, отдельный env-файл с
секретом; порт API 8000 должен быть свободен. Не удаляйте volumes и не запускайте
destructive migration tests. Обычный `alembic upgrade head` выполняет сервис migrate.

```sh
DALASU_DB_PORT=55432 DALASU_API_BIND_HOST=0.0.0.0 \
  docker compose --env-file <test-env-file> -p dalasu-android-test up -d --build
cd src/frontend
flutter test integration_test/app_test.dart -d <serial> --dart-define=TEST_CONNECTION_PROFILE=emulator
flutter test integration_test/app_test.dart -d <serial> --dart-define=TEST_CONNECTION_PROFILE=usb
flutter test integration_test/app_test.dart -d <serial> \
  --dart-define=DEV_LAN_API_BASE_URL=http://192.168.10.3:8000 \
  --dart-define=TEST_CONNECTION_PROFILE=wifi
```

Тест загружает выбранный детерминированный профиль до чтения конфигурации,
проверяет register/login/me, platform storage, logout/login. Он **не проверяет
завершение процесса**. После него заново соберите обычный APK из `lib/main.dart`
и установите его для ручной приёмки: integration test использует другой entrypoint.

## Диагностика

- `unauthorized` в adb: разблокировать Android, подтвердить RSA-ключ Mac.
- Нет устройства: проверить кабель с передачей данных и USB debugging.
- Localhost readiness не отвечает: проверить Docker/API и JWT secret (не выводить
  его), миграции, свободный порт; `/health/live` недостаточно.
- Localhost отвечает, LAN нет: bind host, firewall Mac, правильный IP, VPN,
  guest Wi-Fi/client isolation. На телефоне localhost — сам телефон, не Mac.
- USB не отвечает: проверить serial и `reverse --list`, заново создать mapping.
- 401 после restart: TTL, неизменность JWT secret и БД, правильный origin.
- Сеть восстановлена, но экран не меняется: нажать retry; токен не удалять.
- iPhone: APK несовместим. Для финального AC требуется физический Android.
