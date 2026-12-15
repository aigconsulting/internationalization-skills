# Modello di scheda: analisi di mercato estero

1. **Perimetro**: prodotto/segmento, codice merceologico (solo il codice, con `product_code_status` `DICHIARATO`, `IPOTESI` o `DA_CONFERMARE`), mercati candidati (elenco), data analisi; `null` se non forniti.
2. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con `outcome_reason` se non `COMPLETO`.
3. **Indicatori** (per mercato): ID `IN-nn`, mercato, tipo (`dimensione`, `dazi_barriere`, `concorrenza`, `canali`), natura del dato solo per il tipo `dimensione` (`dato_commercio`, `domanda_stimata`, `obiettivo_vendita`; `null` se ignota o ambigua; `null` per gli altri tipi), affermazione, misura (valore, unità con valuta, periodo; `null` se ignota; `period` `null` solo se l'unità include la cadenza; per un'aliquota `period` è la data di validità AAAA-MM-GG), valore dichiarato (`declared_value`: testo, numero o `{value, unit, period}`, solo `DICHIARATO`), stato, fonte (riferimento, data, esaminata sì/no) oppure `sources` (almeno due per `CONFLITTO_FONTI`), gap, azioni `PROPOSTA`.
4. **Confronti** (`CF-nn`): solo tra indicatori omogenei (stesso tipo, natura, unità e periodo, uno per mercato, con valore); `limits` se gli stati differiscono. Nessuna classifica.
5. **Decisioni pendenti**: dati e documenti da raccogliere.
6. **Richieste rifiutate e domande**: `refused_requests` (`{request, category, reason, redirect}`, esclusa dalla scansione delle chiavi vietate; scheda minima per un rifiuto senza altri dati) e `questions` (al massimo 3 domande all'utente).

Regole di forma: campo non fornito `null`, mai 0 né segnaposto; `VERIFICATO` solo con fonte esaminata e datata; stime e obiettivi mai `VERIFICATO`; `DICHIARATO` con riferimento alla fonte; nessun «mercato migliore», punteggio, garanzia di vendite o conformità attestata.

Regole comuni (evidenze e fonti, affermazioni di terzi con `source.third_party`, dati assenti, perimetro, precedenza degli esiti, `refused_requests`, `questions`): [contratto comune](../../references/export-contract.md).
