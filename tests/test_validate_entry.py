import copy
import json
import pathlib
import unittest

from scripts.validate_entry import validate

EXAMPLE = pathlib.Path(__file__).resolve().parents[1] / "market-entry-strategist" / "references" / "example-entry.json"
A, B = "Paese Demo A (dato sintetico)", "Paese Demo B (dato sintetico)"
CHAT = {"ref": "Dichiarazione dell'utente, messaggio del 2026-12-10", "date": None, "examined": False}
DOC = {"ref": "Preventivo del fornitore", "date": "2026-11-30", "examined": True}


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def get(doc, section, iid):
    return next(d for d in doc[section] if d["id"] == iid)


def complete():
    """Scheda COMPLETO: un mercato, due modalità, tutte le dimensioni, punti contrattuali dichiarati."""
    a = sample()
    a["context"]["target_markets"] = [A]
    a["outcome"], a["outcome_reason"] = "COMPLETO", None
    a["options"] = [o for o in a["options"] if o["market"] == A]
    ev, n = [], 0
    for oid in ("OP-01", "OP-02"):
        for dim in ("costi", "controllo", "margini", "rischi", "tempi", "vincoli"):
            n += 1
            e = {"id": f"EV-{n:02d}", "option_id": oid, "dimension": dim, "statement": f"Valutazione {dim} per {oid}",
                 "measure": None, "status": "IPOTESI", "source": None, "gaps": ["da verificare"]}
            if dim in ("costi", "margini", "tempi"):
                unit = {"costi": "EUR", "margini": "EUR", "tempi": "mesi"}[dim]
                e.update(measure={"value": 10, "unit": unit, "period": "2027"}, status="VERIFICATO",
                         source=copy.deepcopy(DOC), gaps=[])
            if dim == "vincoli":
                e.update(delegated_to="export-compliance-navigator", status="DA_CONFERMARE")
            ev.append(e)
    a["evaluations"] = ev
    a["partner_evidence"] = []
    a["contract_points"] = [
        {"id": "CT-01", "option_id": "OP-01", "topic": "Esclusiva territoriale", "statement": "Clausola presente nella bozza ricevuta",
         "status": "DICHIARATO", "source": copy.deepcopy(CHAT), "gaps": ["leggere la bozza"]},
        {"id": "CT-02", "option_id": "OP-02", "topic": "Responsabilità sui resi", "statement": "Gestita dall'azienda",
         "status": "DICHIARATO", "source": copy.deepcopy(CHAT), "gaps": ["conferma"]}]
    a["comparisons"] = [{"id": "CF-01", "dimension": "costi", "evaluation_ids": ["EV-01", "EV-07"], "limits": None}]
    a["pending_decisions"] = []
    return a


