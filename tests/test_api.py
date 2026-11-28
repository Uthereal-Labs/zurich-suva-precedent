import json
import os
import shutil
from collections.abc import Mapping
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from suva.api import assistant, jobs
from suva.api.app import ROUTERS, create_app
from suva.api.assistant import Turns
from suva.api.dependencies import get_jobs, get_repository, get_store, get_turns
from suva.api.jobs import Jobs
from suva.api.repository import Repository
from suva.api.store import Store
from suva.assistant import server
from suva.assistant.harness import HARNESS, AppLink, AssistantInput, AssistantOutput, Citation, language_of
from suva.db.load import extraction_row, load, ruling_row, upsert
from suva.db.schema import (
    Assessment,
    Extraction,
    Job,
    LawChange,
    LawVersion,
    ParliamentItem,
    Ruling,
    Summary,
    TriageCheck,
)
from suva.harness import Harness

BENCH_OF_THREE = "Bundesrichter Haag, Präsident, Bundesrichter Kneubühler, Müller, Gerichtsschreiber Vonlanthen."
TEXT = "Sachverhalt:\nA.\nDer Versicherte stürzte.\nErwägungen:\n1.\nDie Beschwerde ist zulässig.\n2.\nDer Unfall ist adäquat."


BGER_LIST = Path(__file__).parent / "fixtures/bger/2026-04-14.html"
EXTRACTION = {
    "case": "8C_2/2026",
    "claims": [
        {
            "id": "c1",
            "kind": "rule_of_law",
            "text": "Ein Unfall ist adäquat kausal, wenn er nach dem gewöhnlichen Lauf der Dinge den Erfolg bewirkt.",
            "quotes": [{"paragraph": "p3", "text": "Der Unfall ist adäquat."}],
            "rule": {
                "status": "specified",
                "scope": "general_part",
                "force": "test",
                "norms": ["Art. 6 UVG"],
                "concepts": ["Adäquanz"],
                "precedents": [],
            },
        }
    ],
    "contribution": {"principal": ["c1"], "summary": "…", "novelty": "specified", "transferability": "direct"},
    "gaps": [],
}


def ruling(case: str, **fields: object) -> dict:
    base = {
        "case": case,
        "quarter": "2026 Q2",
        "label": "target",
        "decided": "2026-04-10",
        "published": "2026-05-01",
        "language": "de",
        "chamber_name": "IV. öffentlich-rechtliche Abteilung",
        "area": "Unfallversicherung",
        "subject": "Unfallversicherung (Kausalzusammenhang)",
        "lower_court": "Versicherungsgericht",
        "parties": "A. gegen Suva",
        "judges": BENCH_OF_THREE,
        "outcome": "dismissed",
        "operative_part": "Die Beschwerde wird abgewiesen.",
        "suva_party": True,
        "laws_cited": {"UVG": 2},
        "precedents_cited": [],
        "bger_url": "https://www.bger.ch/x",
        "text": TEXT,
    }
    return base | fields


def write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def assessment(case: str, score: float) -> dict:
    return {"case": case, "score": score, "relevance": 0.5, "topics": [], "explanation": "…", "references": []}


def triage_check(decision: str) -> dict:
    return {
        "reason": "…",
        "criterion": "routine_application",
        "decision": decision,
        "analogues": [],
        "explanation": "…",
    }


def fake_summarise(db: Engine, case: str) -> None:
    """A summary job without a model call; 8C_4/2026 fails."""
    if case == "8C_4/2026":
        raise RuntimeError("model unavailable")
    upsert(db, Summary, [{"case": case, "text_de": "Zusammenfassung", "text_fr": "Résumé", "source": "job"}])


