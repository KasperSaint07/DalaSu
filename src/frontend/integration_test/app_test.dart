import 'package:dalasu/main.dart' as app;
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('launch, navigate and change language on device', (tester) async {
    app.main();
    await tester.pumpAndSettle();
    expect(find.text('Вода с заботой о поле'), findsOneWidget);
    await tester.tap(find.text('Настройки').last);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Русский'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Қазақша').last);
    await tester.pumpAndSettle();
    expect(find.text('Интерфейс тілі'), findsOneWidget);
    await tester.tap(find.text('Басты бет').last);
    await tester.pumpAndSettle();
    expect(find.text('Егістікке қамқорлық, суға үнем'), findsOneWidget);
  });
}
