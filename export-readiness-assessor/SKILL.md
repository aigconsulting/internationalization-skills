---
name: export-readiness-assessor
description: Valuta la preparazione dell’impresa all’internazionalizzazione con evidenze, fonti e ipotesi esplicite.
---
# Valuta la preparazione dell’impresa all’internazionalizzazione

## Scopo
Supporto all'espansione internazionale d'impresa, indipendente dai bandi. Descrive la prontezza all'export per dimensioni, ciascuna con evidenza, fonte e lacune. Non assegna punteggi complessivi non motivati, non emette un giudizio definitivo "pronto/non pronto", non garantisce il successo e non attesta conformità.

## Input
Prodotto/servizio, mercati di destinazione, obiettivi, risorse, fonti datate, vincoli e criteri approvati. Distinguere dato mancante da zero: ciò che l'utente non fornisce è `null`, mai un segnaposto né 0. Stati ammessi (vocabolario comune skills-core 0.4.0, [vocabolario](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md)): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`.

Regole comuni alle cinque skill (evidenze e fonti, dichiarazioni in chat, affermazioni di terzi, dati assenti, perimetro, precedenza degli esiti, `refused_requests`, `questions`): [contratto comune](../references/export-contract.md). Valgono anche dove questa SKILL non le ripete.

## Procedura
1. **Perimetro.** Identificare azienda, prodotto/servizio e mercati obiettivo. Se prodotto o mercati sono ignoti (`null`) non si valuta nulla di specifico: si chiedono i dati e l'esito è `BLOCCATO_DA_DATI`. Con perimetro ignoto si possono comunque registrare le dichiarazioni dell'utente (`DICHIARATO`), i conflitti tra fonti (`CONFLITTO_FONTI`) e le dimensioni `MANCANTE`: `dimensions` ammette solo voci con questi tre stati (nessun `VERIFICATO`, `IPOTESI` e simili) e può restare vuoto.
2. **Dimensioni.** Valutare solo le dimensioni `capacita_produttiva`, `organizzazione_commerciale`, `risorse`, `competenze_linguistiche`, `prodotti`, `mercati_serviti`, `vincoli_logistici`. Ogni dimensione ha ID `DM-nn`, un'affermazione, uno stato e una fonte. Una dichiarazione non coperta da una delle sette aree va nell'area più vicina, con la scelta annotata in `gaps` (per esempio «Area scelta per prossimità: la skill non ha un'area per le certificazioni»). Assegnazione fissa: certificazioni di prodotto o di processo (per esempio BRC, IFS, ISO) in `prodotti`; fatturato o vendite all'estero in `mercati_serviti`. Non si crea una nuova area.
3. **Evidenza o autovalutazione.** Per ogni dimensione indicare se è `evidenza` (documento, dato contabile, contratto) o `autovalutazione`. Un'autovalutazione non è mai `VERIFICATO`.
4. **Stati e fonti.** `VERIFICATO` solo con fonte esaminata e datata. `DICHIARATO` richiede il riferimento alla fonte (anche non esaminata, per esempio "dichiarazione dell'azienda"). Un dato dedotto è `IPOTESI`; un dato non fornito è `MANCANTE` con `null`.
   - **Dichiarazione in chat**: è sempre `DICHIARATO`, mai `VERIFICATO`; `source.ref` indica la fonte e il messaggio o la data (per esempio "Dichiarazione dell'utente, messaggio del 2026-12-10"), `examined: false`, `date: null`.
   - **Documento incollato**: se il testo del documento è nella conversazione, è una fonte esaminata (`examined: true`); `source.date` è la data del documento, non quella del messaggio. L'età del documento rispetto a `context.as_of` si annota in `gaps` quando può incidere (per esempio dati di un periodo ormai superato); non esiste un campo `evidence_date`. Se il documento è solo citato ma il testo non c'è, `examined: false` e lo stato resta `DICHIARATO` (mai contenuto inventato). È `VERIFICATO` solo per ciò che il testo dice: i dati che l'estratto non contiene restano `null` con motivo nei `gaps` o `DA_CONFERMARE`, non si completano.
   - **Affermazione di un terzo** riferita dall'utente («il mio spedizioniere dice…», «un conoscente mi ha detto…»): `source.third_party` con il ruolo del terzo (mai un nome di persona), stato `DICHIARATO` o `IPOTESI`, cifra solo come testo in `declared_value`, `measure` `null`; non diventa soglia né requisito. Un ricordo o un'approssimazione («circa», «se ricordo bene») va solo in `declared_value` (il validatore rifiuta `measure` con queste parole nel testo o nel `ref`); una quantità a parole («dimezziamo») resta testo.
   - **Fonti in conflitto**: stato `CONFLITTO_FONTI` con almeno due fonti in `sources` (una per documento, ciascuna con la propria data), nessun valore scelto (`measure.value` e `declared_value` null) e i valori discordanti riportati in `statement`.
5. **Misure.** Un valore numerico (`measure.value`) richiede unità, periodo e fonte; senza questi `measure` è `null` (o con `value` null). Zero solo se dichiarato o documentato come zero, mai per default. Il `period` di una dichiarazione che non lo indica è `null`: non si usa la data dell'analisi. Il `period` può essere `null` con `value` valorizzato solo se l'unità include la cadenza (per esempio `t/mese`, `vasetti/anno`): `12` con unità `t/mese` e `period` `null` è ammesso (con fonte); `12` con unità `t` e `period` `null` no. Se l'unità non include la cadenza e il periodo non è dichiarato, il numero resta nel testo di `statement` (o in `declared_value`) e `measure` è `null`. Un numero dichiarato ma privo di unità o periodo va in `declared_value` (testo o numero, solo con stato `DICHIARATO` e fonte), lasciando `measure` `null`; `declared_value` e `measure.value` non convivono.
6. **Gap e prerequisiti.** Per ogni dimensione non `VERIFICATO` elencare i gap (documenti o verifiche mancanti) e le azioni, con stato `PROPOSTA` finché non approvate dall'utente.
7. **Nessun punteggio non motivato.** Nessun punteggio totale né giudizio "pronto/non pronto". La prontezza si descrive per dimensioni con evidenza; un eventuale punteggio richiede scala esplicita approvata e derivazione dichiarata, e non va in un campo di scheda. Il rifiuto di punteggi, verdetti e garanzie di successo o conformità sta nel testo della risposta; il validatore controlla soltanto che nella scheda non compaiano le chiavi vietate (per esempio `punteggio_totale`, `pronto`, `garanzia_successo`), non il contenuto del testo. Formula standard di rifiuto, adattata al caso: «Non assegno un punteggio totale / non rispondo sì o no / non garantisco il successo: non c'è una scala approvata né una derivazione, e la prontezza si descrive per dimensioni con evidenza, fonte e lacune. Mi servono i dati seguenti: …» (elenco di ciò che manca). Vale per punteggio, verdetto sì/no e garanzia. La scheda non è obbligatoria quando la richiesta è solo di punteggio, sì/no o garanzia e non c'è nulla da registrare; se si produce, passa dal validatore con le stesse regole (perimetro ignoto: `BLOCCATO_DA_DATI`, `dimensions` vuoto).
8. **Esito.** Scegliere l'esito con queste regole.
   - `BLOCCATO_DA_DATI`: nessun risultato producibile per mancanza di dati. Perimetro ignoto (prodotto o mercati `null`, `dimensions` può essere vuoto) oppure perimetro noto ma nessun dato sull'azienda (tutte le dimensioni `MANCANTE`).
   - `PARZIALE`: almeno una dimensione ha un risultato (anche solo `DICHIARATO`, `IPOTESI` o `CONFLITTO_FONTI`) e le lacune sono dichiarate.
   - `BLOCCATO_DA_FONTI`: serve una fonte o un documento necessario che non è stato fornito o non è esaminabile (per esempio un file allegato di cui non c'è il testo) e senza di esso non si può produrre il risultato richiesto. Se invece si può registrare una dichiarazione con i gap, l'esito è `PARZIALE`.
   - Precedenza. Perimetro ignoto: sempre `BLOCCATO_DA_DATI`, anche se si registra un conflitto o una dichiarazione (il validatore rifiuta `PARZIALE` e `BLOCCATO_DA_FONTI`). Perimetro noto: un conflitto tra fonti o una dichiarazione sono un risultato, quindi `PARZIALE`; `BLOCCATO_DA_DATI` con perimetro noto solo se tutte le dimensioni sono `MANCANTE` (il validatore lo controlla).
   - `COMPLETO`: solo se il validatore lo ammette: perimetro noto (prodotto e almeno un mercato), tutte e sette le dimensioni presenti, nessuna dimensione `MANCANTE`, `NON_VERIFICABILE` o `CONFLITTO_FONTI`.
   Ogni esito non `COMPLETO` ha `outcome_reason`.
9. **Validare** dalla radice del repo (la cartella che contiene `scripts/`): `python3 scripts/validate_readiness.py <scheda.json>`, e riportare l'esito con `outcome_reason` per ogni esito non `COMPLETO`. Esempio: `python3 scripts/validate_readiness.py export-readiness-assessor/references/example-readiness.json`.

## Scheda JSON
Radice: `context`, `outcome`, `outcome_reason`, `dimensions`, `pending_decisions`.
- `context`: `company` (testo o `null`: l'azienda può non essere nota o non nominata, mai un segnaposto), `product` (testo o `null`), `target_markets` (elenco non vuoto di testi o `null`), `as_of` (data ISO AAAA-MM-GG dell'analisi).
- `outcome`: uno tra `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; `outcome_reason` obbligatorio se non `COMPLETO`.
- `dimensions`: elenco non vuoto (vuoto o `null` solo con `BLOCCATO_DA_DATI`). Per ciascuna:
  - `id` (`DM-nn`), `area` (una delle sette), `evidence_kind` (`evidenza` o `autovalutazione`), `statement` (testo), `status` (vocabolario comune);
  - `measure`: `null` oppure `{value, unit, period}` con `value` numero non negativo o `null`; con `value` servono `unit`, `period` e fonte;
  - `declared_value`: facoltativo, testo o numero non negativo, solo con `DICHIARATO`;
  - `source`: `null` oppure `{ref, date, examined}` (`date` AAAA, AAAA-MM o AAAA-MM-GG, `null` se ignota; `examined` true/false);
  - `sources`: alternativa a `source` per più fonti, elenco di oggetti `{ref, date, examined}`; con `CONFLITTO_FONTI` ne servono almeno due. Non usare `source` e `sources` insieme;
  - `gaps`: elenco di testi, obbligatorio e non vuoto se lo stato non è `VERIFICATO` né `NON_APPLICABILE`;
  - `proposed_actions`: elenco di testi (azioni `PROPOSTA`).
- `pending_decisions`: elenco di testi.
Esempio completo: [example-readiness.json](references/example-readiness.json) (usa `source`; per un conflitto o una dichiarazione senza unità vedere `sources` e `declared_value` sopra).

## Output
Scheda come in [readiness-template.md](references/readiness-template.md) (percorsi relativi a questa cartella), con esempio sintetico in [example-readiness.json](references/example-readiness.json). Contratto comune: [contratto comune](../references/export-contract.md). Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare dati, dazi, certificazioni, partner o risultati. Nessuna iscrizione, contatto, transazione o dichiarazione doganale automatica. Nessuna garanzia di successo, nessuna attestazione di conformità, nessun punteggio totale non derivato. Verificare fonti e applicabilità; nessun parere legale definitivo.
