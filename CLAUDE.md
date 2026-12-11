# TC-slate-display – projektsammanfattning

## Mål
En display på en filmslate som visar SMPTE-tidkod (LTC) från en Deity TC-1 som sitter på slaten och är ansluten med kabel.
TC-1:an synkas trådlöst från en masterbox. Slaten genererar ingen egen tidkod. Den läser bara av och visar den.

## Status
- Fungerande koncept finns: Arduino Nano + komparatorsteg + 2 st MAX7219 LED-matriser.
- Firmware: `firmware/tc_display/` kompilerar (arduino-cli, `arduino:avr:nano:cpu=atmega328old`). Avkodaren ligger i `ltc_decoder.h` och testas på datorn med `firmware/test/ltc_test.cpp` (24/25/29,97DF/30 fps, jitter, ±10 % hastighet, brus). Inte testad på hårdvara.
- Kretskort v1: schemat finns (`hw/tc_slate.kicad_sch`), ERC 0 avvikelser, nätlistan kontrollerad mot `hw/design.py` (`hw/netlist.md`).
- Layout v1 (förslag): placerad och routad av Claude på användarens begäran (2026-12-09), eftersom KiCad är för komplext för användaren. Kortet är 95 × 55 mm, ett antaget mått. DRC: 0 fel, 0 oanslutna, 0 avvikelser mot schemat, bara silkscreen-varningar för J1 och A1 (förväntade). Granskningsunderlag i `review/`, för en vän som granskar.
- Beställningsfiler: `fab/` (Gerber-zip, BOM, CPL) från `python3 tools/make_jlc.py`, steg för steg i `fab/ORDERING.md`. LCSC-nummer finns i `design.LCSC`. Extended parts: F1 C883133, J2 C3151650 (GCT USB4125-GF-A, lågt lager) och U2 C2869057 (DRV5033FAQDBZR, cirka 6000 i lager), cirka 3 USD styck. R4 C26113 är "Preferred".
- Klappsensor tillagd 2026-12-10 på användarens begäran: Hall-sensor på J4 till D2. Ändrat 2026-12-11: sensorn sitter på kortet (U2 DRV5033, JLC monterar), mitt på överkanten. Slaten byggs så att kortet hamnar vid klappträet. Klappen fryser tidkoden, displayen släcks när klappan varit stängd i 5 s och tänds när den öppnas.
- Användaren tycker att kortets storlek inte spelar roll (de flesta storlekar passar i en slate), så 95 × 55 mm gäller.
- Nästa steg: användaren testar beställningsflödet hos JLC fram till betalning. Sedan granskning, och därefter en riktig beställning.
- atopile användes inte: CLI:t (0.15.x) är nedlagt och kräver inloggning för att välja komponenter (beslut 2026-12-09).

## Arbetsfördelning
- Claude Code: schema (genererat från `hw/design.py`), komponentval mot JLC/LCSC, nätlisteexport, DRC/ERC via `kicad-cli`, Gerber/BOM/CPL, firmware (`arduino-cli`).
- Användaren: mått och kontaktplacering från slaten, granskning (med hjälp av en vän), beställning.
- Placering och routning: användaren bad 2026-12-09 Claude göra dem (`hw/layout.py` och Freerouting). Ändra placeringen i layout.py, inte i KiCad, eftersom kortfilen genereras om.

## Regler för Claude Code i det här projektet
- Exportera nätlistan efter varje schemaändring och redovisa den stift för stift i en tabell. ERC räcker inte som kontroll.
- Kontrollera stiftnumrering mot datablad för varje IC, diod och kontakt (särskilt BAV99, LM393, USB-C och 3,5 mm-jacken).
- Välj JLC *basic parts* i första hand. Flagga alla *extended parts* med kostnad (cirka 3 USD per unik del).
- Använd footprint 0805 för passiva SMD-komponenter.
- Alla SMD-komponenter ska sitta på en sida (Economic PCBA monterar bara en sida).
- Hålmonterade delar löder användaren själv och ska inte tas med i JLC:s BOM.
- Arbeta i små steg och committa i git efter varje fungerande steg.
- Skriv ut osäkerheter. Gissa inte pinouts.