class ValidateEntry(unittest.TestCase):
    def bad(self, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes(self):
        self.assertEqual(validate(sample()), [])

    def test_complete_passes(self):
        self.assertEqual(validate(complete()), [])

    # stati e fonti
    def test_verified_needs_examined_dated_source(self):
        a = sample(); d = get(a, "evaluations", "EV-01"); d["status"] = "VERIFICATO"
        self.bad(a, "VERIFICATO richiede fonte")
        d["source"] = copy.deepcopy(DOC)
        self.assertEqual(validate(a), [])
        d["source"]["date"] = None
        self.bad(a, "VERIFICATO richiede fonte")
        d["source"] = {"ref": "Preventivo", "date": "2026-11", "examined": False}
        self.bad(a, "VERIFICATO richiede fonte")

    def test_options_never_verified(self):
        a = sample(); d = get(a, "options", "OP-01"); d["status"] = "VERIFICATO"; d["source"] = copy.deepcopy(DOC)
        self.bad(a, "per questa voce sono ammessi solo")

    def test_declared_needs_reference(self):
        a = sample(); get(a, "evaluations", "EV-01")["source"] = None
        self.bad(a, "DICHIARATO richiede il riferimento")

    def test_status_vocabulary(self):
        a = sample(); get(a, "evaluations", "EV-01")["status"] = "CONFERMATO"
        self.bad(a, "fuori dal vocabolario")

    def test_conflict_needs_two_examined_distinct_documents(self):
        def conflict():
            a = sample(); d = get(a, "evaluations", "EV-01")
            d.update(status="CONFLITTO_FONTI", measure=None, statement="Preventivo X contro preventivo Y per l'avvio",
                     sources=[{"ref": "Preventivo X", "date": "2026-11-01", "examined": True},
                              {"ref": "Preventivo Y", "date": "2026-11-20", "examined": True}],
                     gaps=["la scelta della fonte spetta al titolare"])
            del d["source"]
            return a, d
        a, d = conflict(); self.assertEqual(validate(a), [])
        a, d = conflict(); d["sources"] = d["sources"][:1]; self.bad(a, "almeno due fonti documentali")
        a, d = conflict(); d["sources"][1]["examined"] = False; self.bad(a, "fonti esaminate")
        a, d = conflict(); d["declared_value"] = "5"; self.bad(a, "nessun valore scelto")

    def test_gaps_required(self):
        a = sample(); get(a, "evaluations", "EV-03")["gaps"] = []
        self.bad(a, "gaps")

    # numeri, null, segnaposti
    def test_number_only_with_documented_or_declared_status(self):
        a = sample(); get(a, "evaluations", "EV-01")["status"] = "IPOTESI"
        self.bad(a, "non è ammesso")

    def test_measure_needs_unit_period_source(self):
        a = sample(); get(a, "evaluations", "EV-01")["measure"]["unit"] = None
        self.bad(a, "unità e periodo")
        a = sample(); get(a, "evaluations", "EV-01")["measure"]["period"] = None
        self.bad(a, "unità e periodo")
        a = sample(); get(a, "evaluations", "EV-01")["source"] = None
        self.bad(a, "valore solo con fonte")
        a = sample(); get(a, "evaluations", "EV-01")["measure"] = {"value": 4, "unit": "mesi", "period": "2027-Q1"}
        self.assertEqual(validate(a), [])
        a = sample(); get(a, "evaluations", "EV-01")["measure"]["period"] = "primo semestre"
        self.bad(a, "period")

    def test_qualitative_dimensions_have_no_measure(self):
        a = sample(); get(a, "evaluations", "EV-03")["measure"] = {"value": 7, "unit": "punti", "period": "2027"}
        self.bad(a, "qualitativa")
        a = sample(); get(a, "evaluations", "EV-03")["measure"] = None
        self.assertEqual(validate(a), [])

    def test_placeholders_rejected_only_when_whole_value(self):
        for ph in ("n.d.", "non indicato", "N/A", "TBD", "da definire", "ignoto", "unknown", "-", "  "):
            a = sample(); a["context"]["product"] = ph
            self.assertTrue(validate(a), ph)
            a = sample(); get(a, "contract_points", "CT-01")["topic"] = ph
            self.assertTrue(validate(a), ph)
            a = sample(); get(a, "evaluations", "EV-01")["measure"]["unit"] = ph
            self.assertTrue(validate(a), ph)
        a = sample(); get(a, "options", "OP-01")["statement"] = "Distributore da definire, nome n.d."
        self.assertEqual(validate(a), [])
        a = sample(); get(a, "partner_evidence", "PA-01")["partner"] = "n.d."
        self.bad(a, "partner")

    def test_null_allowed_for_unknowns(self):
        a = sample(); a["context"]["target_markets"] = None; a["context"]["product"] = None
        for k in ("options", "evaluations", "partner_evidence", "contract_points", "comparisons"):
            a[k] = []
        a["outcome"], a["outcome_reason"] = "BLOCCATO_DA_DATI", "perimetro ignoto"
        self.assertEqual(validate(a), [])

    def test_generic_product_rejected(self):
        a = sample(); a["context"]["product"] = "prodotto X"
        self.bad(a, "etichetta generica")

    def test_figures_not_in_descriptive_fields(self):
        a = sample(); get(a, "options", "OP-02")["statement"] = "Vendita diretta con margine del 30%"
        self.bad(a, "cifre con unità")
        a = sample(); get(a, "options", "OP-02")["statement"] = "Vendita diretta con 2 agenti interni"
        self.assertEqual(validate(a), [])

    # opzioni e riferimenti
    def test_mode_from_closed_list_and_unique(self):
        a = sample(); get(a, "options", "OP-01")["mode"] = "franchising"
        self.bad(a, "mode")
        a = sample(); get(a, "options", "OP-02")["mode"] = "distributore"
        self.bad(a, "già presente")
        a = sample(); get(a, "options", "OP-01")["market"] = "Paese Demo C"
        self.bad(a, "target_markets")

    def test_option_reference_must_exist(self):
        for sec, iid in (("evaluations", "EV-01"), ("partner_evidence", "PA-01"), ("contract_points", "CT-01")):
            a = sample(); get(a, sec, iid)["option_id"] = "OP-99"
            self.bad(a, "inesistente")
            if sec != "contract_points":  # un punto contrattuale con option_id null è comune a tutte le opzioni
                a = sample(); get(a, sec, iid)["option_id"] = None
                self.bad(a, "option_id: richiesto")

    def test_dimension_from_closed_list(self):
        a = sample(); get(a, "evaluations", "EV-01")["dimension"] = "popolarità"
        self.bad(a, "dimension")

    # partner
    def test_partner_only_with_evidence(self):
        a = sample(); d = get(a, "partner_evidence", "PA-01"); d.update(partner="Distribuzioni Demo", status="DICHIARATO")
        self.bad(a, "DICHIARATO richiede il riferimento")
        d["source"] = copy.deepcopy(CHAT)
        self.assertEqual(validate(a), [])
        d["status"] = "IPOTESI"
        self.bad(a, "per questa voce sono ammessi solo")
        d["status"] = "DA_CONFERMARE"; d["source"] = None
        self.bad(a, "solo con evidenza")
        a = sample(); get(a, "partner_evidence", "PA-01")["evidence_kind"] = "amicizia"
        self.bad(a, "evidence_kind")

    # confronti
    def two_cost_evals(self):
        a = sample(); get(a, "evaluations", "EV-02").update(
            measure={"value": 9000, "unit": "EUR", "period": "2027"}, status="DICHIARATO", source=copy.deepcopy(CHAT))
        a["comparisons"] = [{"id": "CF-02", "dimension": "costi", "evaluation_ids": ["EV-01", "EV-02"], "limits": None}]
        return a

    def test_comparison_homogeneous(self):
        a = self.two_cost_evals(); self.assertEqual(validate(a), [])
        a = self.two_cost_evals(); get(a, "evaluations", "EV-02")["measure"]["unit"] = "USD"
        self.bad(a, "unità diversa")
        a = self.two_cost_evals(); get(a, "evaluations", "EV-02")["measure"]["period"] = "2028"
        self.bad(a, "periodo diverso")
        a = self.two_cost_evals(); get(a, "evaluations", "EV-02")["measure"] = None; get(a, "evaluations", "EV-02")["status"] = "MANCANTE"
        self.bad(a, "non sono confrontabili")

    def test_comparison_rules(self):
        a = sample(); a["comparisons"][0]["evaluation_ids"] = ["EV-03", "EV-01"]
        self.bad(a, "dimensione diversa")
        a = sample(); a["comparisons"][0]["evaluation_ids"] = ["EV-03", "EV-99"]
        self.bad(a, "inesistente")
        a = sample(); a["comparisons"][0]["evaluation_ids"] = ["EV-03"]
        self.bad(a, "almeno due")
        a = sample(); get(a, "evaluations", "EV-04")["option_id"] = "OP-01"
        self.bad(a, "modalità diverse")
        a = sample(); get(a, "evaluations", "EV-04")["option_id"] = "OP-03"
        self.bad(a, "stesso mercato")
        a = sample(); get(a, "evaluations", "EV-04")["status"] = "DICHIARATO"; get(a, "evaluations", "EV-04")["source"] = copy.deepcopy(CHAT)
        a["comparisons"][0]["limits"] = None
        self.bad(a, "limits")

    # rinvii
    def test_delegation_only_compliance_only_vincoli(self):
        a = sample(); get(a, "evaluations", "EV-05")["delegated_to"] = "altra-skill"
        self.bad(a, "delegated_to")
        a = sample(); get(a, "evaluations", "EV-05")["status"] = "VERIFICATO"; get(a, "evaluations", "EV-05")["source"] = copy.deepcopy(DOC)
        self.bad(a, "resta")
        a = sample(); get(a, "evaluations", "EV-05")["measure"] = {"value": 1, "unit": "EUR", "period": "2027"}
        self.bad(a, "non ha valori")
        a = sample(); get(a, "evaluations", "EV-03")["delegated_to"] = "export-compliance-navigator"
        self.bad(a, "solo per la dimensione vincoli")

    def test_forbidden_keys(self):
        for k in ("opzione_migliore", "best_option", "modalita_consigliata", "vincitore", "winner", "ranking", "punteggio_totale",
                  "score", "previsione", "garanzia_successo", "conformita_attestata", "parere_legale", "raccomandazione"):
            a = sample(); a[k] = 1
            self.bad(a, "campo non ammesso")
            a = sample(); get(a, "evaluations", "EV-03")[k] = True
            self.bad(a, "campo non ammesso")
            a = sample(); a["comparisons"][0][k] = "x"
            self.bad(a, "campo non ammesso")

    # esiti
    def test_outcome_reason_required(self):
        a = sample(); a["outcome_reason"] = None
        self.bad(a, "outcome_reason")

    def test_unknown_scope_forces_blocked_by_data(self):
        for o in ("PARZIALE", "COMPLETO", "BLOCCATO_DA_FONTI"):
            a = sample(); a["context"]["target_markets"] = None; a["outcome"] = o
            self.bad(a, "BLOCCATO_DA_DATI")
        a = sample(); a["context"]["target_markets"] = None; a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "restano vuote")

    def test_unknown_scope_allows_declarations_without_option(self):
        a = sample(); a["context"]["target_markets"] = None; a["outcome"] = "BLOCCATO_DA_DATI"
        a["options"] = []; a["comparisons"] = []
        a["evaluations"] = [{"id": "EV-01", "option_id": None, "dimension": "costi", "statement": "Costo citato senza mercato",
                             "measure": None, "declared_value": "indicato a voce", "status": "DICHIARATO",
                             "source": copy.deepcopy(CHAT), "gaps": ["mercato e documento"]}]
        a["partner_evidence"] = []; a["contract_points"] = []
        self.assertEqual(validate(a), [])
        a["evaluations"][0]["status"] = "IPOTESI"; a["evaluations"][0].pop("declared_value")
        self.bad(a, "con perimetro ignoto solo")

    def test_blocked_rules_with_known_scope(self):
        a = sample(); a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "BLOCCATO_DA_DATI solo se nessuna voce ha un risultato")
        a = sample(); a["outcome"] = "BLOCCATO_DA_FONTI"
        self.bad(a, "BLOCCATO_DA_FONTI solo se nessuna voce")
        a = sample()
        a["evaluations"] = [get(a, "evaluations", "EV-02"), get(a, "evaluations", "EV-05")]
        a["partner_evidence"] = []; a["contract_points"] = []; a["comparisons"] = []
        a["outcome"] = "BLOCCATO_DA_DATI"; self.assertEqual(validate(a), [])
        a["outcome"] = "BLOCCATO_DA_FONTI"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_DATI")
        # solo un punto contrattuale da confermare su un documento non fornito: l'unico ostacolo è la fonte
        a["evaluations"] = [get(a, "evaluations", "EV-05")]
        a["contract_points"] = [get(sample(), "contract_points", "CT-01")]
        self.assertEqual(validate(a), [])
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_FONTI")

    def test_skill_hypotheses_alone_are_not_a_result(self):
        """Tema 10: IPOTESI su controllo e rischi scritte dalla skill non rendono PARZIALE la scheda."""
        a = sample()
        a["evaluations"] = [get(a, "evaluations", x) for x in ("EV-02", "EV-03", "EV-04", "EV-05")]
        get(a, "options", "OP-01")["status"] = "PROPOSTA"; get(a, "options", "OP-01")["source"] = None
        a["partner_evidence"] = []; a["contract_points"] = []
        a["outcome"] = "PARZIALE"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_DATI")
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.assertEqual(validate(a), [])
        get(a, "evaluations", "EV-03")["source"] = {"ref": "Dichiarazione dell'utente, messaggio del 2026-12-15", "date": None, "examined": False}
        a["outcome"] = "PARZIALE"
        self.assertEqual(validate(a), [])

    def test_not_applicable_option_is_a_result(self):
        a = sample()
        a["evaluations"] = [get(a, "evaluations", "EV-02")]
        a["partner_evidence"] = []; a["contract_points"] = []; a["comparisons"] = []
        get(a, "options", "OP-03").update(status="NON_APPLICABILE", statement="Vendita online non pertinente: l'utente vende solo a catene", gaps=[])
        self.assertEqual(validate(a), [])

    # Tema 2 della prima prova cieca: rinvio a compliance solo per requisiti regolatori, opzione NON_APPLICABILE
    def test_compliance_delegation_not_for_tax_or_corporate(self):
        a = sample(); get(a, "evaluations", "EV-05")["statement"] = "Vincoli fiscali e stabile organizzazione nel Paese Demo A"
        self.bad(a, "non quelli fiscali o societari")
        a = sample(); d = get(a, "evaluations", "EV-05")
        d.update(statement="Vincoli fiscali per la vendita online nel Paese Demo A", delegated_to=None, status="DA_CONFERMARE",
                 gaps=["Verificare con il consulente fiscale o legale"])
        self.assertEqual(validate(a), [])

    def test_not_applicable_option_source_null_or_motivating(self):
        for src in (None, copy.deepcopy(CHAT)):
            a = sample()
            get(a, "options", "OP-03").update(status="NON_APPLICABILE", source=src, gaps=[],
                                              statement="Vendita online non pertinente: servizio erogato solo in presenza")
            self.assertEqual(validate(a), [], src)

    def test_complete_rules(self):
        a = complete(); a["options"] = a["options"][:1]
        self.bad(a, "almeno due modalità")
        a = complete(); a["evaluations"] = [e for e in a["evaluations"] if not (e["option_id"] == "OP-02" and e["dimension"] == "rischi")]
        a["comparisons"] = []
        self.bad(a, "dimensione rischi per OP-02")
        a = complete(); get(a, "evaluations", "EV-01").update(status="DICHIARATO", source=copy.deepcopy(CHAT), gaps=["preventivo"])
        a["comparisons"][0]["limits"] = "Una valutazione è dichiarata, l'altra documentata"
        self.bad(a, "un costo solo dichiarato è un fatto")
        a = complete(); get(a, "evaluations", "EV-03").update(status="DICHIARATO", source=copy.deepcopy(CHAT), gaps=["contratto"])
        self.assertEqual(validate(a), [])  # margini: scelta o stima dell'organizzazione, DICHIARATO ammesso
        a = complete(); a["partner_evidence"] = [{"id": "PA-01", "option_id": "OP-01", "evidence_kind": "accordo", "partner": "Distributore Demo",
                                                  "statement": "Accordo riferito dall'utente", "status": "DICHIARATO", "source": copy.deepcopy(CHAT), "gaps": ["testo"]}]
        self.bad(a, "accordi e disponibilità dei partner sono fatti")
        a = complete(); get(a, "evaluations", "EV-01").update(measure=None, status="MANCANTE", source=None, gaps=["preventivo"])
        a["comparisons"] = []
        self.bad(a, "COMPLETO richiede per OP-01/costi un valore")
        self.bad(a, "COMPLETO incompatibile con voci")
        a = complete(); a["contract_points"] = a["contract_points"][:1]
        self.bad(a, "punto contrattuale")
        a = complete(); a["contract_points"][0]["status"] = "DA_CONFERMARE"
        self.bad(a, "COMPLETO incompatibile con voci")
        a = complete(); get(a, "evaluations", "EV-03")["source"] = {"ref": "Nota interna", "date": None, "examined": False}
        self.bad(a, "fonti non esaminate")
        a = complete(); a["pending_decisions"] = ["scegliere"]
        self.bad(a, "pending_decisions")
        a = complete(); get(a, "evaluations", "EV-06")["status"] = "MANCANTE"
        self.assertEqual(validate(a), [])  # il rinvio dichiarato non blocca COMPLETO
        a = complete(); a["context"]["target_markets"] = [A, B]
        self.bad(a, "almeno due modalità confrontabili per il mercato")


    # Tema 8 della prima prova cieca: durate e titolare del margine
    def test_duration_without_period(self):
        a = complete(); e = next(x for x in a["evaluations"] if x["dimension"] == "tempi")
        e["measure"] = {"value": 6, "unit": "mesi", "period": None}
        self.assertEqual(validate(a), [])
        e["measure"] = {"value": 6, "unit": "EUR", "period": None}
        self.bad(a, "unità e periodo")
        a = complete(); e = next(x for x in a["evaluations"] if x["dimension"] == "costi")
        e["measure"] = {"value": 6, "unit": "mesi", "period": None}
        self.bad(a, "unità e periodo")

    def test_margin_holder(self):
        a = complete()
        m = [x for x in a["evaluations"] if x["dimension"] == "margini"]
        for x in m:
            x["margin_holder"] = "azienda"
        a["comparisons"].append({"id": "CF-02", "dimension": "margini", "evaluation_ids": [m[0]["id"], m[1]["id"]], "limits": None})
        self.assertEqual(validate(a), [])
        m[1]["margin_holder"] = "partner"
        self.bad(a, "titolare del margine")
        m[1]["margin_holder"] = "distributore"
        self.bad(a, "margin_holder")
        a = complete(); a["evaluations"][0]["margin_holder"] = "azienda"
        self.bad(a, "solo per la dimensione margini")


    # Tema 10 della prima prova cieca: punti contrattuali comuni
    def test_common_contract_point_option_null(self):
        a = complete()
        a["contract_points"] = [{"id": "CT-01", "option_id": None, "topic": "Pagamenti",
                                 "statement": "Pagamento anticipato richiesto a ogni controparte", "status": "DICHIARATO",
                                 "source": copy.deepcopy(CHAT), "gaps": ["verifica con il proprio consulente legale"]}]
        self.assertEqual(validate(a), [])
        a = sample(); get(a, "evaluations", "EV-01")["option_id"] = None
        self.bad(a, "option_id: richiesto")


if __name__ == "__main__":
    unittest.main()
