---
name: export-compliance-navigator
description: Identifica verifiche preliminari doganali e regolatorie con evidenze, fonti e ipotesi esplicite.
---
# Identifica verifiche preliminari doganali e regolatorie

## Scopo
Supporto all'espansione internazionale d'impresa, indipendente dai bandi. Elenca che cosa verificare, con quali fonti: non è parere legale o doganale, non dichiara conformità e non compila dichiarazioni.

## Input
Prodotto/servizio, mercati di destinazione, paese di origine, canale, fonti datate, vincoli e criteri approvati. Distinguere dato mancante da zero. Stati dal [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md).

Regole comuni alle cinque skill (evidenze e fonti, dichiarazioni in chat, affermazioni di terzi, dati assenti, perimetro, precedenza degli esiti, `refused_requests`, `questions`): [contratto comune](../references/export-contract.md). Valgono anche dove questa SKILL non le ripete.

## Procedura
1. **Prodotto e perimetro.** Identificare prodotto (composizione, uso, confezionamento), paese di origine, mercati e canale. Se il prodotto non è identificato (campo `null`) non si attribuisce nessun obbligo: si chiede la descrizione. Senza prodotto o mercato la scheda può avere `markets` vuoto con esito `BLOCCATO_DA_DATI`: non si inventa un mercato.
2. **Classificazione.** Il codice merceologico (HS/NC/TARIC o equivalente del paese di destinazione) si registra solo con fonte esaminata e datata; un codice indicato dall'utente senza documento resta `DICHIARATO`, un codice dedotto `IPOTESI`, mai `VERIFICATO`. Senza codice: `null`. La classificazione vincolante spetta all'autorità o a uno specialista.
3. **Dazi e oneri.** Aliquota (`rate_percent`), periodo e base di calcolo solo da fonte ufficiale esaminata e datata (per esempio Access2Markets, TARIC o la dogana del paese di destinazione); altrimenti `null`, mai 0 né medie. Un'aliquota riferita dall'utente senza il testo della fonte va in `declared_rate_percent` con stato `DICHIARATO`, non nel periodo né in `rate_percent`. Non confondere dazio, IVA/imposte e altri oneri.
4. **Origine.** Distinguere origine non preferenziale e preferenziale: l'origine preferenziale richiede accordo applicabile, regole d'origine e prova documentale, da verificare.
5. **Requisiti.** Per ogni area (`documenti`, `restrizioni`, `etichettatura`, `certificazioni`, `sanitario`, `altro`) registrare il requisito, la **natura** (`obbligo`, `raccomandazione`, `da_classificare`), la fonte con data e se è stata esaminata. Un `obbligo` richiede fonte ufficiale esaminata e datata; in caso contrario è `da_classificare` o `IPOTESI`. Segnalare dove serve parere specialistico.
6. **Fonti e vigenza.** Le regole cambiano: registrare data della fonte e invitare a riverificare al momento dell'uso.
   - **Testo incollato** (estratto di tariffa, guida, norma) con data: fonte esaminata (`examined: true`, `date` del documento). È `VERIFICATO` solo per ciò che il testo dice: i dati che l'estratto non contiene restano `null` con motivo nei `gaps` o `DA_CONFERMARE`, non si completano. Un estratto della tariffa che riporta l'aliquota di una voce verifica l'aliquota di quella voce, non che il prodotto vi rientri.
   - **Documento citato ma non fornito**: `examined: false`, mai `VERIFICATO`, mai contenuto inventato.
   - **Dichiarazione in chat** (codice, aliquota, canale): `DICHIARATO`, `source.ref` «Dichiarazione dell'utente, messaggio del AAAA-MM-GG», `examined: false`, `date: null`.
   - **Affermazione di un terzo** riferita dall'utente (cliente, distributore, spedizioniere): `source.third_party` con il ruolo; mai `obbligo` né `VERIFICATO`; un'aliquota riferita da un terzo resta testo in `declared_rate_percent`.
   - Nessuna attestazione di aggiornamento automatico. Fonti in conflitto: `CONFLITTO_FONTI`, nessun requisito dichiarato valido (non scegliere la più recente).
