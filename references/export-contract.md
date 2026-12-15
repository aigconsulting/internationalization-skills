# Contratto export

Regole comuni alle cinque skill del repository (export-compliance-navigator, export-readiness-assessor, international-market-analyzer, export-plan-designer, market-entry-strategist). Ogni SKILL.md le richiama; i validatori le applicano con il modulo comune `scripts/export_common.py`. Dove una SKILL.md aggiunge una regola propria, la regola comune resta valida.

## Stati ed esiti
Stati dal vocabolario comune di skills-core (commit 63b2779): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`. Esiti: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`. Uno stato non si eleva per inferenza; un dato `MANCANTE` non vale zero.

## Evidenze e fonti
- **Testo incollato o allegato, esaminato e datato**: `source.examined` true, `source.date` la data del documento (non quella di consultazione, che va nel `ref`). È `VERIFICATO` **per ciò che quel testo dice**: i dati che l'estratto riporta. I dati che l'estratto non contiene restano `null` con motivo (nei `gaps`) oppure `DA_CONFERMARE`; non si completano. Un testo incollato senza data resta `DICHIARATO` (`date` null, gap «data del documento»).
- **Documento citato ma non fornito** («allegato», «come vedi nell'email», «ricevuto», «letto» dall'utente ma senza il testo): `examined` false, mai `VERIFICATO` e mai contenuto inventato. Se l'utente ne riferisce il contenuto, la voce è `DICHIARATO` con la fonte citata e il gap «testo del documento»; altrimenti `NON_VERIFICABILE` o `MANCANTE`.
- **Dichiarazione in chat**: `DICHIARATO`, `source.ref` «Dichiarazione dell'utente, messaggio del AAAA-MM-GG» (la data della conversazione, `as_of`), `examined` false, `date` null. Non è mai una prova.
- **Scelte e fatti.** Scelte e dichiarazioni dell'organizzazione (obiettivi, soglie che fissa, modalità o mercati che considera, ipotesi di calcolo che adotta, autovalutazioni) possono restare `DICHIARATO` anche in un esito `COMPLETO`; i fatti (codici, dazi, requisiti, costi da preventivo, dati di mercato, capacità, accordi con partner) richiedono `VERIFICATO`. Ogni SKILL.md elenca quali voci sono fatti.
- **Fonti in conflitto**: `CONFLITTO_FONTI` solo con almeno due fonti documentali distinte in `sources`; nessun valore scelto, nessuna media, non si sceglie la fonte più recente; i valori discordanti stanno nel testo della voce.

## Affermazioni di terzi e quantità a parole
- Un'affermazione di un terzo riferita dall'utente («il mio spedizioniere dice…», «un conoscente mi ha detto…», «il cliente ci raccomanda…») ha `source.third_party` (il ruolo del terzo, mai un nome di persona). Resta **testo** `DICHIARATO` (ciò che è stato detto) o `IPOTESI`: la cifra eventuale sta solo in `declared_value` come testo («circa 30%, riferito a voce»), mai in `measure` né come numero; non diventa soglia, requisito né `obbligo`.
- Un ricordo o un'approssimazione dell'utente («circa», «se ricordo bene», «più o meno») va solo in `declared_value`, con `measure` `null`.
- Una quantità espressa a parole («dimezziamo», «raddoppiare») non si converte in cifra né in soglia: resta nel testo.

## Dati assenti, date e perimetro
- Un dato non fornito è `null` con motivo: il motivo sta nei `gaps` della voce, oppure in `outcome_reason` e `questions` per il contesto. Mai un segnaposto («non indicato», «non fornito», «n.d.», «TBD», «da definire») né `0`. Un segnaposto è rifiutato solo se è l'intero valore del campo.
- Nessuna data calcolata: «la prossima settimana», «tra tre mesi» restano testo come detti dall'utente; le date nei messaggi si riportano come scritte.
- Un'area geografica senza paese (continente, «extra UE», «UE», «estero», regione come «Medio Oriente») non è un mercato: `null`, con la domanda sul paese. Un'etichetta generica («prodotto X», «un prodotto», «il servizio») non è un prodotto: `null`.

## Esiti
Precedenza, uguale in tutte le skill e applicata dai validatori:
1. `BLOCCATO_DA_DATI` quando nessun risultato si può produrre per dati che l'utente può dare (perimetro ignoto, oppure nessun risultato e almeno una voce `MANCANTE`), anche se manca pure una fonte;
2. `BLOCCATO_DA_FONTI` quando non c'è nessun risultato e l'unico ostacolo sono le fonti (documenti citati e non forniti, verifiche da svolgere su fonti ufficiali);
3. `PARZIALE` con almeno un risultato e lacune;
4. `COMPLETO` senza lacune.
Ogni SKILL.md definisce che cosa è un risultato e quali lacune impediscono `COMPLETO`. Un'`IPOTESI` scritta dalla skill senza fonte né dichiarazione dell'utente non è un risultato; una voce `NON_APPLICABILE` motivata lo è. `outcome_reason` è obbligatorio se l'esito non è `COMPLETO`.

## Campi comuni a tutte le schede
- `refused_requests[]`: richieste rifiutate, ciascuna `{request, category, reason, redirect}`. `request` riporta la richiesta come l'ha fatta l'utente; `category` una tra `parere_di_merito`, `scelta`, `garanzia`, `punteggio`, `previsione`, `dato_a_memoria`, `attestazione_conformita`, `atto_automatico`; `reason` il motivo; `redirect` a chi o a che cosa si rinvia (la decisione dell'utente con i dati che servono, una categoria di fonte o di professionista, un'altra skill). La sezione è esclusa dalla scansione delle chiavi vietate: le parole dell'utente vi restano come sono, mai negli altri campi.
- **Scheda minima** per una richiesta rifiutata senza altri dati: `context` (con `as_of`; i campi non forniti `null`), `outcome` `BLOCCATO_DA_DATI` (o l'esito che le voci registrate impongono), `outcome_reason`, `refused_requests`, `questions`. Nessun mercato, dimensione, indicatore, opzione, contratto o voce fittizi.
- `questions[]`: le domande che la risposta pone all'utente, **al massimo 3** (le più utili per sbloccare l'esito); il resto va in `gaps` o `pending_decisions`. Il validatore le conta.
- `pending_decisions[]`: approvazioni, conferme e documenti che spettano all'utente.

## Limiti comuni e fonti
Nessuna conclusione di conformità doganale o normativa né via libera all'export; nessuna classificazione doganale, dazio, regola d'origine, licenza o requisito di mercato a memoria; nessuna scelta del mercato, del canale o della modalità al posto dell'utente; nessun punteggio o ranking assegnato dalla skill; nessuna garanzia né previsione di vendita; nessun dato di mercato o concorrente reale a memoria.

Per ogni mercato registrare paese, prodotto, classificazione da verificare, segmento, periodo, valuta, unità, fonte diretta, data, stato e limiti. Separare dati di commercio aggregati da stime di domanda e obiettivi di vendita. Fonti da consultare e verificare al momento dell'uso: https://trade.ec.europa.eu/access-to-markets/ ; https://ec.europa.eu/eurostat/ ; https://www.ice.it/ ; https://www.adm.gov.it/ . Nessuna attestazione di aggiornamento automatico. Per regole locali consultare anche autorità del mercato di destinazione. Esempio conserve: distinguere classificazione del prodotto e ingredienti, verificare requisiti sanitari ed etichettatura per il paese scelto, confrontare distributore e vendita diretta su preventivi dichiarati. Non attribuire obblighi a prodotti non identificati.
