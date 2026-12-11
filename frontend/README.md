# ARIA – Sinhala Voice AI Assistant (Flutter client)

Flutter Android client for your **existing** FastAPI backend (`backend/main.py`). The backend is not modified or recreated.

## Backend contract this app uses (taken from main.py)

| Purpose | Call |
|---|---|
| Chat + voice reply | `POST /chat` `{message, voice, private}` -> `ai_response, audio_base64, audio_format("wav"), file_data, voice, private, performance` |
| Mic -> text | `POST /transcribe` multipart field `file` -> `transcription` |
| Voice list / preview | `GET /voices`, `POST /speak {text, voice}` (returns WAV) |
| Files | `GET /files/authorized`, `POST /files/browse {folder_path}`, `POST /files/search {query}`, `POST /files/open {path, item_type}` |
| History | `GET /history?limit=`, `DELETE /history` |
| Connection test | `GET /health` |

Errors: FastAPI `{"detail": "..."}` is shown as readable messages; timeouts, no-network and bad URLs are handled separately.

## Setup (Windows, PowerShell)

1. Install Flutter (3.24+) and run `flutter doctor` until Android toolchain is green.
2. In the project folder:
   ```
   flutter create --platforms=android --project-name aria_assistant --org lk.aria .
   python tools/setup_android.py
   flutter pub get
   flutter analyze
   flutter test
   ```
   `flutter create` only adds the missing `android/` folder; it does not overwrite `lib/` or `pubspec.yaml`.
3. Start the backend so phones can reach it (from your backend project root):
   ```
   uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```
   Allow port 8000 in Windows Firewall (Private network).
4. Run:
   - Emulator: `flutter run` (default URL `http://10.0.2.2:8000` already works)
   - Real phone (same Wi-Fi): `flutter run`, then set the server to `http://<PC-IP>:8000` on the onboarding page or in **More -> Server**.
   - Or bake a default: `flutter run --dart-define=ARIA_BASE_URL=http://192.168.1.50:8000`

## Build the APK
```
flutter build apk --release
```
Output: `build/app/outputs/flutter-apk/app-release.apk`

## Structure
```
lib/
  main.dart
  core/        config.dart (base URL, timeouts), theme.dart
  models/      chat_response, chat_message, file_item, history_item, voice_option, orb_state
  services/    api_client.dart (all HTTP), audio_service.dart (record + play)
  providers/   settings_provider (persisted), chat_provider (chat/mic/audio), nav_provider
  widgets/     aria_background, glass_card, aria_orb, aria_robot, mic_button, message_bubble, ...
  screens/     onboarding, home_shell, home, chat, voice_settings, file_manager, settings (history + privacy + server)
tools/setup_android.py   patches manifest (permissions, cleartext HTTP, minSdk 24)
test/models_test.dart
```

## Known limits
- The robot is drawn in code (gradients), not a rendered 3D model. To use a real 3D render, put a PNG in `assets/images/`, declare it in `pubspec.yaml`, and return `Image.asset(...)` from `AriaRobot`.
- File and history parsing is tolerant because `file_service.py` / `database.py` were not provided (see the chat notes).
- "Open on PC" opens the file on the backend computer; the backend has no endpoint that sends file contents to the phone.
