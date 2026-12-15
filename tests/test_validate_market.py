import copy
import json
import pathlib
import unittest

from scripts.validate_market import validate

EXAMPLE = pathlib.Path(__file__).resolve().parents[1] / "international-market-analyzer" / "references" / "example-market.json"
A, B = "Paese Demo A (dato sintetico)", "Paese Demo B (dato sintetico)"


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def ind(doc, iid):
    return next(d for d in doc["indicators"] if d["id"] == iid)


class ValidateMarket(unittest.TestCase):
    def bad(self, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes(self):
        self.assertEqual(validate(sample()), [])

    # fonti e stati
    def test_verified_needs_examined_dated_source(self):
        for change in (("examined", False), ("date", None)):
            a = sample(); ind(a, "IN-01")["source"][change[0]] = change[1]
            self.bad(a, "VERIFICATO richiede fonte")
        a = sample(); ind(a, "IN-01")["source"] = None
        self.bad(a, "VERIFICATO richiede fonte")
        a = sample(); ind(a, "IN-01")["source"]["date"] = "2026-02"
        self.assertEqual(validate(a), [])

    def test_estimate_or_target_never_verified(self):
        for dk in ("domanda_stimata", "obiettivo_vendita"):
            a = sample(); ind(a, "IN-01")["data_kind"] = dk
            self.bad(a, "non può essere VERIFICATO")
        a = sample(); d = ind(a, "IN-01"); d["data_kind"] = "domanda_stimata"; d["status"] = "IPOTESI"; d["gaps"] = ["metodo di stima"]
        ind(a, "IN-02")["data_kind"] = "domanda_stimata"; ind(a, "IN-02")["status"] = "IPOTESI"; ind(a, "IN-02")["gaps"] = ["metodo"]
        self.assertEqual(validate(a), [])

    def test_declared_needs_source_ref(self):
        a = sample(); ind(a, "IN-03")["source"] = None
        self.bad(a, "DICHIARATO richiede il riferimento")

    def test_chat_declaration_is_declared_not_verified(self):
        a = sample(); d = ind(a, "IN-03"); d["status"] = "VERIFICATO"
        self.bad(a, "VERIFICATO richiede fonte")

    def test_status_vocabulary(self):
        a = sample(); ind(a, "IN-03")["status"] = "STATO_INESISTENTE"
        errs = validate(a)
        self.assertTrue(any("fuori dal vocabolario" in e and "NON_APPLICABILE" in e for e in errs), errs)

    def test_unverified_needs_gaps(self):
        a = sample(); ind(a, "IN-03")["gaps"] = []
        self.bad(a, "gaps")
        a = sample(); ind(a, "IN-04")["gaps"] = []
        self.bad(a, "gaps")

    def test_not_applicable_needs_no_gaps_but_no_value(self):
        a = sample(); d = ind(a, "IN-04"); d.update(status="NON_APPLICABILE", gaps=[], statement="Servizio digitale: nessun canale fisico")
        self.assertEqual(validate(a), [])
        d["measure"] = {"value": 3, "unit": "x/anno", "period": None}; d["source"] = {"ref": "r", "date": None, "examined": False}
        self.bad(a, "incompatibile con stato NON_APPLICABILE")

    # misure
    def test_measure_needs_unit_period_source(self):
        a = sample(); ind(a, "IN-01")["measure"]["unit"] = None
        self.bad(a, "unità e periodo")
        a = sample(); ind(a, "IN-01")["measure"]["period"] = None
        self.bad(a, "unità e periodo")
        a = sample(); ind(a, "IN-04")["measure"] = {"value": 5, "unit": "%", "period": "2025"}
        self.bad(a, "valore solo con fonte")
        self.bad(a, "incompatibile con stato MANCANTE")
        a = sample(); ind(a, "IN-01")["measure"]["value"] = -3
        self.bad(a, "non negativo")

    def test_period_null_only_with_cadence_unit(self):
        a = sample(); ind(a, "IN-01")["measure"] = {"value": 12, "unit": "t/mese", "period": None}
        ind(a, "IN-02")["measure"] = {"value": 9, "unit": "t/mese", "period": None}
        self.assertEqual(validate(a), [])
        for u in ("t", "milioni EUR", "mese", "t/lotto"):
            a = sample(); ind(a, "IN-01")["measure"] = {"value": 12, "unit": u, "period": None}
            self.bad(a, "unità e periodo")

    def test_zero_only_if_declared_or_documented(self):
        a = sample(); ind(a, "IN-01")["measure"]["value"] = 0
        self.assertEqual(validate(a), [])
        a = sample(); d = ind(a, "IN-03"); d.update(status="IPOTESI", declared_value=None, measure={"value": 0, "unit": "%", "period": "2026"})
        self.bad(a, "zero solo se dichiarato")

    def test_placeholders_rejected(self):
        for ph in ("n.d.", "non indicato", "N/A", "TBD", "da definire", "ignoto", "unknown", "-", "  "):
            a = sample(); a["context"]["product"] = ph
            self.assertTrue(validate(a), ph)
            a = sample(); ind(a, "IN-01")["measure"]["unit"] = ph
            self.assertTrue(validate(a), ph)
            a = sample(); ind(a, "IN-01")["measure"]["period"] = ph
            self.assertTrue(validate(a), ph)
        a = sample(); ind(a, "IN-01")["market"] = "n.d."
        self.bad(a, "market")
        a = sample(); ind(a, "IN-03")["declared_value"] = "TBD"
        self.bad(a, "declared_value")
        a = sample(); a["context"]["target_markets"] = ["N/A"]
        self.bad(a, "target_markets")
        a = sample(); a["context"]["product_code"] = "unknown"
        self.bad(a, "product_code")

    def test_null_is_allowed_for_unknowns(self):
        a = sample(); a["context"]["product_code"] = None
        self.assertEqual(validate(a), [])
        a = sample(); ind(a, "IN-03")["source"]["date"] = None
        self.assertEqual(validate(a), [])

    def test_forbidden_keys(self):
        for k in ("mercato_migliore", "ranking", "punteggio_totale", "market_score", "garanzia_successo",
                  "vendite_garantite", "conformita_attestata", "parere_legale", "go_no_go"):
            a = sample(); a[k] = 1
            self.bad(a, "campo non ammesso")
            a = sample(); ind(a, "IN-01")[k] = True
            self.bad(a, "campo non ammesso")
            a = sample(); a["comparisons"][0][k] = "x"
            self.bad(a, "campo non ammesso")

    # declared_value e conflitti
    def test_declared_value_rules(self):
        a = sample(); ind(a, "IN-03")["declared_value"] = 7.5
        self.assertEqual(validate(a), [])
        a = sample(); ind(a, "IN-03")["declared_value"] = -1
        self.bad(a, "declared_value")
        a = sample(); ind(a, "IN-04")["declared_value"] = 5
        self.bad(a, "solo con stato DICHIARATO")
        a = sample(); ind(a, "IN-01")["declared_value"] = "1200"
        self.bad(a, "incompatibile con measure.value")
        a = sample(); ind(a, "IN-03")["source"] = None
        self.bad(a, "declared_value: richiede il riferimento")

    def conflict(self):
        a = sample(); d = ind(a, "IN-02")
        d.update(status="CONFLITTO_FONTI", measure=None, source=None, gaps=["risolvere il conflitto"],
                 statement="800 milioni EUR (fonte X) contro 650 milioni EUR (fonte Y)")
        d["sources"] = [
            {"ref": "Fonte X", "date": "2026-02-05", "examined": True},
            {"ref": "Fonte Y", "date": "2026-03-20", "examined": True},
        ]
        a["comparisons"] = []
        return a, d

    def test_conflict_two_sources_ok(self):
        a, _ = self.conflict()
        self.assertEqual(validate(a), [])

    def test_conflict_needs_two_sources_and_no_value(self):
        a, d = self.conflict(); d["sources"] = d["sources"][:1]
        self.bad(a, "almeno due fonti")
        a, d = self.conflict(); d["measure"] = {"value": 800, "unit": "milioni EUR", "period": "2025"}
        self.bad(a, "nessun valore scelto")
        a, d = self.conflict(); d["declared_value"] = "800"
        self.bad(a, "nessun valore scelto")

    def test_source_and_sources_exclusive(self):
        a, d = self.conflict(); d["source"] = {"ref": "x", "date": None, "examined": False}
        self.bad(a, "non entrambi")

    # confronti omogenei
    def test_comparison_ok(self):
        self.assertEqual(validate(sample()), [])

    def test_comparison_rejects_unit_period_kind_datakind(self):
        a = sample(); ind(a, "IN-02")["measure"]["unit"] = "milioni USD"
        self.bad(a, "unità diversa")
        a = sample(); ind(a, "IN-02")["measure"]["period"] = "2024"
        self.bad(a, "periodo diverso")
        a = sample(); ind(a, "IN-02")["kind"] = "concorrenza"
        self.bad(a, "tipo diverso")
        a = sample(); d = ind(a, "IN-02"); d["data_kind"] = "domanda_stimata"; d["status"] = "IPOTESI"; d["gaps"] = ["metodo"]
        self.bad(a, "natura del dato diversa")

    def test_comparison_requires_values_and_known_ids(self):
        a = sample(); a["comparisons"][0]["indicator_ids"] = ["IN-01", "IN-04"]
        self.bad(a, "non ha un valore")
        a = sample(); a["comparisons"][0]["indicator_ids"] = ["IN-01", "IN-99"]
        self.bad(a, "inesistente")
        a = sample(); a["comparisons"][0]["indicator_ids"] = ["IN-01"]
        self.bad(a, "almeno due indicatori")
        a = sample(); a["comparisons"][0]["markets"] = [A]
        self.bad(a, "almeno due mercati")
        a = sample(); a["comparisons"][0]["markets"] = [A, "Paese Demo C"]
        self.bad(a, "context.target_markets")

    def test_comparison_one_indicator_per_market(self):
        a = sample(); ind(a, "IN-02")["market"] = A; ind(a, "IN-02")["id"] = "IN-02"
        self.bad(a, "uno per ciascun mercato")

    def test_comparison_mixed_status_needs_limits(self):
        a = sample(); d = ind(a, "IN-02"); d.update(status="DICHIARATO", source={"ref": "Dichiarazione (sintetica)", "date": None, "examined": False}, gaps=["documento"])
        self.bad(a, "limits")
        a["comparisons"][0]["limits"] = "Un valore è solo dichiarato"
        self.assertEqual(validate(a), [])

    def test_comparison_ids(self):
        a = sample(); a["comparisons"][0]["id"] = "C1"
        self.bad(a, "CF-nn")
        a = sample(); a["comparisons"].append(copy.deepcopy(a["comparisons"][0]))
        self.bad(a, "id duplicato")

    # perimetro ed esiti
    def unknown_scope(self):
        a = sample()
        a["context"].update(product=None, target_markets=None)
        a["outcome"] = "BLOCCATO_DA_DATI"; a["outcome_reason"] = "perimetro ignoto"
        d = ind(a, "IN-03"); d["id"] = "IN-01"; d["market"] = None
        a["indicators"] = [d]; a["comparisons"] = []
        return a

    def test_unknown_scope_allows_declaration_conflict_missing(self):
        a = self.unknown_scope()
        self.assertEqual(validate(a), [])
        a["indicators"] = []
        self.assertEqual(validate(a), [])
        a["indicators"] = None
        self.assertEqual(validate(a), [])

    def test_unknown_scope_rejects_other_statuses_and_outcomes(self):
        for st in ("VERIFICATO", "IPOTESI", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE", "PROPOSTA"):
            a = self.unknown_scope(); a["indicators"][0]["status"] = st
            self.bad(a, "con perimetro ignoto solo")
        for out in ("PARZIALE", "BLOCCATO_DA_FONTI"):
            a = self.unknown_scope(); a["outcome"] = out
            self.bad(a, "l'esito è BLOCCATO_DA_DATI")
        a = self.unknown_scope(); a["outcome"] = "COMPLETO"
        self.bad(a, "perimetro ignoto")
        a = self.unknown_scope(); a["comparisons"] = sample()["comparisons"]
        self.bad(a, "nessun confronto")

    def test_known_scope_empty_indicators_rejected(self):
        a = sample(); a["indicators"] = []; a["comparisons"] = []
        self.bad(a, "indicators")

    def test_market_null_only_when_markets_null(self):
        a = sample(); ind(a, "IN-03")["market"] = None
        self.bad(a, "null solo se")
        a = sample(); ind(a, "IN-03")["market"] = "Paese Demo C"
        self.bad(a, "non presente in context.target_markets")

    def test_known_scope_all_missing_blocked_by_data(self):
        a = sample(); a["comparisons"] = []
        for d in a["indicators"]:
            d.update(status="MANCANTE", measure=None, source=None, declared_value=None, statement="Dato non raccolto", gaps=["dato mancante"])
        a["outcome"] = "BLOCCATO_DA_DATI"; a["outcome_reason"] = "nessun dato"
        self.assertEqual(validate(a), [])
        a["outcome"] = "COMPLETO"
        self.assertTrue(validate(a))
        a = sample(); a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")

    def test_blocked_by_sources_known_scope(self):
        a = sample(); a["comparisons"] = []
        for d in a["indicators"]:
            d.update(status="MANCANTE", measure=None, source=None, declared_value=None, statement="Dato non raccolto", gaps=["dato mancante"])
        # tutto MANCANTE: mancano dati che l'utente può dare, precedenza a BLOCCATO_DA_DATI
        a["outcome"] = "BLOCCATO_DA_FONTI"; a["outcome_reason"] = "allegato citato ma non fornito"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_DATI")
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.assertEqual(validate(a), [])
        # unico ostacolo le fonti: indicatori NON_VERIFICABILE (documento citato senza contenuto riferito)
        for d in a["indicators"]:
            d["status"] = "NON_VERIFICABILE"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_FONTI")
        a["outcome"] = "BLOCCATO_DA_FONTI"
        self.assertEqual(validate(a), [])
        a["outcome"] = "PARZIALE"
        self.bad(a, "senza risultati")

    def test_skill_hypothesis_without_source_is_not_a_result(self):
        a = sample(); a["comparisons"] = []
        for d in a["indicators"]:
            d.update(status="MANCANTE", measure=None, source=None, declared_value=None, statement="Dato non raccolto", gaps=["dato mancante"])
        d = a["indicators"][3]; d.update(status="IPOTESI", statement="Canali da ipotizzare sulla base del prodotto")
        a["outcome"] = "PARZIALE"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_DATI")
        d["source"] = {"ref": "Dichiarazione dell'utente, messaggio del 2026-12-15", "date": None, "examined": False}
        self.assertEqual(validate(a), [])

    def test_blocked_by_sources_rejected_when_a_result_exists(self):
        a = sample(); a["outcome"] = "BLOCCATO_DA_FONTI"; a["outcome_reason"] = "allegato citato ma non fornito"
        self.bad(a, "BLOCCATO_DA_FONTI solo se nessuna voce ha un risultato")
        # conflitto tra sole fonti citate con perimetro noto: PARZIALE ammesso, BLOCCATO_DA_FONTI no
        a, d = self.conflict(); d["sources"][0]["examined"] = False; d["sources"][1]["examined"] = False
        self.assertEqual(validate(a), [])
        a["outcome"] = "BLOCCATO_DA_FONTI"; a["outcome_reason"] = "x"
        self.bad(a, "BLOCCATO_DA_FONTI solo se")

    # data_kind null, declared_value strutturato, prodotto generico, documento senza data
    def test_data_kind_null_allowed_but_not_verified_or_compared_or_complete(self):
        a = sample(); d = ind(a, "IN-03"); d["data_kind"] = None
        self.assertEqual(validate(a), [])
        a = sample(); ind(a, "IN-04")["data_kind"] = None
        self.assertEqual(validate(a), [])
        a = sample(); ind(a, "IN-01")["data_kind"] = None
        self.bad(a, "VERIFICATO richiede data_kind")
        a = sample(); ind(a, "IN-01")["data_kind"] = "n.d."
        self.bad(a, "data_kind")
        a = sample()
        for i in ("IN-01", "IN-02"):
            ind(a, i).update(data_kind=None, status="IPOTESI", gaps=["metodo"])
        self.bad(a, "data_kind) null")
        a = self.complete(); a["indicators"][0].update(data_kind=None, status="DICHIARATO", gaps=["natura del dato"])
        self.bad(a, "COMPLETO richiede data_kind noto")

    def test_complete_needs_market_data_not_only_sales_target(self):
        a = self.complete(); a["indicators"][0].update(data_kind="obiettivo_vendita", status="DICHIARATO", gaps=["x"],
                                                      source={"ref": "Dichiarazione", "date": None, "examined": True})
        self.bad(a, "mancano")

    def test_declared_value_structured(self):
        a = sample(); ind(a, "IN-03")["declared_value"] = {"value": 2000000000, "unit": "USD", "period": None}
        self.assertEqual(validate(a), [])
        a = sample(); ind(a, "IN-03")["declared_value"] = {"value": 100000, "unit": None, "period": None}
        self.assertEqual(validate(a), [])
        for bad in ({"value": None, "unit": "USD", "period": None}, {"value": -1, "unit": "USD"},
                    {"value": 5, "unit": "n.d.", "period": None}, {"value": 5, "unit": "USD", "period": "TBD"},
                    {"value": "5", "unit": "USD"}, {"value": 5, "unit": "USD", "currency": "x"}):
            a = sample(); ind(a, "IN-03")["declared_value"] = bad
            self.assertTrue(validate(a), bad)
        a = sample(); ind(a, "IN-04")["declared_value"] = {"value": 5, "unit": "%", "period": None}
        self.bad(a, "solo con stato DICHIARATO")
        a = sample(); ind(a, "IN-01")["declared_value"] = {"value": 5, "unit": "%", "period": None}
        self.bad(a, "incompatibile con measure.value")

    def test_declared_values_never_enter_comparisons(self):
        # USA in dollari e Canada in euro, senza periodo: solo declared_value, nessun confronto possibile
        a = sample()
        for i, (u) in (("IN-01", "USD"), ("IN-02", "EUR")):
            ind(a, i).update(status="DICHIARATO", measure=None, declared_value={"value": 5, "unit": u, "period": None},
                             source={"ref": "Dichiarazione dell'utente, messaggio del 2026-12-10", "date": None, "examined": False},
                             gaps=["fonte e periodo"])
        a["comparisons"][0]["limits"] = "x"
        self.bad(a, "non ha un valore")
        a["comparisons"] = []
        self.assertEqual(validate(a), [])
        # misure con valute diverse restano rifiutate
        a = sample(); ind(a, "IN-01")["measure"]["unit"] = "milioni USD"; ind(a, "IN-02")["measure"]["unit"] = "milioni EUR"
        self.bad(a, "unità diversa")

    def test_conflict_measure_null_or_value_null(self):
        a, d = self.conflict(); d["measure"] = {"value": None, "unit": None, "period": None}
        self.assertEqual(validate(a), [])
        a, d = self.conflict(); d["measure"] = None
        self.assertEqual(validate(a), [])

    def test_pasted_document_without_date_is_declared_examined(self):
        a = sample(); d = ind(a, "IN-04")
        d.update(status="DICHIARATO", measure={"value": 120000, "unit": "unità/anno", "period": "2025"}, declared_value=None,
                 source={"ref": "Report incollato dall'utente, consultato il 2026-12-10", "date": None, "examined": True},
                 gaps=["data del documento"])
        self.assertEqual(validate(a), [])
        d["status"] = "VERIFICATO"
        self.bad(a, "VERIFICATO richiede fonte esaminata e datata")

    def test_generic_product_label_rejected_only_as_whole_value(self):
        for p in ("prodotto X", "un prodotto", "Il mio prodotto", "servizio", "prodotto generico"):
            a = sample(); a["context"]["product"] = p
            self.bad(a, "etichetta generica")
        for p in ("Prodotto X-200 per caffè", "Conserve di prodotto locale", "macchine per caffè"):
            a = sample(); a["context"]["product"] = p
            self.assertEqual(validate(a), [], p)
        a = sample(); a["context"]["product"] = "prodotto X"
        a["outcome"] = "PARZIALE"
        self.assertTrue(any("perimetro ignoto" in e for e in validate(a)))

    def test_outcome_values_and_reason(self):
        a = sample(); a["outcome"] = "PRONTO"
        self.bad(a, "COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI")
        a = sample(); a.pop("outcome_reason")
        self.bad(a, "outcome_reason")
        a = sample(); a["outcome_reason"] = ""
        self.bad(a, "outcome_reason")

    def complete(self):
        a = sample()
        a["context"]["target_markets"] = [A]
        a["outcome"] = "COMPLETO"; a.pop("outcome_reason")
        a["comparisons"] = []
        src = {"ref": "Fonte ufficiale demo", "date": "2026-02-20", "examined": True}
        a["indicators"] = []
        for i, k in enumerate(("dimensione", "dazi_barriere", "concorrenza", "canali"), start=1):
            a["indicators"].append({
                "id": f"IN-{i:02d}", "market": A, "kind": k, "data_kind": "dato_commercio" if k == "dimensione" else None,
                "statement": f"Indicatore {k} (dato sintetico)",
                "measure": {"value": 10 * i, "unit": "unità demo", "period": "2026-01-01" if k == "dazi_barriere" else "2025"},
                "status": "VERIFICATO", "source": dict(src), "gaps": [], "proposed_actions": []})
        a["pending_decisions"] = []
        return a

    def test_complete_ok(self):
        self.assertEqual(validate(self.complete()), [])

    def test_complete_conditions(self):
        a = self.complete(); a["indicators"].pop()
        self.bad(a, "ogni tipo di indicatore per ogni mercato")
        a = self.complete(); a["indicators"][0].update(status="MANCANTE", measure=None, source=None, gaps=["x"])
        self.bad(a, "COMPLETO incompatibile con indicatori")
        a = self.complete(); a["indicators"][0].update(status="DA_CONFERMARE", gaps=["x"])
        self.bad(a, "COMPLETO incompatibile con indicatori")
        a = self.complete(); a["indicators"][0].update(status="DICHIARATO", gaps=["x"], source={"ref": "Dichiarazione", "date": None, "examined": False})
        self.bad(a, "fonti non esaminate")
        a = self.complete(); a["context"]["product"] = None
        self.bad(a, "perimetro ignoto")
        a = self.complete(); a["context"]["target_markets"] = None
        self.bad(a, "perimetro ignoto")

    def test_complete_needs_every_market(self):
        a = self.complete(); a["context"]["target_markets"] = [A, B]
        self.bad(a, "mancano")

    # Tema 7 della prima prova cieca: data_kind solo per le dimensioni, aliquote datate, codice
    def test_data_kind_only_for_dimension(self):
        a = sample(); ind(a, "IN-03")["data_kind"] = "dato_commercio"
        self.bad(a, "solo per kind dimensione")
        a = sample(); d = ind(a, "IN-04")
        d.update(status="VERIFICATO", statement="Quota della grande distribuzione nel canale (dato sintetico)",
                 measure={"value": 60, "unit": "% vendite", "period": "2025"}, gaps=[],
                 source={"ref": "Studio di settore incollato", "date": "2026-01-10", "examined": True})
        self.assertEqual(validate(a), [])

    def test_complete_coverage_without_data_kind_outside_dimension(self):
        a = self.complete()
        self.assertTrue(all(i["data_kind"] is None for i in a["indicators"][1:]))
        self.assertEqual(validate(a), [])

    def test_rate_period_is_validity_date(self):
        a = self.complete(); a["indicators"][1]["measure"]["period"] = "2026"
        self.bad(a, "data di validità AAAA-MM-GG")
        a["indicators"][1]["measure"]["period"] = "in vigore quest'anno"
        self.bad(a, "data di validità AAAA-MM-GG")

    def test_product_code_only_code_with_status(self):
        a = sample(); a["context"].update(product_code="2005 99", product_code_status="DICHIARATO")
        self.assertEqual(validate(a), [])
        a["context"]["product_code"] = "2005.99.80"
        self.assertEqual(validate(a), [])
        a = sample(); a["context"].update(product_code="2005 99 (da verificare)", product_code_status="DICHIARATO")
        self.bad(a, "solo il codice")
        a = sample(); a["context"].update(product_code="2005 99", product_code_status=None)
        self.bad(a, "product_code_status")
        a = sample(); a["context"].update(product_code="2005 99", product_code_status="VERIFICATO")
        self.bad(a, "product_code_status")
        a = sample(); a["context"]["product_code_status"] = "IPOTESI"
        self.bad(a, "null quando product_code è null")

    # Tema 2 della prima prova cieca: indicatori non pertinenti (servizio digitale)
    def test_not_applicable_indicator_counts(self):
        a = sample(); d = ind(a, "IN-04")
        d.update(status="NON_APPLICABILE", gaps=[], statement="Servizio online: nessun canale fisico di distribuzione")
        self.assertEqual(validate(a), [])
        d["data_kind"] = "dato_commercio"
        self.bad(a, "null per un indicatore NON_APPLICABILE")
        # soli NON_APPLICABILE e MANCANTE: NON_APPLICABILE motivato è un risultato, quindi PARZIALE
        a = sample(); a["comparisons"] = []
        for i in a["indicators"]:
            i.update(status="MANCANTE", measure=None, source=None, data_kind=None, gaps=["dato non raccolto"])
            i.pop("declared_value", None)
        ind(a, "IN-04").update(status="NON_APPLICABILE", gaps=[], statement="Servizio online: nessun canale fisico")
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")
        a["outcome"] = "PARZIALE"
        self.assertEqual(validate(a), [])

    def test_not_applicable_covers_kind_for_complete(self):
        a = self.complete(); a["indicators"][3].update(status="NON_APPLICABILE", measure=None, source=None,
                                                       statement="Servizio online: nessun canale fisico")
        self.assertEqual(validate(a), [])

    # Tema 8 della prima prova cieca: più valori dello stesso tipo, obiettivo non attribuito
    def two_channels(self):
        a = sample(); a["comparisons"] = []
        src = {"ref": "Studio di settore incollato", "date": "2026-01-10", "examined": True}
        for i, seg in ((5, "grande distribuzione"), (6, "negozi specializzati")):
            a["indicators"].append({"id": f"IN-0{i}", "market": A, "kind": "canali", "data_kind": None, "segment": seg,
                                    "statement": f"Quota del canale {seg} (dato sintetico)",
                                    "measure": {"value": 10 * i, "unit": "% vendite", "period": "2025"},
                                    "status": "VERIFICATO", "source": dict(src), "gaps": []})
        return a

    def test_segments_for_multiple_values(self):
        self.assertEqual(validate(self.two_channels()), [])
        a = self.two_channels(); a["indicators"][-1]["segment"] = None
        self.bad(a, "segment distinto")
        a = self.two_channels(); a["indicators"][-1]["segment"] = "grande distribuzione"
        self.bad(a, "segment distinto")

    def test_comparison_same_segment(self):
        a = sample(); ind(a, "IN-01")["segment"] = "vetro"
        self.bad(a, "segmento (segment) diverso")
        ind(a, "IN-02")["segment"] = "vetro"
        self.assertEqual(validate(a), [])

    def test_unattributed_sales_target(self):
        a = sample()
        a["indicators"].append({"id": "IN-05", "market": None, "kind": "dimensione", "data_kind": "obiettivo_vendita",
                                "statement": "Obiettivo di vendita complessivo dichiarato, senza indicare il mercato",
                                "measure": {"value": 50000, "unit": "vasetti", "period": "2027"}, "status": "DICHIARATO",
                                "source": {"ref": "Dichiarazione dell'utente, messaggio del 2026-12-10", "date": None, "examined": False},
                                "gaps": ["Chiedere a quale mercato si riferisce"]})
        self.assertEqual(validate(a), [])
        a["indicators"][-1]["status"] = "IPOTESI"
        self.bad(a, "market")
        a["indicators"][-1]["status"] = "DICHIARATO"; a["context"]["target_markets"] = [A]
        a["comparisons"] = []; a["indicators"] = [i for i in a["indicators"] if i["market"] in (A, None)]
        self.bad(a, "market")

    def test_unattributed_target_does_not_count_for_outcome(self):
        a = self.complete(); a["context"]["target_markets"] = [A, B]
        for k in ("dimensione", "dazi_barriere", "concorrenza", "canali"):
            n = len(a["indicators"]) + 1
            a["indicators"].append({"id": f"IN-{n:02d}", "market": B, "kind": k,
                                    "data_kind": "dato_commercio" if k == "dimensione" else None,
                                    "statement": f"Indicatore {k} B", "measure": {"value": 5, "unit": "unità demo",
                                    "period": "2026-01-01" if k == "dazi_barriere" else "2025"}, "status": "VERIFICATO",
                                    "source": {"ref": "Fonte ufficiale demo", "date": "2026-02-20", "examined": True}, "gaps": []})
        a["indicators"].append({"id": "IN-09", "market": None, "kind": "dimensione", "data_kind": "obiettivo_vendita",
                                "statement": "Obiettivo complessivo", "measure": None, "declared_value": "il doppio dell'anno scorso",
                                "status": "DICHIARATO", "source": {"ref": "Dichiarazione dell'utente, messaggio del 2026-12-10",
                                                                   "date": None, "examined": False}, "gaps": ["mercato"]})
        self.assertEqual(validate(a), [])

    def test_ids_duplicate_and_format(self):
        a = sample(); a["indicators"][1]["id"] = "IN-01"
        self.bad(a, "id duplicato")
        a = sample(); ind(a, "IN-01")["id"] = "I1"
        self.bad(a, "IN-nn")
        a = sample(); ind(a, "IN-01")["kind"] = "altro"
        self.bad(a, "kind")
        a = sample(); ind(a, "IN-01")["data_kind"] = "altro"
        self.bad(a, "data_kind")

    def test_context_shape(self):
        a = sample(); a["context"]["as_of"] = "ieri"
        self.bad(a, "as_of")
        a = sample(); a["context"]["target_markets"] = []
        self.bad(a, "target_markets")
        a = sample(); a["context"]["target_markets"] = [A, A]
        self.bad(a, "duplicati")


if __name__ == "__main__":
    unittest.main()
