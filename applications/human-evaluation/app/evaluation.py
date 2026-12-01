import random
from collections.abc import Sequence
from enum import Enum
from uuid import UUID

from models import (
    AnonymousEvaluator,
    Evaluation,
    EvaluationPresentation,
    SampledDialogue,
)
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlmodel import Session, select

SUGGESTION_FIELDS = (
    "random_suggestion",
    "smart_suggestion",
    "popularity_suggestion",
    "llm_suggestion",
)


class SuggestionTypes(Enum):
    RANDOM = "random_suggestion"
    SMART = "smart_suggestion"
    POPULARITY = "popularity_suggestion"
    LLM = "llm_suggestion"


class EvaluatorResponse(BaseModel):
    choice: SuggestionTypes | None = Field(description="The chosen suggestion")
    choice_reason: str | None = Field(
        default=None, description="The reason for the chosen suggestion"
    )
    relevance_score: int | None = Field(
        default=None, description="The relevance score of the suggestion"
    )
    no_good_option: bool | None = Field(
        default=None, description="Indicates if no good option was available"
    )


def generateEvaluatorSample(
    user_id: UUID, session: Session, sample_size: int = 10
) -> list[tuple[EvaluationPresentation, SampledDialogue]]:
    if sample_size < 0:
        raise ValueError("sample_size must be non-negative")

    user = session.exec(
        select(AnonymousEvaluator).where(AnonymousEvaluator.public_token == user_id)
    ).one_or_none()
    if user is None:
        raise ValueError("No evaluator found for the supplied public token")

    dialogues = session.exec(
        select(SampledDialogue).order_by(func.random()).limit(sample_size)
    ).all()

    assignments = []
    for dialogue in dialogues:
        display_order = [
            field for field in SUGGESTION_FIELDS if getattr(dialogue, field) is not None
        ]
        random.shuffle(display_order)
        presentation = EvaluationPresentation(
            evaluator_id=user.id,
            dialogue_id=dialogue.uuid,
            display_order=display_order,
        )
        session.add(presentation)
        assignments.append((presentation, dialogue))

    session.flush()
    return assignments


def getAllUserEvaluations(
    user_id: UUID, session: Session
) -> Sequence[tuple[EvaluationPresentation, Evaluation, SampledDialogue]]:
    user = session.exec(
        select(AnonymousEvaluator).where(AnonymousEvaluator.public_token == user_id)
    ).one_or_none()
    if user is None:
        raise ValueError("No evaluator found for the supplied public token")

    return session.exec(
        select(EvaluationPresentation, Evaluation, SampledDialogue)
        .join(
            SampledDialogue,
        )
        .join(
            Evaluation,
            isouter=True,
        )
        .where(
            EvaluationPresentation.evaluator_id == user.id,
        )
    ).all()


def getUsersUnansweredEvaluations(
    user_id: UUID, session: Session
) -> Sequence[tuple[EvaluationPresentation, Evaluation, SampledDialogue]]:

    all_evaluations = getAllUserEvaluations(user_id, session)

    unanswered = [
        (presentation, evaluation, dialogue)
        for presentation, evaluation, dialogue in all_evaluations
        if evaluation is None
    ]

    return unanswered


def getUsersAnsweredEvaluations(
    user_id: UUID, session: Session
) -> Sequence[tuple[EvaluationPresentation, Evaluation, SampledDialogue]]:
    all_evaluations = getAllUserEvaluations(user_id, session)
    return [
        (presentation, evaluation, dialogue)
        for presentation, evaluation, dialogue in all_evaluations
        if evaluation is not None
    ]


def getEvaluationPresentationById(
    presentation_id: UUID, session: Session
) -> tuple[EvaluationPresentation, SampledDialogue] | None:
    return session.exec(
        select(EvaluationPresentation, SampledDialogue)
        .join(SampledDialogue)
        .where(EvaluationPresentation.id == presentation_id)
    ).one_or_none()


def addEvaluation(evaluation: Evaluation, session: Session) -> Evaluation:
    session.add(evaluation)
    session.commit()
    return evaluation
