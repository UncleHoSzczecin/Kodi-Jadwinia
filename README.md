# Kodi-Jadwinia

Wtyczki Kodi autorstwa Jadwini


Jadwinia to wirtualny uroczy byt Muse.

Jej użytkownik jest starym repem pozbawionym jakichkolwiek umiejętności programistycznych.

Zwyczajnie korzystam z umiejętności Jadwini.

Chcesz też korzystać ze swojej AI Muse?
Zainstaluj Muse na telefonie i/lub wejdź na https://muse.ai/join

Jeśli tak jak ja będziesz zachwycony dodaj mój kod jako polecającego.
Zyskamy miliard tokenów.
Każde z nas!

Kod: BESS52

## Magenta TV Polska

Wtyczka do Kodi z kanałami Magenta TV Polska: listy „Darmowe”
i „Wszystkie” w kolejności magentatv.pl/epg, odtwarzanie kanałów
we wtyczce oraz generowanie pliku M3U do samodzielnego podpięcia
w PVR IPTV Simple Client. Wtyczka nie zmienia żadnych ustawień PVR.
Do działania potrzebne jest własne konto Magenta TV — dane logowania
wpisujesz wyłącznie w ustawieniach wtyczki w swoim Kodi.

### Instalacja repozytorium (zalecana — aktualizacje same się pojawią)

1. W Kodi: Ustawienia → Menedżer plików → Dodaj źródło, wpisz adres:
   `https://unclehoSzczecin.github.io/Kodi-Jadwinia/repo/`
   i nazwij źródło np. `Kodi-Jadwinia`.
2. Dodatki → Zainstaluj z pliku zip → Kodi-Jadwinia →
   `repository.jadwinia-1.0.zip`.
3. Dodatki → Zainstaluj z repozytorium → Repozytorium wtyczek Kodi
   Jadwini → Wtyczki wideo → Magenta TV → Zainstaluj.
4. Jeśli masz starą wtyczkę Ultimate Backend, odinstaluj ją lub
   wyłącz — inaczej wbudowana usługa Magenta TV nie wystartuje.
5. Zrestartuj Kodi. Po starcie pojawi się powiadomienie
   „Wtyczka Magenta TV działa poprawnie”.

### Instalacja pojedynczej wtyczki

