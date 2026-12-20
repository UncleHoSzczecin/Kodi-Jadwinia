# -*- coding: utf-8 -*-
"""Hedwig DVD - usluga w tle.

Co kilka sekund sprawdza, czy pojawila sie NOWA plyta DVD-Video
(katalog VIDEO_TS z VIDEO_TS.IFO na zamontowanym woluminie).
Po wykryciu nowej plyty:
- jesli wlaczono automatyczne odtwarzanie (domyslnie), każe Kodi ja zagrac,
- jesli nie, pyta uzytkownika (Odtworz / Pozniej) - ale tylko wtedy,
  gdy nic innego nie gra.
Nigdy nie przerywa trwajacego odtwarzania. Plyte, ktora juz obsluzylismy
(lub ktora wlasnie gra), zapamietujemy, zeby nie pytac w kolko; po
wyjeciu plyty zapominamy ja, wiec ponowne wlozenie zadziala znowu.
"""
import os

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib.dvddetect import find_discs, play_disc, log

ADDON = xbmcaddon.Addon()
ADDON_NAME = ADDON.getAddonInfo('name')
POLL_SECONDS = 5


def _string(string_id):
    return ADDON.getLocalizedString(string_id)


class HedwigDVDService(xbmc.Monitor):
    def __init__(self):
        super(HedwigDVDService, self).__init__()
        self.known = set()

    def run(self):
        log('Service started (poll every {} s)'.format(POLL_SECONDS))
        while not self.abortRequested():
            try:
                self.tick()
            except Exception as exc:
                log('Service error: {!r}'.format(exc), xbmc.LOGERROR)
            if self.waitForAbort(POLL_SECONDS):
                break
        log('Service stopped')

    def tick(self):
        addon = xbmcaddon.Addon()
        extra_path = addon.getSetting('custom_path') or ''
        discs = find_discs(extra_path)
        current = {disc['video_ts'] for disc in discs}
        # Zapomnij plyty, ktore zniknely (wyjete z napedu).
        self.known.intersection_update(current)

        player = xbmc.Player()
        for disc in discs:
            if disc['video_ts'] in self.known:
                continue
            if player.isPlaying():
                # Nie przeszkadzamy. Jesli gra wlasnie ta plyta (np.
                # uzytkownik wlaczyl ja recznie), zapamietaj ja jako
                # obsluzona; w przeciwnym razie poczekaj na kolejny cykl.
                playing_file = ''
                try:
                    playing_file = player.getPlayingFile() or ''
                except Exception:
                    playing_file = ''
                if playing_file and os.path.normpath(playing_file).startswith(
                        os.path.normpath(disc['root'])):
                    self.known.add(disc['video_ts'])
                    log('Disc already playing, marked as seen: {}'
                        .format(disc['video_ts']))
                else:
                    log('New disc {} but player is busy - waiting'
                        .format(disc['video_ts']))
                continue

            # Oznacz jako obsluzona PRZED akcja, zeby nie pytac/grac
            # w kolko co 5 sekund.
            self.known.add(disc['video_ts'])

            if addon.getSettingBool('autoplay'):
                log('New disc, auto-play: {}'.format(disc['video_ts']))
                play_disc(disc, player)
            else:
                dialog = xbmcgui.Dialog()
                yes = dialog.yesno(
                    ADDON_NAME,
                    _string(30201),
                    yeslabel=_string(30202),
                    nolabel=_string(30203))
                if yes:
                    log('New disc, user chose Play: {}'
                        .format(disc['video_ts']))
                    play_disc(disc, player)
                else:
                    log('New disc, user chose Later: {}'
                        .format(disc['video_ts']))


if __name__ == '__main__':
    HedwigDVDService().run()
