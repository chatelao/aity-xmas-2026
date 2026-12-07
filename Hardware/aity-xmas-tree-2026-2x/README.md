# AITY Weihnachtsbaum 2026 — 2× Variante

Doppelt so große Kopie (2× linear, ca. 139 × 199 mm) von [aity-xmas-tree-2026](../aity-xmas-tree-2026).

## Unterschiede zur 1×-Variante
- **Abmessungen:** `138,85 × 199,27 mm` (2× linear, 4× Fläche), zentriert auf A4 Hochformat.
- **LEDs (`xmas:LED_SK6812SMINI_3.7x3.5mm` / Symbol `xmas:SK6812SMINI`):** Auf **OPSCO `SK6812SMINI` (`SK6812SMINI-001`)** (`SMD-4P, 3,7 × 3,5 × 1,1 mm`, LCSC **`C7423118`**, JLCPCB Economic & Standard PCBA, Pinbelegung `1=DIN, 2=VDD, 3=DOUT, 4=GND`) angepasst — `12 mA/Kanal`, `4 kHz` PWM, `GRB`, `T0H = 200–400 ns`, 100 % kompatibel zur bestehenden 1×-Firmware ohne Code-Änderungen.
- **Strombudget:** Maximalstrom aller 60 LEDs bei 100 % Weiß ca. `2,16 A` (gegenüber ca. `1,2 A` bei 1×); mit Standard-Firmware-Helligkeit bzw. einem USB-Netzteil mit `≥ 2 A` betreiben.
- **Layout-Anpassungen (Stern & Artwork):** `D202` um `+0,32 mm` in Y auf exakt `4,00 mm` Mittenabstand zu `D207` verschoben; `F.Cu`- und `F.Mask`-Ausschnitte (`≥ 0,35 mm`) in Stern und Außenrand um alle LED-Pads angelegt (Deko-Kupfer potenzialfrei / `net 0`); 5 verwaiste `F.Cu`-Linien im Stern entfernt; `B.SilkS`-Tippfehler bei *employee* korrigiert.
- **Kugeln (`xmas:Kugel_2x`):** Grafik 2× skaliert, THT-Via/Pad entfernt (`board_only`).
- **Taster & Kondensatoren:** Unverändert (`SW_Push_1P1T_XKB_TS-1187A`, 10× `22 µF` `C201..C210` in `C_0603_1608Metric` auf `F.Cu` für einseitige JLCPCB Economic PCBA).
- **Routing-Vorbereitung:** Alte Leiterbahnen/Vias entfernt, bereit für Neu-Routing in **Adom Hydrogen**: `Power`-Netclass auf `0,8 mm` (`/GND` und `/xmas-60-leds/VDD` zugewiesen), `B.Cu` `/GND`-Copper-Pour-Zone und `U101` ESP32-C6 Antennen-Keepout-Zone angelegt (Hinweis: `TP104` auf `F.Cu` überdeckt wie bei 1× teilweise den Antennenbereich).

---

## License

Licensed under **Creative Commons Attribution-NonCommercial 4.0 International (CC-BY-NC-4.0)**. See [`LICENSE`](../../LICENSE) or <https://creativecommons.org/licenses/by-nc/4.0/>.
