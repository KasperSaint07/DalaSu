# DalaSu — Android + Web

Flutter foundation without login/registration or agricultural CRUD screens.
Russian/Kazakh UI, blue/light-blue Material 3 theme, responsive navigation,
system/light/dark modes. Preferences currently last for the application session.
The Figma prototype could not be inspected: this follows the supplied visual
direction, not a pixel-identical reproduction.

## Toolchain

Created with **Flutter 3.50.1 stable / Dart 3.14.0**. Use this SDK version and the
committed pubspec.lock for reproducible builds. Material/Cupertino widgets and
localization delegates use the packages extracted in Flutter 3.50.

Install Flutter, Android Studio (SDK, JDK, emulator), and Chrome. From this folder:

```sh
flutter doctor -v
flutter pub get
flutter gen-l10n
```

Xcode and CocoaPods are not required for Android/Web.

## Run

Web uses a fixed development port for CORS:

```sh
flutter run -d chrome --web-port=8080 --dart-define=API_BASE_URL=http://localhost:8000
```

Android:

```sh
flutter emulators
flutter emulators --launch <emulator-id>
flutter devices
flutter run -d <device-id> --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

API_BASE_URL is the server **origin**, without /api/v1, query or credentials.
Defaults: localhost:8000 for Web, 10.0.2.2:8000 for Android. The latter addresses
the host from the standard Android emulator. Physical phones need the host's
reachable LAN address. Compiled client configuration must not contain secrets.

Start the existing backend according to the [root README](../../README.md).
Set its environment for browser development, then restart the API:

```dotenv
DALASU_CORS_ORIGINS=["http://localhost:8080"]
```

If the page uses 127.0.0.1, allow that exact origin too. Do not use wildcard CORS.
The app starts without the API and displays a recoverable connection error.
GET /health/live is unversioned. Success proves process liveness only, not
database readiness or availability of recommendations.

Android permits cleartext HTTP **only in debug builds**. Release requires HTTPS:

```sh
flutter build web --dart-define=API_BASE_URL=https://api.example.com
flutter build apk --debug --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

Release signing remains the generated development default; production signing
and deployment are outside this task. Web uses hash URLs (/#/settings), so
static hosts need no route rewrites. Serve build/web over HTTP(S), not file://.

## Architecture

- app: composition, routing, theme.
- core/config: environment; core/network: Dio client and typed failures.
- core/widgets: shared layout.
- features/home: landing page.
- features/settings: language/theme controls.
- features/system_status: health repository and asynchronous UI.
- l10n: ru/kk ARB translation sources.
- test: transport and widget tests; integration_test: real-device smoke test.

Routes: /, /settings, /system-status and unknown-route recovery.
Small screens use bottom navigation; widths >=720 use a navigation rail.
Settings/status are nested under home, allowing Android Back to return home.

Add auth, fields, plantings, weather, recommendations and journal only as their
scenarios are implemented. Feature repositories depend on the shared API client;
widgets do not call Dio. Scientific calculations and ownership checks stay on
the backend. Avoid empty scaffolding for future features.

The client accepts token and unauthorized callbacks for future auth integration.
No token storage, fake session, login redirect or refresh mechanism is included.
API request paths are relative to /api/v1/. Writes are never automatically
retried. Callers own idempotency keys and must reuse them only for the exact
same intended operation/body. IDs remain strings. PATCH maps omit unchanged
keys; explicit null is used only for nullable fields. Keep field-local calendar
dates separate from UTC timestamps when adding business DTOs.

Failures retain code/details/request ID without logging request bodies.
UI errors are localized rather than displaying raw exception strings.
Translation Dart files are generated and ignored. Flutter 3.50 gen-l10n still
emits deprecated compatibility delegate imports; app composition explicitly
uses the new UI-package delegates. Only this generated output is excluded from
analysis for the SDK compatibility issue.

## Verification

```sh
flutter analyze
flutter test
flutter build web
flutter test integration_test/app_test.dart -d <android-device-id>
```

Optional automated browser integration requires ChromeDriver matching Chrome:

```sh
chromedriver --port=4444
flutter drive --driver=test_driver/integration_test.dart --target=integration_test/app_test.dart -d chrome
```

Manual acceptance on Android and Chrome:

1. Launch; navigate to settings and return home.
2. Switch language/theme; check text and layout.
3. With the API stopped, check the error and retry control.
4. Start the real backend with correct CORS; retry and verify success.
5. In the browser refresh /#/settings, use Back/Forward, resize, and open
   /#/missing to verify the not-found page.

Build success alone does not establish successful device/browser execution.

### Verified on 2026-12-17

- Flutter analyze: no issues; 9 unit/widget tests passed.
- The same 9 tests passed in Chrome.
- Web release build completed and its home page rendered in headless Chrome.
- Android debug APK built and installed on Medium Phone API 37.0; the on-device
  integration test passed (launch, navigation, language switch).
- A successful request to a running real backend was not verified: localhost:8000
  was unavailable. Success/error/retry behavior is covered with test doubles.
