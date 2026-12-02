# EthioGuard

EthioGuard screens Ethiopian Birr notes and food images. The Flutter app supports Android camera/gallery scans, browser camera/upload scans, optional feedback, and a FastAPI/PostgreSQL API.

All scan platforms send images to the FastAPI service for PyTorch classification and visual analysis. Birr results include image-quality measurements, texture/edge/color evidence, an anomaly map, Grad-CAM visualization, confidence, and a review of which security features remain unverified. Confidence is not calibrated and this is not an official authentication decision. Android phones must be able to reach the configured API; the emulator defaults to `10.0.2.2`, while physical phones need a reachable host configured with `ETHIOGUARD_API_BASE_URL`.

## Run on Windows

After preparing the PyTorch checkpoints, run:

```powershell
run_all.bat chrome
```

To use the web server without automatically opening Chrome, run `run_all.bat` and open the URL printed by Flutter. For an Android phone on a trusted local network, set `ETHIOGUARD_API_BASE_URL` to the Windows host's reachable address before running `run_all.bat <device-id>`.

## Run on Android

Install the Android SDK and connect a device, then run `flutter devices` and `run_all.bat <device-id>`. Scans use the FastAPI service; configure `ETHIOGUARD_API_BASE_URL` as described above for a physical phone.


See [the ML guide](./ml/README.md) for environment setup, data preparation, training, evaluation, and ONNX export. See [the mobile guide](./mobile/README.md) for platform details.
