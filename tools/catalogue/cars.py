"""Finds the make and the model in a product name. First match wins, so tuned cars come before the cars they are based on."""
import re

_TABLE = r"""
Porsche|RWB 911 (930)|\brwb\b.{0,16}\b930|\b930\b.{0,6}\brwb|rauh.?welt.{0,30}930
Porsche|RWB 911 (964)|\brwb\b.{0,16}\b964|\b964\b.{0,6}\brwb|rauh.?welt.{0,30}964
Porsche|RWB 911 (993)|\brwb\b.{0,16}\b993|\b993\b.{0,6}\brwb|rauh.?welt.{0,30}993
Porsche|RWB 911 (997)|\brwb\b.{0,16}\b997|\b997\b.{0,6}\brwb|rauh.?welt.{0,30}997
Porsche|RWB Backdate|\brwb\b.{0,10}backdate|backdate.{0,8}rwb
Toyota|RWB AE86|\brwb\b.{0,10}ae86
Porsche|LBWK 997|\blb.{0,12}997|997.{0,12}(?:lbwk|lb.?works)|liberty walk.{0,8}997
Porsche|Old & New 997|old (?:&|and) new
Porsche|Singer DLS Turbo|singer.{0,12}dls.{0,3}turbo|dls turbo
Porsche|Singer DLS|singer.{0,12}dls
Porsche|Singer 911 Targa|singer.{0,20}targa
Porsche|Singer 911 (964)|\bsinger\b(?!.*(?:sccs|race of))
Porsche|Singer 911 SCCS|singer.{0,20}sccs
Porsche|Gunther Werks 993|gunther
RUF|CTR Anniversary|ruf.{0,14}ctr.{0,4}anniv|ctr anniversary
RUF|CTR Yellowbird|ruf.{0,4}ctr|yellow ?bird
RUF|SCR|ruf.{0,4}scr
RUF|Rodeo|ruf.{0,4}rodeo
Porsche|Bisimoto 935 K3V|bisimoto
Porsche|935 K3|935\s?-?k3
Porsche|935/19|935/?\s?19
Porsche|935|\b935\b
Porsche|934|\b934(?:/5)?\b
Porsche|917 K|\b917
Porsche|918 Spyder|\b918\b
Porsche|959|\b959\b
Porsche|963|\b963\b
Porsche|962|\b962
Porsche|956|\b956\b
Porsche|928|\b928\b
Porsche|904|\b904\b
Porsche|901|\b901\b
Porsche|356|\b356\b
Porsche|718 Cayman GT4 RS|gt4\s?rs|cayman.{0,8}gt4
Porsche|718 Spyder RS|718.{0,4}spyder|spyder rs
Porsche|Cayman GT4 Clubsport|cayman
Porsche|Carrera GT|carrera gt\b(?!s)
Porsche|Taycan|taycan
Porsche|Panamera|panamera
Porsche|Cayenne|cayenne
Porsche|Macan|macan
Porsche|911 GT1|911 gt1|\bgt1\b.{0,6}(?:98|96|evo)|911 gt1
Porsche|992 Stinger GTR|stinger
Porsche|911 (992) GT3 R|(?:992).{0,10}gt3 ?r\b(?!s)|gt3 ?r\b(?!s).{0,12}992
Porsche|911 GT3 R|gt3 ?r\b(?!s)
Porsche|911 GT3 Cup (996)|gt3 cup.{0,14}996|996.{0,14}gt3 cup
Porsche|911 (992) GT3 Cup|992.{0,8}gt3 cup|gt3 cup.{0,8}992|911 cup|911 gt3 cup
Porsche|911 (992) GT3 RS|992(?:\.\d)?\)?.{0,6}gt3 ?rs|gt3 ?rs\s?\(?992
Porsche|911 (991) GT2 RS|gt2 ?rs
Porsche|911 GT3 RS|911.{0,14}gt3 ?rs|gt3 ?rs
Porsche|911 (992) GT3|992.{0,6}gt3|gt3.{0,8}992
Porsche|911 GT3 (996)|996
Porsche|911 GT3|911.{0,12}gt3
Porsche|911 (993) GT2|993.{0,8}gt2|911 gt2
Porsche|911 RSR|\brsr\b
Porsche|911 S/T|\bs/t\b
Porsche|911 Dakar|dakar
Porsche|911 Sport Classic|sport classic
Porsche|911 Turbo S LM GT|turbo s ?lm
Porsche|911 Carrera RS 2.7|rs 2\.7|\b2\.7\b
Porsche|911 (964)|\b964\b
Porsche|911 (930) Turbo|\b930\b
Porsche|911 (992) Turbo S|992.{0,6}turbo|turbo s\b
Porsche|911 (992) Carrera|992.{0,6}carrera|carrera.{0,8}992
Porsche|911 Targa|targa
Porsche|911 Turbo|911.{0,8}turbo
Porsche|911|\b911\b|porsche.{0,4}(?:991|992|993|997)|\bporsche\b
Nissan|LB-ER34 Super Silhouette Skyline|er\s?-?34.{0,20}silhouette|silhouette.{0,20}er\s?-?34|lb-?er34|silhouette skyline
Nissan|LB-Super Silhouette Silvia (S15)|silhouette.{0,24}(?:s\s?15|silvia)|(?:s\s?15|silvia).{0,24}silhouette
Mazda|LB-Super Silhouette RX-7|silhouette.{0,20}rx-?7|rx-?7.{0,20}silhouette
Nissan|LB-Silhouette WORKS GT 35GT-RR|35\s?gt-?rr|silhouette.{0,20}(?:r35|gt-?r\b|gt-?rr)
Lamborghini|LB-Silhouette WORKS Aventador GT EVO|silhouette.{0,24}aventador|aventador.{0,24}(?:silhouette|gt evo)
Lamborghini|LB-Silhouette WORKS Murciélago GT EVO|murci[eé]lago.{0,20}(?:gt evo|silhouette)|silhouette.{0,24}murci
Lamborghini|LB-Silhouette WORKS GT Miura|silhouette.{0,20}miura|miura
Lamborghini|LB WORKS Countach|(?:lb|liberty).{0,14}countach|countach.{0,14}(?:lb|liberty)
Lamborghini|LB WORKS Huracán|(?:lb|liberty).{0,20}hurac|hurac[aá]n.{0,10}(?:lb|liberty)
Lamborghini|LB WORKS Aventador|(?:lb|liberty).{0,20}aventador
Lamborghini|LB WORKS Murciélago|(?:lb|liberty).{0,20}murci
Ferrari|LB-Silhouette WORKS 458 GT|(?:lb|liberty).{0,24}458
Ferrari|LB WORKS F40|(?:lb|liberty).{0,12}f40
Ferrari|LB WORKS 308|(?:lb|liberty).{0,12}308
McLaren|LB WORKS 720S|(?:lb|liberty).{0,12}720s
Dodge|LB WORKS Challenger|(?:lb|liberty).{0,12}challenger
BMW|LB WORKS M4|(?:lb|liberty).{0,8}(?:bmw )?m4\b
BMW|LB WORKS i8|(?:lb|liberty).{0,8}i8
Toyota|LB WORKS GR Supra|(?:lb|liberty).{0,16}supra
Toyota|LB Nation GR86|(?:lb|liberty).{0,18}gr\s?86
Toyota|LB Nation Alphard|(?:lb|liberty).{0,18}(?:alphard|vellfire)
Nissan|LB WORKS GT-R (R35)|(?:lb|liberty).{0,20}(?:gt-?r|r35)|r35.{0,10}(?:lb|liberty)
Nissan|LB WORKS GT-R (R35)|\b35 final
Nissan|Pandem Silvia (S15)|pandem 15\b
Porsche|RWB Backdate|backdate
Nissan|GT-R NISMO GT3|x works gt-?r
Nissan|GT-R|godzilla
Nissan|LB Nation Z|(?:lb|liberty).{0,16}nissan z\b
Nissan|Liberty Walk Kenmeri|liberty walk.{0,30}(?:kenmeri|kpgc110)|(?:kenmeri|kpgc110).{0,30}(?:liberty|lbwk)
Nissan|VeilSide FFZ400 (Z)|ffz\s?400|veilside.{0,14}\bz\b|\bz\b.{0,6}veilside
Mazda|VeilSide Fortune RX-7|veilside.{0,20}(?:rx-?7|fortune)|(?:rx-?7|fd3s).{0,16}veilside|fortune\s?7?\b
Toyota|VeilSide Supra|veilside.{0,14}supra|supra.{0,20}veilside
Toyota|Top Secret Supra GT300|top secret.{0,24}(?:supra|gt-?300)|(?:supra|gt-?300).{0,24}top secret
Nissan|Top Secret GT-R (VR32)|vr\s?32
Nissan|Top Secret GT-R (R34)|top secret.{0,20}r34|r34.{0,20}top secret
Nissan|Top Secret Silvia (S15)|top secret.{0,20}(?:s15|silvia)|(?:s15|silvia).{0,20}top secret
Nissan|Skyline GT-R V8 Drift (Hakosuka)|v8 drift.{0,16}hako|hako.{0,16}v8|v8 drift(?!.*kenmeri)
Nissan|Skyline GT-R V8 Drift (Kenmeri)|v8 drift.{0,16}kenmeri|kenmeri.{0,16}v8
Nissan|Skyline GT-R (KPGC110) Kenmeri|kenmeri|k?pgc0?110
Nissan|Skyline GT-R (KPGC10) Hakosuka|hakosuka|k?pgc[\s-]?10\b|2000\s?gt-?r
Nissan|Skyline C210|\bc210
Nissan|Laurel C130|laurel
Nissan|Stagea|stagea|34 wagon
Nissan|GT-R NISMO GT500|gt500.{0,10}(?:gt-?r)|gt-?r.{0,14}gt500
Nissan|GT-R NISMO GT3|gt-?r.{0,16}gt3|gt3.{0,8}gt-?r
Nissan|Z NISMO GT4|z.{0,10}gt4
Nissan|Z GT500|nissan z.{0,12}gt500|z (?:nismo )?gt500
Nissan|NISMO GT-R LM|gt-?r lm
Nissan|R33 NISMO 400R|400r
Nissan|Skyline GT-R (R34)|r[\s-]?34\b|bnr34
Nissan|Skyline GT-R (R33)|r[\s-]?33\b|bcnr33
Nissan|Skyline GT-R (R32)|r[\s-]?32\b|bnr32|group.?a.{0,12}#?(?:12|22|55|23|1)\b.{0,20}skyline
Nissan|Skyline Tommykaira R-z|tommy\s?kaira
Nissan|Skyline ER34|er34
Nissan|GT-R (R35)|r[\s-]?35\b|gt-?r nismo|gt-?r.{0,8}(?:20[12]\d|t-spec|premium|50th)
Nissan|Silvia (S13)|\bs[\s-]?13\b|ps13
Nissan|Silvia (S14)|\bs[\s-]?14\b|zenki|kouki
Nissan|Silvia (S15)|\bs[\s-]?15\b
Nissan|180SX|180\s?sx
Nissan|Silvia RS-2 HKS|hyper silvia|hiper silvia|silvia rs-?2
Nissan|Silvia|silvia
Nissan|Fairlady Z NISMO 380RS (Z33)|\b380\s?rs|nismo 380
Nissan|Fairlady Z (S30)|s30|fairlady z(?!.*(?:super gt|2022|2023|2024|z34|rz34))|kaido fairlady
Nissan|350Z|350\s?z
Nissan|370Z|370\s?z
Nissan|Fairlady Z / Z (RZ34)|fairlady|nissan z\b|pandem z\b|\bz (?:performance|proto|nismo)
Datsun|Fairlady Z (S30)|datsun.{0,16}fairlady
Datsun|Bluebird 510 Pro Street|sk\s?510|pro street
Datsun|280ZX|280\s?zx
Datsun|240Z|240\s?z
Datsun|Bluebird 510 Wagon|510.{0,12}wagon|wagon.{0,12}510
Datsun|Bluebird 510|\bp?510\b|bluebird
Datsun|620 Pickup|\b620\b
Nissan|S-Cargo|s-?cargo
Nissan|Pulsar GTI-R|pulsar
Nissan|R390 GT1|r390
Nissan|R89C|r89c
Nissan|R91CP|r91
Nissan|Skyline GT-R|skyline
Nissan|GT-R|gt-?r\b(?=.*nissan)|nissan.{0,12}gt-?r
Honda|Ballade Sports CR-X|ballade|cr-?x\b
Honda|Civic Type R (FL5)|fl[\s-]?5
Honda|Civic Type R (FK8)|fk[\s-]?8
Honda|Civic Type R (FK2)|fk[\s-]?2
Honda|Civic Type R (FD2)|fd2
Honda|Civic Type R (EK9)|ek[\s-]?9
Honda|Civic (EG6)|eg[\s-]?6
Honda|Civic Ferio (EG9)|eg[\s-]?9
Honda|Civic (EF)|\bef[\s-]?9?\b|\bef3\b
Honda|Civic (SB1)|sb1
Honda|Civic|civic
Honda|NSX GT3|nsx.{0,8}gt3
Honda|NSX-GT|nsx.{0,3}gt\b|nsx.{0,12}gt500
Honda|NSX (NA1)|nsx(?!.{0,12}(?:evo ?22|type s))|\bna1\b
Acura|NSX GT3 EVO22|nsx
Acura|ARX-06|arx-?06
Acura|ARX-05|arx-?05
Acura|Integra|acura.{0,8}integra
Honda|Integra Type R (DC5)|dc[\s-]?5
Honda|Integra Type R (DC2)|dc[\s-]?2|integra
Honda|S2000|s2000|\bap[12]\b
Honda|Prelude|prelude
Honda|City Turbo II|city turbo|motocompo
Honda|Fit / Jazz|\bfit\b|\bjazz\b
Honda|Accord|accord
Toyota|Supra (A80) JGTC|supra.{0,30}(?:jgtc|le mans 1995|castrol|bpr)|supra gt\b(?!.*a90)
Toyota|TRD 3000GT|3000\s?gt
Toyota|Supra (A70)|ma70|a70
Toyota|GR Supra GT4|supra.{0,6}gt4
Toyota|GR Supra GT500|supra.{0,20}gt500
Toyota|Pandem GR Supra (A90)|pandem.{0,14}supra|supra.{0,10}pandem
Toyota|Darwin Pro GR Supra (A90)|darwin
Toyota|GR Supra (A90)|gr\s?supra|a[\s-]?90|supra.{0,12}20(?:19|2\d)
Toyota|Supra (A80)|supra
Toyota|Pandem GR Yaris|pandem.{0,10}yaris|yaris.{0,10}pandem
Toyota|GR Yaris Rally1|yaris.{0,8}rally\s?1
Toyota|GR Yaris|yaris
Toyota|GR Corolla|gr corolla
Toyota|Corolla Levin (AE92)|ae92
Toyota|Sprinter Trueno (AE86)|ae86|trueno|levin
Toyota|Corolla (KE25)|ke25
Toyota|Corolla|corolla
Toyota|Pandem GR86|pandem.{0,10}(?:gr|gt)\s?86
Toyota|GR86|gr\s?86
Toyota|GT86|gt\s?86|toyota 86
Toyota|GR010 Hybrid|gr010
Toyota|TS050 Hybrid|ts050
Toyota|GR Vios|vios
Toyota|Celica GT-Four (ST185)|celica|st185
Toyota|Altezza|altezza
Toyota|Aristo (JZS161)|aristo|jzs161
Toyota|Chaser (JZX100)|chaser
Toyota|Mark II (JZX100)|mark ii|jzx100
Toyota|Soarer (JZZ30)|soarer|jzz30
Toyota|Crown|crown
Toyota|Century|century
Toyota|Alphard|alphard
Toyota|Vellfire|vellfire
Toyota|Hiace|hiace
Toyota|Hilux|hilux
Toyota|Land Cruiser|land ?cruiser|\blc\s?\d00\b|\bfj\d\d
Toyota|2000GT|2000gt
Toyota|MR2|\bmr2\b
Lexus|LS400|ls\s?400
Lexus|LC500|lc\s?500
Lexus|LFA|\blfa\b
Lexus|RC F GT3|rc\s?f
Lexus|LM|lexus lm
Mazda|787B|787\s?b?
Mazda|RE-Amemiya RX-7 (FD3S)|amemiya.{0,30}fd|fd.{0,20}amemiya|rx-?7.{0,24}amemiya.{0,16}widebody|amemiya.{0,12}super g
Mazda|RE-Amemiya RX-7 (FC3S)|amemiya.{0,30}fc|fc.{0,20}amemiya
Mazda|RE-Amemiya RX-8|amemiya.{0,20}rx-?8|rx-?8.{0,20}amemiya
Mazda|Pandem RX-7 (FC3S)|pandem.{0,20}(?:fc|rx-?7)
Mazda|RE-Amemiya RX-7|amemiya
Mazda|RX-7 (FC3S)|fc\s?3?s?\b(?=.*rx|.*mazda)|rx-?7.{0,8}\(?fc|fc3s
Mazda|RX-7 (FD3S)|rx-?7|fd3s
Mazda|RX-8|rx-?8
Mazda|RX-3|rx-?3
Mazda|RX-Vision GT3|rx-?vision
Mazda|MX-5 Miata / Eunos Roadster (NA)|miata|eunos|mx-?5|roadster(?=.*mazda)
Mazda|AZ-1|az-?1
Mitsubishi|Lancer Evolution VI TME|makinen|m[äa]kinen edition|\btme\b|evo(?:lution)?\s?(?:6\.5|vi tm)
Mitsubishi|Lancer Evolution Wagon|evo(?:lution)?.{0,4}(?:ix )?wagon
Mitsubishi|Lancer Evolution X|evo(?:lution)?\s?(?:x|10)\b
Mitsubishi|Lancer Evolution IX|evo(?:lution)?\s?(?:ix|9)\b
Mitsubishi|Lancer Evolution VI|evo(?:lution)?\s?(?:vi|6)\b
Mitsubishi|Lancer Evolution V|evo(?:lution)?\s?(?:v|5)\b
Mitsubishi|Lancer Evolution IV|evo(?:lution)?\s?(?:iv|4)\b
Mitsubishi|Lancer Evolution III|evo(?:lution)?\s?(?:iii|3)\b
Mitsubishi|Lancer Evolution II|evo(?:lution)?\s?(?:ii|2)\b
Mitsubishi|Lancer Evolution|lancer|mitsubishi evo
Mitsubishi|Starion|starion
Mitsubishi|Pajero|pajero
Mitsubishi|Fuso Super Great|super great
Mitsubishi|Fuso Canter|canter
Mitsubishi|Fuso Flatbed Transporter|fuso|flatbed
Hino|500 Transporter|hino
Subaru|BRZ|\bbrz\b
Subaru|Impreza WRC|impreza.{0,8}(?:wrc|22b|s[1-9]\b)|wrc97
Subaru|WRX STI|wrx|impreza
Suzuki|Jimny|jimny
Isuzu|N-Series / Figaro Truck|isuzu
BMW|M Hybrid V8|hybrid v8
BMW|M8 GTE|m8
BMW|M4 GT3 EVO|m4.{0,6}gt3.{0,6}evo
BMW|M4 GT3|m4.{0,6}gt3
BMW|M6 GT3|m6
BMW|M4 GT4|m4.{0,6}gt4
BMW|M4 CSL|m4 csl
BMW|M4 (F82)|m4.{0,8}(?:f82|gts)|f82
BMW|M4 (G82)|\bm4\b
BMW|M3 Touring|m3.{0,14}touring.{0,8}(?:g81|gt3|24h)?(?!.*e30)|g81
BMW|Pandem M3 / 3 Series (E30)|pandem.{0,8}(?:m3|e30|bmw)
BMW|M3 (E30)|e30
BMW|M3 (E36)|e36
BMW|3 Series / M3 (E46)|e46|m3 gtr
BMW|M3 (E92)|e92
BMW|M3 (G80)|g80
BMW|3 Series 318i|318\s?i
BMW|M3|\bm3\b
BMW|M2|\bm2\b
BMW|M5 Touring|m5.{0,8}touring
BMW|M5|\bm5\b
BMW|M1|\bm1\b
BMW|750iL (E38)|750\s?i|e38
BMW|i7|\bi7\b
BMW|iX|\bix\b
BMW|XM|\bxm\b
BMW|Z3|\bz3\b
BMW|Z4 GT3|\bz4\b
BMW|Z8|\bz8\b
BMW|3.0 CSL|3\.0\s?csl
BMW|2002|\b2002\b(?=.*(?:bmw|monte|turbo))
BMW|Isetta|isetta
BMW|5 Series|5[- ]series
BMW|Alpina B7|alpina
BMW|Vision Neue Klasse|neue klasse|vision|i vision
Mercedes-Benz|AMG F1 W11|w11
Mercedes-Benz|AMG F1 W12|w12
Mercedes-Benz|AMG F1 W13|w13
Mercedes-Benz|AMG F1 W14|w14
Mercedes-Benz|AMG F1 W15|w15
Mercedes-Benz|190 E 2.5-16 Evolution II|190.{0,14}evo(?:lution)?\s?(?:ii|2)
Mercedes-Benz|190 E 2.5-16 Evolution I|190.{0,14}evo(?:lution)?\s?(?:i|1)\b
Mercedes-Benz|190 E|190\s?e|w201
Mercedes-Benz|AMG GT3|amg.{0,12}gt3|gt3.{0,8}amg|gt3 evo 2020
Mercedes-Benz|AMG GT4|amg.{0,12}gt4
Mercedes-Benz|AMG GT Black Series|amg gt.{0,4}black|gt black series
Mercedes-Benz|SLS AMG GT3|sls.{0,8}gt3
Mercedes-Benz|SLS AMG|\bsls\b
Mercedes-Benz|SLR McLaren|\bslr\b
Mercedes-Benz|CLK GTR|clk.{0,8}gtr|gtr.{0,8}clk
Mercedes-Benz|CLK DTM|\bclk\b
Mercedes-Benz|C 63 AMG Black Series|c\s?-?63
Mercedes-Benz|SL 500 Koenig Specials|koenig special
Mercedes-Benz|SL-Class|\bsl\s?-?(?:\d\d\d?|class)
Mercedes-Benz|Maybach S-Class Pullman|pullman
Brabus|Maybach 900|brabus.{0,24}(?:maybach|900|850)
Brabus|G-Class 4x4²|brabus.{0,24}(?:4\s?x\s?4|550|800 adventure|adventure)
Brabus|G-Class|brabus
Mercedes-Benz|Maybach G 650 Landaulet|landaulet
Mercedes-Benz|Maybach GLS|maybach.{0,6}gls
Mercedes-Benz|Maybach S-Class|maybach
Mercedes-Benz|AMG GLS|\bgls\b
Mercedes-Benz|G-Class 4x4²|4\s?x\s?4
Mercedes-Benz|AMG G 63 6x6|6\s?x\s?6
Mercedes-Benz|AMG G 63|\bg\s?-?6[35]\b|g[- ]?class|g-?wagon|g\s?500
Mercedes-Benz|S-Class|s[- ]?class|\bs\s?(?:55|600|65|63)\b
Mercedes-Benz|AMG ONE|amg one|project one
Mercedes-Benz|AMG GT R|amg.{0,3}gt\s?r
Mercedes-Benz|AMG GT|amg.{0,3}gt\b|gt\s?63
Mercedes-Benz|300 SL|300\s?sl
Mercedes-Benz|EQS|\beqs|\beos 580
Mercedes-Benz|EQG|\beqg
Mercedes-Benz|Actros|actros|antos
Mercedes-Benz|Sprinter|mercedes.{0,8}sprinter
Mercedes-Benz|Vision One-Eleven|one-?eleven
Audi|R8 LMS GT4|r8.{0,8}gt4
Audi|R8 LMS GT3 Evo II|r8.{0,14}evo\s?(?:ii|2)
Audi|R8 LMS|r8.{0,4}lms
Audi|R8|\br8\b
Audi|RS 6 Avant|rs\s?-?6
Audi|RS 3 LMS TCR|rs\s?3
Audi|RS e-tron GT|e-?tron
Audi|RS Q e-tron|rs ?q
Audi|RS 5 DTM|rs\s?5
Audi|S1 Hoonitron|hoonitron
Audi|Quattro S1|s1 e2|quattro s1|sport quattro
Audi|A4 quattro|\ba4\b
Audi|Quattro|quattro
Audi|S5 / ABT|\babt\b
Volkswagen|ID. Buzz|buzz
Volkswagen|T1 Panel Van / Kombi|\bt\s?1\b|type ii.{0,6}t1|kombi
Volkswagen|T2 Bus|\bt\s?2\b|type ii
Volkswagen|T3|\bt\s?3\b
Volkswagen|T4|\bt\s?4\b
Volkswagen|Golf GTI|golf|\bgti\b
Volkswagen|Beetle|beetle|k[äa]fer
Volkswagen|Caddy|caddy
Bentley|Continental GT3|continental.{0,4}gt3
Bentley|Continental GT|continental
Bentley|Flying Spur|flying spur
Bentley|Bacalar|bacalar
Bentley|Batur|batur
Bentley|Mulsanne|mulsanne
Bentley|Bentayga|bentayga
Bentley|Speed 8|speed 8
Aston Martin|Valkyrie|valkyrie
Aston Martin|Vantage GT3|vantage.{0,6}gt3|aston martin gt3|vantage.{0,6}gte
Aston Martin|V8 Vantage|v8 vantage
Aston Martin|Vantage|vantage
Aston Martin|DB5|\bdb\s?5\b
Aston Martin|DB10|\bdb\s?10\b
Aston Martin|DB11|\bdb\s?11\b
Aston Martin|DB12|\bdb\s?12\b
Aston Martin|DBS Superleggera|\bdbs\b
Aston Martin|DBX707|\bdbx
Aston Martin|AMR23|amr\s?2\d
Aston Martin|One-77|one-?77
Aston Martin|Valhalla|valhalla
Aston Martin|Vanquish|vanquish
Lamborghini|Countach LPI 800-4|lp[i1]?\s?-?800|countach.{0,8}20(?:21|22)
Lamborghini|Countach|countach
Lamborghini|Huracán STO|hurac[aá]n.{0,4}sto|\bsto\b
Lamborghini|Huracán Sterrato|sterrato
Lamborghini|Huracán GT3 EVO2|hurac[aá]n.{0,6}gt3
Lamborghini|Huracán Super Trofeo|super trofeo
Lamborghini|Huracán|hurac
Lamborghini|Temerario GT3|temerario.{0,4}gt3
Lamborghini|Temerario|temerario
Lamborghini|Aventador SVJ|svj|aventador sv\b
Lamborghini|Aventador|aventador|ultimae
Lamborghini|Revuelto|revuelto
Lamborghini|Sián FKP 37|si[aá]n
Lamborghini|Centenario|centenario
Lamborghini|Urus|urus
Lamborghini|Murciélago|murci
Lamborghini|SC63|sc\s?63
Lamborghini|Diablo|diablo
Lamborghini|Essenza SCV12|essenza
Lamborghini|Veneno|veneno
Lamborghini|Gallardo|gallardo
Lamborghini|Invencible / Autentica|invencible|autentica
Ferrari|F40|\bf\s?40\b
Ferrari|F50|\bf\s?50\b
Ferrari|F80|\bf\s?80\b
Ferrari|F355|f\s?355
Ferrari|348|\b348\b
Ferrari|458 Italia GT3|458
Ferrari|488 GT3|488
Ferrari|499P|499\s?p
Ferrari|296 GTB|296
Ferrari|812 Competizione|812
Ferrari|SF90|sf\s?90
Ferrari|599XX|599
Ferrari|Daytona SP3|sp\s?3
Ferrari|Purosangue|purosangue
Ferrari|LaFerrari|la\s?ferrari|fxx
Ferrari|Testarossa|testarossa
Ferrari|330 P4|p4\b
Ferrari|250|\b250\b
Ferrari|12Cilindri|12\s?cilindri
Ferrari|Roma|\broma\b
Ferrari|Enzo|\benzo\b
Ferrari|512|\b512
Ferrari|365|\b365
Maserati|MC12|mc\s?12
Maserati|MC20 / GT2|mc\s?20|maserati
McLaren|MCL35M|mcl\s?35
McLaren|MCL36|mcl\s?36
McLaren|MCL38|mcl\s?38
McLaren|MCL39|mcl\s?39
McLaren|MCL60|mcl\s?60
McLaren|MP4/4|mp4/4
McLaren|MP4/5B|mp4/5
McLaren|MP4/6|mp4/6
McLaren|F1 GTR|f1 gtr
McLaren|Senna GTR|senna gtr
McLaren|Senna|mclaren senna|senna(?=.*(?:mclaren|cerulean|shmee))
McLaren|720S GT3|720\s?s.{0,4}gt3
McLaren|720S|720\s?s
McLaren|750S|750\s?s
McLaren|765LT|765
McLaren|P1 GTR|p1 gtr
McLaren|P1|mclaren p1|\bp1\b
McLaren|W1|mclaren w1
McLaren|Artura|artura
McLaren|Speedtail|speedtail
McLaren|Solus GT|solus
McLaren|600LT|600\s?lt
McLaren|F1|mclaren.{0,8}f1\b
Red Bull Racing|RB18|rb\s?18
Red Bull Racing|RB19|rb\s?19
Red Bull Racing|RB20|rb\s?20
Red Bull Racing|RB21|rb\s?21
Red Bull Racing|RB16B|rb\s?16
AlphaTauri / RB|AT03|\bat\s?0?3\b
AlphaTauri / RB|AT04|\bat\s?0?4\b
AlphaTauri / RB|VCARB|vcarb
Sauber|C44 / Alfa Romeo C43|c4[1-5]\b|sauber
Haas|VF-24|\bvf-?\d\d|haas
Williams|FW46|\bfw\d\d
Alpine|A523 / A524|alpine
Tyrrell|P34|tyrrell|\bp34\b
Lotus|Type 72 / 99T F1|lotus.{0,12}(?:72|78|79|97t|98t|99t)
Lotus|Pandem Elise|elise
Lotus|Esprit|esprit
Lotus|Evija|evija
Lotus|Emira|emira
Lotus|Exige|exige
Pagani|Zonda Cinque|cinque
Pagani|Zonda Revolución|revoluci
Pagani|Zonda Tricolore|zonda.{0,6}tricolore
Pagani|Zonda HP Barchetta|barchetta
Pagani|Zonda Uno|zonda uno
Pagani|Zonda F|zonda f\b
Pagani|Zonda R|zonda r\b
Pagani|Zonda|zonda
Pagani|Huayra BC|huayra.{0,4}bc
Pagani|Huayra R|huayra.{0,3}r\b
Pagani|Huayra Roadster|huayra.{0,4}roadster
Pagani|Huayra|huayra
Pagani|Imola|imola
Pagani|Utopia|utopia
Koenigsegg|Agera RS|agera
Koenigsegg|CC850|cc\s?850
Koenigsegg|Gemera|gemera
Koenigsegg|Jesko|jesko
Koenigsegg|One:1|one:1
Koenigsegg|Regera|regera
Bugatti|Chiron|chiron
Bugatti|Bolide|bolide
Bugatti|Centodieci|centodieci
Bugatti|Divo|divo
Bugatti|EB110|eb\s?110
Bugatti|La Voiture Noire|voiture
Bugatti|Mistral|mistral
Bugatti|Tourbillon|tourbillon
Bugatti|Veyron|veyron
Bugatti|Vision GT|vision
Bugatti|W16|w\s?16
Chevrolet|Corvette C8.R / Z06 GT3.R|c8\.?\s?r\b|z06.{0,4}gt3|gt3\.?r
Chevrolet|Corvette Z06 / ZR1 (C8)|z\s?06|zr\s?1|e-?ray
Chevrolet|Corvette C3 Greenwood|greenwood|corvette.{0,6}c3
Chevrolet|Corvette C7.R|c7
Chevrolet|Corvette (C2)|corvette.{0,12}(?:1963|1964|split)|\bc2\b
Chevrolet|Corvette Stingray (C8)|corvette|stingray
Chevrolet|Silverado|silverado
Chevrolet|Camaro|camaro
Chevrolet|Cruze WTCC|cruze
Chevrolet|C-10|c-?10\b
Cadillac|V-Series.R|v-?series
Cadillac|DPi-V.R|dpi
Cadillac|Escalade|escalade
Ford|GT40|gt\s?40
Ford|GT LMGTE / GTLM|ford gt.{0,6}(?:lm|gte)|gtlm|lmgte
Ford|GT Mk II|gt mk|mk\s?ii.{0,10}ford gt
Ford|GT|ford gt\b
Ford|Mustang GTD|gtd\b(?=.*(?:mustang|ford))|mustang gtd
Ford|Mustang GT3|mustang gt3
Ford|Mustang GT4|mustang gt4
Ford|Mustang Dark Horse|dark horse
Ford|Shelby GT500 Dragon Snake|dragon\s?snake
Ford|Mustang Shelby GT500 (1967)|(?:1967|\b67\b|eleanor).{0,20}(?:shelby|mustang)|shelby mustang gt500|pop.?race.{0,20}gt500
Ford|Mustang Shelby GT500|gt\s?500
Ford|Mustang Shelby GT350R|gt\s?350
Ford|Hoonicorn|hoonicorn
Ford|Mustang|mustang
Ford|Escort RS Cosworth|escort.{0,6}rs|escort
Ford|Sierra RS Cosworth|sierra
Ford|RS200|rs\s?200
Ford|Puma Rally1|puma
Ford|Fiesta RS|fiesta
Ford|Focus RS WRC|focus
Ford|Bronco|bronco
Ford|F-150 / F-Series|f-?\s?\d50\b
Ford|XB Falcon GT|falcon
Ford|Crown Victoria|crown vic
Shelby|Cobra|cobra
Lincoln|Capri 1954|capri
Lincoln|Continental|lincoln
Dodge|Challenger|challenger
Dodge|Charger|charger
Dodge|Viper ACR|viper
Dodge|Van|dodge.{0,8}van
Jaguar|C-X75|x\s?-?75
Jaguar|E-Type|e-?type
Jaguar|XJ6|\bxj
Jaguar|XJR-9|xjr
Land Rover|Defender 90|defender\s?90|defender.{0,10}\b90\b
Land Rover|Defender 110|defender\s?110|defender.{0,10}\b110\b
Land Rover|Defender 130|defender.{0,8}130
Land Rover|Defender|defender
Land Rover|Discovery|discovery
Land Rover|Range Rover|range rover
Lancia|Delta HF Integrale|delta|integrale
Lancia|Stratos HF|stratos
Lancia|037 Rally|037
Kimera|EVO37 / EVO38|kimera|evo\s?3[78]
Fiat|131 Abarth|131
Fiat|Abarth 124 RGT|\b124\b
Abarth|595|abarth|\b595\b
Alfa Romeo|Giulia GTA / GTAm|giulia|gtam?\b
Alfa Romeo|33 Stradale|stradale
Alfa Romeo|155 V6 TI|\b155\b
Alfa Romeo|F1|alfa romeo
Peugeot|9X8|9x8
Peugeot|205|\b205\b
Peugeot|208|peugeot
Renault|5 Turbo|renault|\br5\b|maxi turbo
Citroën|2CV|2\s?cv
Citroën|C3 / DS3 WRC|citro[eë]n
Volvo|850 Estate|\b850\b
Volvo|240 Turbo|\b240\b
Volvo|242|\b242\b
Saab|900 Turbo|saab
Opel|Kadett GSi|opel|kadett
Hyundai|i20 N Rally1|i20
Hyundai|i30 N TCR|i30
Hyundai|Elantra N|elantra|avante
Hyundai|Ioniq 5 N|ioniq\s?5
Hyundai|Ioniq 6 N|ioniq
Hyundai|N Vision 74|vision 74
Hyundai|Kona N|kona
Hyundai|Casper|casper
Hyundai|Staria|staria
Hyundai|Hyundai|hyundai
Kia|EV / Stinger|\bkia\b
Hongqi|Hongqi|hongqi
Yangwang|U7|yangwang u7
Yangwang|U9|yangwang|\bu9x?\b
NIO|EP9|\bep\s?9\b|\bnio\b
Western Star|49X|western star|49x
Peterbilt|389|peterbilt
Dallara|F3|dallara|formula 3
Rover|Mini Cooper|mini cooper|\bcooper\b
Ducati|Panigale / Diavel|ducati|panigale
Sikorsky|S-58T Helicopter|sikorsky|helicopter
GMA|T.50|\bt\.?\s?50\b|\bt\.33
Rolls-Royce|Rolls-Royce|rolls
Apollo|Intensa Emozione|apollo|\bie\b
Scania|Transporter|scania
Honda|NSX|nsx
Honda|NS-X Prototype|ns-x
Honda|Super-One|super-?one
Kaido House|Kaido Star|kaido star|kh-?47
AMC|Hornet X|hornet
Toleman|TG184|toleman|tg184
Kart|Racing kart|\bkart\b
Cadillac|Eldorado|eldorado
Mercedes-Benz|560 SEC|560\s?sec
Mercedes-Benz|AMG S 63|s\s?63
Mercedes-Benz|AMG GT R|gt-?r\b
Jaguar|XKR|xkr
Volkswagen|T6 Transporter|\bt\s?6\b|transporter
Mazda|RX-2 LB-Super Silhouette|rx-?2
BMW|7 Series|7[- ]series|750li
BMW|3 Series (E90)|e90
BMW|3 Series|3[- ]series
BMW|Isetta|lsetta
BMW|320i|320\s?i
Ferrari|SF23|sf\s?23
Land Rover|Defender 110|land rover 110
Land Rover|Defender 90|land rover 90
Bentley|Continental GT3|gt3
RWB|RWB|\brwb\b
Nissan|LB-Super Silhouette Silvia (S15)|super silhouette 15
Nissan|Pandem Skyline "Pocket Bunny"|pocket bunny
Mazda|RE-Amemiya RX-7 "Super G"|super g\b
Tuk-Tuk|Auto rickshaw|tuk-?tuk
BMW|328 Hommage|328 hommage
BMW|2002 Hommage|2002 hommage
Firefly|Firefly|firefly
"""

