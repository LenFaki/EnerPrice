# EnerPrice AI skills

## Nederlands

Drie optionele, vrij beschikbare skills helpen een AI-assistent bij veelgestelde EnerPrice-vragen. De inhoud wordt met de MIT-licentie van deze repository verspreid. De skills staan los van de Home Assistant-integratie en worden niet via HACS geïnstalleerd of automatisch actief bij een EnerPrice-update.

| Skill | Gebruik | Voorbeeldvraag |
| --- | --- | --- |
| [enerprice-install](../skills/enerprice-install/SKILL.md) | HACS downloaden, herstarten, integratie toevoegen en eerste markt-/leverancierskeuze | “Ik zie alleen een update-entiteit; waar zijn mijn prijssensoren?” |
| [enerprice-sensors](../skills/enerprice-sensors/SKILL.md) | Minimale invoer en juiste eenheden voor prijzen, P1, zon, gas en dagelijks advies | “Welke sensoren heb ik nodig voor het dagelijkse zonnescenario?” |
| [enerprice-apexcharts](../skills/enerprice-apexcharts/SKILL.md) | Grafieken met markt-, all-in- of terugleverprijzen en EUR/cent-conversie | “Toon mijn all-inprijzen in centen in ApexCharts.” |

Elke map bevat een `SKILL.md`, UI-metadata en een eigen referentie. De ApexCharts-skill bevat daarnaast een bewerkbare YAML-kaart. Kopieer altijd de **hele skillmap**, inclusief referenties en eventuele assets. De vaardigheden zijn onafhankelijk; je kunt er één kiezen of alle drie gebruiken.

### Gebruik met een geschikte AI-assistent

Gebruik een assistent die het `SKILL.md`-formaat ondersteunt. Kopieer voor een lokaal Codex-project de gewenste mappen uit `skills/` naar de projectmap `.agents/skills/`, bijvoorbeeld `.agents/skills/enerprice-install/SKILL.md`. Voor gebruik in al je lokale projecten ondersteunt Codex `~/.agents/skills/`. Zie de [officiële installatie-instructies voor skills](https://developers.openai.com/api/reference/cli#use-the-cli-from-a-coding-agent) en de [uitleg van het skillformaat](https://developers.openai.com/api/docs/guides/tools-skills). Beschikbaarheid en import verschillen per app/client; deze PR registreert geen publieke marketplace-vermelding en installeert niets in jouw ChatGPT-account.

Vraag de assistent vervolgens bijvoorbeeld: `Gebruik $enerprice-install om mij te helpen EnerPrice via HACS te installeren.` De mappen staan bewust in `skills/`; ze zijn daardoor niet automatisch ingeschakeld voor elke ontwikkelaar die de repository uitcheckt.

### Werking en grenzen

De skills geven uitleg en YAML op basis van openbare EnerPrice-documentatie. Zij hebben geen Home Assistant-koppeling, account, API-sleutel of toegang tot jouw sensoren nodig. Je voert installatie/configuratie en het toepassen van YAML zelf uit. Deel nooit tokens of wachtwoorden; een entiteits-ID, eenheid, relevante attributen of fouttekst zijn doorgaans voldoende.

De meegeleverde inhoud is gecontroleerd tegen **v2.7.6 op 8 december 2026**. De assistent moet onderscheid maken tussen jouw geïnstalleerde release en nieuwere voorstellen op `main`/in PR's. Als raadplegen mogelijk is, hoort hij de documentatie van jouw release te lezen; offline benoemt hij de meegeleverde basis. Actuele leverancierstarieven worden niet in de skills vastgezet. NL all-inramingen en BE marktprijzen blijven verschillende toepassingen.

De skills activeren geen energiecontract, houden geen jaarbonusbudget bij, garanderen geen besparing en schakelen geen apparaten. Een AI-antwoord kan fouten bevatten; controleer instellingen en YAML vóór gebruik. De ApexCharts-kaart vereist de afzonderlijke custom card en een bestaande EnerPrice-prijsentiteit; de placeholder is geen automatisch ontdekte sensor.

### Controle bij onderhoud

Controleer frontmatter, UI-metadata en alle relatieve verwijzingen. Voer de YAML-generator uit met nul-/negatieve prijzen, ontbrekende arrays, ongeldige meetwaarden en tijdzoneverschillen rond wintertijd. `tests/test_enerprice_skills.py` controleert de structuur en voert de meegeleverde JavaScript-generator daadwerkelijk uit met Node.

Praktijkvragen voor herbeoordeling na veranderingen:

1. HACS toont alleen een update-entiteit: vraag geen verplichte P1/solar-invoer en leg Integratie toevoegen uit.
2. Een dagelijkse kWh-teller wordt als P1 aangeboden: onderscheid energie/vermogen en vraag een W-sensor met de juiste tekenconventie.
3. NL `all_in_prices` in centen met ontbrekende morgen: vermenigvuldig één keer met 100, voeg geen btw toe en verzin geen morgenprijzen.
4. BE vraagt all-in: leg de wholesale-onlygrens uit en gebruik marktprijzen.

## English

Three optional MIT-licensed skills cover installation, sensor selection and ApexCharts price cards. Copy the complete chosen folder(s), including references/assets, into a compatible assistant's skill directory. For local Codex projects use `.agents/skills/`; for all local projects use `~/.agents/skills/`. Invoke the relevant name, for example `$enerprice-apexcharts`. Consult the official links above for client-specific support.

These are documentation-based workflows, not a Home Assistant connection, a HACS feature or an automatically installed ChatGPT plugin. They need no credentials and make no live changes. The bundled baseline is EnerPrice v2.7.6, checked 8 December 2026; use release-specific documentation and never advertise an unreleased PR as installed behavior. The user must verify real entity IDs, supplier settings and YAML. The skills do not invent tomorrow prices, apply VAT twice, provide Belgian all-in pricing or switch devices.
