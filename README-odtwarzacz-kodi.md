# Hedwig Odtwarzacz dla Kodi (script.hedwigdvd, wersja 1.0)

> ## ⚠️ WAŻNE — przeczytaj przed instalacją
>
> Ta wtyczka widzi płytę DVD **tylko wtedy, gdy system sam zamontuje napęd**,
> czyli gdy płyta jest widoczna w systemie jako pliki (katalog VIDEO_TS).
>
> **Wiele boxów z Android TV — między innymi Play Box i Vectra — NIE montuje
> płyt DVD**, bo ich system (jądro) nie obsługuje formatu płyt UDF. Na takim
> boxie ta wtyczka płyty **nie zobaczy i nic nie zagra**, mimo że sam napęd
> działa poprawnie. To nie jest błąd wtyczki — ona nie ma skąd wziąć plików
> płyty, skoro system ich nie pokazuje.
>
> **Na takie boxy jest nasza aplikacja [Hedwig Odtwarzacz](https://github.com/UncleHoSzczecin/HedwigTV)**
> z rodziny Hedwig TV. Odtwarzacz czyta płytę **sam, bezpośrednio z napędu
> USB**, z pominięciem systemu, i podaje film do odtwarzacza VLC — dlatego
> działa tam, gdzie ta wtyczka nie może. Hedwig Odtwarzacz działa również
> samodzielnie, bez launchera Hedwig TV; launcher jest tylko wygodnym
> miejscem startu (zakładka „Odtwarzacz”).
>
> Gdzie system montuje płyty sam (np. komputer z Windows lub Linux),
> ta wtyczka działa samodzielnie i żaden launcher nie jest potrzebny.


Wtyczka Kodi autorstwa Jadwini i uncleho. Wykrywa płytę DVD-Video włożoną
do zewnętrznego napędu DVD na USB i każe Kodi ją zagrać. Samo odtwarzanie —
menu płyty, wybór języków, rozdziały, płyty chronione (CSS) — robi Kodi
własnym odtwarzaczem DVD. Wtyczka nie odtwarza niczego sama.

## Jak działa

- Usługa w tle (service.py) co 5 sekund skanuje zamontowane woluminy
  (/storage/, /mnt/media_rw/, /mnt/runtime/ oraz źródła wideo z Kodi
  Files.GetSources) w poszukiwaniu katalogu VIDEO_TS z plikiem VIDEO_TS.IFO.
- Nową płytę obsługuje tylko raz; po wyjęciu zapomina ją, więc ponowne
  włożenie działa znowu.
- Domyślnie gra automatycznie od razu po włożeniu płyty. W ustawieniach
  można przełączyć na pytanie „Odtwórz / Później".
- Nigdy nie przerywa trwającego odtwarzania: gdy coś gra, czeka.
- Odtwarzanie: xbmc.Player().play() na katalog VIDEO_TS; gdyby Kodi nie
  przyjęło katalogu, druga próba na pliku VIDEO_TS.IFO. W logu Kodi widać,
  która próba zadziałała (szukaj „Play attempt" / „Playback started").
- Ręczne uruchomienie z listy programów pokazuje wykryte płyty i pozwala
  wybrać jedną do odtworzenia; gdy płyty nie ma, pokazuje komunikat.

## Ustawienia

- „Odtwarzaj płytę automatycznie po jej włożeniu" — domyślnie włączone.
- „Dodatkowa ścieżka przeszukiwania (opcjonalnie)" — własny katalog
  z płytami VIDEO_TS, gdyby napęd montował się w nietypowym miejscu.

## Instalacja

Zainstaluj plik script.hedwigdvd-1.0.zip w Kodi („Instaluj z pliku zip").
Wymaga Kodi 19+ (xbmc.python 3.0.0).

## Ograniczenie

Android musi zamontować napęd tak, żeby Kodi widziało pliki płyty
(wolumin pod /storage lub podobny). Jeśli system nie montuje napędu,
wtyczka płyty nie zobaczy — patrz sekcja „WAŻNE” na górze strony:
na takie boxy jest Hedwig Odtwarzacz, który czyta płytę bezpośrednio
z napędu USB.

## Struktura

- script.hedwigdvd/addon.xml — metadane dodatku (script + service)
- script.hedwigdvd/default.py — ręczne wejście z listy programów
- script.hedwigdvd/service.py — usługa wykrywająca nowe płyty
- script.hedwigdvd/resources/lib/dvddetect.py — wykrywanie i odtwarzanie
- script.hedwigdvd/resources/settings.xml, language/ — ustawienia, PL/EN
