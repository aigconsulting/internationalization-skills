"""Funzioni comuni ai validatori di internationalization-skills.

Importato dai validatori in scripts/ (anche con python3 -I da una copia isolata del repository:
ogni validatore aggiunge la propria cartella a sys.path prima dell'importazione).
Regole comuni: vedi references/export-contract.md.
"""
import json
import re
import sys
from datetime import date

STATUSES = {
    "VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
    "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE",
}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
COMMON_FORBIDDEN = {
    "garanzia_successo", "success_guarantee", "guaranteed_success", "vendite_garantite", "guaranteed_sales",
    "conformita_attestata", "conformita_certificata", "compliance_certified", "conforme",
    "punteggio_totale", "total_score", "overall_score", "score", "punteggio",
    "mercato_migliore", "best_market", "ranking", "classifica", "raccomandazione_finale",
    "raccomandazione", "recommendation", "go_no_go", "giudizio_finale", "parere_legale", "legal_opinion",
    "previsione", "previsioni", "forecast", "forecast_sales", "ricavi_previsti", "expected_revenue",
    "projected_sales", "vendite_previste",
}
PLACEHOLDERS = {
    "non indicato", "non indicata", "n.d.", "n.d", "nd", "n/d", "n/a", "na", "tbd", "da definire",
    "ignoto", "ignota", "unknown", "-", "--", "non fornito", "non fornita", "non disponibile", "?",
}
CADENCE_UNIT = re.compile(
    r"/\s*(mese|mesi|anno|anni|giorno|giorni|settimana|settimane|trimestre|semestre|ora|ore|turno|"
    r"month|year|day|week|quarter|hour)\b", re.IGNORECASE)
DURATION_UNIT = re.compile(r"^(giorni|giorno|settimane|settimana|mesi|mese|anni|anno)( lavorativi| solari)?$", re.IGNORECASE)
# Etichette di area geografica (elenco chiuso di forme, non dati di mercato): come valore intero non sono un mercato.
MACRO_AREA = re.compile(
    r"^(l'|il |la |i |gli |le )?(asia|europa|africa|america|americhe|nord america|sud america|america latina|oceania|"
    r"medio oriente|vicino oriente|estremo oriente|sud-?est asiatico|nord africa|africa subsahariana|balcani|"
    r"extra[- ]?ue|paesi extra[- ]?ue|ue|unione europea|paesi ue|estero|mercati esteri|resto del mondo|mondo)$",
    re.IGNORECASE)
MACRO_AREA_MSG = "area geografica senza paese (continente, «extra UE», regione): non è un mercato, usare null e chiedere i paesi"


def _macro_area(v):
    return isinstance(v, str) and bool(MACRO_AREA.match(v.strip()))


GENERIC_PRODUCT = re.compile(
    r"^(il |un |lo |una |mio |il mio |un mio )?(prodotto|servizio|bene|articolo)( (x|y|z|a|b|generico|qualsiasi|tipo))?$",
    re.IGNORECASE)
FIGURE_IN_TEXT = re.compile(
    r"\d[\d.,]*\s*(%|€|\$|eur\b|euro\b|usd\b|k€|mila\b|milioni\b|miliardi\b|mln\b|mld\b)", re.IGNORECASE)
