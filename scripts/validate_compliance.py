#!/usr/bin/env python3
"""Valida una scheda di verifiche doganali e regolatorie per l'export.

Controlla forma e coerenza, non la correttezza normativa.
Regole: codice merceologico e dazio solo con fonte esaminata e datata; un obbligo solo con fonte
ufficiale esaminata e datata e prodotto identificato; campi non forniti null (mai 0 né segnaposti);
nessuna attestazione di conformità, esenzione, via libera o dichiarazione doganale.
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
AREAS = {"dazi", "documenti", "restrizioni", "etichettatura", "certificazioni", "sanitario", "altro"}
KINDS = {"obbligo", "raccomandazione", "da_classificare"}
FORBIDDEN_KEYS = {
    "conforme", "compliance_certified", "conformita_certificata", "esente_dazi", "duty_free",
    "via_libera", "export_approved", "dichiarazione_doganale", "customs_declaration",
    "parere_legale", "legal_opinion",
}
EX_RE = re.compile(r"^EX-\d{2,}$")
RQ_RE = re.compile(r"^RQ-\d{2,}$")
PARTIAL_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")


def _iso(v):
    if not isinstance(v, str) or not PARTIAL_DATE.match(v):
        return False
    try:
        date.fromisoformat(v if len(v) == 10 else v + ("-01" if len(v) == 7 else "-01-01"))
        return True
    except ValueError:
        return False


def _full_date(v):
    try:
        date.fromisoformat(v)
        return True
    except (TypeError, ValueError):
        return False


def _text(v):
    return isinstance(v, str) and v.strip() != ""


def _text_or_null(v):
    return v is None or _text(v)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v not in (float("inf"), float("-inf"))


def _walk(node, path, errors):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in FORBIDDEN_KEYS:
                errors.append(f"{path}.{k}: campo non ammesso (nessuna attestazione di conformità, esenzione, via libera o dichiarazione)")
            _walk(v, f"{path}.{k}", errors)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, f"{path}[{i}]", errors)
    elif isinstance(node, float) and not _num(node):
        errors.append(f"{path}: numero non finito")


def _source_ok(src):
    """Fonte esaminata e datata."""
    return (isinstance(src, dict) and _text(src.get("ref")) and src.get("examined") is True
            and _iso(src.get("date")))


def _check_source_shape(src, tag, errors):
    if src is None:
        return
    if not isinstance(src, dict) or not _text(src.get("ref")):
        errors.append(f"{tag}.source: oggetto con ref oppure null")
        return
    if src.get("date") is not None and not _iso(src.get("date")):
        errors.append(f"{tag}.source.date: data AAAA, AAAA-MM o AAAA-MM-GG oppure null se non nota")
    if not isinstance(src.get("examined"), bool):
        errors.append(f"{tag}.source.examined: true o false (esaminata o solo citata)")


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    _walk(doc, "$", errors)

    ctx = doc.get("context")
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
        ctx = {}
    for f in ("company", "product", "origin_country"):
        if not _text_or_null(ctx.get(f)):
            errors.append(f"context.{f}: testo oppure null se non fornito (non un segnaposto)")
    if not _full_date(ctx.get("as_of")):
        errors.append("context.as_of: data ISO richiesta")
    product_known = _text(ctx.get("product"))

    outcome = doc.get("outcome")
    if outcome not in OUTCOMES:
        errors.append(f"outcome: uno tra {sorted(OUTCOMES)}")
    elif outcome != "COMPLETO" and not _text(doc.get("outcome_reason")):
        errors.append("outcome_reason: motivo richiesto per un esito non COMPLETO")

    markets = doc.get("markets")
    if markets in (None, []) and outcome == "BLOCCATO_DA_DATI":
        return errors  # prodotto o mercato non indicati: nessun mercato da schedare, non se ne inventa uno
    if not isinstance(markets, list) or not markets:
        errors.append("markets: elenco non vuoto richiesto (vuoto o null solo con esito BLOCCATO_DA_DATI)")
        return errors

    seen, seen_rq = set(), set()
    for n, m in enumerate(markets):
        mid = m.get("id") if isinstance(m, dict) else None
        tag = mid if isinstance(mid, str) else f"markets[{n}]"
        if not isinstance(m, dict):
            errors.append(f"{tag}: deve essere un oggetto")
            continue
        if not isinstance(mid, str) or not EX_RE.match(mid):
            errors.append(f"{tag}: id nel formato EX-nn")
        elif mid in seen:
            errors.append(f"{tag}: id duplicato")
        seen.add(mid)
        if not _text(m.get("country")):
            errors.append(f"{tag}.country: richiesto")

        cl = m.get("classification")
        if cl is not None:
            if not isinstance(cl, dict):
                errors.append(f"{tag}.classification: oggetto oppure null")
            else:
                st = cl.get("status")
                if st not in STATUSES:
                    errors.append(f"{tag}.classification.status: fuori dal vocabolario comune")
                for f in ("code", "system"):
                    if not _text_or_null(cl.get(f)):
                        errors.append(f"{tag}.classification.{f}: testo oppure null se non noto")
                _check_source_shape(cl.get("source"), f"{tag}.classification", errors)
                if cl.get("code") is None and st == "VERIFICATO":
                    errors.append(f"{tag}.classification: VERIFICATO senza codice")
                if st == "VERIFICATO" and not _source_ok(cl.get("source")):
                    errors.append(f"{tag}.classification: VERIFICATO richiede fonte esaminata e datata")
                if cl.get("code") is not None and cl.get("source") is None and st not in ("DICHIARATO", "IPOTESI", "DA_CONFERMARE"):
                    errors.append(f"{tag}.classification: codice senza fonte: stato DICHIARATO, IPOTESI o DA_CONFERMARE")
        elif outcome == "COMPLETO":
            errors.append(f"{tag}.classification: null incompatibile con esito COMPLETO")

        duty = m.get("duty")
        if duty is not None:
            if not isinstance(duty, dict):
                errors.append(f"{tag}.duty: oggetto oppure null")
            else:
                rate = duty.get("rate_percent")
                if rate is not None:
                    if not _num(rate) or rate < 0:
                        errors.append(f"{tag}.duty.rate_percent: numero non negativo oppure null")
                    if not _source_ok(duty.get("source")):
                        errors.append(f"{tag}.duty: aliquota solo con fonte esaminata e datata")
                    if not _text(duty.get("period")):
                        errors.append(f"{tag}.duty.period: periodo o base di riferimento richiesti con un'aliquota")
                    if duty.get("status") not in STATUSES:
                        errors.append(f"{tag}.duty.status: fuori dal vocabolario comune")
                    if duty.get("status") == "VERIFICATO" and not _source_ok(duty.get("source")):
                        errors.append(f"{tag}.duty: VERIFICATO richiede fonte esaminata e datata")
                _check_source_shape(duty.get("source"), f"{tag}.duty", errors)
                decl = duty.get("declared_rate_percent")
                if decl is not None:
                    if not _num(decl) or decl < 0:
                        errors.append(f"{tag}.duty.declared_rate_percent: numero non negativo oppure null")
                    if rate is not None:
                        errors.append(f"{tag}.duty: aliquota dichiarata e aliquota verificata insieme: usare solo rate_percent")
                    if duty.get("status") not in ("DICHIARATO", "IPOTESI", "DA_CONFERMARE"):
                        errors.append(f"{tag}.duty: con aliquota solo dichiarata lo stato è DICHIARATO, IPOTESI o DA_CONFERMARE")

        orig = m.get("preferential_origin")
        if orig is not None:
            if not isinstance(orig, dict):
                errors.append(f"{tag}.preferential_origin: oggetto oppure null")
            else:
                if orig.get("claimed") not in (True, False, None):
                    errors.append(f"{tag}.preferential_origin.claimed: true, false o null (da verificare)")
                if orig.get("claimed") is True and not _source_ok(orig.get("proof")):
                    errors.append(f"{tag}.preferential_origin: origine preferenziale solo con prova esaminata e datata (accordo, regole d'origine)")

        reqs = m.get("requirements")
        if reqs is not None and not isinstance(reqs, list):
            errors.append(f"{tag}.requirements: elenco oppure null")
            reqs = None
        for r in reqs or []:
            rid = r.get("id") if isinstance(r, dict) else None
            rtag = f"{tag}/{rid}" if isinstance(rid, str) else f"{tag}/requirements"
            if not isinstance(r, dict):
                errors.append(f"{rtag}: deve essere un oggetto")
                continue
            if not isinstance(rid, str) or not RQ_RE.match(rid):
                errors.append(f"{rtag}: id nel formato RQ-nn")
            elif (mid, rid) in seen_rq:
                errors.append(f"{rtag}: id duplicato")
            seen_rq.add((mid, rid))
            if r.get("area") not in AREAS:
                errors.append(f"{rtag}.area: una tra {sorted(AREAS)}")
            kind, st = r.get("kind"), r.get("status")
            if kind not in KINDS:
                errors.append(f"{rtag}.kind: uno tra {sorted(KINDS)}")
            if st not in STATUSES:
                errors.append(f"{rtag}.status: fuori dal vocabolario comune")
            if not _text(r.get("description")):
                errors.append(f"{rtag}.description: richiesta")
            _check_source_shape(r.get("source"), rtag, errors)
            if kind == "obbligo":
                if not product_known:
                    errors.append(f"{rtag}: nessun obbligo per un prodotto non identificato")
                if not _source_ok(r.get("source")):
                    errors.append(f"{rtag}: un obbligo richiede fonte ufficiale esaminata e datata (altrimenti da_classificare)")
                if st in ("IPOTESI", "MANCANTE"):
                    errors.append(f"{rtag}: un obbligo non può essere {st}")
            if st == "VERIFICATO" and not _source_ok(r.get("source")):
                errors.append(f"{rtag}: VERIFICATO richiede fonte esaminata e datata")
            if r.get("specialist_review") not in (True, False):
                errors.append(f"{rtag}.specialist_review: true o false")
            if st != "VERIFICATO":
                gaps = r.get("gaps")
                if not isinstance(gaps, list) or not gaps or not all(_text(g) for g in gaps):
                    errors.append(f"{rtag}.gaps: fonti o verifiche necessarie per un requisito non verificato")
    return errors


def main(argv):
    if len(argv) != 2:
        print("uso: validate_compliance.py <scheda.json>", file=sys.stderr)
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


if __name__ == "__main__":
    sys.exit(main(sys.argv))