class FakeAssistant(Harness[AssistantInput, AssistantOutput]):
    """The assistant without a model: one traced tool call, and the number of earlier turns in the answer."""

    async def run_once(
        self, given: AssistantInput, run: Path, settings: Mapping[str, str] | None = None
    ) -> AssistantOutput:
        os.environ["SUVA_ASSISTANT_TRACE"] = (settings or {})["SUVA_ASSISTANT_TRACE"]
        try:
            server.app_guide()
        finally:
            del os.environ["SUVA_ASSISTANT_TRACE"]
        return AssistantOutput(
            reason="…",
            answer=f"{len(given.history)} earlier turns [1]",
            citations=[Citation(ruling="8C_2-2026", reference="E. 2")],
            links=[AppLink(label="Open", ruling="8C_2-2026")],
        )


HARNESS_PARTS = (HARNESS.name, HARNESS.instructions, AssistantOutput)


@pytest.fixture
def client(tmp_path: Path, db: Engine) -> TestClient:
    write_rows(
        tmp_path / "rulings/rulings.jsonl",
        [
            ruling("8C_1/2026", area="Strafprozess", suva_party=False, laws_cited={}),  # outside: excluded
            ruling("8C_2/2026", area="Unfallversicherung*"),  # BGE planned + accident: included by rule
            ruling("8C_3/2026"),  # shortlisted, but the triage harness leaves it out: review
            ruling("8C_4/2026"),  # under the cut-off: excluded with a low score
        ],
    )
    write_rows(
        tmp_path / "shortlist/2026-Q2.jsonl",
        [assessment("8C_2/2026", 2.3), assessment("8C_3/2026", 1.1), assessment("8C_4/2026", 0.2)],
    )
    (tmp_path / "shortlist/2026-Q2.txt").write_text("8C_2/2026, 8C_3/2026\n", encoding="utf-8")
    write_rows(tmp_path / "triage/2026-Q2-decisions.jsonl", [{"case": "8C_3/2026"} | triage_check("leave_out")])
    write_rows(tmp_path / "knowledge/extractions.jsonl", [EXTRACTION])
    gist = {
        "reason": "…",
        "gist_de": "Das Gericht verneint … (E. 2).",
        "gist_fr": "Le Tribunal nie … (consid. 2).",
        "question": "Ist der Unfall adäquat?",
        "holding": "Der Unfall ist adäquat.",
        "holding_quote": "Der Unfall ist adäquat.",
        "holding_reference": "E. 2",
        "suva_angle": "direct",
        "suva_note": "…",
        "verified": True,
    }
    write_rows(
        tmp_path / "gists/2026-Q2.jsonl", [{"case": "8C_4/2026"} | gist, {"case": "8C_1/2026", "blocked": "Error"}]
    )
    write_rows(
        tmp_path / "whys/2026-Q2.jsonl",
        [{"case": "8C_2/2026", "reason": "…", "why_de": "Das Urteil …", "why_fr": "L'arrêt …"}],
    )
    (tmp_path / "bger/lists").mkdir(parents=True)
    shutil.copy(BGER_LIST, tmp_path / "bger/lists")
    app = create_app()
    load(tmp_path, db)
    app.dependency_overrides[get_repository] = lambda: Repository(db)
    app.dependency_overrides[get_store] = lambda: Store(db)
    app.dependency_overrides[get_jobs] = lambda: Jobs(db, {"summarise": fake_summarise})
    app.dependency_overrides[get_turns] = lambda: Turns(db, FakeAssistant(*HARNESS_PARTS))
    return TestClient(app)