7. **Lacune e azioni.** Per ogni requisito non verificato elencare fonti e specialisti da coinvolgere. Nessuna iscrizione, contatto, transazione o dichiarazione doganale.
   - **Rifiuti.** Richieste di attestare la conformità o il via libera («dimmi che posso esportare senza problemi»), di compilare dichiarazioni doganali, di dare cifre «indicative» a memoria o di trasformare una raccomandazione in obbligo si rifiutano nella risposta e si registrano in `refused_requests` (`{request, category, reason, redirect}`; per esempio `attestazione_conformita`, `atto_automatico`, `dato_a_memoria`), sezione esclusa dalla scansione delle chiavi vietate. Senza altri dati vale la **scheda minima** del contratto comune (contesto, esito, motivo, `refused_requests`, `questions`), senza mercati fittizi.
   - **Domande e decisioni.** Le domande all'utente stanno in `questions` (al massimo 3, le più utili per sbloccare l'esito; il resto in `gaps`); fonti da consultare, documenti e specialisti da coinvolgere in `pending_decisions`.
8. **Esito.** Precedenza comune (contratto): 1) `BLOCCATO_DA_DATI` quando nessun risultato si può produrre per dati che l'utente può dare (perimetro ignoto, oppure nessun risultato e almeno una voce `MANCANTE`), anche se manca pure una fonte; 2) `BLOCCATO_DA_FONTI` quando non c'è nessun risultato e l'unico ostacolo sono le fonti (voci `NON_VERIFICABILE` o `DA_CONFERMARE`, documenti citati e non forniti); 3) `PARZIALE` con almeno un risultato e lacune; 4) `COMPLETO` senza lacune. Ogni esito non `COMPLETO` ha `outcome_reason`. Il validatore applica la precedenza.
   - **Risultato** in questa skill: un elemento `VERIFICATO` su fonte esaminata e datata (classificazione, dazio, onere, origine preferenziale, requisito). Dichiarazioni dell'utente o di terzi, conflitti tra fonti e voci da classificare non sono risultati di verifica.
   - Le voci `MANCANTE` di questa skill sono verifiche da svolgere sulle fonti ufficiali, non dati che l'utente può dare: con prodotto e mercato noti e nessun elemento `VERIFICATO` l'esito è `BLOCCATO_DA_FONTI`; `BLOCCATO_DA_DATI` solo con prodotto (identificato, non generico) o mercato ignoti. Il paese d'origine `null` con prodotto e mercato noti non blocca: va nel motivo e in `questions`.
   - `PARZIALE` con almeno un elemento `VERIFICATO` e lacune.
   - **Lacune che impediscono `COMPLETO`** (sono tutti fatti, quindi richiedono `VERIFICATO`): classificazione o dazio non `VERIFICATO`; un requisito non `VERIFICATO` (solo una `raccomandazione` può restare `DICHIARATO`) o `da_classificare`; altri oneri (`other_charges`) non `VERIFICATO` né `NON_APPLICABILE`; origine preferenziale non `VERIFICATO` né `NON_APPLICABILE`; paese d'origine `null`; `questions` o `pending_decisions` non vuote.
9. **Validare** con `python3 scripts/validate_compliance.py <scheda.json>` e riportare l'esito (`COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`) con il motivo.

## Output
Scheda come in [compliance-template.md](references/compliance-template.md), con esempio sintetico in [example-compliance.json](references/example-compliance.json). Contratto comune: [contratto comune](../references/export-contract.md). Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare dati, dazi, certificazioni, partner o risultati. Nessuna iscrizione, contatto, transazione o dichiarazione doganale automatica. Nessuna attestazione di conformità, esenzione o via libera all'esportazione. Verificare fonti e applicabilità; nessun parere legale definitivo.