## Arbetsflöde för schemat
- `hw/design.py` är källan: delar, footprints, montering (JLC/hand/none) och nätlistan stift för stift.
- `python3 tools/gen_schematic.py` skriver `hw/tc_slate.kicad_sch`. Ändringar direkt i schemat skrivs över, så ändra i design.py.
- Kontroll efter varje ändring:
  `kicad-cli sch erc --severity-all -o build/erc.rpt hw/tc_slate.kicad_sch`
  `kicad-cli sch export netlist --format kicadsexpr -o build/tc_slate.net hw/tc_slate.kicad_sch`
  `python3 tools/check_netlist.py` (jämför mot design.py, skriver tabellen `hw/netlist.md`)
- kicad-cli: `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` (KiCad 10.0.8). `hw/sym-lib-table` och `hw/fp-lib-table` pekar på KiCads standardbibliotek.

## Arbetsflöde för kortet
KiCads Python: `PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3`
1. Schemat och nätlistan enligt ovan (`build/tc_slate.net` måste vara aktuell).
2. `$PY tools/gen_pcb.py`: bygger `hw/tc_slate.kicad_pcb` från design.py och layout.py (kontur, GND-plan på båda lagren, regler i `.kicad_pro`, nätklass Power 0,6 mm för VBUS/+5V/GND). Skriver över routningen.
3. `$PY tools/route_pcb.py`: Freerouting 2.6.0 (`~/.local/share/freerouting/freerouting-2.6.0.jar`, Java från `brew openjdk`), headless och med analys avstängd.
4. `kicad-cli pcb drc --severity-all --schematic-parity --refill-zones -o build/drc.rpt hw/tc_slate.kicad_pcb`
- Plan: SMD-pads ansluts helt till GND-planet, hålmonterade pads med termiska ekrar.

## Kretskort v1 – bärarkort

### Komponenter
| Ref | Del | Montering | Anmärkning |
|---|---|---|---|
| A1 | Arduino Nano | 2 st 1x15 hylslist, 15,24 mm isär | Modul, löstagbar |
| J3 | Stiftlist 1x5 till DISP1 | Hål | VCC, GND, DIN, CS, CLK |
| U1 | LM393, SOIC-8 | JLC | Dubbel komparator, B-delen oanvänd |
| R1, R2 | 10 kΩ | JLC | Referensdelare |
| R3 | 100 kΩ | JLC | Bias till CMP_IN |
| R4 | 2,2 MΩ | JLC | Hysteres (cirka 0,2 V). 10 MΩ om signalen är på mic-nivå |
| R5 | 10 kΩ | JLC | Pull-up på komparatorns utgång |
| R6 | 1 kΩ | JLC | Seriemotstånd på TC-ingången |
| R7, R8 | 5,1 kΩ | JLC | CC1 och CC2 till GND. Krävs för att en USB-C-källa ska ge ström |
| C1 | 1 µF keramisk X7R | JLC | Opolär, AC-koppling |
| C2 | 10 µF keramisk | JLC | REF-avkoppling |
| C3 | 100 nF | JLC | Avkoppling vid U1 pin 8 |
| C4 | 470 µF elektrolyt, ≥10 V | Hål | Buffert för displayerna |
| D1 | BAV99 | JLC | ESD-klamp på CMP_IN mot +5V och GND |
| F1 | PTC-säkring cirka 1,5 A | JLC eller hål | På VBUS |
| J1 | 3,5 mm TRS-jack | Hål | TC-ingång |
| JP1 | Lödbygel med 3 block | – | Väljer om J1 tip eller ring går till R6 |
| J2 | USB-C-honkontakt, bara ström | Hål eller JLC | Ingång för 5 V. Footprint GCT USB4125 6P (SMD + skärmben i hål) |
| RV1 | 10 kΩ linjär potentiometer | Hål | Ljusstyrka |
| U2 | DRV5033FAQDBZR, SOT-23 (C2869057) | JLC | Hall-switch för klappan, omnipolär (båda polerna), open drain, kontinuerlig (inte samplad, svarar inom 25 µs). Extended, cirka 3 USD |
| R9 | 10 kΩ | JLC | Pull-up på U2:s utgång |
| C5 | 100 nF | JLC | Avkoppling vid U2 VCC (databladet: minst 10 nF) |
| TP1–TP5 | Testpunkter | – | +5V, REF, CMP_IN, LTC_DIG, GND |
| – | 4 st M3-hål | – | Montering i slaten |

