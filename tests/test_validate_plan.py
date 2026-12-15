import copy
import json
import pathlib
import unittest

from scripts.validate_plan import validate

EXAMPLE = pathlib.Path(__file__).resolve().parents[1] / "export-plan-designer" / "references" / "example-plan.json"
A, B = "Paese Demo A (dato sintetico)", "Paese Demo B (dato sintetico)"
CHAT = {"ref": "Dichiarazione dell'utente, messaggio del 2026-12-10", "date": None, "examined": False}
APPROVED = {"ref": "Verbale del titolare del piano", "date": "2026-12-09", "examined": False}


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def get(doc, section, iid):
    return next(d for d in doc[section] if d["id"] == iid)


def complete():
    """Scheda COMPLETO: un solo mercato, dati essenziali DICHIARATO o DECISIONE_APPROVATA."""
    a = sample()
    a["context"]["target_markets"] = [A]
    a["outcome"], a["outcome_reason"] = "COMPLETO", None
    a["criteria"] = []
    a["objectives"] = [get(a, "objectives", "OB-01")]
    a["objectives"][0].update(status="DECISIONE_APPROVATA", source=copy.deepcopy(APPROVED), gaps=[])
    a["costs"] = [get(a, "costs", "CS-01")]
    a["costs"][0].update(status="VERIFICATO", gaps=[], source={"ref": "Preventivo del distributore (testo incollato)", "date": "2026-11-30", "examined": True},
                         statement="Costo di avvio della distribuzione dal preventivo incollato")
    a["costs"].append({"id": "CS-02", "activity_id": "AT-02", "statement": "Costo della fiera approvato a budget",
                       "measure": {"value": 5000, "unit": "EUR", "period": "2027"}, "status": "DECISIONE_APPROVATA",
                       "source": copy.deepcopy(APPROVED), "gaps": []})
    a["kpis"] = [{"id": "KP-01", "objective_id": "OB-01", "statement": "Fatturato export trimestrale",
                  "measure": {"value": 30000, "unit": "EUR", "period": "2027-Q2"}, "status": "DICHIARATO",
                  "source": copy.deepcopy(CHAT), "gaps": ["conferma"]}]
    a["priorities"] = []
    a["prerequisites"] = [get(a, "prerequisites", "PR-01")]
    a["pending_decisions"] = []
    return a