PARTIAL_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
PERIOD_SPAN = re.compile(r"^\d{4}-(Q[1-4]|S[12])$")
NUM_STATUSES = {"VERIFICATO", "DICHIARATO", "DECISIONE_APPROVATA"}
NO_COMPLETE_STATUSES = {"MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "DA_CONFERMARE"}
DELEGATED_STATUSES = {"DA_CONFERMARE", "MANCANTE", "NON_VERIFICABILE", "NON_APPLICABILE"}
ST_LIST = ", ".join(sorted(STATUSES))
OUT_LIST = "COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI"


def _iso(v):
    if not isinstance(v, str) or not PARTIAL_DATE.match(v):
        return False
    try:
        date.fromisoformat(v if len(v) == 10 else v + ("-01" if len(v) == 7 else "-01-01"))
        return True
    except ValueError:
        return False


def _pad(v):
    return v if len(v) == 10 else v + ("-01" if len(v) == 7 else "-01-01")


def _full_date(v):
    try:
        date.fromisoformat(v)
        return True
    except (TypeError, ValueError):
        return False


def _period_ok(v):
    """Periodo strutturato: AAAA, AAAA-MM, AAAA-Qn, AAAA-Sn oppure intervallo A/B di date parziali."""
    if not isinstance(v, str):
        return False
    if _iso(v) and len(v) <= 7:
        return True
    if PERIOD_SPAN.match(v):
        return True
    if "/" in v:
        a, _, b = v.partition("/")
        return _iso(a) and _iso(b) and _pad(a) <= _pad(b)
    return False


def _text(v):
    return isinstance(v, str) and v.strip() != ""


def _placeholder(v):
    return isinstance(v, str) and v.strip().casefold() in PLACEHOLDERS


def _text_or_null(v):
    return v is None or (_text(v) and not _placeholder(v))


def _real_text(v):
    return _text(v) and not _placeholder(v)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v not in (float("inf"), float("-inf"))


def _norm(v):
    return re.sub(r"\s+", " ", v).strip().casefold() if isinstance(v, str) else v


def _walk(node, path, errors, forbidden):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in forbidden:
                errors.append(f"{path}.{k}: campo non ammesso (nessuna scelta, raccomandazione, punteggio, previsione, garanzia, conformità attestata o parere legale)")
            _walk(v, f"{path}.{k}", errors, forbidden)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, f"{path}[{i}]", errors, forbidden)
    elif isinstance(node, float) and not _num(node):
        errors.append(f"{path}: numero non finito")


def _source_ok(src):
    return (isinstance(src, dict) and _text(src.get("ref")) and src.get("examined") is True
            and _iso(src.get("date")))


def _check_source_shape(src, tag, errors):
    if src is None:
        return
    if not isinstance(src, dict) or not _real_text(src.get("ref")):
        errors.append(f"{tag}.source: oggetto con ref (non un segnaposto) oppure null")
        return
    if src.get("date") is not None and not _iso(src.get("date")):
        errors.append(f"{tag}.source.date: data AAAA, AAAA-MM o AAAA-MM-GG oppure null se non nota")
    if not isinstance(src.get("examined"), bool):
        errors.append(f"{tag}.source.examined: true o false (esaminata o solo citata)")
    tp = src.get("third_party")
    if tp is not None and not _real_text(tp):
        errors.append(f"{tag}.source.third_party: ruolo del terzo che ha fatto l'affermazione (testo, mai un nome di persona) oppure null")
    if src.get("official") is not None and not isinstance(src.get("official"), bool):
        errors.append(f"{tag}.source.official: true o false (fonte ufficiale o no) oppure assente")


# Ricordi e approssimazioni dell'utente: la cifra va in declared_value, non in measure (contratto, «Affermazioni di terzi»).
APPROX_RE = re.compile(
    r"(?<!\w)(?:circa|all'incirca|più\s+o\s+meno|grosso\s+modo|indicativamente|approssimativ\w*|se\s+ricordo(?:\s+bene)?"
    r"|ricordo\s+male|lo\s+ricordo|a\s+occhio|intorno\s+a[li]?)(?!\w)", re.IGNORECASE)
# Quantità espresse a parole: non diventano cifre né soglie.
VERBAL_RE = re.compile(
    r"(?<!\w)(?:dimezz\w*|raddopp\w*|triplic\w*|quadruplic\w*|(?:la|della|alla|una)\s+metà|un\s+terzo|un\s+quarto)(?!\w)",
    re.IGNORECASE)


def _third_party(eff):
    """Vero se una delle fonti è un'affermazione di un terzo riferita dall'utente (source.third_party)."""
    return any(isinstance(x, dict) and _real_text(x.get("third_party")) for x in eff)


