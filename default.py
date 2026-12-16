# -*- coding: utf-8 -*-
"""Magenta TV — odtwarzanie kanałów i generowanie pliku .m3u.

Wtyczka działa w dwóch trybach:
  * plugin wideo (xbmc.python.pluginsource): lista kanałów Magenta TV
    Polska pobierana z wbudowanej usługi (silnik Ultimate Backend, port 7777),
    klik kanału = odtwarzanie przez inputstream.adaptive;
  * skrypt (xbmc.python.script): generowanie pliku Magenta.m3u oraz
    zapisywanie danych logowania do wbudowanej usługi.

Wtyczka NIE zmienia żadnych ustawień PVR. Dane logowania Magenta są
przechowywane wyłącznie w ustawieniach Kodi (wtyczki Magenta TV) i nigdy nie trafiają do logów ani plików wtyczki.
"""

import base64
import json
import os
import re
import socket
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

ADDON = xbmcaddon.Addon()
ADDON_NAME = "Magenta TV"
PROVIDER = "magentaeu_pl"

VARIANT_PATHS = {
    0: "/api/providers/magentaeu_pl/m3u",
    1: "/api/providers/magentaeu_pl/m3u/noproxy",
    2: "/api/providers/magentaeu_pl/m3u/clientdrm",
}

AUTH_ERROR_PL = (
    "Magenta odrzuca dane logowania (błąd 401).\n\n"
    "Popraw login i hasło w ustawieniach wtyczki Magenta TV "
    "(kategoria „Logowanie Magenta”), zatwierdź OK, zrestartuj Kodi "
    "i spróbuj ponownie. Bez poprawnego logowania kanały się nie odtworzą."
)


def log(message, level=xbmc.LOGINFO):
    xbmc.log("[Magenta TV] {0}".format(message), level)


def notify(message, icon=xbmcgui.NOTIFICATION_INFO, time_ms=6000):
    xbmcgui.Dialog().notification(ADDON_NAME, message, icon, time_ms)


def show_error(message):
    log(message.replace("\n", " "), xbmc.LOGERROR)
    xbmcgui.Dialog().ok(ADDON_NAME, message)


def backend_url():
    return (ADDON.getSetting("backend_url") or "").strip().rstrip("/") or (
        "http://127.0.0.1:7777"
    )


def setting_int(setting_id, default):
    """Bezpieczny odczyt liczby z ustawień (stary format settings.xml
    przechowuje wszystko jako tekst; getSettingInt rzuca TypeError
    dla typów select/slider)."""
    try:
        return int(float(ADDON.getSetting(setting_id)))
    except (TypeError, ValueError):
        return default