RULES = []
for _line in _TABLE.strip().splitlines():
    _make, _model, _pattern = _line.split("|", 2)
    RULES.append((_make, _model, re.compile(_pattern, re.I)))
MAKES = {make for make, _, _ in RULES}
# A make named in the text beats rules of other makes ("Pagani ... Imola" but also "Mercedes ... 190 E")
_NAMED = [(make, re.compile(r"\b(?:" + words + r")\b", re.I)) for make, words in {
    "Porsche": "porsche|singer", "Nissan": "nissan|skyline|nismo", "Datsun": "datsun", "Honda": "honda|spoon|mugen", "Acura": "acura", "Toyota": "toyota", "Lexus": "lexus",
    "Mazda": "mazda|eunos", "Mitsubishi": "mitsubishi|lancer", "Subaru": "subaru", "Suzuki": "suzuki", "BMW": "bmw", "Mercedes-Benz": r"mercedes\S*|maybach", "Brabus": "brabus", "Audi": "audi",
    "Volkswagen": "volkswagen|vw", "Bentley": "bentley", "Aston Martin": "aston martin", "Lamborghini": "lamborghini|lamborgini", "Ferrari": "ferrari", "Maserati": "maserati", "McLaren": "mclaren",
    "Red Bull Racing": "red bull racing|oracle red bull", "AlphaTauri / RB": "alphatauri|vcarb", "Pagani": "pagani", "Koenigsegg": "koenigsegg", "Bugatti": "bugatti", "Chevrolet": "chevrolet|corvette",
    "Cadillac": "cadillac", "Ford": "ford", "Lincoln": "lincoln", "Dodge": "dodge", "Jaguar": "jaguar", "Land Rover": "land rover|range rover", "Lancia": "lancia", "Alfa Romeo": "alfa romeo",
    "Peugeot": "peugeot", "Renault": "renault", "Citroën": "citro[eë]n", "Volvo": "volvo", "Saab": "saab", "Opel": "opel", "Hyundai": "hyundai", "RUF": "ruf", "Lotus": "lotus", "Fiat": "fiat",
    "Hongqi": "hongqi", "Yangwang": "yangwang", "NIO": "nio", "Hino": "hino", "Shelby": "shelby cobra", "Kimera": "kimera", "Western Star": "western star", "Scania": "scania"}.items()]


