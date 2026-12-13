"""Tests for Agent 2 LangGraph workflow."""
import json

import pytest

from src.agent2.graph.workflow import GraphConfig, create_graph
from src.agent2.guardrails.checks import (
    CheckError,
    check_banned_terms,
    check_no_pii,
    run_all_checks,
    validate_at_least_one_action,
    validate_factor_ids,
    validate_owner_roles,
    validate_refs,
    validate_support_classes,
)
from src.agent2.schemas.context import (
    AgentContext,
    BuildPayload,
    PreviousFactor,
    build_payload,
)
from src.agent2.schemas.plan import ActionIn, PlanDraft


class TestGuardrails:
    """Tests for deterministic guardrails."""

    def test_validate_refs(self):
        """Test reference collection from payload."""
        payload = BuildPayload(
            student_id="STU-001",
            previous_factors=[
                PreviousFactor(
                    id="1",
                    support_class="learning",
                    description="Test",
                    status="confirmed",
                    confidence="high",
                ),
                PreviousFactor(
                    id="2",
                    support_class="attendance_access",
                    description="Test",
                    status="hypothesis",
                    confidence="medium",
                ),
            ],
        )

        refs = validate_refs(payload)
        assert "1" in refs
        assert "2" in refs

    def test_banned_terms_detection(self):
        """Test detection of banned diagnostic terms."""
        plan = PlanDraft.model_construct(
            objectives=["Test"],
            actions=[
                ActionIn.model_construct(
                    title="Test action",
                    description="L'élève présente des signes de dyslexie",
                    support_class="learning",
                    owner_role="teacher",
                    factor_ids=[1],
                )
            ],
            summary="Test",
            model_version="test",
        )

        with pytest.raises(CheckError) as exc:
            check_banned_terms(plan)
        assert "dyslex" in str(exc.value).lower()

    def test_banned_terms_case_insensitive(self):
        """Test banned terms detection is case insensitive."""
        for term in ["DYSLEXIE", "Tdah", "Autisme", "Dépression", "CAS SOCIAL"]:
            plan = PlanDraft.model_construct(
                objectives=["Test"],
                actions=[
                    ActionIn.model_construct(
                        title="Test action",
                        description=f"Trouble: {term}",
                        support_class="learning",
                        owner_role="teacher",
                        factor_ids=[1],
                    )
                ],
                summary="Test",
                model_version="test",
            )
            with pytest.raises(CheckError):
                check_banned_terms(plan)

    def test_no_pii_detection(self):
        """Test PII detection."""
        plan = PlanDraft.model_construct(
            objectives=["Test"],
            actions=[
                ActionIn.model_construct(
                    title="Test action",
                    description="Contactez jean.dupont@email.com pour plus d'infos",
                    support_class="learning",
                    owner_role="teacher",
                    factor_ids=[1],
                )
            ],
            summary="Test",
            model_version="test",
        )

        with pytest.raises(CheckError) as exc:
            check_no_pii(plan)
        assert "PII" in str(exc.value)

    def test_at_least_one_action(self):
        """Test plan must have at least one action."""
        plan = PlanDraft.model_construct(
            objectives=["Test"],
            actions=[],
            summary="Test",
            model_version="test",
        )

        with pytest.raises(CheckError) as exc:
            validate_at_least_one_action(plan)
        assert "au minimum une action" in str(exc.value)

    def test_at_least_one_objective(self):
        """Test plan must have at least one objective."""
        plan = PlanDraft.model_construct(
            objectives=[],
            actions=[
                ActionIn.model_construct(
                    title="Test action",
                    description="Test",
                    support_class="learning",
                    owner_role="teacher",
                    factor_ids=[1],
                )
            ],
            summary="Test",
            model_version="test",
        )

        payload = BuildPayload(
            student_id="STU-001",
            previous_factors=[
                PreviousFactor(
                    id="1",
                    support_class="learning",
                    description="Test",
                    status="confirmed",
                    confidence="high",
                )
            ],
        )

        with pytest.raises(CheckError) as exc:
            run_all_checks(plan, payload)
        assert "au minimum un objectif" in str(exc.value)

    def test_validate_support_classes(self):
        """Test support class validation."""
        plan = PlanDraft.model_construct(
            objectives=["Test"],
            actions=[
                ActionIn.model_construct(
                    title="Test action",
                    description="Test",
                    support_class="invalid_class",
                    owner_role="teacher",
                    factor_ids=[1],
                )
            ],
            summary="Test",
            model_version="test",
        )

        with pytest.raises(CheckError) as exc:
            validate_support_classes(plan)
        assert "invalide" in str(exc.value)

    def test_validate_owner_roles(self):
        """Test owner role validation."""
        plan = PlanDraft.model_construct(
            objectives=["Test"],
            actions=[
                ActionIn.model_construct(
                    title="Test action",
                    description="Test",
                    support_class="learning",
                    owner_role="invalid_role",
                    factor_ids=[1],
                )
            ],
            summary="Test",
            model_version="test",
        )

        with pytest.raises(CheckError) as exc:
            validate_owner_roles(plan)
        assert "invalide" in str(exc.value)

    def test_validate_factor_ids(self):
        """Test factor_id validation."""
        plan = PlanDraft.model_construct(
            objectives=["Test"],
            actions=[
                ActionIn.model_construct(
                    title="Test action",
                    description="Test",
                    support_class="learning",
                    owner_role="teacher",
                    factor_ids=[999],
                )
            ],
            summary="Test",
            model_version="test",
        )

        with pytest.raises(CheckError) as exc:
            validate_factor_ids(plan, {"1"})
        assert "factor_id invalide" in str(exc.value)

    def test_action_must_have_factor_ids(self):
        """Test each action must have at least one factor_id."""
        plan = PlanDraft.model_construct(
            objectives=["Test"],
            actions=[
                ActionIn.model_construct(
                    title="Test action",
                    description="Test",
                    support_class="learning",
                    owner_role="teacher",
                    factor_ids=[],
                )
            ],
            summary="Test",
            model_version="test",
        )

        payload = BuildPayload(
            student_id="STU-001",
            previous_factors=[
                PreviousFactor(
                    id="1",
                    support_class="learning",
                    description="Test",
                    status="confirmed",
                    confidence="high",
                )
            ],
        )

        with pytest.raises(CheckError) as exc:
            run_all_checks(plan, payload)
        assert "factor_id" in str(exc.value)

    def test_full_run_all_checks_valid(self):
        """Test complete validation pipeline with valid plan."""
        payload = BuildPayload(
            student_id="STU-001",
            previous_factors=[
                PreviousFactor(
                    id="1",
                    support_class="learning",
                    description="Difficulté maths",
                    status="confirmed",
                    confidence="high",
                ),
                PreviousFactor(
                    id="2",
                    support_class="attendance_access",
                    description="Absences lundi",
                    status="confirmed",
                    confidence="high",
                ),
            ],
        )

        plan = PlanDraft(
            objectives=["Améliorer les maths", "Réduire les absences"],
            actions=[
                ActionIn(
                    title="Tutorat mathématiques",
                    description="Séances hebdomadaires de remédiation",
                    support_class="learning",
                    owner_role="teacher",
                    factor_ids=[1],
                ),
                ActionIn(
                    title="Transport adapté",
                    description="Mise en place transport lundi matin",
                    support_class="attendance_access",
                    owner_role="support_staff",
                    factor_ids=[2],
                ),
            ],
            summary="Plan ciblant maths et transport",
            model_version="agent2-gemini-0.1",
        )

        # Should not raise
        validated = run_all_checks(plan, payload)
        assert len(validated.actions) == 2
        assert len(validated.objectives) == 2