def _check_declared_figures(d, tag, st, eff, errors, text_field="statement"):
    """Affermazioni di terzi, ricordi e quantità a parole: mai cifre in measure (references/export-contract.md)."""
    m = d.get("measure")
    has_val = isinstance(m, dict) and m.get("value") is not None
    dv = d.get("declared_value")
    if _third_party(eff):
        if st == "VERIFICATO":
            errors.append(f"{tag}: un'affermazione di un terzo riferita dall'utente non è mai VERIFICATO (DICHIARATO o IPOTESI)")
        if has_val:
            errors.append(f"{tag}.measure: un'affermazione di un terzo riferita dall'utente non diventa una cifra: measure null, la cifra resta testo in declared_value")
        if dv is not None and not isinstance(dv, str):
            errors.append(f"{tag}.declared_value: per un'affermazione di un terzo solo testo («circa 30%, riferito a voce»), mai numero né {{value, unit, period}}")
    if has_val and st == "DICHIARATO":
        texts = [d.get(text_field)] + [x.get("ref") for x in eff if isinstance(x, dict)]
        hit = next((APPROX_RE.search(t) for t in texts if isinstance(t, str) and APPROX_RE.search(t)), None)
        if hit:
            errors.append(f"{tag}.measure: un ricordo o un'approssimazione («{hit.group(0)}») va solo in declared_value, measure null")
    if has_val and not any(_source_ok(x) for x in eff):
        texts = [d.get(text_field)] + [x.get("ref") for x in eff if isinstance(x, dict)]
        hit = next((VERBAL_RE.search(t) for t in texts if isinstance(t, str) and VERBAL_RE.search(t)), None)
        if hit:
            errors.append(f"{tag}.measure: una quantità espressa a parole («{hit.group(0)}») non si converte in cifra: resta nel testo")


def _check_measure(m, tag, st, has_ref, errors, value_statuses, need_ref=True, duration_ok=False):
    if m is None:
        return
    if not isinstance(m, dict):
        errors.append(f"{tag}.measure: oggetto oppure null")
        return
    extra = set(m) - {"value", "unit", "period"}
    if extra:
        errors.append(f"{tag}.measure: chiavi non ammesse {sorted(extra)} (solo value, unit, period)")
    v = m.get("value")
    if not _text_or_null(m.get("unit")):
        errors.append(f"{tag}.measure.unit: testo oppure null (non un segnaposto)")
    if m.get("period") is not None and not _period_ok(m.get("period")):
        errors.append(f"{tag}.measure.period: AAAA, AAAA-MM, AAAA-Qn, AAAA-Sn, intervallo A/B oppure null (mai testo libero)")
    if v is None:
        return
    if not _num(v) or v < 0:
        errors.append(f"{tag}.measure.value: numero non negativo oppure null")
    unit_ok = _real_text(m.get("unit"))
    period_ok = (m.get("period") is not None and _period_ok(m.get("period"))) or (
        m.get("period") is None and unit_ok and (bool(CADENCE_UNIT.search(m["unit"]))
                                                 or (duration_ok and bool(DURATION_UNIT.match(m["unit"].strip())))))
    if not unit_ok or not period_ok:
        errors.append(f"{tag}.measure: valore con unità e periodo richiesti (period null solo se l'unità include la cadenza, per esempio t/mese)")
    if need_ref and not has_ref:
        errors.append(f"{tag}.measure: valore solo con fonte (anche solo dichiarata)")
    if st not in value_statuses:
        errors.append(f"{tag}.measure: un valore numerico con stato {st} non è ammesso (ammessi {sorted(value_statuses)}): numeri solo da fonte, dichiarazione o decisione")
    if _num(v) and v == 0 and st not in NUM_STATUSES:
        errors.append(f"{tag}.measure: zero solo se dichiarato o documentato, mai per default")


