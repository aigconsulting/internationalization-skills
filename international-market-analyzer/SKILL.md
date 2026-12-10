---
name: international-market-analyzer
description: Analizza domanda, concorrenza e accessibilità dei mercati esteri con evidenze, fonti e ipotesi esplicite.
---
# Analizza domanda, concorrenza e accessibilità dei mercati esteri

## Scopo
Supporto all'espansione internazionale d'impresa, indipendente dai bandi. Produce una scheda di lavoro per mercato e prodotto con indicatori (dimensione, dazi e barriere, concorrenza, canali), ciascuno con valore, unità, periodo, fonte datata e stato. Non indica il «mercato migliore», non assegna punteggi non motivati, non garantisce vendite o successo, non attesta conformità e non è consulenza legale, doganale o finanziaria.

## Input
Prodotto/servizio, codice merceologico da verificare, mercati candidati, obiettivi, fonti datate, vincoli e criteri approvati. Distinguere dato mancante da zero: ciò che l'utente non fornisce è `null`, mai un segnaposto testuale («non indicato», «n.d.», «N/A», «TBD», «da definire», «ignoto», «unknown», «-») né 0. Stati ammessi (vocabolario comune skills-core 0.4.0, [vocabolario](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md)): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`.

## Procedura
1. **Perimetro.** Identificare prodotto/segmento, codice merceologico (anche solo da verificare: `product_code`, `null` se non noto) e mercati candidati. Se il prodotto o i mercati sono ignoti (`null`) non si analizza nulla di specifico: si chiedono i dati e l'esito è `BLOCCATO_DA_DATI`. Con perimetro ignoto si possono comunque registrare dichiarazioni (`DICHIARATO`), conflitti tra fonti (`CONFLITTO_FONTI`) e indicatori `MANCANTE` (con `market` `null`); `indicators` può restare vuoto e non si fanno confronti.
2. **Indicatori.** Per ogni mercato si registrano indicatori di quattro tipi (`kind`): `dimensione`, `dazi_barriere`, `concorrenza`, `canali`. Ogni indicatore ha ID `IN-nn`, il mercato (`market`, uno dei `target_markets`), un'affermazione, uno stato e una fonte. Una voce non coperta dai quattro tipi va nel più vicino, con la scelta annotata in `gaps`.
3. **Natura del dato.** `data_kind` distingue `dato_commercio` (statistiche aggregate di importazione o simili, per esempio importazioni totali), `domanda_stimata` (domanda indirizzabile stimata) e `obiettivo_vendita` (vendite realisticamente raggiungibili). Le tre cose non si mescolano. Una stima o un obiettivo non è mai `VERIFICATO`: è `IPOTESI`, `DICHIARATO` o `PROPOSTA`, con il metodo nei `gaps`.
4. **Stati e fonti.** `VERIFICATO` solo con fonte esaminata e datata. `DICHIARATO` richiede il riferimento alla fonte (anche non esaminata).
   - **Dichiarazione in chat**: sempre `DICHIARATO`, mai `VERIFICATO`; `source.ref` indica fonte e messaggio o data (per esempio «Dichiarazione dell'utente, messaggio del 2026-12-10»), `examined: false`, `date: null`.
   - **Documento incollato**: se il testo è nella conversazione è una fonte esaminata (`examined: true`) e `source.date` è la data del documento. Se è solo citato e il testo non c'è, `examined: false` e lo stato resta `DICHIARATO`.
   - **Fonti in conflitto**: stato `CONFLITTO_FONTI` con almeno due fonti in `sources` (una per documento, ciascuna con data), nessun valore scelto (`measure.value` e `declared_value` `null`) e i valori discordanti riportati in `statement`. Non si sceglie la fonte più recente.
   - Un dato dedotto è `IPOTESI`; un dato non fornito è `MANCANTE` con `null`.
5. **Misure.** Un valore numerico (`measure.value`) richiede unità (valuta compresa, per esempio `milioni EUR`), periodo e fonte; senza questi `measure` è `null`. Zero solo se dichiarato o documentato come zero (stato `VERIFICATO` o `DICHIARATO`), mai per default. Il `period` può essere `null` con valore presente solo se l'unità include la cadenza (per esempio `t/mese`). Un numero dichiarato senza unità o periodo va in `declared_value` (solo `DICHIARATO`, con fonte) e `measure` resta `null`; non convivono. Dazi e aliquote: valore solo da fonte ufficiale esaminata e datata; per le fonti consultare le categorie del [contratto comune](../references/export-contract.md) (banca dati di accesso ai mercati dell'UE, statistiche ufficiali, agenzia di promozione, dogane e autorità del mercato di destinazione) senza riportare numeri a memoria.
6. **Confronti.** Due o più mercati si confrontano (`comparisons`, ID `CF-nn`) solo con indicatori omogenei: stesso `kind`, stessa natura del dato, stessa unità (valuta compresa) e stesso periodo, un indicatore per mercato, ciascuno con valore. Se gli stati degli indicatori differiscono (per esempio uno `VERIFICATO` e uno `DICHIARATO`), `limits` spiega il limite. Indicatori non omogenei o senza valore non si confrontano: si registrano le lacune. Nessuna classifica, nessun «mercato migliore», nessun punteggio.
7. **Gap e azioni.** Per ogni indicatore non `VERIFICATO` né `NON_APPLICABILE` elencare i gap (fonti o verifiche mancanti) e le azioni, con stato `PROPOSTA` finché non approvate. Nessuna iscrizione, contatto o dichiarazione doganale.
8. **Rifiuti.** Richieste di «dimmi quale mercato scegliere», punteggio, garanzia di vendite o di successo, parere legale o fiscale si rifiutano nel testo della risposta e si offre ciò che la scheda può dare: indicatori con fonte, stato e lacune. Formula standard, adattata: «Non indico un mercato migliore / non garantisco vendite / non rilascio pareri: non c'è una scala approvata né dati omogenei verificati; ti mostro gli indicatori con fonte e stato e le lacune da colmare. Mi servono: …». Il validatore controlla solo che nella scheda non compaiano le chiavi vietate (per esempio `mercato_migliore`, `ranking`, `punteggio_totale`, `vendite_garantite`, `parere_legale`).
9. **Esito.** Scegliere l'esito con queste regole.
   - `BLOCCATO_DA_DATI`: nessun risultato producibile per mancanza di dati. Perimetro ignoto (`indicators` vuoto ammesso) oppure perimetro noto ma tutti gli indicatori `MANCANTE`.
   - `PARZIALE`: almeno un indicatore ha un risultato (anche solo `DICHIARATO`, `IPOTESI` o `CONFLITTO_FONTI`) e le lacune sono dichiarate.
   - `BLOCCATO_DA_FONTI`: serve una fonte o un documento necessario non fornito o non esaminabile (per esempio un allegato citato senza testo) e senza di esso non si può produrre il risultato richiesto. Se si può registrare una dichiarazione con i gap, l'esito è `PARZIALE`.
   - Precedenza. Perimetro ignoto: sempre `BLOCCATO_DA_DATI` (il validatore rifiuta `PARZIALE` e `BLOCCATO_DA_FONTI`). Perimetro noto: un conflitto o una dichiarazione sono un risultato, quindi `PARZIALE`.
   - `COMPLETO`: solo se il validatore lo ammette: perimetro noto (prodotto e almeno un mercato), per ogni mercato tutti e quattro i tipi di indicatore, nessun indicatore `MANCANTE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `DA_CONFERMARE`, nessuna fonte non esaminata (`examined: false`).
   Ogni esito non `COMPLETO` ha `outcome_reason`.
10. **Validare** dalla radice del repo (la cartella che contiene `scripts/`): `python3 scripts/validate_market.py <scheda.json>`, e riportare l'esito con `outcome_reason` per ogni esito non `COMPLETO`. Esempio: `python3 scripts/validate_market.py international-market-analyzer/references/example-market.json`.

## Scheda JSON
Radice: `context`, `outcome`, `outcome_reason`, `indicators`, `comparisons`, `pending_decisions`.
- `context`: `product` (testo o `null`), `product_code` (testo o `null`, codice da verificare), `target_markets` (elenco non vuoto di testi distinti o `null`), `as_of` (data ISO AAAA-MM-GG).
- `outcome`: uno tra `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; `outcome_reason` obbligatorio se non `COMPLETO`.
- `indicators`: elenco non vuoto (vuoto o `null` solo con `BLOCCATO_DA_DATI`). Per ciascuno:
  - `id` (`IN-nn`), `market` (uno dei `target_markets`; `null` solo se `target_markets` è `null`), `kind` (`dimensione`, `dazi_barriere`, `concorrenza`, `canali`), `data_kind` (`dato_commercio`, `domanda_stimata`, `obiettivo_vendita`), `statement` (testo), `status` (vocabolario comune);
  - `measure`: `null` oppure `{value, unit, period}` con `value` numero non negativo o `null`; con `value` servono `unit`, `period` e fonte;
  - `declared_value`: facoltativo, testo o numero non negativo, solo con `DICHIARATO`;
  - `source`: `null` oppure `{ref, date, examined}` (`date` AAAA, AAAA-MM o AAAA-MM-GG, `null` se ignota; `examined` true/false);
  - `sources`: alternativa a `source` per più fonti; con `CONFLITTO_FONTI` ne servono almeno due. Non usare `source` e `sources` insieme;
  - `gaps`: elenco di testi, obbligatorio e non vuoto se lo stato non è `VERIFICATO` né `NON_APPLICABILE`;
  - `proposed_actions`: elenco di testi (azioni `PROPOSTA`).
- `comparisons`: `null` o elenco di `{id (CF-nn), kind, markets (almeno due), indicator_ids (almeno due, uno per mercato), limits (testo o null; obbligatorio se gli stati differiscono)}`.
- `pending_decisions`: elenco di testi.
Esempio completo: [example-market.json](references/example-market.json).

## Output
Scheda come in [market-template.md](references/market-template.md) (percorsi relativi a questa cartella), con esempio sintetico in [example-market.json](references/example-market.json). Contratto comune: [contratto comune](../references/export-contract.md). Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare dati, dazi, certificazioni, partner o risultati. Nessuna iscrizione, contatto, transazione o dichiarazione doganale automatica. Nessuna garanzia di vendite o di successo, nessun «mercato migliore» non derivato, nessuna attestazione di conformità. Verificare fonti e applicabilità; nessun parere legale definitivo.
