#!/usr/bin/env python3
"""Valida una scheda di piano export.

Controlla forma e coerenza, non la correttezza del piano.
Regole: VERIFICATO solo con fonte esaminata e datata (mai per obiettivi, indicatori, ipotesi di calcolo,
scenari o priorità); DICHIARATO con riferimento (messaggio o data); DECISIONE_APPROVATA con riferimento datato;
campi non forniti null (mai 0 né segnaposti testuali, rifiutati solo se sono l'INTERO valore del campo);
numeri solo con stato VERIFICATO, DICHIARATO o DECISIONE_APPROVATA, con unità, periodo strutturato e fonte; l'unica
eccezione sono i risultati di scenario (IPOTESI, calcolati solo da ipotesi dichiarate, mai previsioni);
priorità di mercato solo con criteri approvati; riferimenti (id) esistenti; dipendenze senza cicli;
rinvio per nome a export-compliance-navigator, investment-simulation-skills, business-funding-skills (nessun esito qui);
nessuna previsione, punteggio, classifica, garanzia, raccomandazione di scelta o parere.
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


def _check_measure(m, tag, st, has_ref, errors, value_statuses, need_ref=True):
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
        m.get("period") is None and unit_ok and bool(CADENCE_UNIT.search(m["unit"])))
    if not unit_ok or not period_ok:
        errors.append(f"{tag}.measure: valore con unità e periodo richiesti (period null solo se l'unità include la cadenza, per esempio t/mese)")
    if need_ref and not has_ref:
        errors.append(f"{tag}.measure: valore solo con fonte (anche solo dichiarata)")
    if st not in value_statuses:
        errors.append(f"{tag}.measure: un valore numerico con stato {st} non è ammesso (ammessi {sorted(value_statuses)}): numeri solo da fonte, dichiarazione o decisione")
    if _num(v) and v == 0 and st not in NUM_STATUSES:
        errors.append(f"{tag}.measure: zero solo se dichiarato o documentato, mai per default")


def _check_item(d, tag, errors, *, verifiable=True, value_statuses=NUM_STATUSES, allowed=None,
                text_field="statement", need_ref=True):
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
    _check_measure(d.get("measure"), tag, st, has_ref, errors, value_statuses, need_ref)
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


def _outcome_by_results(outcome, scope_known, states, result_statuses, errors, pending_marker=True):
    if not scope_known:
        return
    if outcome == "BLOCCATO_DA_DATI" and any(s in result_statuses for s in states):
        errors.append("outcome: BLOCCATO_DA_DATI con perimetro noto solo se nessuna voce ha un risultato; con almeno una dichiarazione, un'ipotesi, un conflitto o un dato verificato l'esito è PARZIALE")
    if outcome == "BLOCCATO_DA_FONTI":
        if any(s in result_statuses for s in states):
            errors.append("outcome: BLOCCATO_DA_FONTI solo se nessuna voce ha un risultato; con almeno un risultato l'esito è PARZIALE")
        if not any(s in ("NON_VERIFICABILE", "DA_CONFERMARE") for s in states):
            errors.append("outcome: BLOCCATO_DA_FONTI richiede almeno una voce NON_VERIFICABILE o DA_CONFERMARE (fonte necessaria non fornita o non esaminabile)")


def main(argv, name, validate):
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


FORBIDDEN_KEYS = COMMON_FORBIDDEN | {"ammissibilita", "eligibility", "esito_ammissibilita", "roi", "irr", "tir", "npv", "van"}
DELEGATES = {"export-compliance-navigator", "investment-simulation-skills", "business-funding-skills"}
OB_RE, CR_RE, AS_RE = re.compile(r"^OB-\d{2,}$"), re.compile(r"^CR-\d{2,}$"), re.compile(r"^AS-\d{2,}$")
AT_RE, CS_RE, SC_RE = re.compile(r"^AT-\d{2,}$"), re.compile(r"^CS-\d{2,}$"), re.compile(r"^SC-\d{2,}$")
KP_RE, PM_RE, PR_RE = re.compile(r"^KP-\d{2,}$"), re.compile(r"^PM-\d{2,}$"), re.compile(r"^PR-\d{2,}$")
RESULT_STATUSES = {"VERIFICATO", "DICHIARATO", "CONFLITTO_FONTI", "IPOTESI", "DECISIONE_APPROVATA"}
UNKNOWN_SCOPE_STATUSES = {"DICHIARATO", "CONFLITTO_FONTI", "MANCANTE"}
SCENARIO_KINDS = {"ricavi", "margini", "costi_totali"}
SCENARIO_STATUSES = {"IPOTESI", "MANCANTE", "DA_CONFERMARE", "NON_APPLICABILE", "PROPOSTA"}
CRITERIA_STATUSES = {"PROPOSTA", "DICHIARATO", "DECISIONE_APPROVATA", "MANCANTE", "DA_CONFERMARE"}
PRIORITY_STATUSES = {"PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "DA_CONFERMARE", "NON_APPLICABILE"}
SECTIONS = ("criteria", "objectives", "assumptions", "activities", "costs", "scenarios", "kpis", "priorities", "prerequisites")


def _ref_list(d, key, regex, existing, tag, errors, label, required=False):
    v = d.get(key)
    if v is None or v == []:
        if required:
            errors.append(f"{tag}.{key}: almeno un riferimento ({label})")
        return []
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v) or len(set(v)) != len(v):
        errors.append(f"{tag}.{key}: elenco di id distinti ({label})")
        return []
    for x in v:
        if x not in existing:
            errors.append(f"{tag}.{key}: {x} inesistente ({label})")
    return v


def _cycle(deps):
    state = {}

    def visit(n, stack):
        if state.get(n) == 2:
            return False
        if n in stack:
            return True
        stack.add(n)
        for m in deps.get(n, ()):
            if m in deps and visit(m, stack):
                return True
        stack.discard(n)
        state[n] = 2
        return False
    return any(visit(n, set()) for n in deps)


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    _walk(doc, "$", errors, FORBIDDEN_KEYS)
    ctx = doc.get("context") if isinstance(doc.get("context"), dict) else None
    scope_known, tm = _check_context(ctx, errors)
    ctx = ctx or {}
    hz = ctx.get("horizon")
    if hz is not None:
        if not isinstance(hz, dict) or set(hz) - {"start", "end"}:
            errors.append("context.horizon: oggetto {start, end} oppure null")
        else:
            for f in ("start", "end"):
                if hz.get(f) is not None and not _iso(hz.get(f)):
                    errors.append(f"context.horizon.{f}: data AAAA, AAAA-MM o AAAA-MM-GG oppure null (mai testo libero)")
            if _iso(hz.get("start")) and _iso(hz.get("end")) and _pad(hz["start"]) > _pad(hz["end"]):
                errors.append("context.horizon: start successivo a end")
    outcome = _check_outcome(doc, scope_known, errors)

    lists = {k: _list_of(doc, k, errors) for k in SECTIONS}
    pend = doc.get("pending_decisions")
    if pend is not None and not (isinstance(pend, list) and all(_real_text(x) for x in pend)):
        errors.append("pending_decisions: elenco di testi")
    if not scope_known:
        for k in ("activities", "costs", "scenarios", "kpis", "priorities"):
            if lists[k]:
                errors.append(f"{k}: con perimetro ignoto (prodotto o mercati null) la sezione resta vuota")

    ids = {k: set() for k in SECTIONS}
    info = {}
    states, states_nodeleg = [], []
    unexamined_bad = []

    def run(section, regex, **kw):
        for n, d in enumerate(lists[section]):
            tag, ok = _id_check(d, n, regex, section, ids[section], errors)
            if not ok:
                continue
            res = _check_item(d, tag, errors, **kw)
            info[(section, d.get("id"))] = (d, res)
            states.append(res[0])
            if res[3] and res[0] not in ("DICHIARATO", "DECISIONE_APPROVATA"):
                unexamined_bad.append(tag)

    run("criteria", CR_RE, verifiable=False, allowed=CRITERIA_STATUSES)
    run("objectives", OB_RE, verifiable=False)
    run("assumptions", AS_RE)
    run("activities", AT_RE, verifiable=False)
    run("costs", CS_RE)
    run("scenarios", SC_RE, verifiable=False, allowed=SCENARIO_STATUSES, value_statuses={"IPOTESI"}, need_ref=False)
    run("kpis", KP_RE, verifiable=False)
    run("priorities", PM_RE, verifiable=False, allowed=PRIORITY_STATUSES)
    run("prerequisites", PR_RE)

    def known_item(section, i):
        return info.get((section, i), (None, None))[0]

    # perimetro ignoto: stati ammessi
    if not scope_known:
        for k in ("criteria", "objectives", "assumptions", "prerequisites"):
            for d in lists[k]:
                if isinstance(d, dict) and d.get("status") not in UNKNOWN_SCOPE_STATUSES:
                    errors.append(f"{d.get('id')}.status: con perimetro ignoto solo DICHIARATO, CONFLITTO_FONTI o MANCANTE")

    # criteri e obiettivi
    for d in lists["objectives"]:
        if not isinstance(d, dict):
            continue
        tag = d.get("id")
        if d.get("metric") is not None and not _real_text(d.get("metric")):
            errors.append(f"{tag}.metric: testo oppure null")
    # ipotesi di calcolo
    for d in lists["assumptions"]:
        if isinstance(d, dict) and d.get("status") == "IPOTESI" and isinstance(d.get("measure"), dict) and d["measure"].get("value") is not None:
            pass  # già rifiutato da _check_measure (numero con stato IPOTESI)

    # attività
    deps = {}
    for d in lists["activities"]:
        if not isinstance(d, dict):
            continue
        tag = d.get("id")
        mk = d.get("market")
        if mk is None or not isinstance(tm, list) or mk not in tm:
            errors.append(f"{tag}.market: uno dei context.target_markets")
        if not _text_or_null(d.get("channel")):
            errors.append(f"{tag}.channel: testo oppure null")
        for f in ("start", "end"):
            if d.get(f) is not None and not _iso(d.get(f)):
                errors.append(f"{tag}.{f}: data AAAA, AAAA-MM o AAAA-MM-GG oppure null (mai testo libero)")
        if _iso(d.get("start")) and _iso(d.get("end")) and _pad(d["start"]) > _pad(d["end"]):
            errors.append(f"{tag}: start successivo a end")
        _ref_list(d, "objective_ids", OB_RE, ids["objectives"], tag, errors, "obiettivi")
        dp = _ref_list(d, "depends_on", AT_RE, ids["activities"], tag, errors, "attività")
        if tag in dp:
            errors.append(f"{tag}.depends_on: dipendenza da se stessa")
        deps[tag] = [x for x in dp if x in ids["activities"]]
        # coerenza con orizzonte
        if isinstance(hz, dict):
            for f in ("start", "end"):
                if _iso(d.get(f)) and _iso(hz.get("start")) and _iso(hz.get("end")):
                    if not (_pad(hz["start"]) <= _pad(d[f]) <= _pad(hz["end"])):
                        errors.append(f"{tag}.{f}: fuori dall'orizzonte del piano (context.horizon)")
    if _cycle(deps):
        errors.append("activities.depends_on: dipendenze circolari")
    for d in lists["activities"]:
        if isinstance(d, dict):
            for x in d.get("depends_on") or []:
                o = known_item("activities", x)
                if o and _iso(d.get("start")) and _iso(o.get("end")) and _pad(d["start"]) < _pad(o["end"]):
                    errors.append(f"{d.get('id')}.start: precede la fine di {x}, da cui dipende")

    # costi
    for d in lists["costs"]:
        if not isinstance(d, dict):
            continue
        tag = d.get("id")
        if d.get("activity_id") not in ids["activities"]:
            errors.append(f"{tag}.activity_id: attività inesistente")

    # scenari
    for d in lists["scenarios"]:
        if not isinstance(d, dict):
            continue
        tag = d.get("id")
        if d.get("result_kind") not in SCENARIO_KINDS:
            errors.append(f"{tag}.result_kind: uno tra {sorted(SCENARIO_KINDS)}")
        aids = _ref_list(d, "assumption_ids", AS_RE, ids["assumptions"], tag, errors, "ipotesi di calcolo")
        m = d.get("measure")
        has_val = isinstance(m, dict) and m.get("value") is not None
        if has_val:
            if not aids:
                errors.append(f"{tag}.assumption_ids: un risultato di scenario richiede le ipotesi di calcolo da cui deriva")
            if not _real_text(d.get("method")):
                errors.append(f"{tag}.method: un risultato di scenario richiede il metodo di calcolo (testo, senza cifre)")
            elif FIGURE_IN_TEXT.search(d["method"]):
                errors.append(f"{tag}.method: nessuna cifra nel metodo")
            for a in aids:
                o = known_item("assumptions", a)
                om = o.get("measure") if o else None
                if not o or not isinstance(om, dict) or om.get("value") is None or o.get("status") not in NUM_STATUSES:
                    errors.append(f"{tag}: l'ipotesi {a} non ha un valore da fonte, dichiarazione o decisione: il risultato non è calcolabile")
            if d.get("status") != "IPOTESI":
                errors.append(f"{tag}.status: un risultato di scenario è IPOTESI (calcolo condizionato, non una previsione)")
        elif d.get("status") == "IPOTESI":
            errors.append(f"{tag}: IPOTESI senza risultato: usare MANCANTE o DA_CONFERMARE")

    # indicatori
    for d in lists["kpis"]:
        if isinstance(d, dict) and d.get("objective_id") not in ids["objectives"]:
            errors.append(f"{d.get('id')}.objective_id: obiettivo inesistente")

    # priorità
    orders = {}
    for d in lists["priorities"]:
        if not isinstance(d, dict):
            continue
        tag = d.get("id")
        mk = d.get("market")
        if mk is None or not isinstance(tm, list) or mk not in tm:
            errors.append(f"{tag}.market: uno dei context.target_markets")
        cids = _ref_list(d, "criteria_ids", CR_RE, ids["criteria"], tag, errors, "criteri")
        po = d.get("priority_order")
        approved = d.get("status") == "DECISIONE_APPROVATA"
        crit_ok = bool(cids) and all((known_item("criteria", c) or {}).get("status") == "DECISIONE_APPROVATA" for c in cids)
        if po is not None:
            if not (isinstance(po, int) and not isinstance(po, bool) and po >= 1):
                errors.append(f"{tag}.priority_order: intero >= 1 oppure null")
            elif not approved or not crit_ok:
                errors.append(f"{tag}.priority_order: solo con stato DECISIONE_APPROVATA e criteri tutti DECISIONE_APPROVATA; altrimenti null")
            elif po in orders.values():
                errors.append(f"{tag}.priority_order: ordine duplicato")
            else:
                orders[tag] = po
        if approved and not crit_ok:
            errors.append(f"{tag}: una priorità DECISIONE_APPROVATA richiede criteri (criteria_ids) tutti DECISIONE_APPROVATA")
        if approved and po is None:
            errors.append(f"{tag}.priority_order: richiesto con DECISIONE_APPROVATA")

    # prerequisiti e rinvii
    deleg = []
    for d in lists["prerequisites"]:
        if isinstance(d, dict):
            if _check_delegation(d, d.get("id"), errors, DELEGATES, d.get("status")):
                deleg.append(d.get("id"))
    for k in ("criteria", "objectives", "assumptions", "activities", "costs", "scenarios", "kpis", "priorities"):
        for d in lists[k]:
            if isinstance(d, dict) and d.get("delegated_to") is not None:
                errors.append(f"{d.get('id')}.delegated_to: ammesso solo nei prerequisiti (prerequisites)")

    if outcome and scope_known:
        _outcome_by_results(outcome, scope_known, states, RESULT_STATUSES, errors)
        if outcome == "COMPLETO":
            objs = [d for d in lists["objectives"] if isinstance(d, dict)]
            if not objs:
                errors.append("outcome: COMPLETO richiede almeno un obiettivo")
            for d in objs:
                m = d.get("measure")
                if d.get("status") not in ("DICHIARATO", "DECISIONE_APPROVATA") or not (isinstance(m, dict) and m.get("value") is not None):
                    errors.append(f"outcome: COMPLETO richiede per {d.get('id')} un valore obiettivo DICHIARATO o DECISIONE_APPROVATA")
                if not any(isinstance(k, dict) and k.get("objective_id") == d.get("id") for k in lists["kpis"]):
                    errors.append(f"outcome: COMPLETO richiede almeno un indicatore (kpis) per {d.get('id')}")
            acts = [d for d in lists["activities"] if isinstance(d, dict)]
            for mk in tm:
                if not any(a.get("market") == mk for a in acts):
                    errors.append(f"outcome: COMPLETO richiede almeno un'attività per il mercato {mk}")
            for a in acts:
                cs = [c for c in lists["costs"] if isinstance(c, dict) and c.get("activity_id") == a.get("id")]
                if not any(isinstance(c.get("measure"), dict) and c["measure"].get("value") is not None for c in cs):
                    errors.append(f"outcome: COMPLETO richiede un costo con valore per l'attività {a.get('id')}")
            if len(tm) > 1:
                pm = [p for p in lists["priorities"] if isinstance(p, dict) and p.get("status") == "DECISIONE_APPROVATA"]
                if sorted(p.get("market") for p in pm) != sorted(tm):
                    errors.append("outcome: COMPLETO con più mercati richiede una priorità DECISIONE_APPROVATA per ogni mercato (criteri approvati)")
            bad = [s for k in SECTIONS for d in lists[k] if isinstance(d, dict) and d.get("id") not in deleg
                   for s in [d.get("status")] if s in NO_COMPLETE_STATUSES]
            if bad:
                errors.append("outcome: COMPLETO incompatibile con voci MANCANTE, NON_VERIFICABILE, CONFLITTO_FONTI o DA_CONFERMARE (esclusi i rinvii dichiarati ad altra skill)")
            if unexamined_bad:
                errors.append(f"outcome: COMPLETO incompatibile con fonti non esaminate su voci non dichiarate o approvate: {unexamined_bad}")
            if pend:
                errors.append("outcome: COMPLETO incompatibile con pending_decisions non vuote")
    return errors


if __name__ == "__main__":
    sys.exit(main(sys.argv, "validate_plan.py", validate))