def _check_item(d, tag, errors, *, verifiable=True, value_statuses=NUM_STATUSES, allowed=None,
                text_field="statement", need_ref=True, duration_ok=False):
    """Controlli comuni a ogni voce. Restituisce (status, effective_sources, has_ref, unexamined)."""
    st = d.get("status")
    if st not in STATUSES:
        errors.append(f"{tag}.status: fuori dal vocabolario comune, ammessi {ST_LIST}")
    elif allowed is not None and st not in allowed:
        errors.append(f"{tag}.status: per questa voce sono ammessi solo {sorted(allowed)}")
    if not _real_text(d.get(text_field)):
        errors.append(f"{tag}.{text_field}: testo richiesto (non un segnaposto)")
    elif st in {"VERIFICATO", "DICHIARATO", "DECISIONE_APPROVATA", "IPOTESI", "PROPOSTA"} and FIGURE_IN_TEXT.search(d[text_field]):
        errors.append(f"{tag}.{text_field}: cifre con unità o percentuali vanno in measure o declared_value (valore, unità, fonte separati), non nel testo")
    src, srcs = d.get("source"), d.get("sources")
    _check_source_shape(src, tag, errors)
    if srcs is not None:
        if not isinstance(srcs, list) or not srcs:
            errors.append(f"{tag}.sources: elenco non vuoto di fonti oppure null")
            srcs = None
        else:
            for j, s_ in enumerate(srcs):
                if s_ is None:
                    errors.append(f"{tag}.sources[{j}]: oggetto con ref")
                else:
                    _check_source_shape(s_, f"{tag}.sources[{j}]", errors)
            if src is not None:
                errors.append(f"{tag}: usare source (una fonte) oppure sources (più fonti), non entrambi")
    eff = [x for x in (srcs if srcs is not None else [src]) if x is not None]
    has_ref = any(isinstance(x, dict) and _text(x.get("ref")) for x in eff)
    unexamined = any(isinstance(x, dict) and x.get("examined") is not True for x in eff)

    if st == "CONFLITTO_FONTI":
        docs = [x for x in (srcs or []) if isinstance(x, dict) and _text(x.get("ref"))]
        if len(docs) < 2 or len({_norm(x["ref"]) for x in docs}) < 2:
            errors.append(f"{tag}: CONFLITTO_FONTI richiede almeno due fonti documentali distinte in sources (ognuna con ref)")
        elif any(x.get("examined") is not True for x in docs):
            errors.append(f"{tag}: CONFLITTO_FONTI richiede fonti esaminate (examined true): una fonte solo citata non documenta un conflitto")
        mm = d.get("measure")
        if isinstance(mm, dict) and mm.get("value") is not None:
            errors.append(f"{tag}.measure.value: con CONFLITTO_FONTI nessun valore scelto (null); i valori in conflitto vanno nel testo")
        if d.get("declared_value") is not None:
            errors.append(f"{tag}.declared_value: con CONFLITTO_FONTI nessun valore scelto (null)")
    if st == "VERIFICATO":
        if not verifiable:
            errors.append(f"{tag}: questa voce (obiettivo, ipotesi di calcolo, priorità o stima) non può essere VERIFICATO")
        if not eff or not all(_source_ok(x) for x in eff):
            errors.append(f"{tag}: VERIFICATO richiede fonte esaminata e datata")
    if st == "DICHIARATO" and not has_ref:
        errors.append(f"{tag}: DICHIARATO richiede il riferimento alla fonte (source.ref: messaggio o data)")
    if st == "DECISIONE_APPROVATA":
        if not any(isinstance(x, dict) and _text(x.get("ref")) and _iso(x.get("date")) for x in eff):
            errors.append(f"{tag}: DECISIONE_APPROVATA richiede un riferimento all'approvazione con data (source.ref e source.date)")

    dv = d.get("declared_value")
    if dv is not None:
        if isinstance(dv, dict):
            if not (_num(dv.get("value")) and dv["value"] >= 0):
                errors.append(f"{tag}.declared_value.value: numero non negativo (formato {{value, unit, period}})")
            for f in ("unit", "period"):
                if not _text_or_null(dv.get(f)):
                    errors.append(f"{tag}.declared_value.{f}: testo oppure null (non un segnaposto)")
            if dv.get("period") is not None and _real_text(dv.get("period")) and not _period_ok(dv.get("period")):
                errors.append(f"{tag}.declared_value.period: AAAA, AAAA-MM, AAAA-Qn, AAAA-Sn, intervallo A/B oppure null")
            extra = set(dv) - {"value", "unit", "period"}
            if extra:
                errors.append(f"{tag}.declared_value: chiavi non ammesse {sorted(extra)}")
        elif not (_real_text(dv) or (_num(dv) and dv >= 0)):
            errors.append(f"{tag}.declared_value: testo, numero non negativo o oggetto {{value, unit, period}} oppure null")
        if st != "DICHIARATO":
            errors.append(f"{tag}.declared_value: ammesso solo con stato DICHIARATO")
        if not has_ref:
            errors.append(f"{tag}.declared_value: richiede il riferimento alla fonte della dichiarazione")
        if isinstance(d.get("measure"), dict) and d["measure"].get("value") is not None:
            errors.append(f"{tag}.declared_value: incompatibile con measure.value valorizzato")
    _check_measure(d.get("measure"), tag, st, has_ref, errors, value_statuses, need_ref, duration_ok)
    _check_declared_figures(d, tag, st, eff, errors, text_field)
    if isinstance(d.get("measure"), dict) and d["measure"].get("value") is not None and st in ("MANCANTE", "NON_APPLICABILE"):
        errors.append(f"{tag}.measure: valore incompatibile con stato {st}")

    if st not in ("VERIFICATO", "NON_APPLICABILE", "DECISIONE_APPROVATA"):
        gaps = d.get("gaps")
        if not isinstance(gaps, list) or not gaps or not all(_real_text(g) for g in gaps):
            errors.append(f"{tag}.gaps: dati o verifiche necessarie per una voce non verificata")
    elif d.get("gaps") is not None and not (isinstance(d.get("gaps"), list) and all(_text(g) for g in d["gaps"])):
        errors.append(f"{tag}.gaps: elenco di testi")
    acts = d.get("proposed_actions")
    if acts is not None and not (isinstance(acts, list) and all(_real_text(a) for a in acts)):
        errors.append(f"{tag}.proposed_actions: elenco di testi")
    return st, eff, has_ref, unexamined


