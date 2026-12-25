"""The optimization loop must stop on its own: every round is a full paid evaluation."""

from __future__ import annotations

import uuid

import pytest

from app.constants import MAX_IMPROVEMENT_ROUNDS
from app.graph import workflow
from app.graph.state import OptimizationState


async def _run(monkeypatch, *, config: dict, diagnosis: list[str], eligible_after: int | None):
    evaluated: list[dict] = []
    deployed: list[dict] = []

    async def evaluator(state: OptimizationState) -> OptimizationState:
        evaluated.append(dict(state.pipeline_config))
        state.unified_score, state.faithfulness_score = 0.65, 0.9
        state.diagnosis = diagnosis
        state.deploy_eligible = eligible_after is not None and len(evaluated) > eligible_after
        return state

    async def deployer(state: OptimizationState) -> OptimizationState:
        deployed.append(dict(state.approved_variant or {}))
        return state

    async def observer(state: OptimizationState) -> OptimizationState:
        state.score_drift_detected = True  # worst case: always asks for another round
        return state

    monkeypatch.setattr(workflow, "evaluator_node", evaluator)
    monkeypatch.setattr(workflow, "deployer_node", deployer)
    monkeypatch.setattr(workflow, "observer_node", observer)
    state = OptimizationState(
        run_id=uuid.uuid4(),
        pipeline_id=uuid.uuid4(),
        organization_id=uuid.uuid4(),
        trace_id=uuid.uuid4(),
        golden_set_id=uuid.uuid4(),
        pipeline_config=config,
        approval_mode="auto",
    )
    await workflow.build_optimization_graph().ainvoke(state)
    return evaluated, deployed


async def test_mid_score_pipeline_stops_at_the_round_limit(monkeypatch):
    evaluated, deployed = await _run(
        monkeypatch, config={"top_k": 5}, diagnosis=[], eligible_after=None
    )
    assert len(evaluated) == 1 + MAX_IMPROVEMENT_ROUNDS
    assert deployed == []


async def test_drift_after_deploy_is_bounded_too(monkeypatch):
    evaluated, _ = await _run(monkeypatch, config={"top_k": 5}, diagnosis=[], eligible_after=0)
    assert len(evaluated) == 1 + MAX_IMPROVEMENT_ROUNDS


async def test_improved_variant_is_still_deployed(monkeypatch):
    _, deployed = await _run(monkeypatch, config={"top_k": 5}, diagnosis=[], eligible_after=1)
    assert deployed[0] == {"top_k": 7}


@pytest.mark.parametrize("diagnosis", [[], ["increase_top_k_or_chunk_overlap"]])
async def test_stops_when_the_config_cannot_change(monkeypatch, diagnosis):
    evaluated, _ = await _run(
        monkeypatch, config={"top_k": 20}, diagnosis=diagnosis, eligible_after=None
    )
    assert len(evaluated) == 1
