# -*- coding: utf-8 -*-
"""Hedwig DVD - reczne wejscie z listy programow Kodi.

Pokazuje wykryte plyty DVD-Video i pozwala wybrac jedna do odtworzenia.
Gdy plyty nie ma, pokazuje czytelny komunikat. Odtwarzaniem zajmuje sie
Kodi (menu plyty, jezyki, rozdzialy) - wtyczka tylko wskazuje plyte.
"""
import xbmc
import xbmcaddon
import xbmcgui

from resources.lib.dvddetect import find_discs, play_disc, log

ADDON = xbmcaddon.Addon()
ADDON_NAME = ADDON.getAddonInfo('name')
ADDON_ICON = ADDON.getAddonInfo('icon')


def _string(string_id):
    return ADDON.getLocalizedString(string_id)


def main():
    extra_path = ADDON.getSetting('custom_path') or ''
    discs = find_discs(extra_path)
    dialog = xbmcgui.Dialog()

    if not discs:
        dialog.ok(ADDON_NAME,
                  '{}\n{}'.format(_string(30204), _string(30205)))
        return

    labels = ['{}  ({})'.format(disc['label'], disc['root'])
              for disc in discs]
    if len(discs) == 1:
        chosen = 0
    else:
        chosen = dialog.select(_string(30206), labels)
        if chosen < 0:
            return

    player = xbmc.Player()
    if player.isPlaying():
        # Zasada jak w usludze: nie przerywamy trwajacego ogladania.
        dialog.notification(ADDON_NAME, _string(30207),
                            icon=ADDON_ICON, time=5000)
        log('Manual play skipped - player is busy')
        return

    log('Manual play: {}'.format(discs[chosen]['video_ts']))
    play_disc(discs[chosen], player)


if __name__ == '__main__':
    main()
