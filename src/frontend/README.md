# DalaSu — Android + Web

## Android connection profiles (2026-12-27)

Debug builds now provide a fixed Emulator / USB / optional Wi-Fi selector on
login, registration, session recovery and Connection screens. Build one APK:

```sh
flutter build apk --debug --dart-define=DEV_LAN_API_BASE_URL=http://192.168.10.3:8000
```

Replace the LAN address with the current Mac address. The saved profile loads
before auth restoration; origin-scoped tokens remain separate. AuthController
and GoRouter stay alive during switches. Storage failures offer retry, and late
requests cannot affect the new connection. Profile/release keep fixed
`API_BASE_URL`, without a selector. JWT TTL is 3600 seconds, with no refresh.

See [device setup and acceptance](../../docs/android-physical-device.md) and
[current verification evidence](../../docs/android-device-evidence.md).
**Physical Android acceptance remains NOT COMPLETED**; an emulator and iPhone
cannot establish it. Historical checks below describe earlier builds.

Flutter client with real API login/registration (DAL-54). Agricultural CRUD screens remain out of scope.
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

The client integrates auth/register, auth/login and users/me with stored Bearer tokens and protected routes. No refresh mechanism is included.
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

## DAL-54: authentication

The existing application theme is preserved. Login/registration support Russian
and Kazakh, form validation, loading, server errors and offline retry. Registration
is followed by a separate login; partial success is explained without registering again automatically.

Public routes: /login and /register. /session restores the session before protected
/, /settings and /system-status routes. Startup preserves the intended route.
Logout is available in Settings; it deletes the saved token and clears local state.
The API has no logout/revocation/refresh endpoint. A current-token 401 ends the
session. Network failures preserve stored credentials for retry; storage failures
block protected navigation and offer cleanup retry. Late responses cannot restore
a logged-out session. Passwords are never persisted.

flutter_secure_storage scopes tokens by API origin. Android app backup is disabled.
Web requires HTTPS or localhost. Browser storage is not an HttpOnly cookie and
does not protect against scripts executing in the same origin.

The device integration test now exercises the real API: unique registration,
storage restoration, logout and repeat login. Run only against a development/test
database: it clears the client session before/after, but retains the test account
because there is no delete API.

Manual acceptance: register; restart/refresh; open Settings; logout; try Back;
log in again; check wrong password, duplicate email, offline retry and ru/kk UI.

### DAL-54 verification (2026-12-17)

- 24 unit/widget tests passed; Flutter analyzer reported no issues.
- Android real-API integration passed on API 37: registration, persistent storage,
  session restoration, logout and repeat login, against an isolated local database.
- Web release build passed; login and registration rendered in headless Chrome.
- Independent review findings (startup route preservation and storage-write failure
  recovery) were fixed and covered by regression tests.
- Existing application theme and backend code are unchanged.
- Full Web end-to-end auth was not verified: the external Playwright harness
  could not reliably drive Flutter's dynamic text inputs. Android integration
  and transport/widget tests are the real-API and UI acceptance evidence above.