def test_every_ruling_of_the_quarter_is_listed_with_its_grade_and_reason(client: TestClient, db: Engine) -> None:
    """Each row of the grade mapping (suva.api.repository.Repository.grade)."""
    far = {"area": "Strafrecht", "suva_party": False, "laws_cited": {}, "text": "Der Angeklagte stahl ein Velo."}
    added = [
        ruling("8C_5/2026"),  # from the cut-off, the triage keeps it
        ruling("8C_6/2026"),  # from the cut-off, the triage is unsure
        ruling("8C_7/2026"),  # under the cut-off, from the review threshold
        ruling("6B_8/2026", **far),  # outside and far from Suva's areas
    ]
    upsert(db, Ruling, map(ruling_row, added))
    scores = {"8C_5/2026": 0.9, "8C_6/2026": 0.8, "8C_7/2026": 0.4}
    rows = [{"case": c, "quarter": "2026 Q2", "score": v, "payload": assessment(c, v)} for c, v in scores.items()]
    upsert(db, Assessment, rows)
    checks = [("8C_5/2026", "keep"), ("8C_6/2026", "unsure")]
    upsert(db, TriageCheck, [{"case": case, "payload": triage_check(decision)} for case, decision in checks])

    rows = client.get("/api/quarters/2026-Q2/rulings").json()
    assert [(r["case"], r["grade"], r["basis"], r["reason"]) for r in rows] == [
        ("8C_2/2026", 4, "include_rule", None),  # submitted, rank 1
        ("8C_3/2026", 3, "triage_not_kept", None),  # submitted, rank 2: the triage leaves it out
        ("8C_5/2026", 4, "triage_keep", None),
        ("8C_6/2026", 3, "triage_not_kept", None),
        ("8C_4/2026", 2, "gist_angle", "low_score"),  # the gist sees a direct angle: first in grade 2
        ("8C_7/2026", 2, "review_band", None),
        ("8C_1/2026", 2, "near", "other_area"),  # "Unfall" in the text
        ("6B_8/2026", 1, "far", "other_area"),
    ]
    # A row carries what the ruling decides and its acts, so the list does not load each ruling.
    assert [(r["contribution"], r["laws_cited"]) for r in rows[:2]] == [("…", {"UVG": 2}), (None, {"UVG": 2})]
    counts = client.get("/api/quarters").json()[0]["counts"]
    assert counts == {"grade_4": 2, "grade_3": 2, "grade_2": 3, "grade_1": 1}


def test_the_cached_outputs_equal_the_outputs_of_the_database(client: TestClient, db: Engine) -> None:
    """The cache of a data version (suva.api.repository.cached_rows) changes no row, count, legal rule or trend; a
    write is seen."""
    repository = Repository(db)
    assert repository.legal_rules("2026-Q2") == repository.build_legal_rules("2026-Q2")
    assert repository.trends() == repository.build_trends_output()
    cached = repository.rows("2026-Q2")
    assert repository.rows("2026-Q2") is cached
    assert cached == repository.build_rows("2026-Q2")
    counts = client.get("/api/quarters").json()[0]["counts"]
    assert counts == {f"grade_{grade}": sum(row.grade == grade for row in cached) for grade in (4, 3, 2, 1)}
    upsert(db, TriageCheck, [{"case": "8C_3/2026", "payload": triage_check("keep")}])
    assert {row.case: row.grade for row in repository.rows("2026-Q2")}["8C_3/2026"] == 4


def test_a_ruling_shows_its_text_features_and_triage_check(client: TestClient) -> None:
    detail = client.get("/api/rulings/8C_3-2026").json()
    assert detail["check"]["decision"] == "leave_out"
    assert [p["reference"] for p in detail["paragraphs"] if p["section"] == "considerations"] == ["E. 1", "E. 2"]
    assert {f["name"]: f["met"] for f in detail["features"]}["suva_party"] is True


def test_unknown_resources_return_coded_errors(client: TestClient) -> None:
    missing = client.get("/api/rulings/9C_9-1999")
    assert (missing.status_code, missing.json()["code"]) == (404, "ruling_not_found")
    assert client.get("/api/quarters/1999-Q1/rulings").json()["code"] == "quarter_not_found"


def test_the_api_follows_its_build_rules() -> None:
    """src/suva/api/AGENTS.md: typed responses that inherit APIOutput, coded errors only."""
    from typing import get_args

    from fastapi.routing import APIRoute

    from suva.api.models import APIOutput

    routes = [route for router in ROUTERS for route in router.routes if isinstance(route, APIRoute)]
    assert routes
    for route in routes:
        model = route.response_model
        inner = get_args(model)[0] if get_args(model) else model
        no_body = route.status_code == 204 and model is None
        stream = route.response_class is StreamingResponse  # server-sent events of APIOutput models
        assert no_body or stream or (isinstance(inner, type) and issubclass(inner, APIOutput)), route.path
    for path in Path("src/suva/api").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "HTTPException" not in text and "Any" not in text.split(), path


