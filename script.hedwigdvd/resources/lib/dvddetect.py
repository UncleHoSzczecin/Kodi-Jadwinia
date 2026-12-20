# -*- coding: utf-8 -*-
"""Hedwig DVD - wspolna logika wykrywania plyt DVD-Video i odtwarzania.

Wykrywanie: skanujemy zamontowane woluminy (typowe korzenie Androida
/storage/, /mnt/media_rw/, /mnt/runtime/ oraz zrodla wideo z Kodi
Files.GetSources) w poszukiwaniu katalogu VIDEO_TS z plikiem VIDEO_TS.IFO.

Odtwarzanie: robi je samo Kodi (xbmc.Player) - najpierw probujemy zagrac
katalog VIDEO_TS, a jesli Kodi go nie przyjmie, plik VIDEO_TS.IFO.
Kodi uzywa wtedy wlasnej nawigacji DVD (menu plyty, jezyki, rozdzialy).
"""
import json
import os

import xbmc
import xbmcvfs

ADDON_ID = 'script.hedwigdvd'

# Korzenie, pod ktorymi Android montuje napedy USB (i ich podkatalogi).
SCAN_ROOTS = ('/storage/', '/mnt/media_rw/', '/mnt/runtime/')

# Schematy, ktorych nie skanujemy jako zrodel plyt (wtyczki, protokoly
# strumieniowe); dyski sieciowe pomijamy swiadomie, zeby cykliczne
# skanowanie uslugi nie obciazalo sieci.
SKIP_SCHEMES = ('plugin://', 'upnp://', 'smb://', 'nfs://', 'http://',
                'https://', 'ftp://', 'addons://', 'sources://')


def log(msg, level=xbmc.LOGINFO):
    xbmc.log('[{}] {}'.format(ADDON_ID, msg), level)


def _listdir(path):
    """Zwraca (katalogi, pliki) dla sciezki; najpierw VFS Kodiego."""
    try:
        dirs, files = xbmcvfs.listdir(path)
        return list(dirs), list(files)
    except Exception:
        pass
    try:
        entries = os.listdir(path)
        dirs = [e for e in entries
                if os.path.isdir(os.path.join(path, e))]
        files = [e for e in entries
                 if os.path.isfile(os.path.join(path, e))]
        return dirs, files
    except Exception:
        return [], []


def _join(base, name):
    if base.endswith(('/', '\\')):
        return base + name
    return base + '/' + name


def find_video_ts(base):
    """Jesli pod `base` jest katalog VIDEO_TS z VIDEO_TS.IFO, zwroc
    pelna sciezke katalogu VIDEO_TS; inaczej None."""
    dirs, _files = _listdir(base)
    for name in dirs:
        if name.upper() == 'VIDEO_TS':
            vt = _join(base, name)
            _subdirs, vfiles = _listdir(vt)
            for fname in vfiles:
                if fname.upper() == 'VIDEO_TS.IFO':
                    return vt
    return None


def _candidate_bases(extra_path=''):
    """Bazy do sprawdzenia: korzenie skanowania, ich podkatalogi
    (punkty montowania) oraz zrodla wideo z Kodi."""
    bases = []

    def add(path):
        if path and path not in bases:
            bases.append(path)

    for root in SCAN_ROOTS:
        add(root)
        subdirs, _ = _listdir(root)
        for sub in subdirs:
            subpath = _join(root, sub)
            add(subpath)
            # /mnt/runtime ma warstwy (default/read/write/<punkt>),
            # /storage i /mnt/media_rw zwykle tylko jedna.
            if 'runtime' in root:
                deeper, _ = _listdir(subpath)
                for deep in deeper:
                    add(_join(subpath, deep))

    for src in _jsonrpc_source_paths():
        add(src)

    if extra_path:
        add(extra_path)
        subdirs, _ = _listdir(extra_path)
        for sub in subdirs:
            add(_join(extra_path, sub))

    return bases


def _jsonrpc_source_paths():
    """Sciezki lokalnych zrodel wideo z Kodi (Files.GetSources)."""
    paths = []
    try:
        request = {'jsonrpc': '2.0', 'method': 'Files.GetSources',
                   'params': {'media': 'video'}, 'id': 1}
        raw = xbmc.executeJSONRPC(json.dumps(request))
        response = json.loads(raw)
        sources = (response.get('result') or {}).get('sources') or []
        for src in sources:
            path = src.get('file') or ''
            if not path:
                continue
            if path.lower().startswith(SKIP_SCHEMES):
                continue
            try:
                path = xbmcvfs.translatePath(path)
            except Exception:
                pass
            paths.append(path)
    except Exception as exc:
        log('Files.GetSources failed: {!r}'.format(exc), xbmc.LOGWARNING)
    return paths


def find_discs(extra_path=''):
    """Zwraca liste wykrytych plyt: dict(root, video_ts, label)."""
    discs = []
    seen = set()
    for base in _candidate_bases(extra_path):
        vt = find_video_ts(base)
        if not vt:
            continue
        key = os.path.normpath(vt)
        if key in seen:
            continue
        seen.add(key)
        root = os.path.dirname(key.rstrip('/')) or base
        label = os.path.basename(root) or 'DVD'
        discs.append({'root': root, 'video_ts': vt, 'label': label})
        log('Detected DVD-Video disc: {} (VIDEO_TS: {})'.format(root, vt))
    return discs


def _wait_for_playback(player, monitor, tries=20):
    for _ in range(tries):
        if player.isPlaying():
            return True
        if monitor.waitForAbort(0.1):
            return False
    return player.isPlaying()


def play_disc(disc, player=None):
    """Kaze Kodi zagrac plyte. Zwraca True, jesli odtwarzanie ruszylo.

    Proba 1: katalog VIDEO_TS. Proba 2: plik VIDEO_TS.IFO.
    Logujemy, ktora proba zadzialala.
    """
    player = player or xbmc.Player()
    if player.isPlaying():
        log('Player is busy - not starting playback of {}'
            .format(disc['video_ts']))
        return False

    monitor = xbmc.Monitor()
    video_ts = disc['video_ts']

    log('Play attempt 1: VIDEO_TS directory {}'.format(video_ts))
    try:
        player.play(video_ts)
    except Exception as exc:
        log('Play attempt 1 raised: {!r}'.format(exc), xbmc.LOGWARNING)
    if _wait_for_playback(player, monitor):
        log('Playback started from VIDEO_TS directory: {}'.format(video_ts))
        return True

    ifo = None
    _dirs, files = _listdir(video_ts)
    for fname in files:
        if fname.upper() == 'VIDEO_TS.IFO':
            ifo = _join(video_ts, fname)
            break
    if ifo:
        log('Play attempt 2: IFO file {}'.format(ifo))
        try:
            player.play(ifo)
        except Exception as exc:
            log('Play attempt 2 raised: {!r}'.format(exc), xbmc.LOGWARNING)
        if _wait_for_playback(player, monitor):
            log('Playback started from VIDEO_TS.IFO: {}'.format(ifo))
            return True

    log('Playback did not start for {}'.format(video_ts), xbmc.LOGWARNING)
    return False
