// This file is selected only for web builds; the mobile implementation is in
// The native inference channel is Android-only; browser camera capture uses web DOM APIs.
// ignore_for_file: avoid_web_libraries_in_flutter, deprecated_member_use

import 'dart:html' as html;
import 'dart:ui_web' as ui_web;

import 'package:flutter/material.dart';

const _viewType = 'ethioguard-browser-camera-preview';
bool _viewFactoryRegistered = false;
html.VideoElement? _cameraVideo;

Future<String?> captureImageFromBrowserCamera(BuildContext context) {
  return showDialog<String>(
    context: context,
    builder: (_) => const _BrowserCameraDialog(),
  );
}

class _BrowserCameraDialog extends StatefulWidget {
  const _BrowserCameraDialog();

  @override
  State<_BrowserCameraDialog> createState() => _BrowserCameraDialogState();
}

class _BrowserCameraDialogState extends State<_BrowserCameraDialog> {
  html.MediaStream? _stream;
  String? _error;
  bool _starting = true;

  @override
  void initState() {
    super.initState();
    if (!_viewFactoryRegistered) {
      ui_web.platformViewRegistry.registerViewFactory(_viewType, (int _) {
        _cameraVideo = html.VideoElement()
          ..autoplay = true
          ..muted = true
          ..setAttribute('playsinline', 'true')
          ..style.width = '100%'
          ..style.height = '100%'
          ..style.objectFit = 'contain';
        return _cameraVideo!;
      });
      _viewFactoryRegistered = true;
    }
    WidgetsBinding.instance.addPostFrameCallback((_) => _startCamera());
  }

  Future<void> _startCamera() async {
    try {
      final mediaDevices = html.window.navigator.mediaDevices;
      if (mediaDevices == null) {
        throw StateError('This browser does not provide camera access.');
      }

      // Select a real video input explicitly. `video: true` can select an
      // unavailable virtual/default device in desktop browsers and end in an
      // AbortError while the browser waits for a source to start.
      final devices = await mediaDevices.enumerateDevices();
      final cameras = devices.where((device) => device.kind == 'videoinput');
      if (cameras.isEmpty) {
        throw StateError(
            'No camera was found. Connect a webcam and try again.');
      }
      final cameraId = cameras.first.deviceId;
      final stream = await mediaDevices.getUserMedia({
        'video': {
          if (cameraId.isNotEmpty) 'deviceId': {'exact': cameraId},
          'width': {'ideal': 1280},
          'height': {'ideal': 720},
          'frameRate': {'ideal': 24, 'max': 30},
        },
        'audio': false,
      });
      if (!mounted) {
        for (final track in stream.getTracks()) {
          track.stop();
        }
        return;
      }
      _stream = stream;
      // HtmlElementView may be mounted after initState's first frame. Wait for
      // its factory to provide the <video> element before attaching the stream.
      for (var attempt = 0; _cameraVideo == null && attempt < 30; attempt++) {
        await Future<void>.delayed(const Duration(milliseconds: 100));
      }
      final video = _cameraVideo;
      if (video == null) {
        throw StateError('The camera preview could not be initialized.');
      }
      video.srcObject = stream;
      await video.play();
      setState(() => _starting = false);
    } catch (error) {
      if (mounted) {
        _stopCamera();
        setState(() {
          _starting = false;
          _error = _cameraErrorMessage(error);
        });
      }
    }
  }

  String _cameraErrorMessage(Object error) {
    final details = error.toString();
    if (details.contains('NotAllowedError') || details.contains('Permission')) {
      return 'Camera access is blocked. Allow camera access for this site in your browser settings, then reload.';
    }
    if (details.contains('NotFoundError') || details.contains('No camera')) {
      return 'No camera was found. Connect a webcam or choose an image instead.';
    }
    if (details.contains('NotReadableError') ||
        details.contains('AbortError')) {
      return 'The camera could not start. Close other apps using the webcam, then try again. You can also choose an image.';
    }
    return 'Could not start the camera: $details';
  }

  void _capture() {
    final video = _cameraVideo;
    if (video == null || video.videoWidth == 0 || video.videoHeight == 0) {
      setState(() => _error = 'The camera is not ready yet.');
      return;
    }
    final canvas = html.CanvasElement(
      width: video.videoWidth,
      height: video.videoHeight,
    );
    canvas.context2D.drawImage(video, 0, 0);
    Navigator.of(context).pop(canvas.toDataUrl('image/jpeg', 0.9));
  }

  void _stopCamera() {
    for (final track in _stream?.getTracks() ?? <html.MediaStreamTrack>[]) {
      track.stop();
    }
    _stream = null;
    _cameraVideo?.srcObject = null;
  }

  @override
  void dispose() {
    _stopCamera();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
        title: const Text('Take a photo'),
        content: SizedBox(
          width: 560,
          height: 360,
          child: _error != null
              ? Center(child: Text(_error!, textAlign: TextAlign.center))
              : Stack(
                  fit: StackFit.expand,
                  children: [
                    const HtmlElementView(viewType: _viewType),
                    if (_starting)
                      const Center(child: CircularProgressIndicator()),
                  ],
                ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cancel'),
          ),
          FilledButton.icon(
            onPressed: _starting || _error != null ? null : _capture,
            icon: const Icon(Icons.camera_alt),
            label: const Text('Capture photo'),
          ),
        ],
      );
}
