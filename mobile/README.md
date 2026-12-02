# EthioGuard mobile and web app

The Flutter app supports camera and image-upload scans on Android, Windows, and web. All platforms use the FastAPI service for image analysis and Grad-CAM explanations; scans require a reachable API.

The API analyzes the original image resolution for broad color, edge, sharpness, and texture differences, and produces a PyTorch Grad-CAM attention map. Its classifier confidence is not calibrated. Signature shape, stroke width, serial numbers, thread alignment, watermark transmission, and microprinting are explicitly reported as unverified unless a future version adds note registration and trusted denomination/series references. This is an experimental screening aid, not an official authentication decision.

## Run on Windows

From the repository root, start the backend and browser app:

```powershell
run_all.bat chrome
```

The backend listens on `http://127.0.0.1:8000`; Flutter serves the app on port 5000. The default `run_all.bat` target is `web-server` if you prefer to open that URL yourself.

## Run on Android

Build or install using a connected device ID:

```powershell
flutter doctor -v
flutter devices
run_all.bat <device-id>
```

Install the Android SDK and accept its licenses if Flutter reports a missing or outdated SDK. The default `10.0.2.2` address is for the Android emulator, not a physical phone. For a phone on the same trusted private network as the Windows host, set `ETHIOGUARD_API_BASE_URL` to `http://<windows-host-ip>:8000` before running `run_all.bat <device-id>`. Allow the backend through the Windows firewall only on the trusted private network; the API does not provide authentication. Feedback remains optional and uses the existing API and PostgreSQL path.

## Run in a browser

Browser webcam capture and image upload send the image to the local FastAPI endpoint. Start with `run_all.bat chrome`, or run the backend and Flutter separately as described in [the ML setup guide](../ml/README.md).