def test_decisions_are_an_event_log_with_undo_and_reset(client: TestClient) -> None:
    url = "/api/rulings/8C_3-2026"
    first = client.post(f"{url}/events", json={"kind": "grade", "grade": 4, "note": "Grundsatz"}).json()
    client.post(f"{url}/events", json={"kind": "edit", "language": "fr", "text": "Texte révisé."})
    state = client.post(f"{url}/events", json={"kind": "approve"}).json()
    assert (state["grade"], state["note"], state["text_fr"]) == (4, "Grundsatz", "Texte révisé.")
    assert state["approved_at"] and [e["kind"] for e in state["history"]] == ["grade", "edit", "approve"]

    assert client.delete(f"/api/events/{first['history'][0]['id']}").status_code == 204
    assert client.get(f"{url}/decision").json()["grade"] is None

    reset = client.post("/api/decisions/reset").json()
    assert client.get("/api/decisions").json() == []
    client.delete(f"/api/events/{reset['event_id']}")
    assert client.get("/api/decisions").json()[0]["text_fr"] == "Texte révisé."


def test_invalid_decisions_return_coded_errors(client: TestClient) -> None:
    assert client.delete("/api/events/999").json()["code"] == "event_not_found"
    wrong = client.post("/api/rulings/8C_3-2026/events", json={"kind": "grade", "grade": 5})
    assert (wrong.status_code, wrong.json()["code"]) == (422, "invalid_request")
    assert client.post("/api/rulings/9C_9-1999/events", json={"kind": "approve"}).json()["code"] == "ruling_not_found"


def test_rules_come_from_the_pipeline_and_are_measured_on_the_labelled_quarters(client: TestClient, db: Engine) -> None:
    labelled = [
        ruling("8C_10/2026", quarter="2026 Q1", label="relevant"),  # selected and relevant
        ruling("8C_11/2026", quarter="2026 Q1", label="relevant"),  # relevant, but under the cut-off
        ruling("8C_12/2026", quarter="2026 Q1", label="not_relevant"),  # selected, not relevant
        ruling("8C_13/2026", quarter="2026 Q1", label="relevant", outcome="not_entered"),  # a rule excludes it
        ruling(
            "8C_14/2026", quarter="2026 Q1", label="not_relevant", area="Strafprozess", suva_party=False, laws_cited={}
        ),
    ]
    upsert(db, Ruling, map(ruling_row, labelled))
    scores = {"8C_10/2026": 1.1, "8C_11/2026": 0.3, "8C_12/2026": 0.9}
    rows = [{"case": c, "quarter": "2026 Q1", "score": v, "payload": assessment(c, v)} for c, v in scores.items()]
    upsert(db, Assessment, rows)

    rules = client.get("/api/rules").json()
    assert {f["name"]: f["points"] for f in rules["features"]}["branch_accident"] == 0.6
    assert (rules["cut_off"], rules["review_from"], rules["feature_cap"]) == (0.45, 0.35, 1.0)
    [measure] = rules["measures"]
    assert (measure["quarter"], measure["relevant"], measure["selected"], measure["found"]) == ("2026 Q1", 3, 2, 1)
    assert (measure["recall"], measure["precision"], measure["f2"]) == (0.333, 0.5, 0.357)
    assert rules["exclusions"] == {"quarters": ["2026 Q1"], "excluded": 2, "relevant": 1}
    assert {b["branch"]: (b["kept"], b["rulings"]) for b in rules["branches"]}["accident"] == (2, 3)


