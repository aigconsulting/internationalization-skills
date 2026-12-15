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
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_common import *  # noqa: E402,F401,F403  (modulo comune: references/export-contract.md)
from export_common import (  # noqa: E402
    _scannable, _num, _check_common_sections, _iso, _pad, _text_or_null, _real_text, _walk, _check_item, _id_check, _list_of, _check_context, _check_outcome, _check_delegation, _outcome_precedence, _is_result, SOURCE_BLOCK_STATUSES, run,
)


FORBIDDEN_KEYS = COMMON_FORBIDDEN | {"ammissibilita", "eligibility", "esito_ammissibilita", "roi", "irr", "tir", "npv", "van"}
DELEGATES = {"export-compliance-navigator", "investment-simulation-skills", "business-funding-skills"}
OB_RE, CR_RE, AS_RE = re.compile(r"^OB-\d{2,}$"), re.compile(r"^CR-\d{2,}$"), re.compile(r"^AS-\d{2,}$")
AT_RE, CS_RE, SC_RE = re.compile(r"^AT-\d{2,}$"), re.compile(r"^CS-\d{2,}$"), re.compile(r"^SC-\d{2,}$")
KP_RE, PM_RE, PR_RE = re.compile(r"^KP-\d{2,}$"), re.compile(r"^PM-\d{2,}$"), re.compile(r"^PR-\d{2,}$")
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


FORMULAS = ("prodotto", "somma", "differenza")


def _check_formula(d, tag, aids, known_item, errors):
    """Ricalcola il risultato di scenario dai valori delle ipotesi, nell'ordine di assumption_ids."""
    f = d.get("formula")
    if f not in FORMULAS:
        errors.append(f"{tag}.formula: una tra {list(FORMULAS)} (richiesta con un risultato: il validatore ricalcola il valore)")
        return
    vals = []
    for a in aids:
        o = known_item("assumptions", a)
        om = o.get("measure") if o else None
        if not isinstance(om, dict) or not _num(om.get("value")):
            return
        vals.append(om["value"])
    if not vals:
        return
    if f == "prodotto":
        calc = 1
        for v in vals:
            calc *= v
    elif f == "somma":
        calc = sum(vals)
    else:
        calc = vals[0] - sum(vals[1:])
    got = d["measure"]["value"]
    if _num(got) and abs(got - calc) > max(abs(calc) * 0.005, 0.01):
        errors.append(f"{tag}.measure.value: non corrisponde alla formula {f} applicata alle ipotesi {aids} (atteso {calc:g})")


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    _walk(_scannable(doc), "$", errors, FORBIDDEN_KEYS)
    n_refused = _check_common_sections(doc, errors)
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
            states.append((res[0], res[2], d.get("delegated_to") is not None))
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
            _check_formula(d, tag, aids, known_item, errors)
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
        own = [(st, ref) for st, ref, dlg in states if not dlg]
        has_result = any(_is_result(st, ref) for st, ref in own)
        data_missing = not own or any(st == "MANCANTE" for st, _ in own)
        source_block = any(st in SOURCE_BLOCK_STATUSES for st, _ in own)
        _outcome_precedence(outcome, scope_known, has_result, data_missing, source_block, errors)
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
            # i costi sono fatti (preventivi): per COMPLETO VERIFICATO o DECISIONE_APPROVATA (budget deciso), mai solo dichiarati
            for c in lists["costs"]:
                if isinstance(c, dict) and c.get("status") not in ("VERIFICATO", "DECISIONE_APPROVATA", "NON_APPLICABILE"):
                    errors.append(f"outcome: COMPLETO richiede per il costo {c.get('id')} un valore VERIFICATO (preventivo esaminato e datato) o DECISIONE_APPROVATA: un costo solo dichiarato è un fatto da documentare")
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
    sys.exit(run(sys.argv, "validate_plan.py", validate))
