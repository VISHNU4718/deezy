from deezy.copilot.evidence import assess_requirement, quote_in_text
from deezy.copilot.extract import extract_requirements, filter_grounded, heuristic_extract, llm_configured
from deezy.copilot.scoring import Requirement, combine, coverage, experience_fit, label_for, score_fit

FACTS = [
    "Languages: Java, Python, JavaScript, TypeScript, C, SQL",
    "Backend & Frontend: Node.js, Express.js, FastAPI, REST APIs, WebSockets, Socket.IO, JWT, React.js, Next.js, HTML5, CSS3, Tailwind CSS",
    "MVSR Engineering College | Location: Hyderabad, Telangana, India | Aug 2023 – Aug 2027. Bachelor of Technology (B.Tech) in Computer Science & Information Technology | CGPA: 7.89 / 10",
    "Built an LLM-powered resume screening agent with Python and FastAPI REST APIs: prompt-engineered structured JSON extraction with a repair retry, evidence quotes per requirement, and deterministic weighted scoring; parses PDF, DOCX, and TXT.",
]


def test_quote_must_be_verbatim_in_a_fact():
    assert quote_in_text("Python and FastAPI REST APIs", FACTS[3])
    assert not quote_in_text("led a team of fifty engineers at Google", FACTS[3])


def test_met_requires_a_verbatim_quote_that_names_the_requirement():
    evidence = assess_requirement("FastAPI", FACTS)
    assert evidence.status == "met"
    assert "FastAPI" in evidence.quote
    assert quote_in_text(evidence.quote, "\n".join(FACTS))


def test_invented_experience_is_not_quoted():
    evidence = assess_requirement("five years of Kubernetes production experience", FACTS)
    assert evidence.status == "missing"
    assert evidence.quote == ""


def test_score_is_deterministic_and_not_produced_by_an_llm():
    requirements = [
        Requirement("Python", "must_have"),
        Requirement("FastAPI", "must_have"),
        Requirement("React.js", "must_have"),
        Requirement("Kubernetes", "nice_to_have"),
    ]
    first = score_fit(requirements, FACTS, "We need Python, FastAPI and React.js. Kubernetes is a plus.")
    second = score_fit(requirements, FACTS, "We need Python, FastAPI and React.js. Kubernetes is a plus.")
    assert first == second
    assert first.score >= 70
    assert first.label == "strong"
    statuses = {item.text: item.status for item in first.assessments}
    assert statuses["Python"] == "met"
    assert statuses["Kubernetes"] == "missing"


def test_weights_renormalise_when_experience_does_not_apply():
    # No "N years" in the JD, so experience is dropped.
    requirements = [Requirement("Python", "must_have")]
    result = score_fit(requirements, FACTS, "Internship using Python.")
    assert result.experience is None
    assert result.coverage == 1.0
    expected = combine(1.0, result.similarity, None)
    assert result.score == expected


def test_experience_fit_is_truthful_when_years_are_stated():
    assert experience_fit(0, 3) == 0.0
    assert experience_fit(3, 3) == 1.0
    assert experience_fit(1.5, 3) == 0.5
    assert experience_fit(None, None) is None


def test_coverage_counts_nice_to_have_half():
    assessments = score_fit(
        [Requirement("Python", "must_have"), Requirement("Kubernetes", "nice_to_have")],
        FACTS,
        "Python required. Kubernetes preferred.",
    )
    # 1.0 + 0.5*0  over  1 + 0.5
    assert coverage(assessments.assessments) == 1.0 / 1.5


def test_label_thresholds():
    assert label_for(70) == "strong"
    assert label_for(45) == "fair"
    assert label_for(44.9) == "weak"


def test_heuristic_extractor_only_emits_phrases_present_in_the_jd():
    jd = """
    Software Engineering Intern — Hyderabad

    Requirements:
    - Experience with Python and FastAPI
    - React.js
    - Preferred: Kubernetes
    """
    requirements = heuristic_extract(jd)
    texts = [item.text.lower() for item in requirements]
    assert any("python" in text for text in texts)
    assert any("fastapi" in text for text in texts)
    assert any("react" in text for text in texts)
    assert any("kubernetes" in text and item.kind == "nice_to_have" for item, text in zip(requirements, texts))
    for item in requirements:
        assert item.text.lower() in jd.lower() or all(
            token in jd.lower() for token in item.text.lower().split() if len(token) > 3
        )


def test_filter_drops_invented_requirements():
    kept = filter_grounded(
        [Requirement("Python", "must_have"), Requirement("secret government clearance", "must_have")],
        "We are hiring a Python intern in Hyderabad.",
    )
    assert [item.text for item in kept] == ["Python"]


def test_extract_falls_back_without_a_key(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert llm_configured() is False
    extraction = extract_requirements("- Python\n- FastAPI\n")
    assert extraction.mode == "fallback"
    assert extraction.warning
    assert any(
        item.text.lower() in ("python", "fastapi") or "python" in item.text.lower() for item in extraction.requirements
    )