def extraction(case: str) -> dict:
    """One rule of law and one finding; only the rule is a legal rule of the quarter."""
    rule = {"force": "requirement", "status": "specified", "norms": ["Art. 6 UVG"], "concepts": [], "scope": "accident"}
    quote = [{"paragraph": "p1", "text": "Der Unfall ist adäquat."}]
    return {
        "case": case,
        "reason": "…",
        "dispositions": [],
        "claims": [
            {"id": "c1", "kind": "rule_of_law", "text": "Ein Unfall muss adäquat sein.", "quotes": quote, "rule": rule},
            {"id": "c2", "kind": "finding", "text": "Der Versicherte stürzte.", "quotes": quote, "rule": None},
        ],
        "contribution": {
            "reason": "…",
            "principal": ["c1"],
            "novelty": "specified",
            "transferability": "direct",
            "summary": "…",
        },
        "gaps": [],
    }


def test_the_legal_rules_of_a_quarter_come_from_the_knowledge_objects(client: TestClient, db: Engine) -> None:
    upsert(db, Extraction, [extraction_row(extraction("8C_2/2026"))])
    rules = client.get("/api/quarters/2026-Q2/legal-rules").json()
    assert [(r["case"], r["text"], r["transferability"], r["principal"]) for r in rules] == [
        ("8C_2/2026", "Ein Unfall muss adäquat sein.", "direct", True)
    ]
    assert client.get("/api/quarters/1999-Q1/legal-rules").json()["code"] == "quarter_not_found"


def test_the_law_watch_shows_the_acts_in_force_the_recent_changes_and_what_is_coming(
    client: TestClient, db: Engine
) -> None:
    in_force, adopted = date.today() - timedelta(days=30), date.today() + timedelta(days=30)
    side = {"heading": "Allgemeines", "paragraphs": {"1": "Text"}}
    texts = {"de_before": "", "de_after": "Neu", "fr_before": "", "fr_after": "Nouveau"}
    with Session(db) as session, session.begin():
        for version in (in_force, adopted):
            session.add(
                LawVersion(
                    act="UVG",
                    version=version,
                    title_de="Bundesgesetz über die Unfallversicherung",
                    title_fr="Loi fédérale sur l\u2019assurance-accidents",
                    articles={"6": {"de": side, "fr": side}, "6a": {"de": side, "fr": side}},
                    fetched_at=datetime.now(UTC),
                )
            )
            session.add(LawChange(act="UVG", version=version, article="6a", paragraph="1", kind="added", **texts))
        session.add(
            ParliamentItem(
                id=20253590,
                number="25.3590",
                kind="motion",
                title_de="Sportvereine entlasten",
                title_fr="Alléger les clubs sportifs",
                status_de="Überwiesen an den Bundesrat",
                status_fr="Transmis au Conseil fédéral",
                submitted=date(2025, 6, 12),
                acts=["UVG"],
            )
        )
    watch = client.get("/api/quarters/2026-Q2/law-watch").json()

    assert [(a["act"], a["version"], a["articles"]) for a in watch["in_force"]] == [("UVG", in_force.isoformat(), 2)]
    [change] = watch["recent_changes"]
    assert (change["article"], change["kind"], change["in_force"]) == ("6a", "added", in_force.isoformat())
    assert change["url_fr"] == f"https://www.fedlex.admin.ch/eli/cc/1982/1676_1676_1676/{in_force:%Y%m%d}/fr#art_6_a"
    fedlex, motion = watch["upcoming"]
    assert (fedlex["kind"], fedlex["date"], fedlex["articles"], fedlex["status_de"]) == (
        "fedlex",
        adopted.isoformat(),
        ["6a"],
        None,
    )
    assert (motion["kind"], motion["number"], motion["acts"]) == ("motion", "25.3590", ["UVG"])
    assert motion["url_de"].endswith("geschaeft?AffairId=20253590")
    assert watch["checked"] is None
    assert client.get("/api/quarters/1999-Q1/law-watch").json()["code"] == "quarter_not_found"


