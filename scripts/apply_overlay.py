#!/usr/bin/env python3
"""Apply the Femboygram overlay to a pinned exteraless checkout.

Usage:

    python scripts/apply_overlay.py --root /path/to/exteraless

The script is intentionally strict: every textual anchor must match exactly
once. If the upstream checkout is not the pinned commit, it fails loudly
instead of producing a half-branded build.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OVERLAY = REPO_ROOT / "overlay"

PINNED_COMMIT = "996db78c7bba8c6fc4e33d85ede9db21141aa12a"
PACKAGE_ID = "com.gahaglet.femboygram"
VERSION_NAME = "13.3.1"
VERSION_CODE = 13301
BRAND = "Femboygram"

CHANNEL = "femboygram149"
DEVELOPER = "Maimai_Ogsell"
SOURCE_URL = "https://github.com/Gahaglet/FemboygramAndroid"

# Longest first: "Nagram X" must win over "Nagram".
BRAND_TOKENS = [
    "Nagram X",
    "NagramX",
    "Nagram",
    "exteraGram",
    "ExteraGram",
    "exteragram",
    "exteraless",
    "Exteraless",
    "AyuGram",
    "AYUGRAM",
]

STRING_ELEMENT = re.compile(r"(<string\b[^>]*>)(.*?)(</string>)", re.S)
ALIAS_BLOCK = re.compile(r"\n[ \t]*<activity-alias\b.*?</activity-alias>", re.S)


class PatchError(SystemExit):
    pass


def fail(message: str) -> None:
    raise PatchError(f"overlay: {message}")


def read(path: Path) -> str:
    if not path.is_file():
        fail(f"missing file: {path}")
    return path.read_text(encoding="utf-8")


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="")


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        fail(f"{label}: expected exactly 1 match, found {count}")
    return text.replace(old, new, 1)


def patch_file(path: Path, old: str, new: str, label: str) -> None:
    write(path, replace_once(read(path), old, new, label))


def copy_overlay_tree(root: Path) -> int:
    copied = 0
    for source in OVERLAY.rglob("*"):
        if not source.is_file():
            continue
        relative = source.relative_to(OVERLAY)
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied += 1
    return copied


def patch_gradle(root: Path) -> None:
    properties = root / "gradle.properties"
    text = read(properties)
    text = replace_once(
        text,
        "APP_PACKAGE=com.exteraless.app",
        f"APP_PACKAGE={PACKAGE_ID}",
        "gradle.properties APP_PACKAGE",
    )
    text = replace_once(
        text,
        "APP_VERSION_CODE=7346",
        f"APP_VERSION_CODE={VERSION_CODE}",
        "gradle.properties APP_VERSION_CODE",
    )
    text = re.sub(
        r"^APP_VERSION_NAME=.*$",
        f"APP_VERSION_NAME={VERSION_NAME}",
        text,
        count=1,
        flags=re.M,
    )
    write(properties, text)

    build_gradle = root / "TMessagesProj" / "build.gradle"
    patch_file(
        build_gradle,
        "def verCode = 1261",
        f"def verCode = {VERSION_CODE}",
        "build.gradle verCode",
    )


def patch_google_services(root: Path) -> None:
    path = root / "TMessagesProj" / "google-services.json"
    data = json.loads(read(path))
    for client in data.get("client", []):
        info = client.setdefault("client_info", {}).setdefault("android_client_info", {})
        if info.get("package_name") == "com.exteraless.app":
            info["package_name"] = PACKAGE_ID
    write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def patch_manifest(root: Path) -> None:
    path = root / "TMessagesProj" / "src" / "main" / "AndroidManifest.xml"
    text = read(path)

    text = replace_once(
        text,
        'android:label="@string/NagramX"',
        'android:label="@string/AppName"',
        "manifest label",
    )
    text = replace_once(
        text,
        "org.telegram.messenger.ExteralessIcon",
        "org.telegram.messenger.FemboygramIcon",
        "manifest launcher alias",
    )

    blocks = ALIAS_BLOCK.findall(text)
    if len(blocks) < 2:
        fail(f"manifest: expected several activity-alias blocks, found {len(blocks)}")

    kept_launcher = 0
    for block in blocks:
        name_match = re.search(r'android:name="([^"]+)"', block)
        if not name_match:
            fail("manifest: activity-alias without android:name")
        name = name_match.group(1)
        if name == "org.telegram.messenger.FemboygramIcon":
            kept_launcher += 1
            continue
        # Only launcher icons (org.telegram.messenger.*Icon) are pruned.
        # CallsActivity is a functional alias for contact call intents and stays.
        if re.fullmatch(r"org\.telegram\.messenger\.\w+Icon", name):
            text = text.replace(block, "")
    if kept_launcher != 1:
        fail(f"manifest: expected exactly one Femboygram alias, kept {kept_launcher}")
    if "org.telegram.messenger.ExteralessIcon" in text:
        fail("manifest: inherited launcher alias still present")
    if 'android:name="org.telegram.ui.CallsActivity"' not in text:
        fail("manifest: CallsActivity alias was removed")

    # Contact profile/call mime types follow the application id.
    text = text.replace("vnd.com.exteraless.app", f"vnd.{PACKAGE_ID}")

    # The only visible launcher entry must not keep the inherited brand comment.
    text = text.replace(
        "У NagramX эту роль играл BlueIcon, из-за чего на свежей установке\n"
        "             на рабочем столе появлялась синяя иконка апстрима.",
        "В лаунчере остаётся только фирменная иконка Femboygram.",
    )
    write(path, text)


def patch_strings(root: Path) -> int:
    changed_values = 0
    files = sorted((root / "TMessagesProj" / "src" / "main" / "res").glob("values*/strings*.xml"))
    if not files:
        fail("strings: no values*/strings*.xml files found")

    def replace_brand(value: str, name: str) -> str:
        result = value
        if name == "OEAyuDatabaseImportInfo":
            # "exports from exteraless and AyuGram" -> "... from Femboygram and Telegram"
            result = result.replace("AyuGram", "Telegram")
        for token in BRAND_TOKENS:
            result = result.replace(token, BRAND)
        return result

    for path in files:
        text = read(path)
        local = 0

        def repl(match: re.Match[str]) -> str:
            nonlocal local
            head, value, tail = match.group(1), match.group(2), match.group(3)
            name_match = re.search(r'name="([^"]+)"', head)
            name = name_match.group(1) if name_match else ""
            updated = replace_brand(value, name)
            if updated != value:
                local += 1
            return head + updated + tail

        updated_text = STRING_ELEMENT.sub(repl, text)
        if updated_text != text:
            write(path, updated_text)
            changed_values += local
    return changed_values


def add_credits_strings(root: Path) -> None:
    res = root / "TMessagesProj" / "src" / "main" / "res"
    english = res / "values" / "strings_oe.xml"
    russian = res / "values-ru-rRU" / "strings_oe.xml"

    english_block = """
    <string name="FemboygramCredits">Credits</string>
    <string name="FemboygramDeveloper">Developer</string>
    <string name="FemboygramCreditDeveloper">Lead developer</string>
    <string name="FemboygramCreditCoauthor">Co-author</string>
    <string name="FemboygramCreditFriend">Creator\\'s friend</string>
    <string name="FemboygramIconInfo">Telegram with Ghost Mode, message history and plugins</string>
