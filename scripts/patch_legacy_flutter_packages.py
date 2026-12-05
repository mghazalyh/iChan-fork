"""Deterministic compatibility fixes for locked legacy Dart packages on Flutter 3.3.
Run after flutter pub get, before compiling. Never alters the Flutter SDK.
"""
import json
from pathlib import Path
from urllib.parse import urlparse, unquote
from urllib.request import url2pathname

config = Path(".dart_tool/package_config.json").resolve()
packages = {p["name"]: p for p in json.loads(config.read_text())["packages"]}

def root(name, version):
    uri = urlparse(packages[name]["rootUri"])
    path = Path(url2pathname(uri.path)) if uri.scheme == "file" else (config.parent / unquote(uri.path)).resolve()
    if path.name != name + "-" + version:
        raise RuntimeError(f"Unexpected {name} version: {path}")
    return path

def patch(name, version, relative, replacements):
    path = root(name, version) / relative
    text = path.read_text()
    for old, new in replacements:
        if old in text:
            text = text.replace(old, new)
        elif new not in text:
            raise RuntimeError(f"Missing expected patch in {path}: {old}")
    path.write_text(text)
    print("Patched", name, relative)

patch("pull_to_refresh", "1.6.2", "lib/src/smart_refresher.dart", [
    ("ancestorWidgetOfExactType(SmartRefresher)", "findAncestorWidgetOfExactType<SmartRefresher>()"),
    ("ancestorStateOfType(TypeMatcher<SmartRefresherState>())", "findAncestorStateOfType<SmartRefresherState>()"),
    ("inheritFromWidgetOfExactType(RefreshConfiguration)", "dependOnInheritedWidgetOfExactType<RefreshConfiguration>()"),
])
patch("pull_to_refresh", "1.6.2", "lib/src/internals/indicator_wrap.dart", [
    ("? refresher.controller.headerMode", "? (refresher.controller.headerMode as ValueNotifier<V>)"),
    (": refresher.controller.footerMode;", ": (refresher.controller.footerMode as ValueNotifier<V>);"),
])
patch("extended_image", "1.1.1", "lib/src/extended_image.dart", [
    ("MediaQuery.of(context, nullOk: true)", "MediaQuery.maybeOf(context)"),
])
patch("flutter_svg", "0.18.1", "lib/src/picture_provider.dart", [
    ("Localizations.localeOf(context, nullOk: true)", "Localizations.maybeLocaleOf(context)"),
])
patch("youtube_player_flutter", "7.0.0+7", "lib/src/player/youtube_player.dart", [
    ("overflow: Overflow.visible", "clipBehavior: Clip.none"),
])
patch("chewie", "0.9.10", "lib/src/chewie_player.dart", [
    ("resizeToAvoidBottomPadding: false", "resizeToAvoidBottomInset: false"),
    ("inheritFromWidgetOfExactType(_ChewieControllerProvider)", "dependOnInheritedWidgetOfExactType<_ChewieControllerProvider>()"),
])
patch("chewie_audio", "1.0.0+1", "lib/src/chewie_player.dart", [
    ("inheritFromWidgetOfExactType(_ChewieAudioControllerProvider)", "dependOnInheritedWidgetOfExactType<_ChewieAudioControllerProvider>()"),
])
# TypedData became restricted in Dart 2.18. Keep the Hash byte accessor contract
# and its actual implementation, without implementing the VM-only interface.
patch("cryptoutils", "0.4.0", "lib/hash.dart", [
    ("abstract class Hash implements TypedData {", "abstract class Hash {\n  ByteBuffer get buffer;\n  int get elementSizeInBytes;\n  int get lengthInBytes;\n  int get offsetInBytes;"),
])
# These old Pigeon methods are test-only, never used by production video playback.
# Fail explicitly if a caller attempts to use obsolete test mocks.
messages = root("video_player_platform_interface", "2.1.0") / "lib/messages.dart"
source = messages.read_text()
if "channel.setMockMessageHandler(" in source:
    source = source.replace("channel.setMockMessageHandler(", "_unsupportedLegacyTestMock(channel, ")
    source += "\nvoid _unsupportedLegacyTestMock(dynamic channel, dynamic handler) {\n  throw UnsupportedError('Legacy test mock requires a modern test messenger.');\n}\n"
    messages.write_text(source)
elif "_unsupportedLegacyTestMock" not in source:
    raise RuntimeError("Unexpected Pigeon test helper layout")
print("Patched video_player_platform_interface test-only helper")