def http_get(url, timeout):
    """GET; zwraca (tekst, nagłówki). Rzuca HTTPError/URLError/timeout."""
    request = urllib.request.Request(
        url, headers={"User-Agent": "Kodi script.magenta.m3u"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
        headers = response.headers
    return raw.decode("utf-8", errors="replace"), headers


def describe_http_error(err, backend):
    if err.code in (401, 403):
        return AUTH_ERROR_PL
    if err.code == 503:
        return (
            "Wbudowana usługa zwróciła błąd 503.\n\n"
            "Najczęściej oznacza to brak konfiguracji usługi albo błędne "
            "dane logowania Magenta. Sprawdź ustawienia wtyczki Magenta TV "
            "(kategoria „Logowanie Magenta”)."
        )
    if err.code == 404:
        return (
            "Wbudowana usługa zwróciła błąd 404.\n\n"
            "Provider Magenta TV Poland nie jest włączony. Zapisz dane logowania w ustawieniach wtyczki "
            "Magenta TV (włącza to providera) i zrestartuj Kodi."
        )
    return (
        "Wbudowana usługa zwróciła błąd HTTP {0}.\n\n"
        "Sprawdź log Kodi i ustawienia wtyczki Magenta TV.".format(err.code)
    )


def describe_conn_error(err, backend, timeout):
    reason = getattr(err, "reason", err)
    if isinstance(reason, (socket.timeout, TimeoutError)) or "timed out" in str(
        reason
    ).lower():
        return (
            "Przekroczono limit czasu ({0} s).\n\n"
            "Tak długo trwa to zwykle przy błędnych danych logowania "
            "Magenta (błąd 401). Popraw login i hasło w ustawieniach "
            "wtyczki Magenta TV i spróbuj ponownie.".format(timeout)
        )
    return (
        "Nie udało się połączyć z wbudowaną usługą pod adresem:\n{0}\n\n"
        "Sprawdź, czy wbudowana usługa działa (port 7777; jeśli port zajmuje stara wtyczka Ultimate Backend, odinstaluj ją) "
        "i czy adres w ustawieniach wtyczki jest poprawny.\n\n"
        "Szczegóły: {1}".format(backend, reason)
    )


# ------------------------------------------------- lista kanałów ze strony
# Kolejność, numery i podział Darmowe/Wszystkie pochodzą z pliku
# resources/kanaly.json (spisane z magentatv.pl/epg). „Darmowe” to kanały
# z filtra „Wykupione” na stronie. Nie polegamy na API pakietu
# (/user/account zwraca 401 „Device is not registered”).

# Znane różnice nazw: nazwa z backendu -> nazwa ze strony
# (obie po normalizacji normalize_name()).
NAME_ALIASES = {
    "tvp3warszawa": "tvpwarszawa",
    "tvp3": "tvpwarszawa",
    "zoomtv": "zoomtv",
    "cnn": "cnn",
}

_SITE_CHANNELS = None


def normalize_name(name):
    """Normalizacja nazwy kanału do dopasowania: małe litery, bez
    znaków diakrytycznych, spacji i znaków specjalnych."""
    text = unicodedata.normalize("NFKD", (name or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("ł", "l")
    return re.sub(r"[^a-z0-9]", "", text)


def load_site_channels():
    """Wczytuje resources/kanaly.json; zwraca listę wpisów
    {number, name, darmowe} w kolejności strony."""
    global _SITE_CHANNELS
    if _SITE_CHANNELS is not None:
        return _SITE_CHANNELS
    candidates = []
    try:
        addon_path = ADDON.getAddonInfo("path")
    except Exception:  # noqa: BLE001
        addon_path = ""
    if addon_path:
        candidates.append(os.path.join(addon_path, "resources", "kanaly.json"))
    candidates.append(
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "resources", "kanaly.json")
    )
    channels = []
    for path in candidates:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            channels = data.get("channels") or []
            if channels:
                break
        except (OSError, ValueError):
            continue
    if not channels:
        log("Nie udało się wczytać resources/kanaly.json", xbmc.LOGWARNING)
    _SITE_CHANNELS = channels
    return channels


def _site_candidates(backend_name):
    """Kandydaci nazwy ze strony dla nazwy z backendu (po normalizacji),
    jako lista poziomów: najpierw dokładne/aliasy, na końcu warianty
    jakości (HD/SD/UHD/4K) — strona rozróżnia np. „Telewizja Republika”
    i „Telewizja Republika HD”, więc obcinanie sufiksu to ostateczność."""
    norm = normalize_name(backend_name)
    exact = [norm]
    if norm in NAME_ALIASES:
        exact.append(NAME_ALIASES[norm])
    # TVP3 <miasto> w backendzie = TVP <miasto> na stronie
    if norm.startswith("tvp3") and len(norm) > 4:
        exact.append("tvp" + norm[4:])
    stripped = []
    for suffix in ("uhd", "hd", "sd", "4k"):
        if norm.endswith(suffix) and len(norm) > len(suffix):
            stripped.append(norm[: -len(suffix)])
    return [exact, stripped]


def order_channels(backend_channels):
    """Dopasowuje kanały backendu do listy ze strony i układa je
    w kolejności strony. Kanały backendu spoza listy strony dopisuje
    na końcu w kolejności backendu; kanały strony niedostępne
    w backendzie pomija. Dopisuje do kanałów pola _site_number,
    _site_name, _darmowe, _site_index."""
    site = load_site_channels()
    by_norm = {}
    for index, entry in enumerate(site):
        by_norm.setdefault(normalize_name(entry.get("name")), (index, entry))
    used = set()
    pending = list(backend_channels)
    # Dwa przebiegi: najpierw dokładne dopasowania wszystkich kanałów,
    # potem warianty z obciętym sufiksem jakości — żeby np. „TVP1 HD”
    # nie zajęło miejsca dokładnego „TVP1”.
    for level in (0, 1):
        still_pending = []
        for ch in pending:
            found = None
            for candidate in _site_candidates(ch.get("Name"))[level]:
                hit = by_norm.get(candidate)
                if hit and hit[0] not in used:
                    found = hit
                    break
            if found is None:
                still_pending.append(ch)
            else:
                index, entry = found
                used.add(index)
                ch["_site_number"] = entry.get("number")
                ch["_site_name"] = entry.get("name")
                ch["_darmowe"] = bool(entry.get("darmowe"))
                ch["_site_index"] = index
        pending = still_pending
    for ch in pending:
        ch["_site_number"] = None
        ch["_site_name"] = None
        ch["_darmowe"] = False
        ch["_site_index"] = None
    matched = [ch for ch in backend_channels if ch["_site_index"] is not None]
    matched.sort(key=lambda ch: ch["_site_index"])
    return matched + pending


def darmowe_channels(ordered_channels):
    return [ch for ch in ordered_channels if ch.get("_darmowe")]


# ---------------------------------------------------------------- logowanie

def save_credentials():
    """Zapisuje login/hasło do wbudowanej usługi tej wtyczki."""
    username = (ADDON.getSetting("magentaeu_pl_username") or ADDON.getSetting("magenta_username") or "").strip()
    password = (ADDON.getSetting("magentaeu_pl_password") or ADDON.getSetting("magenta_password") or "")
    if not username or not password:
        show_error(
            "Brak danych logowania.\n\n"
            "Wpisz najpierw login i hasło Magenta w ustawieniach wtyczki "
            "Magenta TV (kategoria „Logowanie Magenta”), a potem użyj "
            "zatwierdź OK."
        )
        return
    ADDON.setSetting("enable_magentaeu_pl", "true")
    ADDON.setSetting("magentaeu_pl_username", username)
    ADDON.setSetting("magentaeu_pl_password", password)
    log("Zapisano dane logowania do wbudowanej usługi (bez hasła w logu).")
    xbmcgui.Dialog().ok(
        ADDON_NAME,
        "Dane logowania zapisane do wbudowanej usługi Magenta TV.\n\n"
        "Zrestartuj teraz Kodi, żeby usługa zalogowała się "
        "nowymi danymi.",
    )


# ------------------------------------------------------------- generowanie m3u

def save_file(path, content):
    directory = os.path.dirname(path)
    if directory and not xbmcvfs.exists(directory):
        xbmcvfs.mkdirs(directory)
    handle = xbmcvfs.File(path, "w")
    try:
        if not handle.write(content.encode("utf-8")):
            raise IOError("xbmcvfs write failed")
    finally:
        handle.close()


def _parse_m3u_entries(content):
    entries = []
    entry = []
    for line in content.splitlines():
        if line.startswith("#EXTINF"):
            if entry:
                entries.append(entry)
            entry = [line]
        elif entry and line.strip():
            entry.append(line)
    if entry:
        entries.append(entry)
    return entries


def _entry_channel_id(entry):
    m = re.search(r'tvg-id="([^"]*)"', entry[0])
    return m.group(1) if m else None


def _entry_name(entry):
    m = re.search(r'tvg-name="([^"]*)"', entry[0])
    if m:
        return m.group(1)
    return entry[0].rsplit(",", 1)[-1] if "," in entry[0] else ""


def _normalize_m3u_entry(entry, ch):
    """Przebudowuje wpis M3U do formatu, który PVR IPTV Simple Client
    w Kodi 21 poprawnie odtwarza przez inputstream.adaptive:
    tvg-chno z numerem ze strony, manifest_type=mpd (URL kończy się
    ?client_drm=true, więc PVR nie rozpoznaje DASH po rozszerzeniu),
    bez atrybutów catchup (psują parsowanie niektórych wersji PVR)."""
    url = ""
    kodiprops = []
    for line in entry[1:]:
        if line.startswith("#KODIPROP:"):
            if "manifest_type" not in line:
                kodiprops.append(line)
        elif line.strip() and not line.startswith("#"):
            url = line.strip()
    if not any("inputstream=" in k for k in kodiprops):
        kodiprops.insert(0, "#KODIPROP:inputstream=inputstream.adaptive")
    is_hls = ".m3u8" in url
    kodiprops.insert(
        1,
        "#KODIPROP:inputstream.adaptive.manifest_type={0}".format(
            "hls" if is_hls else "mpd"
        ),
    )
    name = ch.get("_site_name") or ch.get("Name") or _entry_name(entry)
    number = ch.get("_site_number") or ch.get("ChannelNumber")
    logo = ch.get("LogoUrl") or ""
    attrs = 'tvg-id="{0}" tvg-name="{1}"'.format(ch.get("Id", ""), name)
    if number:
        attrs += ' tvg-chno="{0}" ch-number="{0}"'.format(number)
    if logo:
        attrs += ' tvg-logo="{0}"'.format(logo)
    attrs += ' group-title="Magenta TV"'
    lines = ["#EXTINF:-1 {0},{1}".format(attrs, name)]
    lines.extend(kodiprops)
    lines.append(url)
    return lines


def _synthesized_entry(ch, backend):
    """Wpis dla kanału obecnego na liście usługi, ale pominiętego przy
    generowaniu M3U przez backend (np. TVP1/TVP2/TVN). Pobiera
    konfigurację DRM z API manifestu tak jak odtwarzanie we wtyczce."""
    channel_id = str(ch.get("Id", ""))
    stream_url = "{0}/api/providers/{1}/channels/{2}/stream/index.mpd?client_drm=true".format(
        backend, PROVIDER, urllib.parse.quote(channel_id, safe="")
    )
    entry = ["#EXTINF:-1 ,", "#KODIPROP:inputstream=inputstream.adaptive", stream_url]
    try:
        manifest_api = "{0}/api/providers/{1}/channels/{2}/manifest".format(
            backend, PROVIDER, urllib.parse.quote(channel_id, safe="")
        )
        _text, headers = http_get(manifest_api, 60)
        encoded = headers.get("x-kodi-drm-configs") if headers else None
        if encoded:
            drm_configs = json.loads(base64.b64decode(encoded).decode("utf-8"))
            legacy = drm_legacy_value(drm_configs)
            if legacy:
                entry.insert(
                    2, "#KODIPROP:inputstream.adaptive.drm_legacy={0}".format(legacy)
                )
    except Exception as err:  # noqa: BLE001
        log(
            "Nie udało się pobrać DRM dla brakującego kanału {0}: {1}".format(
                ch.get("Name"), err
            ),
            xbmc.LOGWARNING,
        )
    return _normalize_m3u_entry(entry, ch)


def build_m3u(content, selected_channels, backend, darmowe_only=False):
    """Buduje listę M3U w kolejności strony z wpisów backendu,
    normalizuje format dla PVR i dokłada kanały pominięte przez
    backend. Przy pełnej liście wpisy spoza listy kanałów usługi
    dopisuje na końcu."""
    by_id = {}
    by_name = {}
    for ch in selected_channels:
        if ch.get("Id"):
            by_id[str(ch["Id"])] = ch
        for name in (ch.get("Name"), ch.get("_site_name")):
            if name:
                by_name.setdefault(normalize_name(name), ch)
    found = {}
    leftovers = []
    for entry in _parse_m3u_entries(content):
        ch = None
        cid = _entry_channel_id(entry)
        if cid and cid in by_id:
            ch = by_id[cid]
        if ch is None:
            ch = by_name.get(normalize_name(_entry_name(entry)))
        if ch is not None and str(ch.get("Id")) not in found:
            found[str(ch.get("Id"))] = _normalize_m3u_entry(entry, ch)
        elif not darmowe_only:
            leftovers.append(entry)
    out = [
        '#EXTM3U x-tvg-url="{0}/api/providers/{1}/epg"'.format(backend, PROVIDER)
    ]
    missing = 0
    for ch in selected_channels:
        lines = found.get(str(ch.get("Id")))
        if lines is None:
            missing += 1
            lines = _synthesized_entry(ch, backend)
        out.extend(lines)
    if missing:
        log(
            "Dołożono {0} kanałów pominiętych przez backend przy generowaniu M3U".format(
                missing
            )
        )
    for entry in leftovers:
        out.extend(entry)
    return "\n".join(out) + "\n"


def build_plugin_m3u(selected_channels, backend):
    """Lista M3U z wpisami plugin:// — PVR IPTV Simple Client rozwiązuje
    je przez tę wtyczkę, która przy każdym włączeniu kanału pobiera
    świeżą konfigurację DRM (dokładnie jak odtwarzanie we wtyczce).
    Wpisy z drm_legacy wpisanym na stałe przy generowaniu kończyły się
    w PVR błędem licencji HTTP 422, bo token licencji z chwili
    generowania nie był akceptowany przy późniejszym odtwarzaniu.
    Generowanie nie wymaga pobierania DRM dla każdego kanału, więc
    jest szybkie (jedno zapytanie o listę kanałów)."""
    out = [
        '#EXTM3U x-tvg-url="{0}/api/providers/{1}/epg"'.format(backend, PROVIDER)
    ]
    for ch in selected_channels:
        name = ch.get("_site_name") or ch.get("Name") or ""
        number = ch.get("_site_number") or ch.get("ChannelNumber")
        logo = ch.get("LogoUrl") or ""
        attrs = 'tvg-id="{0}" tvg-name="{1}"'.format(ch.get("Id", ""), name)
        if number:
            attrs += ' tvg-chno="{0}" ch-number="{0}"'.format(number)
        if logo:
            attrs += ' tvg-logo="{0}"'.format(logo)
        attrs += ' group-title="Magenta TV"'
        url = "plugin://script.magenta.m3u/?" + urllib.parse.urlencode(
            {"action": "play", "id": ch.get("Id", ""), "name": name}
        )
        out.append("#EXTINF:-1 {0},{1}".format(attrs, name))
        out.append(url)
    return "\n".join(out) + "\n"


def generate_m3u(darmowe_only=False):
    output_path = (ADDON.getSetting("output_path") or "").strip() or (
        "/storage/emulated/0/Download/Magenta.m3u"
    )
    if darmowe_only:
        directory = os.path.dirname(output_path)
        output_path = os.path.join(directory, "Magenta-darmowe.m3u") if directory else "Magenta-darmowe.m3u"
    backend = backend_url()
    timeout = setting_int("timeout", 300) or 300
    # Domyślnie wpisy plugin:// (PVR rozwiązuje je przez wtyczkę ze
    # świeżym DRM przy każdym włączeniu; generowanie jest szybkie).
    # Wariant bezpośredni (drm_legacy wpisany w plik) zostaje w
    # ustawieniach jako opcja zapasowa.
    plugin_mode = setting_int("m3u_mode", 0) == 0
    if plugin_mode:
        progress = xbmcgui.DialogProgressBG()
        progress.create(ADDON_NAME, "Pobieram listę kanałów z wbudowanej usługi…")
        try:
            ordered = fetch_channels(backend)
        except Exception as err:  # noqa: BLE001
            progress.close()
            show_error("Nie udało się pobrać listy kanałów: {0}".format(err))
            return
        selected = darmowe_channels(ordered) if darmowe_only else ordered
        if not selected:
            progress.close()
            show_error("Lista kanałów jest pusta.\n\n" + AUTH_ERROR_PL)
            return
        content = build_plugin_m3u(selected, backend)
        channels = content.count("#EXTINF")
        progress.update(90, ADDON_NAME, "Zapisuję plik {0}…".format(output_path))
        try:
            save_file(output_path, content)
        except Exception as err:  # noqa: BLE001
            progress.close()
            show_error(
                "Nie udało się zapisać pliku:\n{0}\n\nSzczegóły: {1}".format(
                    output_path, err
                )
            )
            return
        progress.close()
        log("Zapisano {0} kanałów (plugin://) do {1}".format(channels, output_path))
        notify(
            "Gotowe: {0} kanałów zapisano do {1}".format(channels, output_path),
            xbmcgui.NOTIFICATION_INFO,
            8000,
        )
        return
    # Wariant bezpośredni: clientdrm z konfiguracją DRM we wpisach.
    url = backend + VARIANT_PATHS[2]

    progress = xbmcgui.DialogProgressBG()
    progress.create(
        ADDON_NAME,
        "Pobieram listę kanałów z wbudowanej usługi…\n"
        "Może to potrwać kilka minut.",
    )
    try:
        log("Pobieram {0} (timeout {1}s)".format(url, timeout))
        content, headers = http_get(url, timeout)
    except urllib.error.HTTPError as err:
        progress.close()
        show_error(describe_http_error(err, backend))
        return
    except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as err:
        progress.close()
        show_error(describe_conn_error(err, backend, timeout))
        return

    channels = content.count("#EXTINF")
    if "#EXTM3U" not in content or channels == 0:
        progress.close()
        show_error(
            "Wbudowana usługa zwróciła pustą listę kanałów.\n\n" + AUTH_ERROR_PL
        )
        return

    # Kolejność jak na magentatv.pl/epg; Darmowe wg resources/kanaly.json.
    try:
        ordered = fetch_channels(backend)
    except Exception as err:  # noqa: BLE001
        progress.close()
        show_error("Nie udało się pobrać listy kanałów: {0}".format(err))
        return
    if ordered is not None:
        selected = darmowe_channels(ordered) if darmowe_only else ordered
        if darmowe_only and not selected:
            progress.close()
            show_error("Nie znaleziono kanałów Darmowe na liście usługi.")
            return
        content = build_m3u(content, selected, backend, darmowe_only=darmowe_only)
        channels = content.count("#EXTINF")
        if channels == 0:
            progress.close()
            show_error("Wygenerowana lista kanałów wyszła pusta.")
            return
    progress.update(90, ADDON_NAME, "Zapisuję plik {0}…".format(output_path))
    try:
        save_file(output_path, content)
    except Exception as err:  # noqa: BLE001
        progress.close()
        show_error(
            "Nie udało się zapisać pliku:\n{0}\n\n"
            "Sprawdź ścieżkę w ustawieniach wtyczki i uprawnienia "
            "Kodi do pamięci.\n\nSzczegóły: {1}".format(output_path, err)
        )
        return
    progress.close()
    log("Zapisano {0} kanałów do {1}".format(channels, output_path))
    notify(
        "Gotowe: {0} kanałów zapisano do {1}".format(channels, output_path),
        xbmcgui.NOTIFICATION_INFO,
        8000,
    )


# ------------------------------------------------------------------- plugin

def plugin_url(base, params):
    return base + "?" + urllib.parse.urlencode(params)


def add_item(handle, base, label, params, is_folder, playable=False, art=None):
    item = xbmcgui.ListItem(label=label)
    if art:
        item.setArt(art)
    if playable:
        item.setProperty("IsPlayable", "true")
    xbmcplugin.addDirectoryItem(
        handle, plugin_url(base, params), item, isFolder=is_folder
    )


def list_root(handle, base):
    add_item(handle, base, "Kanały Darmowe", {"action": "channels_darmowe"}, True)
    add_item(handle, base, "Kanały Wszystkie", {"action": "channels"}, True)
    add_item(handle, base, "Generuj plik M3U (Darmowe)", {"action": "generate_darmowe"}, False)
    add_item(handle, base, "Generuj plik M3U (Wszystkie)", {"action": "generate"}, False)
    add_item(
        handle, base, "Ustawienia (logowanie Magenta)", {"action": "settings"}, False
    )
    xbmcplugin.endOfDirectory(handle)


def fetch_channels(backend):
    """Lista kanałów z JSON API backendu, ułożona w kolejności
    magentatv.pl/epg (resources/kanaly.json); kanały spoza listy
    strony na końcu."""
    url = "{0}/api/providers/{1}/channels".format(backend, PROVIDER)
    text, _headers = http_get(url, 60)
    data = json.loads(text)
    return order_channels(data.get("channels") or [])


def list_channels(handle, base, darmowe_only=False):
    backend = backend_url()
    try:
        channels = fetch_channels(backend)
        if darmowe_only:
            channels = darmowe_channels(channels)
    except urllib.error.HTTPError as err:
        show_error(describe_http_error(err, backend))
        xbmcplugin.endOfDirectory(handle, succeeded=False)
        return
    except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as err:
        show_error(describe_conn_error(err, backend, 60))
        xbmcplugin.endOfDirectory(handle, succeeded=False)
        return
    except ValueError:
        show_error("Wbudowana usługa zwróciła nieprawidłową listę kanałów.")
        xbmcplugin.endOfDirectory(handle, succeeded=False)
        return

    if darmowe_only and not channels:
        show_error(
            "Nie znaleziono kanałów Darmowe na liście usługi.\n\n"
            "Pełna lista: „Kanały Wszystkie”."
        )
        xbmcplugin.endOfDirectory(handle, succeeded=False)
        return
    if not channels:
        show_error("Lista kanałów jest pusta.\n\n" + AUTH_ERROR_PL)
        xbmcplugin.endOfDirectory(handle, succeeded=False)
        return

    for ch in channels:
        name = ch.get("Name") or ch.get("Id") or "Kanał"
        number = ch.get("_site_number") or ch.get("ChannelNumber")
        label_name = ch.get("_site_name") or name
        label = "{0}. {1}".format(number, label_name) if number else label_name
        art = {}
        if ch.get("LogoUrl"):
            art = {"thumb": ch["LogoUrl"], "icon": ch["LogoUrl"]}
        add_item(
            handle,
            base,
            label,
            {"action": "play", "id": ch.get("Id", ""), "name": label_name},
            False,
            playable=True,
            art=art,
        )
    xbmcplugin.setContent(handle, "videos")
    xbmcplugin.endOfDirectory(handle)


def drm_legacy_value(drm_configs):
    """Buduje wartość inputstream.adaptive.drm_legacy tak jak backend
    w dyrektywach #KODIPROP pliku m3u (priorytet: ClearKey > Widevine
    > PlayReady). Zwraca None, gdy brak konfiguracji DRM."""
    if not isinstance(drm_configs, dict) or not drm_configs:
        return None
    for system in (
        "org.w3.clearkey",
        "com.widevine.alpha",
        "com.microsoft.playready",
    ):
        data = drm_configs.get(system)
        if not isinstance(data, dict):
            continue
        license_info = data.get("license") or {}
        parts = [system]
        if system == "org.w3.clearkey" and license_info.get("keyids"):
            keyids = license_info["keyids"]
            parts.append(
                ",".join("{0}:{1}".format(kid, key) for kid, key in keyids.items())
            )
        elif license_info.get("server_url"):
            parts.append(license_info["server_url"])
            headers = license_info.get("req_headers")
            if headers:
                if isinstance(headers, dict):
                    parts.append(urllib.parse.urlencode(headers))
                elif isinstance(headers, str) and headers.strip().startswith("{"):
                    try:
                        parts.append(
                            urllib.parse.urlencode(json.loads(headers))
                        )
                    except ValueError:
                        parts.append(headers)
                else:
                    parts.append(str(headers))
        else:
            continue
        return "|".join(parts)
    return None


def build_stream_item(channel_id, name):
    """Buduje ListItem strumienia kanału (jak dotychczasowe odtwarzanie
    we wtyczce). Zwraca (item, stream_url) albo (None, komunikat błędu)."""
    backend = backend_url()
    manifest_api = "{0}/api/providers/{1}/channels/{2}/manifest".format(
        backend, PROVIDER, urllib.parse.quote(str(channel_id), safe="")
    )
    try:
        text, headers = http_get(manifest_api, 60)
        info = json.loads(text)
    except urllib.error.HTTPError as err:
        return None, describe_http_error(err, backend)
    except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as err:
        return None, describe_conn_error(err, backend, 60)
    except ValueError:
        return None, "Wbudowana usługa zwróciła nieprawidłową odpowiedź o kanale."

    stream_url = info.get("manifest_url") or (
        "{0}/api/providers/{1}/channels/{2}/stream/index.mpd".format(
            backend, PROVIDER, urllib.parse.quote(str(channel_id), safe="")
        )
    )
    separator = "&" if "?" in stream_url else "?"
    stream_url = stream_url + separator + "client_drm=true"

    item = xbmcgui.ListItem(label=name or "Magenta TV", path=stream_url)
    item.setProperty("inputstream", "inputstream.adaptive")
    stream_format = (info.get("stream_format") or "").lower()
    item.setProperty(
        "inputstream.adaptive.manifest_type",
        "hls" if stream_format == "hls" else "mpd",
    )

    drm_configs = None
    encoded = headers.get("x-kodi-drm-configs") if headers else None
    if encoded:
        try:
            drm_configs = json.loads(base64.b64decode(encoded).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            drm_configs = None
    legacy = drm_legacy_value(drm_configs)
    if legacy:
        item.setProperty("inputstream.adaptive.drm_legacy", legacy)
    else:
        log(
            "Brak konfiguracji DRM dla kanału {0} — przy błędnym "
            "logowaniu (401) odtwarzanie się nie uda.".format(channel_id),
            xbmc.LOGWARNING,
        )
    return (item, stream_url), None


def play_channel(handle, channel_id, name):
    result, error = build_stream_item(channel_id, name)
    if error:
        show_error(error)
        xbmcplugin.setResolvedUrl(handle, False, xbmcgui.ListItem())
        return
    item, _stream_url = result
    xbmcplugin.setResolvedUrl(handle, True, item)


def run_plugin(argv):
    base = argv[0]
    handle = int(argv[1])
    params = {}
    if len(argv) > 2 and argv[2]:
        params = dict(urllib.parse.parse_qsl(argv[2].lstrip("?")))
    action = params.get("action", "")
    if action == "channels":
        list_channels(handle, base)
    elif action in ("channels_darmowe", "channels_package"):
        list_channels(handle, base, darmowe_only=True)
    elif action == "play":
        play_channel(handle, params.get("id", ""), params.get("name", ""))
    elif action == "generate":
        generate_m3u()
        xbmcplugin.endOfDirectory(handle, succeeded=False)
    elif action in ("generate_darmowe", "generate_package"):
        generate_m3u(darmowe_only=True)
        xbmcplugin.endOfDirectory(handle, succeeded=False)
    elif action == "settings":
        ADDON.openSettings()
        xbmcplugin.endOfDirectory(handle, succeeded=False)
    else:
        list_root(handle, base)


def quit_kodi():
    """Zapisuje dane logowania i dopiero potem wyłącza Kodi.

    Przycisk w ustawieniach ma option="close", więc Kodi zamyka okno
    ustawień i zapisuje wpisane wartości przed uruchomieniem tego skryptu.
    Tu dodatkowo wymuszamy zapis ustawień (setSetting tych samych wartości
    powoduje zapis settings.xml) i synchronizujemy pola zapasowe, a dopiero
    po krótkiej pauzie na zapis dyskowy wyłączamy Kodi.
    """
    xbmc.sleep(300)
    addon = xbmcaddon.Addon("script.magenta.m3u")
    username = (addon.getSetting("magentaeu_pl_username") or "").strip()
    password = addon.getSetting("magentaeu_pl_password") or ""
    if username:
        addon.setSetting("magentaeu_pl_username", username)
        addon.setSetting("magenta_username", username)
    if password:
        addon.setSetting("magentaeu_pl_password", password)
        addon.setSetting("magenta_password", password)
    addon.setSetting("enable_magentaeu_pl", "true")
    log("Zapisano dane logowania przed wyłączeniem Kodi (bez hasła w logu).")
    xbmc.sleep(300)
    xbmc.executebuiltin("Quit()")


def main():
    argv = sys.argv
    if len(argv) > 1 and argv[1] == "quit_kodi":
        quit_kodi()
    elif len(argv) > 1 and argv[1] == "save_credentials":
        save_credentials()
    elif len(argv) > 1 and argv[1] == "generate_m3u":
        generate_m3u()
    elif argv and argv[0].startswith("plugin://"):
        run_plugin(argv)
    else:
        # Uruchomienie jako skrypt z menu programów: generuj plik m3u.
        generate_m3u()


if __name__ == "__main__":
    main()
