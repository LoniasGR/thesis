import uuid
from contextlib import asynccontextmanager
from typing import Annotated

from db import SessionDep, create_db_and_tables
from evaluation import (
    EvaluatorResponse,
    addEvaluation,
    generateEvaluatorSample,
    getEvaluationPresentationById,
    getUsersAnsweredEvaluations,
    getUsersUnansweredEvaluations,
)
from fastapi import Cookie, FastAPI, Path, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mappings import proposal
from models import AnonymousEvaluator, Evaluation, SingleEvaluation
from pydantic import ValidationError


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)

origins = [
    "http://localhost:3000",
    "http://localhost:8080",
    "thesis.lavdelas.me",
    "https://thesis.lavdelas.me",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.frontend("/", directory="frontend")


@app.get("/api")
def read_root(
    response: Response,
    session: SessionDep,
    user_id: Annotated[str | None, Cookie()] = None,
):
    if user_id is None:
        user = AnonymousEvaluator()
        session.add(user)
        session.flush()
        assignments = generateEvaluatorSample(user.public_token, session)
        session.commit()
        response.set_cookie(key="user_id", value=str(user.public_token))
        return {
            "finished": False,
            "unanswered": [str(presentation.id) for presentation, _ in assignments],
        }
    # Here we need to check if the pool of dialogues is finished or they have more to
    # evaluate
    try:
        unanswered = getUsersUnansweredEvaluations(uuid.UUID(user_id), session)
        return {
            "finished": not len(unanswered) > 0,
            "unanswered": [str(presentation.id) for presentation, _, _ in unanswered],
        }
    except Exception as e:
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )


@app.get("/api/answered")
def get_already_answered(
    session: SessionDep, user_id: Annotated[str | None, Cookie()] = None
):
    if user_id is None:
        raise ValueError("No user_id cookie found")
    answered = getUsersAnsweredEvaluations(uuid.UUID(user_id), session)
    return {
        "answered": [
            {
                "presentation_id": str(presentation.id),
                "dialogue_id": dialogue.uuid,
                "dialogue": dialogue.dialogue,
                "evaluation_id": str(evaluation.id) if evaluation else None,
                "evaluation_choice": evaluation.choice if evaluation else None,
                "goal": dialogue.goal,
                "suggestions": [
                    {
                        "type": field.removesuffix("_suggestion"),
                        "intent": getattr(dialogue, field),
                        "text": proposal(getattr(dialogue, field)),
                    }
                    for field in presentation.display_order
                ],
            }
            for presentation, evaluation, dialogue in answered
        ]
    }


@app.get("/api/{presentation_id}", response_model=SingleEvaluation)
def get_presentation(
    presentation_id: Annotated[uuid.UUID, Path(title="Presentation ID")],
    session: SessionDep,
    user_id: Annotated[str | None, Cookie()] = None,
):
    if user_id is None:
        raise ValueError("No user_id cookie found")

    evaluation_presentation = getEvaluationPresentationById(presentation_id, session)
    if evaluation_presentation is None:
        raise ValueError("No evaluation presentation found for the supplied ID")
    presentation, dialogue = evaluation_presentation
    return {
        "presentation_id": str(presentation.id),
        "dialogue_id": dialogue.uuid,
        "dialogue": dialogue.dialogue,
        "goal": dialogue.goal,
        "suggestions": [
            {
                "type": field.removesuffix("_suggestion"),
                "intent": getattr(dialogue, field),
                "text": proposal(getattr(dialogue, field)),
            }
            for field in presentation.display_order
        ],
    }


@app.post("/api/{presentation_id}")
def evaluate(
    presentation_id: Annotated[uuid.UUID, Path(title="Presentation ID")],
    evaluation: EvaluatorResponse,
    session: SessionDep,
    user_id: Annotated[str | None, Cookie()] = None,
):
    if user_id is None:
        raise ValueError("No user_id cookie found")
    # Here you would handle the evaluation submission logic
    evaluation_presentation = getEvaluationPresentationById(presentation_id, session)
    if evaluation_presentation is None:
        raise ValueError("No evaluation presentation found for the supplied ID")
    try:
        result = Evaluation.model_validate(
            {
                "presentation_id": evaluation_presentation[0].id,
                "choice": evaluation.choice,
                "choice_reason": evaluation.choice_reason,
                "relevance_score": evaluation.relevance_score,
                "no_good_option": (
                    evaluation.no_good_option
                    if evaluation.no_good_option is not None
                    else False
                ),
            }
        )
        addEvaluation(result, session)
        return {"status": "success"}
    except ValidationError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
