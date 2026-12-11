#!/usr/bin/env python3
"""Run once, from the project root, AFTER `flutter create --platforms=android .`

Patches the generated Android project for ARIA:
  * INTERNET + RECORD_AUDIO permissions
  * cleartext HTTP (needed for http://192.168.x.x backends)
  * minSdk 24 (required by the `record` plugin)
  * app label "ARIA"
  * removes the default counter-app widget test
"""
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent.parent
manifest = root / "android/app/src/main/AndroidManifest.xml"
if not manifest.exists():
    sys.exit("android/ not found. Run: flutter create --platforms=android --project-name aria_assistant .")

m = manifest.read_text(encoding="utf-8")
perms = [
    "android.permission.INTERNET",
    "android.permission.RECORD_AUDIO",
    "android.permission.MODIFY_AUDIO_SETTINGS",
]
missing = [p for p in perms if p not in m]
if missing:
    block = "".join(f'    <uses-permission android:name="{p}"/>\n' for p in missing)
    m = m.replace("<application", block + "    <application", 1)
if "usesCleartextTraffic" not in m:
    m = m.replace("<application", '<application\n        android:usesCleartextTraffic="true"', 1)
m = re.sub(r'android:label="[^"]*"', 'android:label="ARIA"', m, count=1)
manifest.write_text(m, encoding="utf-8")
print("patched", manifest.relative_to(root))

for name in ("build.gradle.kts", "build.gradle"):
    g = root / "android/app" / name
    if g.exists():
        t = g.read_text(encoding="utf-8")
        n = re.sub(r"minSdk(Version)?(\s*=\s*|\s+)flutter\.minSdkVersion",
                   lambda mo: f"minSdk{mo.group(1) or ''}{mo.group(2)}24", t)
        if n != t:
            g.write_text(n, encoding="utf-8")
            print("minSdk -> 24 in", g.relative_to(root))
        else:
            print("minSdk line not auto-patched in", g.relative_to(root), "- set it to 24 manually if it is lower")

wt = root / "test/widget_test.dart"
if wt.exists():
    wt.unlink()
    print("removed default test/widget_test.dart")
print("done")