class TestWorkflow:
    """Tests for LangGraph workflow."""

    @pytest.fixture
    def mock_graph_config(self):
        return GraphConfig(
            model_name="gemini-1.5-flash",
            temperature=0.2,
            max_retries=2,
        )

    def test_create_graph(self, mock_graph_config):
        """Test graph creation."""
        graph = create_graph(mock_graph_config)
        assert graph is not None


class TestSchemas:
    """Tests for Pydantic schemas."""

    def test_plan_draft_serialization(self):
        """Test PlanDraft serialization."""
        plan = PlanDraft(
            objectives=["Test"],
            actions=[
                ActionIn(
                    title="Test action",
                    description="Test description",
                    support_class="learning",
                    owner_role="teacher",
                    factor_ids=[1],
                )
            ],
            summary="Test summary",
            model_version="test-version",
        )

        dumped = plan.model_dump(mode="json", exclude_none=True)
        assert "objectives" in dumped
        assert "actions" in dumped
        assert dumped["model_version"] == "test-version"
        assert len(dumped["actions"]) == 1
        assert dumped["actions"][0]["factor_ids"] == [1]

    def test_action_in_validation(self):
        """Test ActionIn validation."""
        # Valid
        action = ActionIn(
            title="Test",
            description="Desc",
            support_class="learning",
            owner_role="teacher",
            factor_ids=[1],
        )
        assert action.support_class == "learning"
        assert action.owner_role == "teacher"

        # Invalid support_class
        with pytest.raises(ValueError):
            ActionIn(
                title="Test",
                description="Desc",
                support_class="invalid",
                owner_role="teacher",
                factor_ids=[1],
            )

        # Invalid owner_role
        with pytest.raises(ValueError):
            ActionIn(
                title="Test",
                description="Desc",
                support_class="learning",
                owner_role="invalid",
                factor_ids=[1],
            )


class TestOfflineContext:
    """Tests using fixture data."""

    def test_load_fixture(self):
        """Test loading offline fixture."""
        fixture_path = "tests/fixtures/case_transport.json"
        with open(fixture_path, encoding="utf-8") as f:
            data = json.load(f)

        context = AgentContext.model_validate(data)
        assert context.case_id == "CASE-2026-010"
        assert context.student_id == "STU-0010"
        assert context.status == "planning"
        assert len(context.events) > 0
        assert len(context.questionnaires) == 2
        assert len(context.signals) == 2

    def test_build_payload_from_fixture(self):
        """Test building payload from fixture."""
        fixture_path = "tests/fixtures/case_transport.json"
        with open(fixture_path, encoding="utf-8") as f:
            data = json.load(f)

        AgentContext.model_validate(data)
        payload = build_payload(data)

        assert payload["student_id"] == "STU-0010"
        assert len(payload["questionnaires"]) == 2
        # Check ref_ids are generated
        for q in payload["questionnaires"]:
            for qa in q["qa"]:
                assert qa["ref_id"].startswith("Q")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])