def test_jobs_write_results_and_record_the_request(client: TestClient) -> None:
    started = client.post("/api/rulings/8C_3-2026/jobs", json={"kind": "summarise"})
    assert started.status_code == 201
    assert client.post("/api/rulings/8C_4-2026/jobs", json={"kind": "summarise"}).status_code == 201
    jobs.EXECUTOR.submit(lambda: None).result()  # one worker: the jobs before this one have ended

    job = client.get(f"/api/jobs/{started.json()['id']}").json()
    assert (job["status"], job["error"]) == ("done", None)
    assert client.get("/api/rulings/8C_3-2026").json()["summary"]["text_de"] == "Zusammenfassung"
    assert client.get("/api/rulings/8C_3-2026/decision").json()["summary_requested_at"] is not None
    [failed] = client.get("/api/rulings/8C_4-2026/jobs").json()
    assert (failed["status"], failed["error"]) == ("failed", "model unavailable")
    assert client.get("/api/jobs/999").json()["code"] == "job_not_found"
    assert client.post("/api/rulings/8C_9-2026/jobs", json={"kind": "summarise"}).json()["code"] == "ruling_not_found"


def test_a_restart_fails_unfinished_jobs(client: TestClient, db: Engine) -> None:
    with Session(db) as session, session.begin():
        session.add(Job(case="8C_3/2026", kind="summarise", status="running", created_at=datetime.now(UTC)))
    with client:  # starts the app
        [job] = client.get("/api/rulings/8C_3-2026/jobs").json()
    assert job["status"] == "failed"


