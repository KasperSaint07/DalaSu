import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/network/api_failure.dart';
import '../../../core/widgets/page_content.dart';
import '../../../core/widgets/connection_switcher.dart';
import '../../../l10n/app_localizations.dart';
import '../data/health_repository.dart';

class SystemStatusScreen extends ConsumerWidget {
  const SystemStatusScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final text = AppLocalizations.of(context)!;
    final health = ref.watch(healthCheckProvider);
    return PageContent(
      children: [
        Text(
          text.connection,
          style: Theme.of(context).textTheme.headlineMedium,
        ),
        const SizedBox(height: 12),
        Text(text.connectionDescription),
        const SizedBox(height: 16),
        const ConnectionSwitcher(),
        const SizedBox(height: 24),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: health.when(
              skipLoadingOnRefresh: false,
              data: (_) => Column(
                children: [
                  Icon(
                    Icons.check_circle_outline,
                    size: 48,
                    color: Theme.of(context).colorScheme.primary,
                  ),
                  const SizedBox(height: 16),
                  Text(text.serverAvailable),
                  const SizedBox(height: 8),
                  Text(text.livenessOnly, textAlign: TextAlign.center),
                ],
              ),
              loading: () => Column(
                children: [
                  const CircularProgressIndicator(),
                  const SizedBox(height: 16),
                  Text(text.checking),
                ],
              ),
              error: (error, stack) {
                final failure = error is ApiFailure ? error : null;
                return Column(
                  children: [
                    Icon(
                      Icons.cloud_off_outlined,
                      size: 48,
                      color: Theme.of(context).colorScheme.error,
                    ),
                    const SizedBox(height: 16),
                    Text(
                      failure?.kind == FailureKind.timeout
                          ? text.connectionTimeout
                          : text.serverUnavailable,
                    ),
                    const SizedBox(height: 8),
                    Text(text.connectionHint, textAlign: TextAlign.center),
                    if (failure?.requestId != null) ...[
                      const SizedBox(height: 12),
                      SelectableText(
                        '${text.requestId}: ${failure!.requestId}',
                      ),
                    ],
                  ],
                );
              },
            ),
          ),
        ),
        const SizedBox(height: 20),
        Align(
          alignment: Alignment.centerLeft,
          child: FilledButton.icon(
            onPressed: health.isLoading
                ? null
                : () => ref.invalidate(healthCheckProvider),
            icon: const Icon(Icons.refresh),
            label: Text(text.checkAgain),
          ),
        ),
      ],
    );
  }
}
