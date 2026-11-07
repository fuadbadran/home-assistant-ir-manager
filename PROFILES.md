# Daikin profile catalog

Pinned SmartIR commit: `3dca407e3c475b57c02c08b97ae521a4ef0bbf43`

A profile lists candidate models, not a guarantee for every firmware or indoor unit. Only source-original 1102 Cool/24/Auto was physically confirmed in the original setup. Converted/normalized profiles require on-site tests.

| Profile | Models | Availability |
|---|---|---|
| 1100 | FTXS25CVMB, FTXS35CVMB, FTXS60BVMB, FVXS25BVMB | experimental |
| 1101 | FTXS20LVMA, FTXS25LVMA, FTXS35LVMA, FTXS46LVMA, FTXS50LVMA, FTXS60LVMA, FTXS71LVMA, FTXS85LVMA, FTXS95LVMA, FVXS50FV1B, FTXL35J2V1B, FTXM25UVMA, FTXM35UVMA, FTXD25DVMA, FTXS35G2V1B, FTXM71UVMA, FTM09PV2S, FTXM35QVMA | Not offered: Duration cannot be encoded as Tuya uint16 |
| 1102 | FTV20AXV14 | offline_validated |
| 1103 | Unknown | experimental |
| 1104 | TF25DVM | experimental |
| 1105 | FTX12NMVJU | Not offered: Source appears to use Fahrenheit; Celsius mapping requires verification |
| 1106 | ATX20KV1B, ATX25KV1B, ATX35KV1B | Not offered: Duration cannot be encoded as Tuya uint16 |
| 1107 | FTX25JAV1NB | experimental |
| 1108 | FTXG25EV1BS, FTXG35EV1BS, FTXG35EV1BW, FTXV25WVMA | experimental |
| 1109 | BRC4C158 | Not offered: Duration cannot be encoded as Tuya uint16 |
| 1110 | FTC15NV14, FTC20NV14, FTC25NV14, FTC35NV14 | experimental |
| 1111 | FTE09NV25 | experimental |
| 1112 | ATKC09TV2S, FTKQ12TV2S | experimental |
| 1113 | FTXV35AV1B | experimental |
| 1114 | FTXM35UVMZ | experimental |
| 1115 | ftxb-c | experimental |
| 1116 | FCQ100KAVEA | experimental |
| 1117 | DTXF35TVMA, FTX18UVJU, FTX24UVJU | experimental |
| 1118 | ARC452A21, FTXS09LVJU, FTXS12LVJU, FTXS15LVJU, FTXS18LVJU, FTXS24LVJU | Not offered: Duration cannot be encoded as Tuya uint16 |
| 1119 | FTXS60FVMA | Not offered: Duration cannot be encoded as Tuya uint16 |
| 4100 | FTXS25CVMB, FTXS35CVMB, FTXS60BVMB, FVXS25BVMB | Not offered: Not a Broadlink Base64 profile |
| 5120 | ARC433B51 | experimental |
| 5121 | FTKQ25SAVMV | experimental |
| 5122 | FWT02GATNMV1, FWT03GATNMV1, FWT04GATNMV1, FWT05GATNMV1, FWT06GATNMV1 | experimental |
| 5123 | ATXB25C2V1B, ATXB35C2V1B, ARC470A1 | Not offered: Duration cannot be encoded as Tuya uint16 |
| 5124 | ATKC18TV2S | Not offered: Duration cannot be encoded as Tuya uint16 |
| 5125 | ARC478A51 | Not offered: Duration cannot be encoded as Tuya uint16 |
| 5126 | FTXF20D5V1B, FTXF25D5V1B, FTXF35D5V1B, FTXF42D5V1B | experimental |
| 5127 | ATXB50CV1B, GS02 (Remote) | Not offered: No unambiguous swing-off variant |

Other known Daikin protocol families include DAIKIN, DAIKIN2, DAIKIN64, DAIKIN128, DAIKIN152, DAIKIN160, DAIKIN176, DAIKIN200, DAIKIN216 and DAIKIN312. These are protocol families, not interchangeable Tuya code files. This release does not claim to generate all of them.

Sources: [SmartIR catalog](https://github.com/smartHomeHub/SmartIR/blob/master/docs/CLIMATE.md), [IRremoteESP8266 supported protocols](https://github.com/crankyoldgit/IRremoteESP8266/blob/master/SupportedProtocols.md).