"""
    russian_block = """
    <string name="FemboygramCredits">Авторы</string>
    <string name="FemboygramDeveloper">Разработчик</string>
    <string name="FemboygramCreditDeveloper">Ведущий разработчик</string>
    <string name="FemboygramCreditCoauthor">Соавтор</string>
    <string name="FemboygramCreditFriend">Друг создателя</string>
    <string name="FemboygramIconInfo">Telegram с Ghost Mode, историей сообщений и плагинами</string>
"""

    for path, block in ((english, english_block), (russian, russian_block)):
        text = read(path)
        if "FemboygramCredits" in text:
            continue
        text = replace_once(text, "</resources>", block + "</resources>", f"credits strings {path.name}")
        write(path, text)

    # Short description under the launcher icon in the picker.
    english = read(res / "values" / "strings_oe.xml")
    if 'name="AppIconInfoExteraless"' in english:
        english = re.sub(
            r'<string name="AppIconInfoExteraless">.*?</string>',
            '<string name="AppIconInfoExteraless">Telegram with Ghost Mode, message history and plugins</string>',
            english,
            count=1,
            flags=re.S,
        )
        write(res / "values" / "strings_oe.xml", english)

    russian = read(res / "values-ru-rRU" / "strings_oe.xml")
    if 'name="AppIconInfoExteraless"' in russian:
        russian = re.sub(
            r'<string name="AppIconInfoExteraless">.*?</string>',
            '<string name="AppIconInfoExteraless">Telegram с Ghost Mode, историей сообщений и плагинами</string>',
            russian,
            count=1,
            flags=re.S,
        )
        write(res / "values-ru-rRU" / "strings_oe.xml", russian)


def patch_launcher_icons(root: Path) -> None:
    path = root / "TMessagesProj" / "src" / "main" / "java" / "org" / "telegram" / "ui" / "LauncherIconController.java"
    text = read(path)
    start = text.index("    public enum LauncherIcon {")
    end = text.index("\n    }\n}", start)
    replacement = """    public enum LauncherIcon {
        EXTERALESS("FemboygramIcon", R.drawable.exteraless_icon_background,
                R.drawable.exteraless_icon_foreground, R.string.AppIconExteraless);

        public final String key;
        public final int background;
        public final int foreground;
        public final int title;
        public final boolean premium;
        public final boolean deprecated;

        private ComponentName componentName;

        public ComponentName getComponentName(Context ctx) {
            if (componentName == null) {
                componentName = new ComponentName(ctx.getPackageName(), "org.telegram.messenger." + key);
            }
            return componentName;
        }

        LauncherIcon(String key, int background, int foreground, int title) {
            this.key = key;
            this.background = background;
            this.foreground = foreground;
            this.title = title;
            this.premium = false;
            this.deprecated = false;
        }

        LauncherIcon(String key, int background, int foreground, int title, boolean premium) {
            this(key, background, foreground, title);
        }"""
    text = text[:start] + replacement + text[end:]
    write(path, text)


def patch_app_icons(root: Path) -> None:
    path = root / "TMessagesProj" / "src" / "main" / "java" / "app" / "exteraless" / "appicons" / "AppIcons.java"
    text = read(path)
    start = text.index("    static {\n")
    end = text.index("    }\n", start) + len("    }\n")
    text = text[:start] + """    static {
        DESCRIPTIONS.put("EXTERALESS", R.string.AppIconInfoExteraless);
    }
""" + text[end:]
    write(path, text)


def patch_about_header(root: Path) -> None:
    path = (
        root
        / "TMessagesProj"
        / "src"
        / "main"
        / "java"
        / "app"
        / "exteraless"
        / "settings"
        / "AboutHeaderCell.java"
    )
    patch_file(path, "0xFFE83030", "0xFFF05B8C", "AboutHeaderCell logo background")


def patch_links(root: Path) -> None:
    java = root / "TMessagesProj" / "src" / "main" / "java"

    about = java / "tw" / "nekomimi" / "nekogram" / "settings" / "NekoAboutActivity.java"
    text = read(about)
    text = replace_once(
        text,
        'openByUserName("NagramX", NekoAboutActivity.this, 1)',
        f'openByUserName("{CHANNEL}", NekoAboutActivity.this, 1)',
        "NekoAbout xChannel",
    )
    text = replace_once(
        text,
        'openByUserName("nagram_channel", NekoAboutActivity.this, 1)',
        f'openByUserName("{CHANNEL}", NekoAboutActivity.this, 1)',
        "NekoAbout channel",
    )
    text = replace_once(
        text,
        'openByUserName("NagramTips", NekoAboutActivity.this, 1)',
        f'openByUserName("{CHANNEL}", NekoAboutActivity.this, 1)',
        "NekoAbout tips",
    )
    text = replace_once(
        text,
        '"https://crowdin.com/project/NagramX"',
        f'"{SOURCE_URL}"',
        "NekoAbout crowdin",
    )
    text = replace_once(
        text,
        '"https://github.com/risin42/NagramX"',
        f'"{SOURCE_URL}"',
        "NekoAbout source",
    )
    text = replace_once(text, '"@NagramX"', f'"@{CHANNEL}"', "NekoAbout xChannel value")
    text = replace_once(text, '"@nagram_channel"', f'"@{CHANNEL}"', "NekoAbout channel value")
    text = replace_once(text, '"@" + "NagramTips"', f'"@{CHANNEL}"', "NekoAbout tips value")
    write(about, text)

    settings = java / "org" / "telegram" / "ui" / "SettingsActivity.java"
    patch_file(
        settings,
        "0xFF993C38, 0xFF993C38",
        "0xFFF05B8C, 0xFFE23E75",
        "SettingsActivity brand color",
    )

    utils = java / "com" / "exteragram" / "messenger" / "utils" / "AppUtils.java"
    patch_file(
        utils,
        'builder.append("\\nbased on @exteraless");',
        f'builder.append("\\n@{CHANNEL}");',
        "AppUtils origin line",
    )

    locale = java / "com" / "exteragram" / "messenger" / "utils" / "text" / "LocaleUtils.java"
    patch_file(locale, 'return "exteraless";', f'return "{BRAND}";', "LocaleUtils fallback app name")

    neko_general = java / "tw" / "nekomimi" / "nekogram" / "settings" / "NekoGeneralSettingsActivity.java"
    patch_file(neko_general, '"exteraGram",', f'"{BRAND}",', "icon replacement set name")

    plugins = java / "app" / "exteraless" / "plugins" / "ui" / "PluginsInfoActivity.java"
    patch_file(
        plugins,
        '"https://plugins.exteragram.app"',
        f'"{SOURCE_URL}/blob/main/docs/PLUGINS.md"',
        "plugin docs URL",
    )

    session = java / "org" / "telegram" / "ui" / "Cells" / "SessionCell.java"
    patch_file(
        session,
        '|| session.app_name.contains("exteraless")) {',
        f'|| session.app_name.contains("exteraless") || session.app_name.contains("{BRAND}")) {{',
        "SessionCell app detection",
    )

    neko_config = java / "tw" / "nekomimi" / "nekogram" / "NekoConfig.java"
    patch_file(
        neko_config,
        'addConfig("customSavePath", configTypeString, "exteraless")',
        f'addConfig("customSavePath", configTypeString, "{BRAND}")',
        "NekoConfig download folder",
    )

    crash = java / "app" / "exteraless" / "crash" / "CrashLog.java"
    patch_file(crash, 'report.append("exteraless ")', f'report.append("{BRAND} ")', "CrashLog header")

    backup = java / "app" / "exteraless" / "backup" / "EtgBackup.java"
    patch_file(backup, 'return "exteraless-" +', 'return "femboygram-" +', "backup file prefix")


def patch_updater(root: Path) -> None:
    java = root / "TMessagesProj" / "src" / "main" / "java"

    launch = java / "org" / "telegram" / "ui" / "LaunchActivity.java"
    text = read(launch)
    anchor = (
        "    public void checkAppUpdate(boolean force, Browser.Progress progress, boolean updateAlways) {\n"
        "        if (!tw.nekomimi.nekogram.helpers.remote.BaseRemoteHelper.hasMetadataChannel()) {"
    )
    replacement = (
        "    public void checkAppUpdate(boolean force, Browser.Progress progress, boolean updateAlways) {\n"
        "        // Femboygram ships without an upstream auto-updater: updates are published\n"
        "        // in the @femboygram149 channel and installed manually.\n"
        "        if (progress != null) {\n"
        "            progress.end();\n"
        "        }\n"
        "        return;\n"
        "    }\n"
        "\n"
        "    private void checkAppUpdateLegacy(boolean force, Browser.Progress progress, boolean updateAlways) {\n"
        "        if (!tw.nekomimi.nekogram.helpers.remote.BaseRemoteHelper.hasMetadataChannel()) {"
    )
    text = replace_once(text, anchor, replacement, "LaunchActivity updater gate")
    write(launch, text)

    updater = java / "app" / "exteraless" / "updater" / "GitHubUpdater.java"
    text = read(updater)
    text = replace_once(
        text,
        'private static final String REPO = "exteraless/exteraless";',
        'private static final String REPO = "Gahaglet/FemboygramAndroid";',
        "GitHubUpdater repo",
    )
    text = replace_once(
        text,
        'private static final String PREFS = "exteraless_updater";',
        'private static final String PREFS = "femboygram_updater";',
        "GitHubUpdater prefs",
    )
    text = text.replace('.header("User-Agent", "exteraless")', '.header("User-Agent", "Femboygram")')
    write(updater, text)


def patch_resource_packages(root: Path) -> None:
    xml = root / "TMessagesProj" / "src" / "main" / "res" / "xml"
    for name in ("auth.xml", "auth_menu.xml", "shortcuts.xml", "sync_contacts.xml"):
        path = xml / name
        text = read(path)
        if "com.exteraless.app" not in text:
            fail(f"{name}: expected the old package name")
        write(path, text.replace("com.exteraless.app", PACKAGE_ID))

    contacts = xml / "contacts.xml"
    text = read(contacts)
    if "vnd.com.exteraless.app" not in text:
        fail("contacts.xml: expected the old mime type")
    write(contacts, text.replace("vnd.com.exteraless.app", f"vnd.{PACKAGE_ID}"))


def patch_misc_branding(root: Path) -> None:
    java = root / "TMessagesProj" / "src" / "main" / "java"

    client = java / "app" / "exteraless" / "ai" / "network" / "Client.java"
    text = read(client)
    text = replace_once(
        text,
        '.addHeader("HTTP-Referer", "https://github.com/exteraless/exteraless")',
        f'.addHeader("HTTP-Referer", "{SOURCE_URL}")',
        "AI client referer",
    )
    text = replace_once(
        text,
        '.addHeader("X-Title", "exteraless")',
        '.addHeader("X-Title", "Femboygram")',
        "AI client title",
    )
    write(client, text)

    crash = java / "app" / "exteraless" / "crash" / "CrashReportDialog.java"
    patch_file(crash, '"exteraless crash"', '"Femboygram crash"', "crash clipboard label")

    lyrics = java / "app" / "exteraless" / "player" / "OnlineLyrics.java"
    text = read(lyrics)
    old = (
        'return "exteraless/" + BuildVars.BUILD_VERSION_STRING + '
        '" (https://github.com/exteraless/exteraless)";'
    )
    new = f'return "Femboygram/" + BuildVars.BUILD_VERSION_STRING + " ({SOURCE_URL})";'
    write(lyrics, replace_once(text, old, new, "lyrics user agent"))


def patch_cloud_entry_points(root: Path) -> None:
    java = root / "TMessagesProj" / "src" / "main" / "java"
    settings = java / "tw" / "nekomimi" / "nekogram" / "settings" / "NekoSettingsActivity.java"
    text = read(settings)
    text = replace_once(
        text,
        "        menu.addItem(MENU_SEARCH, R.drawable.outline_header_search, resourcesProvider);\n"
        "        menu.addItem(MENU_SYNC, R.drawable.cloud_sync, resourcesProvider);",
        "        menu.addItem(MENU_SEARCH, R.drawable.outline_header_search, resourcesProvider);",
        "NekoSettings cloud button",
    )
    text = replace_once(
        text,
        "                } else if (id == MENU_SYNC) {\n"
        "                    presentFragment(new app.exteraless.settings.OpenExteraCloudActivity());\n"
        "                }",
        "                }",
        "NekoSettings cloud branch",
    )
    write(settings, text)


def verify_package(root: Path) -> None:
    properties = read(root / "gradle.properties")
    if f"APP_PACKAGE={PACKAGE_ID}" not in properties:
        fail("final check: APP_PACKAGE was not rewritten")
    manifest = read(root / "TMessagesProj" / "src" / "main" / "AndroidManifest.xml")
    if "org.telegram.messenger.FemboygramIcon" not in manifest:
        fail("final check: Femboygram launcher alias missing")
    if "org.telegram.messenger.ExteralessIcon" in manifest:
        fail("final check: inherited launcher alias still present")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Path to the exteraless checkout")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    if not (root / "TMessagesProj" / "build.gradle").is_file():
        fail(f"{root} does not look like an exteraless checkout")

    copied = copy_overlay_tree(root)
    patch_gradle(root)
    patch_google_services(root)
    patch_manifest(root)
    changed = patch_strings(root)
    add_credits_strings(root)
    patch_launcher_icons(root)
    patch_app_icons(root)
    patch_about_header(root)
    patch_links(root)
    patch_resource_packages(root)
    patch_misc_branding(root)
    patch_updater(root)
    patch_cloud_entry_points(root)
    verify_package(root)

    print(f"Overlay applied to {root}")
    print(f"  copied files: {copied}")
    print(f"  branded string values: {changed}")
    print(f"  package: {PACKAGE_ID}, version: {VERSION_NAME} ({VERSION_CODE})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
