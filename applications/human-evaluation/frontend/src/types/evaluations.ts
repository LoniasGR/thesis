export type EvaluationsList = {
    finished: boolean;
    unanswered: Array<string>;
}

export type Suggestion = {
    type: string;
    intents: string;
    text: string;
}

export type SingleEvaluation = {
    presentation_id: string;
    dialogue_id: string;
    dialogue: string;
    goal: string;
    suggestions: Array<Suggestion>;
}

export type Evaluation = {
    uuid: string;
    dialogue: string;
    goal: string;
    suggestions: Array<Suggestion>;
    choice: string;
    choice_reason: string;
    choice_strategy: string;
    choice_suggestion: string;
}

export type EvaluationSubmit = {
    choice: string | null;
    choice_reason: string | null;
    relevance_score: number | null;
    no_good_option: boolean | null;
}