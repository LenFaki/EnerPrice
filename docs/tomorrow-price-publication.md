# Morgenprijzen eerder ophalen / Earlier tomorrow prices

In voorbereiding voor de volgende release; niet aanwezig in 2.7.6.

## Nederlands

EnerPrice gebruikt standaard Nord Pool, daarna Energy-Charts en alleen als je dit zelf hebt ingeschakeld ENTSO-E met je API-token. Enever is geen prijsbron van EnerPrice. Een bron kan vandaagprijzen leveren terwijl morgenprijzen daar nog ontbreken.

De normale API-controle blijft ieder uur op minuut 7. Daarnaast controleert EnerPrice vanaf 12:00 tot middernacht in `Europe/Amsterdam` om de vijf minuten op minuten 2, 7, 12, 17, enzovoort, zolang een volledige morgenreeks ontbreekt. Dit venster volgt Nederlandse tijd, inclusief zomer-/wintertijd, ook als Home Assistant in een andere tijdzone draait. Buiten dit venster blijft de uurcontrole actief. De extra controles gebruiken dezelfde coordinator en stoppen zodra de volledige morgenreeks beschikbaar is; de normale uurcontrole blijft bestaan. Statusupdates op uur-/kwartiergrenzen doen geen API-opvraag.

Vanaf 12:00 probeert EnerPrice ook de volgende ingeschakelde bron wanneer de eerste vandaagprijzen heeft maar geen volledige morgenreeks. Zodra een bron vandaag en een volledige morgen levert, wordt zijn complete snapshot gebruikt. Vandaag en morgen worden niet uit verschillende bronnen of prijsresoluties samengesteld. De weergegeven bron en het fallbackattribuut horen bij deze keuze. Een latere update kan terugkeren naar de voorkeursbron als die dan compleet is. Als geen bron een volledige morgen levert, blijven de vandaagprijzen van de eerste bruikbare bron beschikbaar.

Een volledige morgenreeks bevat precies alle uur- of kwartierintervallen van de volgende Nederlandse kalenderdag. Dit zijn 23, 24 of 25 uren, of 92, 96 of 100 kwartieren. Ontbrekende intervallen, dubbele tijdstippen, verkeerde datums, tijdstippen zonder tijdzone en niet-eindige bedragen tellen niet als gepubliceerd. Zo'n morgenreeks wordt nog niet aan grafieken en adviezen aangeboden. Negatieve en nulprijzen blijven geldig.

Als morgen nog niet is gepubliceerd, is dat geen fout in de vandaagprijzen. Een storing bij een extra bron wordt alleen op debugniveau gemeld zolang vandaag beschikbaar blijft. Het bestaande gedrag bij uitval van alle vandaagbronnen en de datumgebonden cache blijft gelden. Bij langdurige ontbrekende publicatie zijn extra API-aanvragen nodig; normaal vervallen die zodra morgen compleet is.

Er is geen garantie op prijzen om 13:00 of binnen exact vijf minuten. Publicatie en storingen bij de bronnen, netwerkvertragingen, request-retries en Home Assistant kunnen voor vertraging zorgen. Dit verkort de eigen wachttijd en benut een andere beschikbare bron; het versnelt de marktpublicatie niet. Er zijn geen gewijzigde tarieven of extra instellingen nodig.

## English

Prepared for the next release, not included in 2.7.6. Keep the hourly API refresh at minute 7 and add five-minute checks (minutes 2, 7, 12, …, 57) from noon until midnight Europe/Amsterdam while a complete next-day series is missing. Extra checks stop after publication; interval-boundary state updates remain local.

After noon, continue to the next enabled provider even when the preferred provider already supplies today prices. Select a whole provider snapshot with a complete tomorrow, keeping source attribution and raw resolution consistent. If none has a complete tomorrow, retain the first usable today. ENTSO-E remains opt-in; Enever is not used. Incomplete, duplicate, wrong-date or invalid next-day series are withheld. Validate full hourly/quarter-hour coverage across 23/24/25-hour DST days. Secondary errors while today remains usable are debug-only.

No guaranteed publication time or exact five-minute latency: upstream publication, outages, request retries and runtime scheduling still apply. More API requests are made only while tomorrow remains unavailable in the afternoon/evening. Existing supplier amounts and configuration remain valid.
