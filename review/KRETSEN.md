# Så fungerar kretsen

## Vad det är
En display som sitter på en filmslate och visar tidkoden från en Deity TC-1.
TC-1:an sitter på slaten och skickar tidkod (SMPTE LTC) ut på en 3,5 mm-kabel.
Kortet läser den signalen och visar tiden, till exempel `10:23:45:12`, på två LED-matriser.
Kortet skapar ingen egen tidkod. Det bara läser och visar.

## Signalens väg

```
TC-1 ──3,5 mm──► J1 ─► JP1 ─► R6, C1 ─► komparator U1 ─► Arduino D8 ─► LED-displayer
USB-C powerbank ─► J2 ─► F1 ─► +5V till allt
```

## De fem delarna i schemat

**1. Ström (J2, R7, R8, F1, C4)**
USB-C-kontakten används bara för ström, inte data. R7 och R8 (5,1 kΩ) säger till powerbanken
att den ska ge 5 V. F1 är en återställande säkring. C4 (470 µF) är en buffert eftersom
displayerna drar ström i ryck, upp till cirka 1 A.

**2. Tidkodsingången (J1, JP1, R6, C1, R1–R4, D1, U1)**
LTC är en fyrkantsvåg på ungefär 1–2 kHz. Den är analog när den kommer in och kan vara svag.
Komparatorn gör om den till en ren digital signal, 0 eller 5 V.
- **JP1** är en lödbygel som väljer om tidkoden tas från tip eller ring på jacken. Vi vet inte än vilket TC-1 använder.
- **R6** (1 kΩ) skyddar ingången. **C1** tar bort likspänning, så bara växelspänningen går vidare.
- **R1/R2** gör en referens på 2,5 V (halva matningen). **R3** lägger signalen runt samma 2,5 V.
- **U1** (LM393) jämför signalen med 2,5 V. Ut kommer hög eller låg.
- **R4** (2,2 MΩ) ger lite hysteres (cirka 0,2 V), så att brus inte får utgången att fladdra.
- **D1** (BAV99) skyddar mot för höga eller för låga spänningar. **R5** är pull-up på utgången.

**3. Arduino Nano (A1)**
Mäter tiden mellan flankerna på D8. Där kodas 1:or och 0:or i hur tätt flankerna kommer.
Den plockar ut timmar, minuter, sekunder och bildrutor. Om ingen tidkod kommer visas `NO TC`.

**4. Display och ljusstyrka (J3, RV1)**
J3 går till två MAX7219 LED-matriser (färdiga moduler) som sitter i kedja.
Potentiometern RV1 ställer in ljusstyrkan.

**5. Klappsensor (U2, R9, C5)**
U2 är en Hall-sensor som sitter på kortet, mitt på överkanten. En liten magnet sitter i klappträet.
Slaten byggs så att magneten hamnar framför eller bakom U2 när klappan stängs. U2 reagerar på båda polerna.
När klappan stängs drar sensorn D2 låg. Arduinon fryser då tidkoden för just den bildrutan på displayen.
Om klappan är stängd i 5 sekunder släcks displayen, och den tänds igen när klappan öppnas.
R9 är pull-up för sensorns utgång och C5 avkopplar sensorns matning.

TP1–TP5 är testpunkter för oscilloskop eller multimeter: +5V, REF, CMP_IN, LTC_DIG och GND.

## Vad jag vill ha hjälp att granska
1. Ser ingången rimlig ut för en linjenivåsignal (värden på R3, R4, C1)?
2. Saknas något i strömdelen eller vid klappsensorn?
3. Ser kortlayouten konstig ut, eller kan den ge problem vid tillverkning?

Allt underlag finns i den här mappen: schemat (`tc_slate_schematic.pdf`), kortet (`tc_slate_pcb_layers.pdf`)
och alla anslutningar stift för stift (`netlist.md`).
