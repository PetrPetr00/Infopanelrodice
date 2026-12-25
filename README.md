# INFOPANEL pro rodiče – v1.36

LaskaKit ESPD-3.5" ESP32-S3, naležato 480×320.

Na tabuli je:
- hodiny, den a datum,
- počasí s max/min, teplota doma, svátek nebo narozeniny,
- odjezdy z A. Poledníka (ODIS),
- dolní pruh: srážky na 6 h, výstrahy ČHMÚ, ovzduší (smog), připomínky, zítřek, východ/západ slunce,
- meteoradar ČHMÚ s mapou (stejný zdroj jako MeteoPlaneRadar),
- vzkazy z mobilu.

## Ovládání na tabuli
| Ťuknutí | Co se stane |
|---|---|
| hodiny nebo počasí | radar na 40 s |
| **tramvaj** vpravo nahoře | odjezdy (po minutě se samy zavřou, „zpět“ vlevo dole) |
| v odjezdech na spoj | jízdní řád linky na celý den |
| na radaru | přiblížit na Ostravsko / zpět celá ČR |
| na radaru „zpět“ (vlevo dole) nebo na pruh | zavřít radar |
| v odjezdech na modrý nadpis | další odjezdy do budoucna (po 30 s se samo vrátí) |
| na zápas v dolním pruhu | nadcházející zápasy Vítkovic a Baníku |
| dole na pruh | další informace (na pranostiku = velkým písmem, pak „další“ / „zpět“) |
| vzkaz | přečteno (do mobilu přijde „Přečteno“) |
| podržet prst na fotce nebo na hodinách | galerie: ťuknutím vybrat fotky, pak „smazat vybrané“ |
| v noci | tabule se na 1 minutu rozsvítí |

Radar se sám ukáže každých 5 minut (20 s). Fotky jsou od v1.49 vypnuté; zapnou se příkazem `fotky zap` (vypnou `fotky vyp`) nebo na webu a pak se s radarem střídají. Když se blíží srážky, ukáže se radar 2× častěji. Interval jde změnit na webu.

## První nahrání (kabelem, Arduino IDE)
1. Ve Správci knihoven doinstalujte **PNGdec** (bitbank2) **přesně ve verzi 1.1.6** (novější 1.1.7 neukáže radar). Ostatní knihovny už jsou ze synovy tabule (TFT_eSPI se Setup303, U8g2_for_TFT_eSPI, ArduinoJson, WiFiManager).
2. Otevřete `Infopanel_rodice.ino`. Celý program je v `main.cpp`.
3. Nastavení desky je stejné jako u syna: ESP32S3 Dev Module, Flash 16MB, PSRAM OPI, **Partition Scheme „16M Flash (3MB APP/9.9MB FATFS)“**.
4. Po startu si tabule vytvoří Wi-Fi **Infopanel-nastaveni**. Připojte se k ní mobilem a vyberte svou síť.

## Wi-Fi rodičů (doma předem)
Otevřete web **http://infopanel.local** a v kartě **Wi-Fi sítě** přidejte síť rodičů (název a heslo).
Tabule si pamatuje až 8 sítí a připojí se k nejsilnější, kterou zná. U rodičů ji stačí zapojit do zásuvky.
Změna Wi-Fi přímo na tabuli: hned po zapnutí držte prst 2 s na displeji.

### Nouzově přímo na displeji (bez mobilu i počítače)
- Podržte prst asi 2 s na **tlačítku s tramvají** (kde je ikonka Wi-Fi). Když je tabule bez Wi-Fi, stačí ťuknout na červený pruh dole.
- Když tabule po zapnutí nenajde známou síť, ťukněte na **zadat na displeji**.
- Vyberte síť, napište heslo a zvolte **doma** nebo **na dovolené**.

## Upozornění na déšť
Do kanálu vzkazů přijde zpráva, když se blíží déšť, sníh nebo bouřka: za jak dlouho, od kterého města, jak dlouho a jak silně. Druhá přijde, když přestane.
Hlídá se místo, kde tabule právě je. V noci nechodí. Stav vypíše příkaz `dest`, vypnout jde na webu.

## Dovolená (cestovní režim)
Na webu přidejte síť z dovolené (třeba mamčin hotspot) a **odškrtněte „síť doma“**.
Když se k ní tabule připojí:
- sama zjistí polohu podle okolních Wi-Fi sítí (BeaconDB); když to nejde, zkusí to podle internetové adresy,
- ukáže počasí z toho místa a místo tramvají předpověď na 3 dny,
- radar zobrazí jen v ČR,
- polohu znovu ověřuje každých 30 min, takže hotspot může cestovat.

Kdyby se poloha trefila špatně, vyplňte u sítě GPS (např. `43.296, 17.017`).
Na dálku: `misto` řekne, kde tabule je (a zkusí polohu znovu), `misto 48.89, 16.68 Šakvice` nastaví polohu ručně (platí, dokud je tabule na té síti), `misto auto` vrátí automatiku.

## ntfy (aplikace v mobilu) – přihlaste se ke 2 kanálům
Názvy obou kanálů najdete na webu tabule. Obsahují kód desky, takže je nikdo neuhodne.
- **…-vzkazy**: co sem napíšete, ukáže se rodičům přes celou obrazovku.
  - Když zprávu začnete datem, uloží se jako **připomínka**, např. `24.12. 9:00 přijedeme na oběd` nebo `27.12. popelnice`.
  - Připomínka se ukáže v pruhu den předem od 15:00 a pak v daný den.
- **…-sprava**: tabule sem hlásí zapnutí, problémy (odjezdy, počasí nebo radar nejdou) a každý den v 9:00 „vše OK“.
  - Příkazy: `stav`, `restart`, `aktualizuj`, `radar`, `jas 50`, `nastaveni`, `nastav {"brDay":70}`, `pripominky`, `smaz pripominky`, `smaz vzkaz`, `vzkaz text`, `misto`, `fotka`, `fotky`, `smaz posledni` (jen naposledy poslaná fotka), `smaz fotky` (všechny poslané), `kalendar`, `dest`, `sport`, `zapasy` (nadcházející zápasy Vítkovic a Baníku), `tabulka`, `pranostika` (ukáže dnešní pranostiky na tabuli i v mobilu).
  - Příkazy starší než 10 minut se ignorují.

## Aktualizace
Repozitář **PetrPetr00/Infopanelrodice** (veřejný), v kořeni jsou `firmware.bin` a `firmware.json`.
Tabule se na novou verzi podívá 3 min po startu a pak každou hodinu, odkudkoli s internetem.
Když nová verze nenaběhne, do 2 minut se vrátí ke staré.
Na dálku jde aktualizace vynutit příkazem `aktualizuj`.

## Teplota doma
Měří čidlo přímo v čipu, a protože čip hřeje, je potřeba korekce (výchozí −25 °C).
Změřte teplotu teploměrem vedle tabule a korekci upravte na webu, nebo příkazem `nastav {"inOffset":-23.5}`.

## Zdroje dat
- ODIS: mpvnet.cz/odis/tab
- počasí, srážky po 15 min a ovzduší: Open-Meteo
- výstrahy ČHMÚ: meteoalarm.org
- radar: opendata.chmi.cz (kompozit maxz)
- pranostiky: česká Wikipedie (stránky jednotlivých dnů a měsíců, CC BY-SA 4.0)
- mapa a svátky: z projektu MeteoPlaneRadar (chiptron.cz, MIT)
