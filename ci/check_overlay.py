#!/usr/bin/env python3
"""Validate that the Femboygram overlay was applied to an exteraless checkout."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PACKAGE_ID = "com.gahaglet.femboygram"
VERSION_CODE = 13301
CHANNEL = "femboygram149"
DEVELOPER = "Maimai_Ogsell"

FORBIDDEN = [
    re.compile(r"exteraless", re.I),
    re.compile(r"exteragram", re.I),
    re.compile(r"ayugram", re.I),
    re.compile(r"nagram", re.I),
]

STRING_ELEMENT = re.compile(r"<string\b[^>]*>(.*?)</string>", re.S)

errors: list[str] = []
notes: list[str] = []


def fail(message: str) -> None:
    errors.append(message)


def read(path: Path) -> str:
    if not path.is_file():
        fail(f"missing file: {path}")
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def check_gradle(root: Path) -> None:
    properties = read(root / "gradle.properties")
    if f"APP_PACKAGE={PACKAGE_ID}" not in properties:
        fail("gradle.properties: APP_PACKAGE is not Femboygram")
    if "APP_VERSION_NAME=13.3.1" not in properties:
        fail("gradle.properties: unexpected APP_VERSION_NAME")

    build = read(root / "TMessagesProj" / "build.gradle")
    if f"def verCode = {VERSION_CODE}" not in build:
        fail("build.gradle: version code was not patched")

    services = read(root / "TMessagesProj" / "google-services.json")
    if PACKAGE_ID not in services:
        fail("google-services.json: package name was not patched")


def check_manifest(root: Path) -> None:
    manifest = read(root / "TMessagesProj" / "src" / "main" / "AndroidManifest.xml")
    if 'android:label="@string/AppName"' not in manifest:
        fail("manifest: label is not @string/AppName")
    if "org.telegram.messenger.FemboygramIcon" not in manifest:
        fail("manifest: FemboygramIcon alias missing")
    if "ExteralessIcon" in manifest or "ExteralessIcon" in manifest:
        fail("manifest: inherited launcher alias still present")
    aliases = re.findall(r"<activity-alias\b", manifest)
    if len(aliases) != 2:
        fail(f"manifest: expected 2 activity-alias (launcher + CallsActivity), found {len(aliases)}")
    if 'android:name="org.telegram.ui.CallsActivity"' not in manifest:
        fail("manifest: CallsActivity alias is missing")
    if "vnd.com.exteraless.app" in manifest:
        fail("manifest: old contact mime type still present")
    if f"vnd.{PACKAGE_ID}" not in manifest:
        fail("manifest: new contact mime type missing")

    for bad in ("AyuIcon", "BlueprintIcon", "NyaIcon", "QuackIcon"):
        if f"org.telegram.messenger.{bad}" in manifest:
            fail(f"manifest: inherited alias {bad} still present")


def check_strings(root: Path) -> None:
    res = root / "TMessagesProj" / "src" / "main" / "res"
    files = sorted(res.glob("values*/strings*.xml"))
    if not files:
        fail("strings: no values*/strings*.xml files")
        return

    visible = 0
    for path in files:
        text = read(path)
        for match in STRING_ELEMENT.finditer(text):
            value = match.group(1)
            visible += 1
            for pattern in FORBIDDEN:
                if pattern.search(value):
                    snippet = value.strip().replace("\n", " ")[:80]
                    fail(f"{path.parent.name}/{path.name}: inherited brand in value: {snippet}")
                    break

    status = f"strings: checked {visible} values in {len(files)} files"
    notes.append(status)

    app_name = read(res / "values" / "strings.xml")
    if 'name="AppName">Femboygram<' not in app_name:
        fail("values/strings.xml: AppName is not Femboygram")


def check_xml_resources(root: Path) -> None:
    xml = root / "TMessagesProj" / "src" / "main" / "res" / "xml"
    for name in ("auth.xml", "auth_menu.xml", "shortcuts.xml", "sync_contacts.xml"):
        text = read(xml / name)
        if "com.exteraless.app" in text:
            fail(f"{name}: old package name still present")
        if PACKAGE_ID not in text:
            fail(f"{name}: new package name missing")

    contacts = read(xml / "contacts.xml")
    if "com.exteraless.app" in contacts:
        fail("contacts.xml: old mime type still present")
    if f"vnd.{PACKAGE_ID}" not in contacts:
        fail("contacts.xml: new mime type missing")


def check_icons(root: Path) -> None:
    res = root / "TMessagesProj" / "src" / "main" / "res"
    required = [
        "mipmap-mdpi/ic_launcher_exteraless.png",
        "mipmap-xxxhdpi/ic_launcher_exteraless.png",
        "mipmap-xxxhdpi/ic_launcher_exteraless_round.png",
        "mipmap-anydpi-v26/ic_launcher_exteraless.xml",
        "drawable-xxhdpi/exteraless_icon.png",
        "drawable/exteraless_icon_background.xml",
        "drawable/exteraless_icon_monochrome.xml",
        "drawable-anydpi/exteraless_notification.xml",
        "drawable-mdpi/notification.webp",
        "drawable-hdpi/notification.webp",
        "drawable-xhdpi/notification.webp",
        "drawable-xxhdpi/notification.webp",
    ]
    for relative in required:
        path = res / relative
        if not path.is_file():
            fail(f"icons: missing {relative}")
        elif path.stat().st_size < 80:
            fail(f"icons: suspiciously small {relative}")

    icon_dir = res / "mipmap-xxxhdpi"
    for name in ("ic_launcher_exteraless.png", "ic_launcher.png"):
        path = icon_dir / name
        if path.is_file() and path.stat().st_size < 5_000:
            fail(f"icons: {name} does not look like generated art")


def check_java(root: Path) -> None:
    java = root / "TMessagesProj" / "src" / "main" / "java"

    settings = read(java / "app" / "exteraless" / "settings" / "OpenExteraSettingsActivity.java")
    for expected in (
        f'"{CHANNEL}"',
        f'"{DEVELOPER}"',
        "DeepSeek V4.1 Flash",
        "Gahaglet",
        "Elvix",
        "FemboygramCredits",
        "https://github.com/Gahaglet/FemboygramAndroid",
    ):
        if expected not in settings:
            fail(f"settings screen: missing {expected}")
    if "the8055u" in settings or "BlueprintDsgn" in settings:
        fail("settings screen: inherited designer links still present")
    if "UpdaterSheet" in settings:
        fail("settings screen: inherited updater still wired")

    launcher = read(java / "org" / "telegram" / "ui" / "LauncherIconController.java")
    enum_values = re.findall(r"^\s{8}([A-Z][A-Z0-9_]*)\(", launcher, re.M)
    if enum_values != ["EXTERALESS"]:
        fail(f"launcher icons: expected one picker entry, found {enum_values}")
    if '"FemboygramIcon"' not in launcher:
        fail("launcher icons: alias key is not FemboygramIcon")

    launch = read(java / "org" / "telegram" / "ui" / "LaunchActivity.java")
    if "checkAppUpdateLegacy" not in launch:
        fail("updater: auto-update gate was not applied")

    about = read(java / "tw" / "nekomimi" / "nekogram" / "settings" / "NekoAboutActivity.java")
    for bad in ("NagramX", "nagram_channel", "risin42", "crowdin.com/project/NagramX"):
        if bad in about:
            fail(f"NekoAboutActivity: inherited link {bad}")

    credits_ru = read(root / "TMessagesProj" / "src" / "main" / "res" / "values-ru-rRU" / "strings_oe.xml")
    if "Ведущий разработчик" not in credits_ru:
        fail("strings: Russian credits are missing")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args(argv)

    root = args.root.resolve()
    check_gradle(root)
    check_manifest(root)
    check_xml_resources(root)
    check_strings(root)
    check_icons(root)
    check_java(root)

    for note in notes:
        print(f"ok: {note}")

    if errors:
        print("\nBranding check failed:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    print("Branding check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
