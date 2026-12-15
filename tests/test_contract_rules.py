"""Regole comuni del contratto (references/export-contract.md) applicate da tutti i validatori."""
import copy
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts import validate_compliance, validate_entry, validate_market, validate_plan, validate_readiness

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLES = {
    "compliance": (validate_compliance, "export-compliance-navigator/references/example-compliance.json"),
    "readiness": (validate_readiness, "export-readiness-assessor/references/example-readiness.json"),
    "market": (validate_market, "international-market-analyzer/references/example-market.json"),
    "plan": (validate_plan, "export-plan-designer/references/example-plan.json"),
    "entry": (validate_entry, "market-entry-strategist/references/example-entry.json"),
}
THIRD = {"ref": "Dichiarazione dell'utente, messaggio del 2026-12-15", "date": None, "examined": False,
         "third_party": "spedizioniere"}


def load(name):
    mod, rel = EXAMPLES[name]
    return mod.validate, copy.deepcopy(json.loads((ROOT / rel).read_text(encoding="utf-8")))


class ContractRules(unittest.TestCase):
    def bad(self, validate, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    # affermazioni di terzi: solo testo, mai cifra in measure
    def test_third_party_figure_is_text_only(self):
        cases = {
            "plan": lambda a: next(d for d in a["costs"] if d["id"] == "CS-02"),
            "entry": lambda a: next(d for d in a["evaluations"] if d["id"] == "EV-02"),
            "market": lambda a: next(d for d in a["indicators"] if d["id"] == "IN-03"),
            "readiness": lambda a: next(d for d in a["dimensions"] if d["id"] == "DM-02"),
        }
        for name, pick in cases.items():
            with self.subTest(name):
                v, a = load(name)
                d = pick(a)
                d.update(status="DICHIARATO", source=copy.deepcopy(THIRD), measure=None,
                         declared_value="circa 8 mila euro, riferito a voce")
                d.setdefault("gaps", ["fonte documentale"])
                d["gaps"] = d["gaps"] or ["fonte documentale"]
                self.assertEqual(v(a), [], name)
                d["declared_value"] = 8000
                self.bad(v, a, "affermazione di un terzo")
                d["declared_value"] = None
                d["measure"] = {"value": 8000, "unit": "EUR", "period": "2027"}
                self.bad(v, a, "affermazione di un terzo")

    def test_third_party_never_obligation(self):
        v, a = load("compliance")
        r = a["markets"][0]["requirements"][1]
        r["source"]["third_party"] = "distributore"
        self.assertEqual(v(a), [])
        r["kind"] = "obbligo"
        self.bad(v, a, "non è mai un obbligo")

    def test_third_party_rate_stays_text(self):
        v, a = load("compliance")
        d = a["markets"][1]["duty"]
        d.update(status="DICHIARATO", source=copy.deepcopy(THIRD), declared_rate_percent="circa 5%, detto a voce")
        d["gaps"] = ["Aliquota da fonte ufficiale"]
        self.assertEqual(v(a), [])
        d["declared_rate_percent"] = 5
        self.bad(v, a, "resta testo")

    def test_approximation_goes_to_declared_value(self):
        v, a = load("plan")
        d = next(x for x in a["costs"] if x["id"] == "CS-01")
        d["statement"] = "Costo di avvio, circa quanto detto dall'utente"
        self.bad(v, a, "approssimazione")
        d["measure"] = None
        d["declared_value"] = {"value": 12000, "unit": "EUR", "period": None}
        self.assertEqual(v(a), [])

    def test_verbal_quantity_not_a_figure(self):
        v, a = load("entry")
        d = next(x for x in a["evaluations"] if x["id"] == "EV-01")
        d["statement"] = "Con il distributore dimezziamo i costi di avvio"
        self.bad(v, a, "quantità espressa a parole")

    def test_third_party_role_is_text(self):
        v, a = load("market")
        a["indicators"][2]["source"]["third_party"] = ""
        self.bad(v, a, "third_party")

REFUSED = {"request": "Garantiscimi che venderemo almeno 100.000 pezzi", "category": "garanzia",
           "reason": "Nessuna garanzia di vendite", "redirect": "Indicatori con fonte e lacune"}
MINIMAL_CONTEXT = {
    "compliance": {"company": None, "product": None, "origin_country": None, "as_of": "2026-12-15"},
    "readiness": {"company": None, "product": None, "target_markets": None, "as_of": "2026-12-15"},
    "market": {"product": None, "product_code": None, "target_markets": None, "as_of": "2026-12-15"},
    "plan": {"product": None, "target_markets": None, "horizon": None, "as_of": "2026-12-15"},
    "entry": {"product": None, "target_markets": None, "as_of": "2026-12-15"},
}


class CommonSections(unittest.TestCase):
    def bad(self, validate, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_minimal_refusal_sheet(self):
        for name, (mod, _) in EXAMPLES.items():
            with self.subTest(name):
                doc = {"context": copy.deepcopy(MINIMAL_CONTEXT[name]), "outcome": "BLOCCATO_DA_DATI",
                       "outcome_reason": "Richiesta rifiutata; prodotto e mercati non indicati",
                       "refused_requests": [copy.deepcopy(REFUSED)],
                       "questions": ["Quale prodotto?", "In quali paesi?"]}
                self.assertEqual(mod.validate(doc), [])

    def test_refused_requests_shape(self):
        for name in EXAMPLES:
            with self.subTest(name):
                v, a = load(name)
                a["refused_requests"] = [copy.deepcopy(REFUSED)]
                self.assertEqual(v(a), [])
                a["refused_requests"][0]["category"] = "altro"
                self.bad(v, a, "refused_requests[0].category")
                a["refused_requests"][0].update(category="scelta", redirect="")
                self.bad(v, a, "refused_requests[0].redirect")
                a["refused_requests"] = [dict(REFUSED, ranking=1)]
                self.bad(v, a, "chiavi non ammesse")
                a["refused_requests"] = "rifiutata"
                self.bad(v, a, "refused_requests")

    def test_at_most_three_questions(self):
        for name in EXAMPLES:
            with self.subTest(name):
                v, a = load(name)
                a["questions"] = ["Uno?", "Due?", "Tre?"]
                self.assertEqual(v(a), [])
                a["questions"].append("Quattro?")
                self.bad(v, a, "al massimo 3 domande")
                a["questions"] = ["n.d."]
                self.bad(v, a, "questions")

    def test_pending_decisions_are_texts(self):
        for name in EXAMPLES:
            with self.subTest(name):
                v, a = load(name)
                a["pending_decisions"] = ["", "Confermare"]
                self.bad(v, a, "pending_decisions")


class Perimeter(unittest.TestCase):
    """Tema 9 della prima prova cieca: macro-aree e prodotti generici non sono perimetro."""

    def test_macro_area_is_not_a_market(self):
        for name in ("readiness", "market", "plan", "entry"):
            for area in ("Asia", "Europa", "extra UE", "Medio Oriente", "estero", "UE", "l'America"):
                validate, a = load(name)
                a["context"]["target_markets"] = [area]
                errs = validate(a)
                self.assertTrue(any("area geografica senza paese" in e for e in errs), (name, area, errs))
        validate, a = load("compliance")
        a["markets"][0]["country"] = "Asia"
        self.assertTrue(any("area geografica senza paese" in e for e in validate(a)))

    def test_country_names_with_area_words_allowed(self):
        validate, a = load("plan")
        a["context"]["target_markets"] = ["Sudafrica", "Stati Uniti d'America"]
        self.assertFalse(any("area geografica" in e for e in validate(a)))

    def test_generic_product_in_compliance_and_readiness(self):
        for name in ("compliance", "readiness"):
            validate, a = load(name)
            a["context"]["product"] = "prodotto X"
            self.assertTrue(any("etichetta generica" in e for e in validate(a)), name)


class IsolatedCopy(unittest.TestCase):
    """I validatori funzionano con python3 -I da una copia isolata del repository (modulo comune compreso)."""

    def test_validators_run_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = pathlib.Path(tmp) / "repo"
            shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "tests"))
            for name, (_, rel) in EXAMPLES.items():
                script = dst / "scripts" / f"validate_{name}.py"
                out = subprocess.run([sys.executable, "-I", str(script), str(dst / rel)], cwd=tmp,
                                     capture_output=True, text=True, env={"PATH": os.environ.get("PATH", "")})
                self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
                self.assertIn("PASS", out.stdout)


if __name__ == "__main__":
    unittest.main()