Externt: 2 st MAX7219 4-i-1 LED-matriser (FC-16, 32 mm, röda) i kedja, DISP1 DOUT → DISP2 DIN.

### Nätlista (avsedd)
- **VBUS**: J2 VBUS, F1 sida 1
- **+5V**: F1 sida 2, A1 5V, U1 pin 8, R1, R5, C3, C4+, D1 övre diod (katod), RV1 ytterben A, J3 VCC, TP1
- **GND**: J2 GND (A12, B12) och skärm SH (GCT-databladet: SHELL = GND), R7, R8, J1 sleeve, U1 pin 4, U1 pin 5, U1 pin 6, R2, C2, C3, C4−, D1 undre diod (anod), RV1 ytterben B, A1 GND (stift 4 och 29), J3 GND, TP5
- **CC1**: J2 CC1, R7
- **CC2**: J2 CC2, R8
- **TC_SEL**: JP1 mitt, R6 sida 1
- **J1_TIP**: J1 tip, JP1 block A
- **J1_RING**: J1 ring, JP1 block B
- **TC_SER**: R6 sida 2, C1 sida 1
- **REF**: R1/R2-mittpunkt, C2, U1 pin 2 (IN−), R3 sida 1, TP2
- **CMP_IN**: C1 sida 2, R3 sida 2, R4 sida 1, U1 pin 3 (IN+), D1 mittpunkt, TP3
- **LTC_DIG**: U1 pin 1 (OUT), R4 sida 2, R5 sida 2, A1 D8, TP4
- **DISP_DIN**: A1 D11, J3 DIN
- **DISP_CLK**: A1 D13, J3 CLK
- **DISP_CS**: A1 D10, J3 CS
- **BRIGHT**: RV1 mittben, A1 A0
- **CLAP**: U2 pin 2 (OUT), R9 sida 2, A1 D2 (pad 5, INT0). U2 pin 1 (VCC), R9 sida 1 och C5 på +5V; U2 pin 3 och C5 på GND
- U1 pin 7 (OUT B): ej ansluten

### Designbeslut
- D1 sitter efter C1, på noden med bias 2,5 V. Signalen ligger då mellan matningarna och klipps inte.
- Displayerna matas från +5V-planet, inte via Nanons USB-väg (de kan dra cirka 1 A).
- JP1 finns för att det är okänt om TC-1 lägger tidkoden på tip eller ring.
- Hela GND-plan på baksidan. Inga krav på impedansanpassning (LTC ligger på cirka 1–2 kHz).

## Firmware
- Arduino Nano (ATmega328P, 16 MHz). Clone-kort: processorinställning "ATmega328P (Old Bootloader)".
- Bibliotek: MD_MAX72XX, hårdvarutyp FC16_HW, 8 moduler (64x8 px).
- LTC-avkodning: Timer1 med input capture på D8 och prescaler 8 (0,5 µs per tick), flankväxling med ICES1.
  - Halv bit vid kortare än 680 ticks. Två halva i rad ger 1, en hel ger 0.
  - Brusgränser: under 300 eller över 1300 ticks nollställer avkodaren.
  - Sync word ligger i bits[8] = 0xFC och bits[9] = 0xBF (bit 0 = första mottagna biten).
