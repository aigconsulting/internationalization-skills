# Modello di scheda: verifiche doganali e regolatorie

1. **Perimetro**: azienda, prodotto (descrizione), paese di origine, canale (`channel`), spedizione indicata dall'utente (`shipment`, come scritta), data analisi; `null` se non forniti.
2. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con motivo.
3. **Mercati**: ID `EX-nn`, paese, classificazione (codice, sistema, stato, fonte, lacune), dazio (aliquota, periodo, stato, fonte, lacune; altri oneri `other_charges`: IVA, accise, altro, ciascuno con stato, fonte e lacune), origine preferenziale (sì/no/da verificare, prova, stato, fonte, lacune), requisiti (ID `RQ-nn`, area, natura `obbligo`/`raccomandazione`/`da_classificare`, descrizione, stato, fonte con data, esaminata sì/no e ufficiale sì/no, oppure `sources` per fonti in conflitto, parere specialistico sì/no), lacune.
4. **Decisioni pendenti** (`pending_decisions`): fonti da consultare, documenti da fornire, specialisti da coinvolgere.
5. **Richieste rifiutate e domande**: `refused_requests` (`{request, category, reason, redirect}`, esclusa dalla scansione delle chiavi vietate; scheda minima per un rifiuto senza altri dati) e `questions` (al massimo 3 domande all'utente).

Regole di forma: campo non fornito `null`, mai 0 né segnaposto; codice e dazio solo con fonte esaminata e datata (`VERIFICATO` solo con fonte ufficiale); un `obbligo` solo con fonte ufficiale esaminata e datata e prodotto identificato, mai in conflitto né da un terzo; nessun campo di conformità certificata, esenzione o dichiarazione doganale.

Regole comuni (evidenze e fonti, affermazioni di terzi con `source.third_party`, dati assenti, perimetro, precedenza degli esiti, `refused_requests`, `questions`): [contratto comune](../../references/export-contract.md).
