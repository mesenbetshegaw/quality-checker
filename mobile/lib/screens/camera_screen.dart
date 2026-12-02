import 'package:material_ui/material_ui.dart';
import 'package:flutter/foundation.dart';
import 'package:image_picker/image_picker.dart';
import '../core/result.dart';
import '../services/browser_camera_stub.dart'
    if (dart.library.html) '../services/browser_camera_web.dart'
    as browser_camera;
import '../services/image_service.dart';
import '../services/inference_service.dart';
import 'result_screen.dart';

class CameraScreen extends StatefulWidget {
  const CameraScreen({required this.mode, super.key});
  final DetectionMode mode;
  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen> {
  final _images = ImageService();
  final _inference = InferenceService();
  bool busy = false;
  Future<void> scan(Future<XFile?> Function() source) async {
    final image = await source();
    if (image == null || !mounted) return;
    await _scanBytes(image.readAsBytes(), image.path);
  }

  Future<void> _scanBytes(
      Future<Uint8List> imageBytes, String imagePath) async {
    if (!mounted) return;
    setState(() => busy = true);
    try {
      final prediction = await _inference.predict(
        mode: widget.mode,
        imagePath: imagePath,
        imageBytes: await imageBytes,
      );
      if (mounted) {
        Navigator.pushReplacement(
            context,
            MaterialPageRoute(
                builder: (_) => ResultScreen(result: prediction.toResult())));
      }
    } catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('Scan failed: $error')));
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> _openCamera() async {
    if (!kIsWeb) {
      await scan(_images.capture);
      return;
    }
    final capturedImage =
        await browser_camera.captureImageFromBrowserCamera(context);
    if (!mounted || capturedImage == null) return;
    final imageData = Uri.parse(capturedImage).data;
    if (imageData == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
            content: Text('The camera returned an unreadable image.')),
      );
      return;
    }
    await _scanBytes(
      Future<Uint8List>.value(imageData.contentAsBytes()),
      'camera-capture.jpg',
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(
          title: Text(
              widget.mode == DetectionMode.birr ? 'Scan Birr' : 'Scan food')),
      body: Center(
          child: busy
              ? const CircularProgressIndicator()
              : Column(mainAxisAlignment: MainAxisAlignment.center, children: [
                  FilledButton.icon(
                      onPressed: _openCamera,
                      icon: const Icon(Icons.camera_alt),
                      label: const Text('Use camera')),
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                      onPressed: () => scan(_images.chooseFromGallery),
                      icon: const Icon(Icons.photo),
                      label: const Text('Choose image'))
                ])));
}