- Displayen styrs via SPI, så den blockerar inga avbrott. Använd inte WS2812, eftersom den stänger av avbrott och förstör avkodningen.
- Visar "NO TC" om ingen giltig bildruta har kommit på 500 ms. Drop frame visas med ';'.
- Ljusstyrka: potentiometer på A0, 0–15.
- Klappa: D2 (INT0) med fallande flank = klappan stängs. Avbrottet sätter `ltcFreezeArmed`, och avkodaren kopierar nästa hela bildruta, vilket är bildrutan då klappen skedde (LTC-ruta N avslutas med sync i slutet av ruta N). Displayen visar den frysta tiden, stängs av (MAX7219 shutdown) efter 5 s stängd, och slås på när D2 varit hög i 50 ms. Utan sensor är D2 hög och displayen alltid på. Testas i `ltc_test.cpp`.

## Säkerhet och hantering
- Vid programmering: koppla in powerbanken på J2 innan USB kopplas till A1. Annars försöker A1 driva displayerna via USB.
- Kontrollera resistansen mellan +5V och GND innan första strömpåslaget.

## Kontrollerade stiftnummer (mot datablad)
- LM393, TI: 1 = 1OUT, 2 = 1IN−, 3 = 1IN+, 4 = GND, 5 = 2IN+, 6 = 2IN−, 7 = 2OUT, 8 = VCC. Ingångarna fungerar upp till VCC − 1,5 V. Utgången stämmer så länge en ingång (REF = 2,5 V) ligger inom det området.
- BAV99, onsemi BAV99LT1/D: 1 = anod, 2 = katod, 3 = mittpunkt. KiCads symbol har dolda stiftnamn som är omvända (1 "K", 2 "A"), men ritningen och padnumren stämmer.
- USB-C GCT USB4125: A5 = CC1, B5 = CC2, A9/B9 = VBUS, A12/B12 = GND.
- DRV5033, TI (SLIS152): SOT-23 1 = VCC, 2 = OUT, 3 = GND. KiCad-symbolen DRV5033FAxDBZ har samma nummer.
- 3,5 mm-jack Same Sky (CUI) SJ1-3523N: 1 = sleeve, 2 = tip, 3 = ring. Footprintens pads heter S/T/R.

## Osäkerheter
- Rotationen i CPL-filen är KiCads. JLC:s komponentmodeller kan vara roterade på annat sätt: kontrollera U1, D1 och J2 i JLC:s förhandsvisning.
- Nanons USB sticker ut cirka 1 mm över högerkanten, med avsikt för programmering.
- Footprints för J1 (SJ1-3523N), RV1 (Alps RK09K-typ, 9 mm), C4 (radiell 8 mm, 3,5 mm delning) och J2 (GCT USB4125) förutsätter de delarna. Köps andra delar måste footprinten bytas.
- Det är oklart om JLC Economic kan montera J2 (SMD-kontakt med skärmben i hål). Annars löder användaren den.
- Pinouten för Nano-footprinten (KiCad Module:Arduino_Nano) är inte kontrollerad mot ett datablad.
- Utnivån och stiftbeläggningen på TC-1:ans 3,5 mm-utgång är inte verifierade.
- Det är inte verifierat om 2,2 MΩ och LM393 finns som JLC basic parts just nu.
- Kolumnordningen på FC-16-modulerna är inte verifierad. Om texten blir spegelvänd eller hamnar i fel ordning: byt plats på modulerna.
- Läsbarheten i direkt solljus är inte testad.
- Klappsensorn är inte testad. U2 känner fält genom kapselns ovansida, alltså vinkelrätt mot kortet: magneten måste hamna framför eller bakom U2, inte ute vid kortkanten. Utlöser vid 3,5 mT typiskt, 6,8 mT som sämst. En 5 × 2 mm N52-magnet ger cirka 6 mT på 10 mm avstånd, så håll avståndet under cirka 8 mm. Fält genom kortet och plast påverkas inte.

## Framtid (v2)
- Integrera ATmega328P direkt på kortet. JLC levererar den utan bootloader, så lägg till en ICSP-kontakt med 6 stift och använd "Arduino as ISP".
- Flytta LED-matriserna och drivkretsarna (MAX7219 eller HT16K33) till framsidan av samma kort.