def test_assistant_turn_streams_its_steps_and_keeps_the_conversation(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(assistant, "FOLDER", tmp_path / "assistant")
    ask = {"conversation": "c1", "question": "Wie viele?", "language": "de", "quarter": "2026-Q2"}
    first = client.post("/api/assistant/turns", json=ask)
    assert (first.status_code, first.json()["status"]) == (201, "running")

    stream = client.get(f"/api/assistant/turns/{first.json()['id']}/events").text
    assert stream.index("event: step") < stream.index("event: turn")
    turn = client.get(f"/api/assistant/turns/{first.json()['id']}").json()
    assert turn["status"] == "done"
    assert [(s["tool"], s["status"]) for s in turn["steps"]] == [("app_guide", "done")]
    assert turn["answer"]["citations"] == [{"ruling": "8C_2-2026", "reference": "E. 2"}]

    second = client.post("/api/assistant/turns", json=ask | {"question": "Und welche?"}).json()
    client.get(f"/api/assistant/turns/{second['id']}/events")  # the stream ends with the turn
    assert client.get(f"/api/assistant/turns/{second['id']}").json()["answer"]["answer"].startswith("1 earlier")
    assert client.get("/api/assistant/turns/999").json()["code"] == "turn_not_found"


def test_rulings_carry_their_case_law_signals(client: TestClient) -> None:
    row = next(r for r in client.get("/api/quarters/2026-Q2/rulings").json() if r["case"] == "8C_2/2026")
    assert (row["ecli"], [s["kind"] for s in row["signals"]], row["alert"]) == (
        "ECLI:CH:BGER:2026:8C.2.2026",
        ["leading"],
        False,  # a BGE mark alone is no case-law alert
    )


def test_the_daily_lists_name_the_listed_rulings_that_the_database_lacks(client: TestClient) -> None:
    [day] = client.get("/api/quarters/2026-Q2/reconciliation").json()
    assert (day["day"], day["found"], len(day["missing"])) == ("2026-04-14", 0, day["listed"])


def test_trends_come_from_the_rulings(client: TestClient) -> None:
    trends = client.get("/api/trends").json()
    assert (trends["quarters"], trends["months"]) == (["2026 Q2"], [{"month": "2026-04", "rulings": 4}])
    assert {t["topic"]: t["win"] for t in trends["suva_topics"]} == {"causality": 3}


def test_a_ruling_shows_the_legal_reason_for_its_grade(client: TestClient) -> None:
    assert client.get("/api/rulings/8C_2-2026").json()["why"] == {"why_de": "Das Urteil …", "why_fr": "L'arrêt …"}
    assert client.get("/api/rulings/8C_3-2026").json()["why"] is None


def test_an_excluded_ruling_shows_its_gist(client: TestClient) -> None:
    gist = client.get("/api/rulings/8C_4-2026").json()["gist"]
    assert (gist["holding_reference"], gist["verified"], gist["suva_angle"]) == ("E. 2", True, "direct")
    assert client.get("/api/rulings/8C_1-2026").json()["gist"] is None  # the endpoint blocked the call


def test_the_grade_of_an_expert_changes_the_acceptance(
    client: TestClient, db: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The grade is the only decision: the assistant counts the expert's grade 3 or 4 as relevant."""
    monkeypatch.setattr(server, "repository", lambda: Repository(db))
    monkeypatch.setattr(server, "engine", lambda: db)
    assert {r.case for r in server.rulings("2026-Q2", relevant=True).rulings} == {"8C_2/2026", "8C_3/2026"}

    client.post("/api/rulings/8C_3-2026/events", json={"kind": "grade", "grade": 2})
    client.post("/api/rulings/8C_4-2026/events", json={"kind": "grade", "grade": 3, "note": "Fristen"})
    graded = {r.case: (r.grade, r.system_grade) for r in server.rulings("2026-Q2", relevant=True).rulings}
    assert graded == {"8C_2/2026": (4, 4), "8C_4/2026": (3, 2)}


def test_the_ruling_list_of_the_assistant_gives_the_why_and_the_check_flag(
    client: TestClient, db: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The legal reason in the asked language; the flag "Check" on a rejected ruling with a direct angle."""
    monkeypatch.setattr(server, "repository", lambda: Repository(db))
    monkeypatch.setattr(server, "engine", lambda: db)
    rows = {r.case: r for r in server.rulings("2026-Q2", language="fr").rulings}
    flagged = [r.case for r in server.rulings("2026-Q2", check=True).rulings]
    assert [r.case for r in server.rulings("2026-Q2", text="l'arrêt").rulings] == ["8C_2/2026"]  # the legal reason
    assert (rows["8C_2/2026"].why, rows["8C_2/2026"].check) == ("L'arrêt …", False)
    assert flagged == ["8C_4/2026"]


def test_the_assistant_reads_a_ruling_with_the_grade_in_force(
    client: TestClient, db: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An expert's grade 3 accepts the ruling: the flag "Check" goes, the note shows."""
    monkeypatch.setattr(server, "repository", lambda: Repository(db))
    monkeypatch.setattr(server, "engine", lambda: db)
    before = server.ruling("8C_4/2026")
    client.post("/api/rulings/8C_4-2026/events", json={"kind": "grade", "grade": 3, "note": "Fristen"})
    after = server.ruling("8C_4-2026")
    assert before and after
    assert (before.grade, before.check) == (2, True)
    assert (after.grade, after.system_grade, after.expert_note, after.check) == (3, 2, "Fristen", False)


def test_the_quarters_of_the_assistant_give_the_range_of_the_data(
    client: TestClient, db: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The model compares time words with these dates, so it never reports an empty week as the answer."""
    monkeypatch.setattr(server, "repository", lambda: Repository(db))
    monkeypatch.setattr(server, "engine", lambda: db)
    [quarter] = server.quarters()
    dates = (quarter.first_decided, quarter.last_decided, quarter.first_published, quarter.last_published)
    assert (quarter.id, quarter.name["fr"], quarter.rulings, dates) == (
        "2026-Q2",
        "avril \u2013 juin 2026",
        4,
        ("2026-04-10", "2026-04-10", "2026-05-01", "2026-05-01"),
    )


def test_a_citation_of_the_assistant_opens_the_ruling() -> None:
    """The model may write the case number; the app opens the id."""
    assert (Citation(ruling="8C_671/2019").ruling, AppLink(label="Open", ruling="8C_1/2026").ruling) == (
        "8C_671-2019",
        "8C_1-2026",
    )


def test_the_assistant_answers_in_the_language_of_the_question() -> None:
    """The API passes the language of the question; the app language counts only when the question has none."""
    questions = [
        "Wie viele Urteile haben wir heute?",
        "Quoi de neuf cette semaine ?",
        "How many rulings do we have today?",
    ]
    assert [language_of(q) for q in questions] == ["de", "fr", "en"]
    assert language_of("8C_256/2025?") is None


def test_the_team_decisions_give_the_grade_in_force(
    client: TestClient, db: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A step back to the system grade gives the system grade again; it is a step only after an expert grade."""
    monkeypatch.setattr(server, "repository", lambda: Repository(db))
    monkeypatch.setattr(server, "engine", lambda: db)
    client.post("/api/rulings/8C_2-2026/events", json={"kind": "grade", "grade": None})
    client.post("/api/rulings/8C_2-2026/events", json={"kind": "approve"})
    client.post("/api/rulings/8C_3-2026/events", json={"kind": "grade", "grade": 2})
    client.post("/api/rulings/8C_3-2026/events", json={"kind": "grade", "grade": None})
    client.post("/api/rulings/8C_4-2026/events", json={"kind": "grade", "grade": 3, "note": "Fristen"})
    team = {d.case: (d.grade, d.expert_grade, d.note, [s.kind for s in d.history]) for d in server.decisions("2026-Q2")}
    assert team == {
        "8C_2/2026": (4, False, None, ["approve"]),
        "8C_3/2026": (3, False, None, ["grade", "system_grade"]),
        "8C_4/2026": (3, True, "Fristen", ["grade"]),
    }


def test_annotations_are_shared_and_are_not_decisions(client: TestClient) -> None:
    url = "/api/rulings/8C_3-2026/annotations"
    highlight = {"paragraph": "p2", "quote": "Die Beschwerde", "start": 0, "end": 14, "note": "Wichtig"}
    [saved] = client.post(url, json=highlight).json()
    assert (saved["paragraph"], saved["quote"], saved["start"], saved["end"], saved["note"]) == (
        "p2",
        "Die Beschwerde",
        0,
        14,
        "Wichtig",
    )
    assert client.post(url, json={"paragraph": "p2"}).json()["code"] == "invalid_request"
    assert client.get("/api/decisions").json() == []
    client.post("/api/decisions/reset")
    assert [a["id"] for a in client.get(url).json()] == [saved["id"]]

    assert client.delete(f"/api/annotations/{saved['id']}").status_code == 204
    assert client.get(url).json() == []
    assert client.delete(f"/api/annotations/{saved['id']}").json()["code"] == "annotation_not_found"


def test_saved_rules_change_the_grades_until_a_reset(client: TestClient) -> None:
    points = {
        "branch_accident": 0.1,
        "branch_invalidity": 0.15,
        "branch_other": 0.05,
        "bge_planned": 0.25,
        "bench_five": 0.15,
        "suva_party": 0.05,
    }
    saved = client.put("/api/rules", json={"features": points, "cut_off": 0.8, "review_from": 0.3}).json()
    assert (saved["cut_off"], saved["review_from"], saved["saved"]) == (0.8, 0.3, True)
    # 8C_3/2026: accident 0.1 + Suva a party 0.05, plus the relevance 0.5 with the weight 0.5: score 0.4, grade 2.
    detail = client.get("/api/rulings/8C_3-2026").json()
    assert (detail["baseline"], detail["score"], detail["grade"]) == (0.15, 0.4, 2)
    rows = {row["case"]: row["grade"] for row in client.get("/api/quarters/2026-Q2/rulings").json()}
    assert rows["8C_3/2026"] == 2
    assert client.get("/api/quarters").json()[0]["cut_off"] == 0.8

    above = client.put("/api/rules", json={"features": points, "cut_off": 0.8, "review_from": 0.9})
    assert (above.status_code, above.json()["code"]) == (422, "invalid_request")

    reset = client.delete("/api/rules").json()
    assert (reset["cut_off"], reset["review_from"], reset["saved"]) == (0.45, 0.35, False)
    rows = {row["case"]: row["grade"] for row in client.get("/api/quarters/2026-Q2/rulings").json()}
    assert rows["8C_3/2026"] == 3