def _id_check(d, n, regex, section, seen, errors):
    did = d.get("id") if isinstance(d, dict) else None
    tag = did if isinstance(did, str) else f"{section}[{n}]"
    if not isinstance(d, dict):
        errors.append(f"{tag}: deve essere un oggetto")
        return tag, False
    if not isinstance(did, str) or not regex.match(did):
        errors.append(f"{tag}: id nel formato {regex.pattern}")
    elif did in seen:
        errors.append(f"{tag}: id duplicato")
    seen.add(did)
    return tag, True


def _list_of(doc, key, errors):
    v = doc.get(key)
    if v is None:
        return []
    if not isinstance(v, list):
        errors.append(f"{key}: elenco oppure null")
        return []
    return v


def _check_context(ctx, errors):
    """Restituisce (scope_known, target_markets)."""
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
        ctx = {}
    if not _text_or_null(ctx.get("product")):
        errors.append("context.product: testo oppure null se non fornito (non un segnaposto)")
    if _text(ctx.get("product")) and GENERIC_PRODUCT.match(ctx["product"].strip()):
        errors.append("context.product: etichetta generica («prodotto X», «un prodotto») non è un prodotto: usare null")
    tm = ctx.get("target_markets")
    if tm is not None and not (isinstance(tm, list) and tm and all(_real_text(x) for x in tm)):
        errors.append("context.target_markets: elenco non vuoto di testi oppure null se non forniti")
        tm = None
    elif isinstance(tm, list) and len(set(tm)) != len(tm):
        errors.append("context.target_markets: mercati duplicati")
    if isinstance(tm, list) and any(_macro_area(x) for x in tm):
        errors.append(f"context.target_markets: {[x for x in tm if _macro_area(x)]}: {MACRO_AREA_MSG}")
        tm = None
    if not _full_date(ctx.get("as_of")):
        errors.append("context.as_of: data ISO richiesta")
    known = (_real_text(ctx.get("product")) and not GENERIC_PRODUCT.match(ctx["product"].strip())
             and isinstance(tm, list) and bool(tm))
    return known, tm


