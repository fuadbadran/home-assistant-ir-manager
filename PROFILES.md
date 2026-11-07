# IR model profile catalog

Pinned SmartIR commit: `3dca407e3c475b57c02c08b97ae521a4ef0bbf43`

A profile lists candidate models, not a guarantee for every firmware or indoor unit. Only source-original Daikin 1102 Cool/24/Auto was physically confirmed in the original setup. Converted/normalized profiles require on-site tests. O General uses Fujitsu-family candidates only; see BRANDS.md.

| Brand | File | Models | Availability |
|---|---|---|---|
| Daikin | 1100 | FTXS25CVMB, FTXS35CVMB, FTXS60BVMB, FVXS25BVMB | experimental |
| Daikin | 1101 | FTXS20LVMA, FTXS25LVMA, FTXS35LVMA, FTXS46LVMA, FTXS50LVMA, FTXS60LVMA, FTXS71LVMA, FTXS85LVMA, FTXS95LVMA, FVXS50FV1B, FTXL35J2V1B, FTXM25UVMA, FTXM35UVMA, FTXD25DVMA, FTXS35G2V1B, FTXM71UVMA, FTM09PV2S, FTXM35QVMA | Not offered: Duration cannot be encoded as Tuya uint16 |
| Daikin | 1102 | FTV20AXV14 | offline_validated |
| Daikin | 1103 | Unknown | experimental |
| Daikin | 1104 | TF25DVM | experimental |
| Daikin | 1105 | FTX12NMVJU | Not offered: Source appears to use Fahrenheit; Celsius mapping requires verification |
| Daikin | 1106 | ATX20KV1B, ATX25KV1B, ATX35KV1B | Not offered: Duration cannot be encoded as Tuya uint16 |
| Daikin | 1107 | FTX25JAV1NB | experimental |
| Daikin | 1108 | FTXG25EV1BS, FTXG35EV1BS, FTXG35EV1BW, FTXV25WVMA | experimental |
| Daikin | 1109 | BRC4C158 | Not offered: Duration cannot be encoded as Tuya uint16 |
| Daikin | 1110 | FTC15NV14, FTC20NV14, FTC25NV14, FTC35NV14 | experimental |
| Daikin | 1111 | FTE09NV25 | experimental |
| Daikin | 1112 | ATKC09TV2S, FTKQ12TV2S | experimental |
| Daikin | 1113 | FTXV35AV1B | experimental |
| Daikin | 1114 | FTXM35UVMZ | experimental |
| Daikin | 1115 | ftxb-c | experimental |
| Daikin | 1116 | FCQ100KAVEA | experimental |
| Daikin | 1117 | DTXF35TVMA, FTX18UVJU, FTX24UVJU | experimental |
| Daikin | 1118 | ARC452A21, FTXS09LVJU, FTXS12LVJU, FTXS15LVJU, FTXS18LVJU, FTXS24LVJU | Not offered: Duration cannot be encoded as Tuya uint16 |
| Daikin | 1119 | FTXS60FVMA | Not offered: Duration cannot be encoded as Tuya uint16 |
| Daikin | 4100 | FTXS25CVMB, FTXS35CVMB, FTXS60BVMB, FVXS25BVMB | Not offered: Not a Broadlink Base64 profile |
| Daikin | 5120 | ARC433B51 | experimental |
| Daikin | 5121 | FTKQ25SAVMV | experimental |
| Daikin | 5122 | FWT02GATNMV1, FWT03GATNMV1, FWT04GATNMV1, FWT05GATNMV1, FWT06GATNMV1 | experimental |
| Daikin | 5123 | ATXB25C2V1B, ATXB35C2V1B, ARC470A1 | Not offered: Duration cannot be encoded as Tuya uint16 |
| Daikin | 5124 | ATKC18TV2S | Not offered: Duration cannot be encoded as Tuya uint16 |
| Daikin | 5125 | ARC478A51 | Not offered: Duration cannot be encoded as Tuya uint16 |
| Daikin | 5126 | FTXF20D5V1B, FTXF25D5V1B, FTXF35D5V1B, FTXF42D5V1B | experimental |
| Daikin | 5127 | ATXB50CV1B, GS02 (Remote) | Not offered: No unambiguous swing-off variant |
| Samsung | 1400 | Unknown | Not offered: Missing or unsupported command payload |
| Samsung | 1401 | AR**HSF/JFS** | Not offered: Duration cannot be encoded as Tuya uint16 |
| Samsung | 1402 | AR**TSHGAWK | experimental |
| Samsung | 1403 | AR**TXHZ*** | experimental |
| Samsung | 1404 | AR**TSHZ**** | experimental |
| Samsung | 1405 | AR**TSHQBURN | Not offered: Duration cannot be encoded as Tuya uint16 |
| Samsung | 1406 | AQV12PWD | Not offered: Not a Broadlink Base64 profile |
| Samsung | 1407 | AR**NXWS*** | Not offered: Mode has no complete commands |
| Samsung | 1408 | AR18HSFSAWKNEU Ver.01 | experimental |
| Samsung | 1409 | AR12NXFPEWQN | Not offered: Duration cannot be encoded as Tuya uint16 |
| Samsung | 1410 | RG10A/BGEF (Remote) | Not offered: Duration cannot be encoded as Tuya uint16 |
| Samsung | 1411 | ARxxKSF | experimental |
| LG | 1060 | R09AWN, R24AWN, E09EK | experimental |
| LG | 1061 | Unknown | Not offered: Unsupported operating mode |
| LG | 1062 | P12RK, A06AWV | Not offered: Duration cannot be encoded as Tuya uint16 |
| LG | 1063 | P12EP1 | experimental |
| LG | 1064 | Unknown | experimental |
| LG | 1065 | LG080EC, LG100EC, LG150EC, LG200EC | experimental |
| LG | 1066 | LA090HYV, LA120HYV, LAN090HYV, LAN120HYV | experimental |
| LG | 1067 | W12TCM | experimental |
| LG | 1068 | AKB74295303 | Not offered: Unsupported operating mode |
| LG | 1069 | AKB74295304 | experimental |
| LG | 1070 | PC09SQ NSJ | experimental |
| LG | 4060 | G09LH | Not offered: Not a Broadlink Base64 profile |
| LG | 7062 | P12RK | Not offered: Not a Broadlink Base64 profile |
| LG | 7065 | LG080EC, LG100EC, LG150EC, LG200EC | Not offered: Not a Broadlink Base64 profile |
| Mitsubishi Electric | 1120 | MSZ-GL25VGD, MSZ-GL35VGD, MSZ-GL42VGD, MSZ-GL50VGD, MSZ-GL60VGD, MSZ-GL71VGD, MSZ-GL80VGD | Not offered: Duration cannot be encoded as Tuya uint16 |
| Mitsubishi Electric | 1121 | MSZ-GA25VA, MSZ-GA35VA | Not offered: No unambiguous swing-off variant |
| Mitsubishi Electric | 1122 | MSZ-AP50VGKD, MSZ-AP60VGKD | experimental |
| Mitsubishi Electric | 1123 | SRK25ZSX-SRC25ZSX | experimental |
| Mitsubishi Electric | 1124 | MSZ-SF25VE3, MSZ-SF35VE3, MSZ-SF42VE3, MSZ-SF50VE3, MSZ-AP15VGD, MSZ-AP20VG, MSZ-AP20VGD, MSZ-AP25VGD, MSZ-AP60VGD2, MSZ-AP60VGKD2, MSZ-AP71VGD2, MSZ-AP71VGKD2, MSZ-AP80VGD2, MSZ-AP80VGKD2 | Not offered: Duration cannot be encoded as Tuya uint16 |
| Mitsubishi Electric | 1125 | MLZ-KP25VF, MLZ-KP35VF, MLZ-KP50VF | experimental |
| Mitsubishi Electric | 1126 | MSX09-NV II, MSH-07RV, MSH-12RV, MS-24RV | experimental |
| Mitsubishi Electric | 1127 | MSZ-HJ25VA | experimental |
| Mitsubishi Electric | 1128 | MSZ-HJ25VA, MSZ-HJ35VA | Not offered: Duration cannot be encoded as Tuya uint16 |
| Mitsubishi Electric | 1129 | MSZ-GE22VA, MSZ-EF12NAW | Not offered: No unambiguous swing-off variant |
| Mitsubishi Electric | 1130 | MS-SGD18VC | experimental |
| Mitsubishi Electric | 1131 | PAR-FL32MA | experimental |
| Mitsubishi Electric | 1132 | MSC-A12YV | experimental |
| Mitsubishi Electric | 1133 | MSXY-FN10VE, MSXY-FN07VE, MSXY-FN13VE, MSXY-FN18VE | Not offered: Unsupported operating mode |
| Mitsubishi Electric | 1134 | MG-GN18VF, MS-GN18VF, MS-GN13VF | experimental |
| Mitsubishi Electric | 1135 | MSZ-GE60VAD, MSZ-GE71VAD, MSZ-GE80VAD | experimental |
| Mitsubishi Electric | 1136 | MSXY-FP10VG, MSXY-FP13VG, MSXY-FP18VG | experimental |
| Mitsubishi Electric | 1137 | MSZ-HR25VF, MSZ-HR35VF | Not offered: No unambiguous swing-off variant |
| Mitsubishi Electric | 1138 | Remote KM09D/166901 | experimental |
| Mitsubishi Electric | 1139 | MLZ-KP09NA2, MLZ-KP18NA2 | Not offered: Source appears to use Fahrenheit; Celsius mapping requires verification |
| Mitsubishi Electric | 5140 | MSC-A12WV | Not offered: No unambiguous swing-off variant |
| Mitsubishi Electric | 4124 | MSZ-SF25VE3, MSZ-SF35VE3, MSZ-SF42VE3, MSZ-SF50VE3, MSZ-AP20VG, MSZ-AP25VGD | Not offered: Not a Broadlink Base64 profile |
| Mitsubishi Electric | 4129 | DXK18Z1-S | Not offered: Not a Broadlink Base64 profile |
| Mitsubishi Electric | 7124 | MSZ-SF25VE3, MSZ-SF35VE3, MSZ-SF42VE3, MSZ-SF50VE3, MSZ-AP20VG, MSZ-AP25VGD | Not offered: Not a Broadlink Base64 profile |
| Mitsubishi Electric | 1141 | MSZ-AP25VDG2, MSZ-AP25VDKG2, MSZ-AP35VDG2, MSZ-AP35VDKG2, MSZ-AP42VDG2, MSZ-AP42VDKG2, MSZ-AP50VDG2, MSZ-AP50VDKG2 | Not offered: No unambiguous swing-off variant |
| Mitsubishi Electric | 1142 | MSY-GE13VA, MSY-GE15VA, MSY-GE15VE | Not offered: No unambiguous swing-off variant |
| Mitsubishi Electric | 1143 | MSZ-FH Remote SG15C | Not offered: No unambiguous swing-off variant |
| Mitsubishi Heavy | 1680 | SRK25ZJ-S1, SRK13CRV-S1 | experimental |
| Mitsubishi Heavy | 1681 | SRK71ZK-S | experimental |
| Mitsubishi Heavy | 1682 | SRKM25H, SRK40HBE, RKS502A502, RKS502A503 | experimental |
| Mitsubishi Heavy | 1683 | DXK12ZMA-S | experimental |
| Mitsubishi Heavy | 1684 | DXK24ZRA | Not offered: Duration cannot be encoded as Tuya uint16 |
| Mitsubishi Heavy | 1685 | SRK50ZS-S, SRK-2824T | experimental |
| Mitsubishi Heavy | 1686 | SRK20ZSA-W, SRK25ZSA-W, SRK35ZSA-W, SRK50ZSA-W | experimental |
| Mitsubishi Heavy | 1687 | SRK35ZJX-S, SRK20ZJX-S | experimental |
| Mitsubishi Heavy | 1688 | SRK25ZSP-W, SRK35ZSP-W, SRK45ZSP-W | experimental |
| Mitsubishi Heavy | 1689 | DXK12ZSA-W | Not offered: Only base64 data is allowed |
| Mitsubishi Heavy | 1690 | FDUM VF2 | experimental |
| Mitsubishi Heavy | 1691 | SRK71ZRA-W | Not offered: No unambiguous swing-off variant |
| Mitsubishi Heavy | 1692 | DXK12Z3-S, DXK09Z5-S, DXK15Z5-S | Not offered: Missing or unsupported command payload |
| Mitsubishi Heavy | 1693 | SRK71ZEA-S1 | Not offered: Truncated packet |
| Fujitsu | 1280 | AR-RBE1E | Not offered: Duration cannot be encoded as Tuya uint16 |
| Fujitsu | 1281 | Unknown | Not offered: Truncated extended duration |
| Fujitsu | 1282 | AR-JW11 | Not offered: Invalid base64-encoded string: number of data characters (337) cannot be 1 more than a multiple of 4 |
| Fujitsu | 1283 | AR-AB5 | experimental |
| Fujitsu | 1284 | AR-REG1U | Not offered: Duration cannot be encoded as Tuya uint16 |
| Fujitsu | 1285 | AR-RCE1E, AR-REG1U with AGU9RLF, AR-PZ2 | Not offered: Truncated extended duration |
| Fujitsu | 4285 | AR-RCE1E | Not offered: Not a Broadlink Base64 profile |
| Fujitsu | 7285 | AR-RCE1E | Not offered: Not a Broadlink Base64 profile |
| Fujitsu | 1286 | AR-JE5 | experimental |
| Fujitsu | 1287 | ASYG-LMCE, AR-REB1E, AR-REM7E, AR-REW3E, AR-REW2E | Not offered: Truncated extended duration |
| Fujitsu | 1288 | AR-AB8 | experimental |
| Fujitsu | 1289 | AR-REW1E | Not offered: Missing or unsupported command payload |
| Fujitsu | 1290 | AR-RFL7J | experimental |
| Fujitsu | 1291 | AR-REF1E | Not offered: Duration cannot be encoded as Tuya uint16 |
| Fujitsu | 1292 | ASYG18LF, AR-RY12 | Not offered: Duration cannot be encoded as Tuya uint16 |
| Fujitsu | 1293 | ASYG07LM, ASYG09LM, AR-REB1E | Not offered: Duration cannot be encoded as Tuya uint16 |
| Fujitsu | 1294 | AR-RY4 | experimental |
| Fujitsu | 1295 | AR-REG1U, ASMG18CMCA | experimental |
| Fujitsu | 1296 | AR-RY4 | experimental |
| Fujitsu | 1297 | AR-RY13 | experimental |
| Fujitsu | 1298 | ASTG18LVCB | Not offered: Duration cannot be encoded as Tuya uint16 |
| Fujitsu | 1299 | AR-JE4 | Not offered: Duration cannot be encoded as Tuya uint16 |
| Fujitsu | 7290 | AR-JE8 | Not offered: Not a Broadlink Base64 profile |
| Gree | 1180 | GWH12-KF-K3DNA5G-I | experimental |
| Gree | 1181 | Unknown | experimental |
| Gree | 1182 | GMV-R45G/NaB-K | experimental |
| Gree | 1183 | Gree Smart inverter models. WiFi off. Health on. Swing modes: [swing]_[led] | Not offered: No unambiguous swing-off variant |
| Gree | 1184 | GWH09KF, GC-EAF09HR | experimental |
| Gree | 1185 | KFR-50LW, YAP1F2 | Not offered: Duration cannot be encoded as Tuya uint16 |
| Gree | 1186 | GWH18ACD-D3DNA 1M | Not offered: Only base64 data is allowed |
| Gree | 1187 | Unknown model | experimental |
| Gree | 1188 | VIR18HP230V1AH | Not offered: Source appears to use Fahrenheit; Celsius mapping requires verification |
| Gree | 4180 | Unknown | Not offered: Not a Broadlink Base64 profile |
| Gree | 4181 | YB1FA | Not offered: Not a Broadlink Base64 profile |
| Gree | 1189 | Gree YAY1F1 Remote | Not offered: No unambiguous swing-off variant |
| Gree | 1190 | Y812A, KFR-25G, NaJ31-K | experimental |
| Gree | 1191 | GMV5 GMV-ND45T/A-T | Not offered: Duration cannot be encoded as Tuya uint16 |
| Midea | 1380 | Unknown | experimental |
| Midea | 1381 | Unknown | experimental |
| Midea | 1382 | MSY-12HRDN1 | experimental |
| Midea | 1383 | KFR-35G | Not offered: Duration cannot be encoded as Tuya uint16 |
| Midea | 1384 | MSMACU-18HRFN1-QRD0GW | experimental |
| Midea | 1385 | R11HG/E | Not offered: Unsupported operating mode |
| Midea | 1386 | KFR-32GW | experimental |
| Midea | 1387 | RG70E/BGEF (Remote) | Not offered: Duration cannot be encoded as Tuya uint16 |
| Midea | 1388 | 42MAQA09S5 | experimental |
| Midea | 1389 | MAP05R1WWT | Not offered: Source appears to use Fahrenheit; Celsius mapping requires verification |
| Midea | 1390 | RG52C1/BGE (Remote) | Not offered: Duration cannot be encoded as Tuya uint16 |
| Midea | 1391 | RG58E3/BGEF | Not offered: Unsupported operating mode |
| Midea | 1392 | MPD-12CRN7 | experimental |
| Midea | 1393 | MPPHB-09CRN7-QB6-N | Not offered: Duration cannot be encoded as Tuya uint16 |
| Midea | 1394 | RG70C/BGEF (Remote) | Not offered: Unsupported operating mode |
| Midea | 1395 | RG10B(D1)/BGEFU1 (Remote) | experimental |
| Midea | 1396 | MI2-56GDN1 | experimental |
| Midea | 1397 | RG51G5/CEU1 | Not offered: Source appears to use Fahrenheit; Celsius mapping requires verification |
| Midea | 4380 | MCD-24HRN1-Q1 | Not offered: Not a Broadlink Base64 profile |
| Midea | 4381 | RG70C1/BGEF | Not offered: Not a Broadlink Base64 profile |
| Midea | 7386 | KFR-32GW | Not offered: Not a Broadlink Base64 profile |
| Carrier | 1160 | Unknown | experimental |
| Carrier | 1161 | 40GKX-024RB | experimental |
| Carrier | 1162 | 42TVGS024-703 | experimental |
| Carrier | 1163 | 40MAQB12B--3, 40MAQB18B--3 | Not offered: Source appears to use Fahrenheit; Celsius mapping requires verification |
| Carrier | 1164 | 42LUVH025N-1 | Not offered: Invalid base64-encoded string: number of data characters (277) cannot be 1 more than a multiple of 4 |
| Carrier | 1165 | 42P250HX, 53P250HX | experimental |
| Carrier | 1166 | CS-A121N | experimental |
| Hisense | 1520 | Unknown | Not offered: Duration cannot be encoded as Tuya uint16 |
| Hisense | 1521 | Unknown | experimental |
| Hisense | 1522 | DGR11R2, DG11L1-12 | experimental |
| Hisense | 1523 | RCH-RZY1-0 | experimental |
| Hisense | 1524 | DG11J1-99 | Not offered: Source appears to use Fahrenheit; Celsius mapping requires verification |
| Hisense | 5520 | AS-07UR4SYDD815G | Not offered: Not a Broadlink Base64 profile |
| Hisense | 7523 | DGR11R2 | Not offered: Not a Broadlink Base64 profile |
| Panasonic | 1020 | CS-CE7HKEW, CS-CE9HKEW, CS-CE12HKEW, CS-PC24MKF, CS-C24PKF | experimental |
| Panasonic | 1021 | CS-RE9GKE, CS-RE12GKE, CS-RE9PKR, CSCU-Z25TKR | experimental |
| Panasonic | 1022 | CS-Z25TK | experimental |
| Panasonic | 1023 | CS-HE9JKE, CS-HE12JKE, CS-HE9LKE | experimental |
| Panasonic | 1024 | CS-MRE7MKE | experimental |
| Panasonic | 1025 | CS-E18FKR | experimental |
| Panasonic | 1026 | CS-PC12QKT | experimental |
| Panasonic | 1027 | CS-SA9CKP, CS-E12CKP | experimental |
| Panasonic | 1028 | CS-U9RKR, CS-U12RKR | experimental |
| Panasonic | 1029 | CS-LJ22~LJ90BA2(YA2) | experimental |
| Panasonic | 1030 | CS-E12JKDW | Not offered: No unambiguous swing-off variant |
| Panasonic | 1031 | SRK25ZMP-S, SRK35ZMP-S, SRK45ZMP-S | experimental |
| Panasonic | 1032 | CS-CU-HU18YKYF | experimental |
| Panasonic | 7032 | A75C428 (Remote) (Not Tested), A75C443 (Remote), A75C559 (Remote) (Not Tested), A75C598 (Remote) (Not Tested) | Not offered: Not a Broadlink Base64 profile |
| Panasonic | 1033 | CS-UZ34VKE | Not offered: No unambiguous swing-off variant |
| Panasonic | 1034 | CS-MKS7NKU, CS-MKS9NKU, CS-MKS12NKU | experimental |
| Panasonic | 1035 | CW-HU70ZA (tested; remote ACXA75C20160), CW-HU90ZA, CW-HU120ZA, CW-HU180ZA, CW-HU70AA, CW-HU90AA, CW-HU120AA, CW-HU180AA, CW-HZ70AA, CW-HZ90AA, CW-HZ180AA | Not offered: No unambiguous swing-off variant |
| Toshiba | 1260 | RAS-13NKV-E / RAS-13NAV-E, RAS-13NKV-A / RAS-13NAV-A, RAS-16NKV-E / RAS-16NAV-E, RAS-16NKV-A / RAS-16NAV-A, RAS-M10SKV-E | experimental |
| Toshiba | 1261 | WH-TA05NE, WH-TA11EJ | Not offered: Unsupported operating mode |
| Toshiba | 1262 | RAC-PD0812CRRU, RAC-PD1013CWRU, RAC-PD1213CWRU, RAC-PD1414CWRU | Not offered: Source appears to use Fahrenheit; Celsius mapping requires verification |
| Toshiba | 1263 | RAS-B07J2KVSG-E, RAS-B07J2KVG-E, RAS-B10J2KVSG-E, RAS-B13J2KVSG-E, RAS-B10SKVP-E | experimental |
| Toshiba | 1264 | RAS-13SKVR-A | Not offered: Unsupported operating mode |
| Toshiba | 1265 | RAS-25SKVP2-ND, RAS-35SKVP2-ND | Not offered: Unsupported operating mode |
| Toshiba | 7260 | RAS-18NKV-E / RAS-18NAV-E | Not offered: Not a Broadlink Base64 profile |
| Sharp | 1300 | AY-B22DM | Not offered: Unsupported operating mode |
| Sharp | 1301 | AY-X13BE | experimental |
| Sharp | 1302 | AY-XP30EJ | experimental |
| Sharp | 7300 | AH-AP9GMY | Not offered: Not a Broadlink Base64 profile |
| Haier | 1320 | HSU12Xc7-W, 2XC7-G | experimental |
| Haier | 1321 | Top-Tech 14 | experimental |
| Haier | 1322 | HSU-09HPL03/R03 | experimental |
| Hitachi | 1080 | RAC-50HK1 | experimental |
| Hitachi | 1081 | RAC-10EH1, RAC-18EH1, RAS-10EH1, RAS-10EH3, RAS-18EH1 | experimental |
| Hitachi | 1082 | RAS-25YHA, RAS-35YHA | Not offered: Duration cannot be encoded as Tuya uint16 |
| Hitachi | 1083 | RAS-32CNH2 | experimental |
| Hitachi | 1084 | RAS-DX18HDK, RAK-35RPC | Not offered: Duration cannot be encoded as Tuya uint16 |
| Hitachi | 1085 | RPA24B3BL | experimental |
| Hitachi | 1086 | RAC-28NK1, RAC-36NK1 | Not offered: Duration cannot be encoded as Tuya uint16 |
| Hitachi | 1087 | RAS-E25YHAB, RAS-E35YHAB, RAS-E50YHAB | experimental |
| Hitachi | 1088 | RAF-25REX, RAF-35REX, RAF-50REX | experimental |
| Hitachi | 1089 | RAK-35RXE | Not offered: Unsupported operating mode |
| Hitachi | 1090 | RAK-50RPE | Not offered: Truncated extended duration |
| Hitachi | 1091 | HSPE2700FCINV, HSPE3200FCINV, HSPE5400FCINV, HSPE6400FCINV | Not offered: Duration cannot be encoded as Tuya uint16 |
| Hitachi | 1092 | RAS-E14HB | experimental |
| Hitachi | 1093 | RMC324EAD | experimental |
| TCL | 1900 | TAC-12CHSD/XA21I | Not offered: Duration cannot be encoded as Tuya uint16 |
| TCL | 1901 | TAC-12CHSD/XA71IN | Not offered: Duration cannot be encoded as Tuya uint16 |
| AUX | 1960 | Unknown | experimental |
| AUX | 1961 | AUX FREEDOM AUX-09FH | Not offered: Unsupported operating mode |
| AUX | 1962 | iClima ICI-09A | experimental |
| AUX | 1963 | Kendal Split Inverter | Not offered: Unsupported operating mode |
| AUX | 1964 | HMASW-H09A4 | experimental |
| Chigo | 1580 | Unknown | experimental |
| Chigo | 1581 | ZH/TY-01 | experimental |
| Chigo | 1582 | ZH/TT-14 | experimental |
| Chigo | 4580 | Unknown | Not offered: Not a Broadlink Base64 profile |
| Chigo | 4581 | ZH/LW-03 | Not offered: Not a Broadlink Base64 profile |
| Akai | 1440 | Unknown | Not offered: Duration cannot be encoded as Tuya uint16 |
| Akai | 1441 | TEM-26CHSAAK5, TEM-70CHSAAK5, TEM-26CHSAKA5, TEM-35CHSAKA, TEM-50CHSAKA, TEM-35CHSABH, TEM-35CHSF | experimental |
| Sanyo | 1500 | Unknown | experimental |
| Sanyo | 1501 | SAP-KR124EHEA | Not offered: Duration cannot be encoded as Tuya uint16 |
| Whirlpool | 1540 | SPIS412L | Not offered: Duration cannot be encoded as Tuya uint16 |
| Whirlpool | 1541 |  | Not offered: Invalid upstream JSON; not repaired or guessed |
| Whirlpool | 1542 | SPIS412L | experimental |
| Bosch | 2740 | 5000i | Not offered: Duration cannot be encoded as Tuya uint16 |
| Electrolux | 1700 | EACS/I-HAT/N3 | experimental |
| Electrolux | 1701 | EACS-HA | experimental |
| Electrolux | 1702 | QI/QE09F, QI/QE09R, QI/QE12F, QI/QE12R, QI/QE18F, QI/QE18R, QI/QE22F, QI/QE22R, XI/XE09F, XI/XE09R, XI/XE12F, XI/XE12R, XI/XE18F, XI/XE18R, XI/XE22F, XI/XE22R | Not offered: Only unrepeated Broadlink IR is supported |
| Electrolux | 1703 | EXP26U758CW | experimental |
| Electrolux | 1704 | EPI12LEIWI | Not offered: Excess data after padding |
| Electrolux | 1705 | EACM-10 HR/N3 | Not offered: No unambiguous swing-off variant |
| Electrolux | 1706 | EXP34U338HW | experimental |

Other known Daikin protocol families include DAIKIN, DAIKIN2, DAIKIN64, DAIKIN128, DAIKIN152, DAIKIN160, DAIKIN176, DAIKIN200, DAIKIN216 and DAIKIN312. These are protocol families, not interchangeable Tuya code files. This release does not claim to generate all of them.

Sources: [SmartIR catalog](https://github.com/smartHomeHub/SmartIR/blob/master/docs/CLIMATE.md), [IRremoteESP8266 supported protocols](https://github.com/crankyoldgit/IRremoteESP8266/blob/master/SupportedProtocols.md).
