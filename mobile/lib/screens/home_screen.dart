import 'package:material_ui/material_ui.dart';
import '../core/result.dart';
import '../widgets/mode_selector.dart';
import 'camera_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  DetectionMode mode = DetectionMode.birr;

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('EthioGuard')),
        body: Padding(
          padding: const EdgeInsets.all(24),
          child:
              Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text('Protect what matters',
                style: Theme.of(context).textTheme.headlineMedium),
            const SizedBox(height: 8),
            const Text(
              'Screen Birr or food with image diagnostics and explainable model output.',
            ),
            const SizedBox(height: 8),
            const Text(
              'Scans require the configured EthioGuard API. On a physical phone, set ETHIOGUARD_API_BASE_URL to an address the phone can reach.',
            ),
            const SizedBox(height: 28),
            ModeSelector(
                value: mode,
                onChanged: (value) => setState(() => mode = value)),
            const Spacer(),
            FilledButton.icon(
                onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                        builder: (_) => CameraScreen(mode: mode))),
                icon: const Icon(Icons.camera_alt),
                label: const Text('Start scan')),
            const SizedBox(height: 12),
            const Text(
              'The selected image is sent to the configured API for analysis.',
              textAlign: TextAlign.center,
            ),
          ]),
        ),
      );
}