SISTERS = [{"Nissan", "Datsun"}, {"Honda", "Acura"}, {"Ford", "Shelby"}, {"Toyota", "Lexus"}, {"Porsche", "RUF"}, {"Mercedes-Benz", "Brabus"}, {"Fiat", "Abarth"}, {"Lancia", "Kimera"}, {"Porsche", "Toyota"}]


def identify(name, hint=""):
    """('Porsche', '911 (992) GT3 R') for a product name; empty strings when unknown."""
    name = re.sub(r"#\s?\d{1,3}\b", " ", name)  # a race number: "#918" is no 918 Spyder
    name = re.sub(r"\bporsche (?:centrum|centre|zentrum)\b", " ", re.sub(r"[★☆*]", " ", name).replace("‑", "-"), flags=re.I)  # a dealer, not the car
    named = [make for make, words in _NAMED if words.search(name)]
    for first in ("Brabus", "Western Star", "Scania"):  # the tuner, and the truck that carries another car
        if first in named:
            named = [first]
    for make, model, pattern in RULES:
        if (not named or make in named) and pattern.search(name):
            return make, model
    if hint and not named:  # what a source's own "make" column says, when the name alone is not enough
        named = [make for make, words in _NAMED if words.search(hint)]
    for make, model, pattern in RULES if named else ():  # a "Nissan 280ZX" is filed under Datsun
        if any({make, n} in SISTERS for n in named) and pattern.search(name):
            return make, model
    return (named[0], "") if named else ("", "")