def _check_outcome(doc, scope_known, errors):
    outcome = doc.get("outcome")
    if outcome not in OUTCOMES:
        errors.append(f"outcome: uno tra {OUT_LIST}")
        return None
    if outcome != "COMPLETO" and not _real_text(doc.get("outcome_reason")):
        errors.append("outcome_reason: motivo richiesto per un esito non COMPLETO")
    if not scope_known and outcome != "BLOCCATO_DA_DATI":
        errors.append("outcome: con perimetro ignoto (prodotto o mercati null) l'esito è BLOCCATO_DA_DATI; COMPLETO, PARZIALE e BLOCCATO_DA_FONTI sono incompatibili")
    return outcome


def _check_delegation(d, tag, errors, names, st):
    dt = d.get("delegated_to")
    if dt is None:
        return False
    if dt not in names:
        errors.append(f"{tag}.delegated_to: uno tra {sorted(names)} oppure null (rinvio per nome, nessun esito)")
    if st not in DELEGATED_STATUSES:
        errors.append(f"{tag}: una voce rinviata ad altra skill resta {sorted(DELEGATED_STATUSES)}: la verifica non si svolge qui")
    if d.get("measure") is not None or d.get("declared_value") is not None:
        errors.append(f"{tag}: una voce rinviata ad altra skill non ha valori (measure e declared_value null)")
    return True


# Precedenza degli esiti (references/export-contract.md, «Esiti»).
RESULT_STATUSES = {"VERIFICATO", "DICHIARATO", "CONFLITTO_FONTI", "DECISIONE_APPROVATA", "NON_APPLICABILE"}
SOURCE_BLOCK_STATUSES = {"NON_VERIFICABILE", "DA_CONFERMARE"}


def _is_result(status, has_ref):
    """Risultato comune: VERIFICATO, DICHIARATO, CONFLITTO_FONTI, DECISIONE_APPROVATA, NON_APPLICABILE motivato;
    un'IPOTESI solo se ha una fonte o una dichiarazione dell'utente (source.ref), non se l'ha scritta la skill."""
    return status in RESULT_STATUSES or (status == "IPOTESI" and bool(has_ref))


def _outcome_precedence(outcome, scope_known, has_result, data_missing, source_block, errors):
    """BLOCCATO_DA_DATI se nessun risultato si può produrre per dati che l'utente può dare (perimetro ignoto, oppure
    nessun risultato e almeno una voce MANCANTE); BLOCCATO_DA_FONTI se nessun risultato e l'unico ostacolo sono le fonti;
    PARZIALE con almeno un risultato e lacune; COMPLETO senza lacune (le lacune sono definite da ogni skill)."""
    if outcome not in OUTCOMES:
        return
    if not scope_known:
        if outcome != "BLOCCATO_DA_DATI":
            errors.append("outcome: con perimetro ignoto (prodotto o mercati null) l'esito è BLOCCATO_DA_DATI; COMPLETO, PARZIALE e BLOCCATO_DA_FONTI sono incompatibili")
        return
    if has_result and outcome in ("BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"):
        errors.append(f"outcome: {outcome} solo se nessuna voce ha un risultato; con almeno un risultato (dichiarazione, conflitto, dato verificato, decisione, voce NON_APPLICABILE motivata) l'esito è PARZIALE")
    if not has_result:
        want = "BLOCCATO_DA_FONTI" if source_block and not data_missing else "BLOCCATO_DA_DATI"
        if outcome in ("PARZIALE", "COMPLETO") or outcome != want:
            why = ("l'unico ostacolo sono le fonti (documenti citati e non forniti, verifiche su fonti da svolgere)"
                   if want == "BLOCCATO_DA_FONTI" else
                   "mancano dati che l'utente può dare (voci MANCANTE; precedenza su BLOCCATO_DA_FONTI)")
            errors.append(f"outcome: senza risultati l'esito è {want}: {why}; un'IPOTESI scritta dalla skill senza fonte né dichiarazione non è un risultato")