class ValidatePlan(unittest.TestCase):
    def bad(self, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes(self):
        self.assertEqual(validate(sample()), [])

    def test_complete_passes(self):
        self.assertEqual(validate(complete()), [])

    # stati e fonti
    def test_verified_needs_examined_dated_source(self):
        a = sample(); d = get(a, "costs", "CS-01"); d["status"] = "VERIFICATO"
        self.bad(a, "VERIFICATO richiede fonte")
        d["source"] = {"ref": "Preventivo del fornitore", "date": "2026-11-30", "examined": True}
        self.assertEqual(validate(a), [])
        d["source"]["date"] = None
        self.bad(a, "VERIFICATO richiede fonte")
        d["source"] = {"ref": "Preventivo", "date": "2026-11", "examined": False}
        self.bad(a, "VERIFICATO richiede fonte")

    def test_goals_and_estimates_never_verified(self):
        for sec, iid in (("objectives", "OB-01"), ("activities", "AT-01"), ("scenarios", "SC-01"), ("priorities", "PM-01")):
            a = sample(); d = get(a, sec, iid); d["status"] = "VERIFICATO"
            d["source"] = {"ref": "Documento", "date": "2026-11-30", "examined": True}
            self.bad(a, "non può essere VERIFICATO")

    def test_declared_needs_reference(self):
        a = sample(); get(a, "objectives", "OB-01")["source"] = None
        self.bad(a, "DICHIARATO richiede il riferimento")
        a = sample(); get(a, "objectives", "OB-01")["source"] = {"ref": "Messaggio del 2026-12-10", "date": None, "examined": False}
        self.assertEqual(validate(a), [])

    def test_approved_needs_dated_reference(self):
        a = sample(); d = get(a, "objectives", "OB-01"); d["status"] = "DECISIONE_APPROVATA"
        self.bad(a, "DECISIONE_APPROVATA richiede")
        d["source"] = copy.deepcopy(APPROVED)
        self.assertEqual(validate(a), [])

    def test_status_vocabulary(self):
        a = sample(); get(a, "objectives", "OB-01")["status"] = "CONFERMATO"
        self.bad(a, "fuori dal vocabolario")

    def test_conflict_needs_two_examined_distinct_documents(self):
        def conflict():
            a = sample(); d = get(a, "costs", "CS-02")
            d.update(status="CONFLITTO_FONTI", measure=None, statement="Preventivo X contro preventivo Y per la fiera",
                     sources=[{"ref": "Preventivo X", "date": "2026-11-01", "examined": True},
                              {"ref": "Preventivo Y", "date": "2026-11-20", "examined": True}],
                     gaps=["la scelta della fonte spetta al titolare"])
            return a, d
        a, d = conflict(); self.assertEqual(validate(a), [])
        a, d = conflict(); d["sources"] = d["sources"][:1]; self.bad(a, "almeno due fonti documentali")
        a, d = conflict(); d["sources"][1]["ref"] = "preventivo x"; self.bad(a, "almeno due fonti documentali")
        a, d = conflict(); d["sources"][1]["examined"] = False; self.bad(a, "fonti esaminate")
        a, d = conflict(); d["measure"] = {"value": 5, "unit": "EUR", "period": "2027"}; self.bad(a, "nessun valore scelto")
        a, d = conflict(); d["source"] = copy.deepcopy(CHAT); self.bad(a, "non entrambi")

    def test_gaps_required_unless_verified_or_approved(self):
        a = sample(); get(a, "objectives", "OB-01")["gaps"] = []
        self.bad(a, "gaps")
        a = sample(); d = get(a, "objectives", "OB-01"); d.update(status="DECISIONE_APPROVATA", gaps=[], source=copy.deepcopy(APPROVED))
        self.assertEqual(validate(a), [])

    # numeri e null
    def test_number_statuses(self):
        a = sample(); get(a, "assumptions", "AS-01")["status"] = "IPOTESI"
        self.bad(a, "non è ammesso")
        a = sample(); get(a, "objectives", "OB-01")["status"] = "PROPOSTA"
        self.bad(a, "non è ammesso")

    def test_measure_needs_unit_period_source(self):
        a = sample(); get(a, "costs", "CS-01")["measure"]["unit"] = None
        self.bad(a, "unità e periodo")
        a = sample(); get(a, "costs", "CS-01")["measure"]["period"] = None
        self.bad(a, "unità e periodo")
        a = sample(); get(a, "costs", "CS-01")["source"] = None
        self.bad(a, "valore solo con fonte")
        a = sample(); get(a, "costs", "CS-01")["measure"]["value"] = -1
        self.bad(a, "non negativo")
        a = sample(); get(a, "costs", "CS-01")["measure"] = {"value": 800, "unit": "EUR/mese", "period": None}
        self.assertEqual(validate(a), [])

    def test_period_is_structured(self):
        for p in ("2027", "2027-03", "2027-Q2", "2027-S1", "2027-01/2027-06"):
            a = sample(); get(a, "costs", "CS-01")["measure"]["period"] = p
            self.assertEqual(validate(a), [], p)
        for p in ("primo semestre", "2027-13", "Q2", "2027-06/2027-01", "prossimo anno"):
            a = sample(); get(a, "costs", "CS-01")["measure"]["period"] = p
            self.bad(a, "period")

    def test_zero_only_if_documented(self):
        a = sample(); get(a, "costs", "CS-01")["measure"]["value"] = 0
        self.assertEqual(validate(a), [])

    def test_placeholders_rejected_only_when_whole_value(self):
        for ph in ("n.d.", "non indicato", "N/A", "TBD", "da definire", "ignoto", "unknown", "-", "  "):
            a = sample(); a["context"]["product"] = ph
            self.assertTrue(validate(a), ph)
            a = sample(); get(a, "activities", "AT-01")["channel"] = ph
            self.assertTrue(validate(a), ph)
            a = sample(); get(a, "objectives", "OB-01")["metric"] = ph
            self.assertTrue(validate(a), ph)
            a = sample(); get(a, "costs", "CS-01")["measure"]["unit"] = ph
            self.assertTrue(validate(a), ph)
        a = sample(); get(a, "activities", "AT-01")["statement"] = "Avvio da definire con il distributore, n.d. il nome"
        self.assertEqual(validate(a), [])
        a = sample(); a["context"]["product"] = "Passata di pomodoro, formato n.d."
        self.assertEqual(validate(a), [])

    def test_null_allowed_for_unknowns(self):
        a = sample()
        a["context"]["horizon"] = None
        get(a, "activities", "AT-01").update(start=None, end=None, channel=None)
        get(a, "objectives", "OB-01")["metric"] = None
        self.assertEqual(validate(a), [])
        a = sample(); a["context"]["target_markets"] = None; a["context"]["product"] = None
        for k in ("activities", "costs", "scenarios", "kpis", "priorities", "objectives", "assumptions", "prerequisites", "criteria"):
            a[k] = []
        a["outcome"], a["outcome_reason"] = "BLOCCATO_DA_DATI", "prodotto e mercati ignoti"
        self.assertEqual(validate(a), [])

    def test_generic_product_rejected(self):
        for p in ("prodotto X", "un prodotto", "il mio servizio"):
            a = sample(); a["context"]["product"] = p
            self.bad(a, "etichetta generica")

    def test_figures_not_in_descriptive_fields(self):
        a = sample(); get(a, "objectives", "OB-01")["statement"] = "Fatturato di 150000 EUR nel Paese Demo A"
        self.bad(a, "cifre con unità")
        a = sample(); get(a, "activities", "AT-01")["statement"] = "Sconto del 15% al distributore"
        self.bad(a, "cifre con unità")
        a = sample(); get(a, "activities", "AT-01")["statement"] = "Fase 1 della distribuzione, 2 incontri"
        self.assertEqual(validate(a), [])

    def test_declared_value(self):
        a = sample(); d = get(a, "costs", "CS-01"); d["measure"] = None; d["declared_value"] = {"value": 12000, "unit": "EUR", "period": None}
        self.assertEqual(validate(a), [])
        d["declared_value"] = "circa dodicimila, ricordo non verificato"
        self.assertEqual(validate(a), [])
        d["declared_value"] = {"value": -1, "unit": "EUR", "period": None}
        self.bad(a, "declared_value")
        a = sample(); get(a, "costs", "CS-01")["declared_value"] = "12000"
        self.bad(a, "incompatibile con measure.value")
        a = sample(); get(a, "objectives", "OB-02")["declared_value"] = 5
        self.bad(a, "solo con stato DICHIARATO")

    # riferimenti e date
    def test_references_must_exist(self):
        for sec, iid, key, val, frag in (
                ("costs", "CS-01", "activity_id", "AT-99", "attività inesistente"),
                ("kpis", "KP-01", "objective_id", "OB-99", "obiettivo inesistente"),
                ("activities", "AT-01", "objective_ids", ["OB-99"], "inesistente"),
                ("activities", "AT-02", "depends_on", ["AT-99"], "inesistente"),
                ("scenarios", "SC-01", "assumption_ids", ["AS-01", "AS-99"], "inesistente")):
            a = sample(); get(a, sec, iid)[key] = val
            self.bad(a, frag)

    def test_market_must_be_in_context(self):
        a = sample(); get(a, "activities", "AT-01")["market"] = "Paese Demo C"
        self.bad(a, "context.target_markets")

    def test_dates_partial_but_never_free_text(self):
        for v in ("2027", "2027-03", "2027-03-15"):
            a = sample(); get(a, "activities", "AT-02")["start"] = v
            get(a, "activities", "AT-01")["end"] = "2027-01"
            self.assertEqual(validate(a), [], v)
        for v in ("a luglio", "2027-13", "prossimo anno"):
            a = sample(); get(a, "activities", "AT-02")["start"] = v
            self.bad(a, "mai testo libero")

    def test_dependencies_no_cycles_no_self_and_order(self):
        a = sample(); get(a, "activities", "AT-01")["depends_on"] = ["AT-02"]
        self.bad(a, "circolari")
        a = sample(); get(a, "activities", "AT-01")["depends_on"] = ["AT-01"]
        self.bad(a, "da se stessa")
        a = sample(); get(a, "activities", "AT-02")["start"] = "2027-03"
        self.bad(a, "precede la fine")
        a = sample(); get(a, "activities", "AT-01")["end"] = "2026-01"
        self.bad(a, "start successivo a end")

    def test_horizon(self):
        a = sample(); a["context"]["horizon"] = {"start": "2027-12", "end": "2027-01"}
        self.bad(a, "start successivo a end")
        a = sample(); get(a, "activities", "AT-02")["start"] = "2028-02"
        self.bad(a, "fuori dall'orizzonte")

    # scenari
    def test_scenario_result_rules(self):
        a = sample(); get(a, "scenarios", "SC-01")["assumption_ids"] = []
        self.bad(a, "richiede le ipotesi")
        a = sample(); get(a, "scenarios", "SC-01")["method"] = None
        self.bad(a, "richiede il metodo")
        a = sample(); get(a, "scenarios", "SC-01")["method"] = "Prezzo di 3,2 EUR per volumi"
        self.bad(a, "nessuna cifra nel metodo")
        a = sample(); get(a, "assumptions", "AS-02").update(measure=None, status="MANCANTE", source=None)
        self.bad(a, "non è calcolabile")
        a = sample(); get(a, "scenarios", "SC-01")["status"] = "DICHIARATO"
        self.bad(a, "per questa voce sono ammessi solo")
        a = sample(); get(a, "scenarios", "SC-01")["result_kind"] = "previsione"
        self.bad(a, "result_kind")
        a = sample(); get(a, "scenarios", "SC-01").update(measure=None, status="MANCANTE")
        self.assertEqual(validate(a), [])
        a = sample(); get(a, "scenarios", "SC-01").update(measure=None)
        self.bad(a, "IPOTESI senza risultato")

    # priorità
    def test_priority_only_with_approved_criteria(self):
        a = sample(); get(a, "priorities", "PM-01").update(priority_order=1)
        self.bad(a, "priority_order")
        a = sample(); p = get(a, "priorities", "PM-01")
        p.update(status="DECISIONE_APPROVATA", criteria_ids=["CR-01"], priority_order=1, source=copy.deepcopy(APPROVED))
        self.bad(a, "criteri (criteria_ids) tutti DECISIONE_APPROVATA")
        get(a, "criteria", "CR-01").update(status="DECISIONE_APPROVATA", source=copy.deepcopy(APPROVED))
        self.assertEqual(validate(a), [])
        q = get(a, "priorities", "PM-02")
        q.update(status="DECISIONE_APPROVATA", criteria_ids=["CR-01"], priority_order=1, source=copy.deepcopy(APPROVED))
        self.bad(a, "ordine duplicato")
        q["priority_order"] = 2
        self.assertEqual(validate(a), [])
        p["criteria_ids"] = ["CR-99"]
        self.bad(a, "inesistente")

    # rinvii
    def test_delegation_by_name_without_outcome(self):
        a = sample(); get(a, "prerequisites", "PR-01")["delegated_to"] = "altra-skill"
        self.bad(a, "delegated_to")
        a = sample(); d = get(a, "prerequisites", "PR-01"); d["status"] = "VERIFICATO"
        d["source"] = {"ref": "Esito", "date": "2026-12-01", "examined": True}
        self.bad(a, "resta")
        a = sample(); get(a, "prerequisites", "PR-01")["measure"] = {"value": 5, "unit": "%", "period": "2027"}
        self.bad(a, "non ha valori")
        a = sample(); get(a, "costs", "CS-01")["delegated_to"] = "export-compliance-navigator"
        self.bad(a, "solo nei prerequisiti")
        for n in ("export-compliance-navigator", "investment-simulation-skills", "business-funding-skills"):
            a = sample(); get(a, "prerequisites", "PR-01")["delegated_to"] = n
            self.assertEqual(validate(a), [], n)

    def test_forbidden_keys(self):
        for k in ("mercato_migliore", "ranking", "punteggio_totale", "score", "previsione", "forecast", "ricavi_previsti",
                  "garanzia_successo", "vendite_garantite", "conformita_attestata", "parere_legale", "raccomandazione",
                  "ammissibilita", "roi"):
            a = sample(); a[k] = 1
            self.bad(a, "campo non ammesso")
            a = sample(); get(a, "scenarios", "SC-01")[k] = True
            self.bad(a, "campo non ammesso")

    # esiti
    def test_outcome_reason_required(self):
        a = sample(); a["outcome_reason"] = None
        self.bad(a, "outcome_reason")
        self.assertEqual(validate(complete()), [])

    def test_unknown_scope_forces_blocked_by_data(self):
        for o in ("PARZIALE", "COMPLETO", "BLOCCATO_DA_FONTI"):
            a = sample(); a["context"]["product"] = None; a["outcome"] = o
            self.bad(a, "BLOCCATO_DA_DATI")
        a = sample(); a["context"]["target_markets"] = None
        self.bad(a, "BLOCCATO_DA_DATI")

    def test_unknown_scope_restricts_sections_and_statuses(self):
        a = sample(); a["context"]["product"] = None; a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "la sezione resta vuota")
        self.bad(a, "con perimetro ignoto solo")

    def test_blocked_by_data_with_known_scope_needs_no_result(self):
        a = sample(); a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "BLOCCATO_DA_DATI solo se nessuna voce ha un risultato")

    def test_blocked_by_sources_rules(self):
        a = sample(); a["outcome"] = "BLOCCATO_DA_FONTI"
        self.bad(a, "BLOCCATO_DA_FONTI solo se nessuna voce ha un risultato")
        a = sample()
        for sec in ("objectives", "assumptions", "scenarios", "criteria"):
            for d in a[sec]:
                d.update(status="NON_VERIFICABILE" if sec in ("objectives", "assumptions") else "DA_CONFERMARE",
                         measure=None, source=None, gaps=["documento citato ma non fornito"])
        for sec in ("costs", "kpis", "priorities", "activities"):
            a[sec] = []
        a["prerequisites"] = [d for d in a["prerequisites"] if d["status"] != "NON_APPLICABILE"]
        a["outcome"] = "BLOCCATO_DA_FONTI"
        self.assertEqual(validate(a), [])
        for sec in ("objectives", "assumptions", "scenarios", "criteria", "prerequisites"):
            for d in a[sec]:
                d["status"] = "MANCANTE"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_DATI")
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.assertEqual(validate(a), [])
        # un rinvio ad altra skill (DA_CONFERMARE) non è un ostacolo di fonte di questa scheda
        for sec in ("objectives", "assumptions", "scenarios", "criteria"):
            a[sec] = []
        a["prerequisites"] = [get(sample(), "prerequisites", "PR-01")]
        a["outcome"] = "BLOCCATO_DA_FONTI"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_DATI")

    def test_complete_needs_documented_costs(self):
        a = complete(); a["costs"][1].update(status="DICHIARATO", source=copy.deepcopy(CHAT), gaps=["preventivo"])
        self.bad(a, "un costo solo dichiarato è un fatto")

    def test_complete_rules(self):
        a = complete(); a["objectives"] = []
        self.bad(a, "almeno un obiettivo")
        a = complete(); a["objectives"][0].update(status="DICHIARATO", source=copy.deepcopy(CHAT), gaps=["approvazione"])
        self.assertEqual(validate(a), [])
        a = complete(); a["objectives"][0]["measure"] = None
        self.bad(a, "valore obiettivo")
        a = complete(); a["kpis"] = []
        self.bad(a, "almeno un indicatore")
        a = complete(); a["costs"] = a["costs"][:1]
        self.bad(a, "costo con valore per l'attività AT-02")
        a = complete(); a["activities"] = a["activities"][:1]; a["costs"] = a["costs"][:1]
        self.assertEqual(validate(a), [])
        a = complete(); get(a, "assumptions", "AS-02").update(status="DA_CONFERMARE", measure=None)
        self.bad(a, "non è calcolabile")  # lo scenario SC-01 dipende da AS-02
        self.bad(a, "COMPLETO incompatibile con voci")
        a = complete(); a["activities"][0]["status"] = "MANCANTE"
        self.bad(a, "COMPLETO incompatibile con voci")
        a = complete(); a["pending_decisions"] = ["approvare"]
        self.bad(a, "pending_decisions")
        a = complete(); get(a, "scenarios", "SC-01")["source"] = {"ref": "Foglio di calcolo", "date": None, "examined": False}
        self.bad(a, "fonti non esaminate")
        a = complete(); a["prerequisites"][0]["status"] = "MANCANTE"
        self.assertEqual(validate(a), [])  # un rinvio dichiarato non blocca COMPLETO
        a = complete(); a["context"]["target_markets"] = [A, B]
        self.bad(a, "almeno un'attività per il mercato")
        self.bad(a, "priorità DECISIONE_APPROVATA per ogni mercato")


    # Tema 2 della prima prova cieca: NON_APPLICABILE motivato
    def test_not_applicable_prerequisite_for_service(self):
        a = sample(); d = get(a, "prerequisites", "PR-03")
        self.assertEqual(d["status"], "NON_APPLICABILE")
        d["measure"] = {"value": 1, "unit": "magazzini/anno", "period": None}
        self.bad(a, "NON_APPLICABILE")
        a = sample(); get(a, "prerequisites", "PR-03")["statement"] = ""
        self.bad(a, "PR-03")

    def test_not_applicable_counts_as_result(self):
        a = sample()
        for sec in ("objectives", "assumptions", "scenarios", "criteria"):
            for d in a[sec]:
                d.update(status="MANCANTE", measure=None, source=None, gaps=["dato non fornito"])
        for sec in ("costs", "kpis", "priorities", "activities"):
            a[sec] = []
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")
        a["outcome"] = "PARZIALE"
        self.assertEqual(validate(a), [])


    # Tema 8 della prima prova cieca: formula degli scenari
    def test_scenario_formula_recomputed(self):
        a = sample(); sc = a["scenarios"][0]
        self.assertEqual(sc["formula"], "prodotto")
        sc["measure"]["value"] = 150000
        self.bad(a, "non corrisponde alla formula prodotto")
        a = sample(); a["scenarios"][0].pop("formula")
        self.bad(a, "formula")
        a = sample(); a["scenarios"][0]["formula"] = "media"
        self.bad(a, "formula")
        a = sample(); sc = a["scenarios"][0]; sc["formula"] = "somma"; sc["measure"]["value"] = 40003.2
        self.assertEqual(validate(a), [])
        a = sample(); sc = a["scenarios"][0]; sc["formula"] = "differenza"; sc["assumption_ids"] = ["AS-02", "AS-01"]
        sc["measure"]["value"] = 39996.8
        self.assertEqual(validate(a), [])

    def test_conflict_figures_allowed_in_statement(self):
        a = sample(); d = get(a, "assumptions", "AS-01")
        d.update(status="CONFLITTO_FONTI", measure=None, source=None, gaps=["scegliere la fonte"],
                 statement="Il listino indica 3,20 EUR per vasetto, il preventivo 3,50 EUR per vasetto",
                 sources=[{"ref": "Listino incollato", "date": "2026-10-01", "examined": True},
                          {"ref": "Preventivo incollato", "date": "2026-11-15", "examined": True}])
        a["scenarios"][0].update(measure=None, status="MANCANTE", gaps=["ipotesi in conflitto"])
        self.assertEqual(validate(a), [])


if __name__ == "__main__":
    unittest.main()