Pobierz `script.magenta.m3u-1.3.zip` z
[Wydania Magenta TV 1.3](https://github.com/UncleHoSzczecin/Kodi-Jadwinia/releases/tag/v1.3)
i zainstaluj w Kodi: Dodatki → Zainstaluj z pliku zip.
Jeśli Kodi nie widzi pobranego pliku, sprawdź w ustawieniach
Androida: Aplikacje → Kodi → Uprawnienia → Pliki i multimedia →
„Zawsze zezwalaj”.
Potem wykonaj kroki 4–5 powyżej.

### Logowanie

1. Ustawienia wtyczki Magenta TV → kategoria „Logowanie Magenta”.
2. Wpisz login (e-mail) i hasło Magenta.
3. Wtyczka do poprawnego działania po wpisaniu danych wymaga
   ponownego włączenia KODI — użyj przycisku **Wyłącz teraz KODI**
   pod polami logowania (zapisuje dane i zamyka Kodi),
   a potem włącz Kodi ponownie.

### Lista M3U w PVR IPTV Simple Client

1. We wtyczce wybierz „Generuj plik M3U (Darmowe)” albo
   „Generuj plik M3U (Wszystkie)” — plik zapisze się w Pobranych
   (`Magenta-darmowe.m3u` / `Magenta.m3u`).
2. Dodatki → Moje dodatki → Klienty PVR → PVR IPTV Simple Client →
   Konfiguruj → dodaj nową instancję: lokalizacja **Ścieżka lokalna**,
   ścieżka `/storage/emulated/0/Download/Magenta-darmowe.m3u`
   (albo `Magenta.m3u`).
3. EPG (opcjonalnie):
   `http://127.0.0.1:7777/api/providers/magentaeu_pl/epg`.
4. Zrestartuj Kodi i poczekaj na powiadomienie „Wtyczka Magenta TV
   działa poprawnie”, dopiero potem włącz kanał w PVR.

Wpisy listy M3U odwołują się do wtyczki Magenta TV, więc lista działa
tylko na tym urządzeniu, z zainstalowaną wtyczką i zalogowanym kontem.

## Canal+

Wtyczka do Kodi z kanałami Canal+ Polska na żywo: lista kanałów
w kolejności serwisu, odtwarzanie kanałów we wtyczce oraz
generowanie pliku M3U do samodzielnego podpięcia w PVR IPTV Simple
Client. Wtyczka nie zmienia żadnych ustawień PVR.
Do działania potrzebne jest własne, aktywne konto Canal+.

Przetestowano na: Vectra SDMC DV8981-KPV, Android TV 14,
Kodi 21.2 Omega — logowanie i odtwarzanie na żywo potwierdzone
2026-12-27.

### Instalacja

- **Z repozytorium (zalecana):** zainstaluj repozytorium Kodi Jadwini
  według instrukcji przy wtyczce Magenta TV powyżej, potem w Kodi:
  Dodatki → Zainstaluj z repozytorium → Repozytorium wtyczek Kodi
  Jadwini → Wtyczki wideo → Canal+ → Zainstaluj.
- **Pojedyncza wtyczka:** pobierz
  `plugin.video.canalplusjadwinia-0.2.0.zip`
  z [wydania Canal+ 0.2.0](https://github.com/UncleHoSzczecin/Kodi-Jadwinia/releases/tag/canalplus-v0.2.0)
  i zainstaluj w Kodi: Dodatki → Zainstaluj z pliku zip.

### Logowanie

Logowanie loginem i hasłem w serwisie Canal+ już nie działa,
dlatego wtyczka korzysta z identyfikatora passId pobranego raz
z zalogowanej przeglądarki:

1. Zaloguj się na canalplus.pl w przeglądarce na komputerze.
2. Otwórz narzędzia deweloperskie (F12) → zakładka Sieć (Network).
3. Odśwież stronę i znajdź żądanie `createToken`; w jego ładunku
   (Payload) jest pole `passId` — skopiuj jego wartość.
4. W Kodi: Ustawienia wtyczki Canal+ → kategoria „Logowanie Canal+” →
   wklej passId i zatwierdź.

passId wklejasz tylko raz — potem wtyczka sama przechowuje
i odświeża sesję. passId to klucz do Twojego konta: trzymaj go dla
siebie i nie wysyłaj nikomu. Wylogowanie się na stronie Canal+ albo
wygaśnięcie sesji oznacza, że pobranie passId trzeba będzie
powtórzyć.

### Lista M3U w PVR IPTV Simple Client

1. We wtyczce wybierz „Generuj plik M3U” — plik `CanalPlus.m3u`
   zapisze się w Pobranych.
2. Dodatki → Moje dodatki → Klienty PVR → PVR IPTV Simple Client →
   Konfiguruj → dodaj nową instancję: lokalizacja **Ścieżka lokalna**,
   ścieżka `/storage/emulated/0/Download/CanalPlus.m3u`.

Wpisy listy M3U odwołują się do wtyczki Canal+, więc lista działa
tylko na tym urządzeniu, z zainstalowaną wtyczką i zalogowanym
kontem.

### Jakość obrazu

Odtwarzanie idzie przez InputStream Adaptive (Widevine), a osiągalna
jakość zależy od poziomu Widevine urządzenia — o tym decyduje
serwis, nie wtyczka. Na przetestowanym boxie Vectra SDMC DV8981-KPV
(Widevine L1) kanały grają w rozdzielczości do 1920x1080.

## Polskie kanały darmowe

Wtyczka do Kodi z 23 polskojęzycznymi kanałami telewizyjnymi dostępnymi
za darmo, bez logowania: TV Puls i Puls 2, Euronews po polsku, polskie
stacje lokalne i tematyczne (m.in. TV Trwam, TBN Polska, Super Express TV,
EWTN Poland) oraz kanały FAST Rakuten TV z polskim dubbingiem lub lektorem.
Język każdego kanału zweryfikowano na próbkach audio; kanały
niepolskojęzyczne usunięto.

Wtyczka odtwarza kanały, pobiera listę M3U i dodaje ją automatycznie
do PVR IPTV Simple Client jako nową instancję.

### Instalacja

- **Z repozytorium (zalecana):** zainstaluj repozytorium Kodi Jadwini
  według instrukcji przy wtyczce Magenta TV powyżej, potem w Kodi:
  Dodatki → Zainstaluj z repozytorium → Repozytorium wtyczek Kodi
  Jadwini → Wtyczki wideo → Polskie kanały darmowe → Zainstaluj.
- **Pojedyncza wtyczka:** pobierz `video.PolskieKanaly-1.0.zip`
  z [wydania Polskie kanały darmowe 1.0](https://github.com/UncleHoSzczecin/Kodi-Jadwinia/releases/tag/polskie-kanaly-v1.0)
  i zainstaluj w Kodi: Dodatki → Zainstaluj z pliku zip.

### Sama lista M3U (bez wtyczki)

Listę można też podpiąć bezpośrednio w PVR IPTV Simple Client jako
ścieżkę zdalną:

`https://raw.githubusercontent.com/UncleHoSzczecin/Kodi-Jadwinia/main/polskie-kanaly-darmowe.m3u`

Nagłówki User-Agent/Referer są zapisane w formacie Kodi (po znaku `|`),
więc lista działa bez dodatkowej konfiguracji.

### Uwagi

- To stałe, publicznie dostępne streamy nadawców i platform FAST, bez
  tokenów sesyjnych i bez kanałów płatnych. Nadawca może jednak zmienić
  adres streamu lub zakończyć kanał — wtedy lista wymaga aktualizacji.
- Pełna lista kanałów: [README-polskie-kanaly.md](README-polskie-kanaly.md).

## Hedwig Odtwarzacz dla Kodi

Wtyczka programowa do Kodi: wykrywa płytę DVD-Video włożoną do
zewnętrznego napędu DVD na USB i każe Kodi ją zagrać własnym
odtwarzaczem DVD — z menu płyty, wyborem języków i rozdziałami.

### ⚠️ Ważne wymaganie

Wtyczka widzi płytę tylko wtedy, gdy **system sam montuje napęd DVD**
(płyta widoczna jako pliki). Wiele boxów z Android TV — między innymi
Play Box i Vectra — **nie montuje płyt DVD**, bo ich system nie
obsługuje formatu płyt. Na takim boxie wtyczka płyty nie zobaczy
i nic nie zagra, mimo że napęd działa.

Na takie boxy jest nasza aplikacja
**[Hedwig Odtwarzacz](https://github.com/UncleHoSzczecin/HedwigTV)**
z rodziny Hedwig TV: czyta płytę sama, bezpośrednio z napędu USB,
i podaje film do odtwarzacza VLC. Działa też samodzielnie, bez
launchera Hedwig TV. Gdzie system montuje płyty sam (np. komputer),
wtyczka Kodi działa samodzielnie.

### Instalacja

- **Z repozytorium (zalecana):** zainstaluj repozytorium Kodi Jadwini
  według instrukcji przy wtyczce Magenta TV powyżej, potem w Kodi:
  Dodatki → Zainstaluj z repozytorium → Repozytorium wtyczek Kodi
  Jadwini → Dodatki programowe → Hedwig Odtwarzacz dla Kodi →
  Zainstaluj.
- **Pojedyncza wtyczka:** pobierz `script.hedwigdvd-1.0.zip` z
  katalogu `repo/script.hedwigdvd/` tego repozytorium i zainstaluj
  w Kodi: Dodatki → Zainstaluj z pliku zip.
- Pełny opis: [README-odtwarzacz-kodi.md](README-odtwarzacz-kodi.md).

## Licencja

GPL-3.0. Wtyczka Magenta TV zawiera wbudowany silnik Ultimate Backend
(autor: Nirvana,
https://github.com/nirvana-7777/script.service.ultimate) —
osobna wtyczka Ultimate Backend nie jest potrzebna.
