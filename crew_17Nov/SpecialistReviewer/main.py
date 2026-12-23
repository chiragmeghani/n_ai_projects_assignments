"""Configure and Run a Specialist Reviewer.

A release board assigns one specialist to review a change. Complete only:
1. build_specialist
2. build_review_task
3. run_specialist

Agent/task factories, typed ReviewDecision validation, failure types, constants,
and a Groq-compatible runner are supplied. Pytest injects deterministic
factories and a fake runner, so it makes no provider or network call.

Required behavior:
- Build the specialist with exactly the config role, goal, and a copied private
  context dictionary.
- Build a task assigned to that specialist with the supplied description,
  EXPECTED_OUTPUT text, and ReviewDecision output schema.
- Run exactly one configured task.
- Validate runner output through ReviewDecision.model_validate.
- Accept only declared Decision values. REQUEST_CHANGES requires at least one
  nonblank correction; other decisions must return no corrections.
- Replace any model-provided specialist_id with the code-owned config ID.
- Return ReviewFailure(config.id, "malformed_output") for malformed output.

Not required: a full crew, specialist prompt writing, Pydantic implementation,
real model calls during evaluation, or deployment.
"""

from __future__ import annotations

from utils.models import (
    EXPECTED_OUTPUT,
    Factories,
    ReviewDecision,
    ReviewFailure,
    ReviewInput,
    SpecialistConfig,
)


def build_specialist(config: SpecialistConfig, agent_factory):
    # TODO 1: Call agent_factory with exactly config.role, config.goal, and a
    # copied private_context dictionary so the factory cannot mutate config.
    return agent_factory(
        role=config.role,
        goal=config.goal,
        context=config.private_context.copy(),
    )


def build_review_task(review_input: ReviewInput, specialist, task_factory):
    # TODO 2: Use task_factory to bind review_input.description,
    # EXPECTED_OUTPUT, ReviewDecision as the output schema, and the supplied
    # specialist as the assigned agent.
    description = f"Review release {review_input.release_id}: {review_input.change_summary}"
    return task_factory(
        description=description,
        expected_output=EXPECTED_OUTPUT,
        output_schema=ReviewDecision,
        agent=specialist,
    )


def run_specialist(
    config: SpecialistConfig,
    review_input: ReviewInput,
    factories: Factories,
    runner,
) -> ReviewDecision | ReviewFailure:
    # TODO 3: Build one specialist and one task, execute runner exactly once,
    # and validate through ReviewDecision.model_validate. Enforce declared
    # decisions and correction rules, overwrite any model specialist_id with
    # config.id, and normalize malformed output to the documented ReviewFailure.
    try:
        # Build specialist and task
        specialist = build_specialist(config, factories.agent_factory)
        task = build_review_task(review_input, specialist, factories.task_factory)

        # Execute the task through the runner
        raw_output = runner(task)

        # Validate the raw output
        decision = ReviewDecision.model_validate(raw_output)

        # Replace specialist_id with the trusted config.id
        decision.specialist_id = config.id

        return decision
    except (ValueError, TypeError, KeyError) as e:
        # Catch validation errors and return a malformed output failure
        return ReviewFailure(config.id, "malformed_output")