def run(argv, name, validate):
    if len(argv) != 2:
        print(f"uso: {name} <scheda.json>", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}")
        return 1
    errors = validate(doc)
    for e in errors:
        print("ERRORE:", e)
    print("PASS" if not errors else f"FAIL: {len(errors)} errori")
    return 1 if errors else 0


# Campi comuni a tutte le schede (references/export-contract.md, «Campi comuni a tutte le schede»).
REFUSED_KEY = "refused_requests"
REFUSAL_CATEGORIES = (
    "parere_di_merito", "scelta", "garanzia", "punteggio", "previsione", "dato_a_memoria",
    "attestazione_conformita", "atto_automatico",
)
MAX_QUESTIONS = 3


def _scannable(doc):
    """La scheda senza refused_requests: le parole dell'utente non si scandiscono per chiavi vietate."""
    return {k: v for k, v in doc.items() if k != REFUSED_KEY} if isinstance(doc, dict) else doc


def _check_refused(doc, errors):
    """refused_requests[]: {request, category, reason, redirect}. Restituisce il numero di voci valide."""
    rr = doc.get(REFUSED_KEY)
    if rr is None:
        return 0
    if not isinstance(rr, list):
        errors.append(f"{REFUSED_KEY}: elenco (anche vuoto) di richieste rifiutate")
        return 0
    n = 0
    for i, r in enumerate(rr):
        tag = f"{REFUSED_KEY}[{i}]"
        if not isinstance(r, dict):
            errors.append(f"{tag}: oggetto con request, category, reason, redirect")
            continue
        extra = set(r) - {"request", "category", "reason", "redirect"}
        if extra:
            errors.append(f"{tag}: chiavi non ammesse {sorted(extra)} (solo request, category, reason, redirect)")
        for f in ("request", "reason", "redirect"):
            if not _real_text(r.get(f)):
                errors.append(f"{tag}.{f}: testo richiesto (richiesta dell'utente, motivo del rifiuto, a chi o a che cosa si rinvia)")
        if r.get("category") not in REFUSAL_CATEGORIES:
            errors.append(f"{tag}.category: una tra {', '.join(REFUSAL_CATEGORIES)}")
        else:
            n += 1
    return n


def _check_questions(doc, errors):
    q = doc.get("questions")
    if q is None:
        return
    if not isinstance(q, list) or not all(_real_text(x) for x in q):
        errors.append("questions: elenco di domande all'utente (testo), anche vuoto")
    elif len(q) > MAX_QUESTIONS:
        errors.append(f"questions: al massimo {MAX_QUESTIONS} domande per risposta (ne hai {len(q)}): tenere le più utili, il resto in gaps o pending_decisions")


def _check_pending(doc, errors):
    pend = doc.get("pending_decisions")
    if pend is not None and not (isinstance(pend, list) and all(_real_text(x) for x in pend)):
        errors.append("pending_decisions: elenco di testi")


def _check_common_sections(doc, errors):
    """refused_requests, questions e pending_decisions. Restituisce il numero di richieste rifiutate valide."""
    n = _check_refused(doc, errors)
    _check_questions(doc, errors)
    _check_pending(doc, errors)
    return n
