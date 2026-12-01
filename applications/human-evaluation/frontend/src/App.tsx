import { getEvaluationData, getEvaluations, submitEvaluation } from '#/api/evaluation'
import { Bubble, BubbleContent } from '#/components/ui/bubble'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '#/components/ui/card'
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from '#/components/ui/empty'
import { Message, MessageContent } from '#/components/ui/message'
import { MessageScrollerProvider } from '#/components/ui/message-scroller'
import { Questionnaire, QuestionnaireActions, QuestionnaireChoice, QuestionnaireChoices, QuestionnaireDescription, QuestionnaireError, QuestionnaireItem, QuestionnaireSubmit, QuestionnaireTitle } from '#/components/ui/questionnaire'
import type { EvaluationSubmit, SingleEvaluation } from '#/types/evaluations'
import { QueryClient, QueryClientProvider, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef } from 'react'
import { Toaster, toast } from "@/components/ui/toast"
import { AxiosError } from 'axios'

function EvaluationFinished() {
  return (
    <Empty className="h-full">
      <EmptyHeader>
        <EmptyTitle>Έχετε απαντήσει σε όλες τις συστάσεις</EmptyTitle>
        <EmptyDescription>
          Σας ευχαριστούμε για την συμμετοχή σας.
        </EmptyDescription>
      </EmptyHeader>
    </Empty>
  )
}

function EvaluationInProgress({ evaluation }: { evaluation: SingleEvaluation }) {
  const queryClient = useQueryClient();
  const formRef = useRef<HTMLFormElement>(null);
  const mutation = useMutation({
    mutationFn: (data: EvaluationSubmit) => submitEvaluation(evaluation.presentation_id, data),
    onSuccess: () => {
      window.scrollTo(0, 0);
      formRef.current?.reset();
      queryClient.invalidateQueries({ queryKey: ["evaluations"] });
    },
    onError: (error) => {
      toast.add({
        title: "Failed to submit evaluation",
        description: error instanceof Error ? error.message : String(error),
        type: "error",
      });
    }
  });

  const handleSubmit = async (event: React.SubmitEvent<HTMLFormElement>) => {
    event.preventDefault()
    const answers = new FormData(event.currentTarget)
    const evaluationSubmit: EvaluationSubmit = {
      choice: answers.get("suggestions")?.toString() !== "no_good_option" ? `${answers.get("suggestions")?.toString()}_suggestion` : null,
      choice_reason: null,
      relevance_score: null,
      no_good_option: answers.get("suggestions")?.toString() === "no_good_option"
    }
    mutation.mutate(evaluationSubmit);
  }

  const evaluation_items = [{
    name: "suggestions",
    prompt: "Επιλέξτε την πιο ταιριαστή πρόταση της ψηφιακής βοηθού",
    description: "Παρακαλώ επιλέξτε την πρόταση του chatbot που θεωρείτε ότι θα σας έκανε να συνεχίσετε την συνομιλία.",
    required: true,
    choices: evaluation.suggestions.map(suggestion => ({
      description: suggestion.text,
      value: suggestion.type
    })).concat([{
      description: "Καμία δεν θα με έκανε να συνεχίσω / Δεν υπάρχει καλή πρόταση",
      value: "no_good_option"
    }])
  }]
  return (
    <>
      {evaluation.dialogue.split('\n').map((line, index) => {
        const message = { id: index, role: line.split(': ')[0].trim() === "user" ? "user" : "assistant", content: line.split(': ')[1] }
        return (
          <Message
            className={message.id > 0 ? "mt-4" : ""}
            key={message.id}
            align={message.role === "user" ? "end" : "start"}
          >
            <MessageContent>
              <Bubble variant={message.role === "user" ? "default" : "muted"}>
                <BubbleContent>{message.content}</BubbleContent>
              </Bubble>
            </MessageContent>
          </Message>
        )
      })}
      <Card className="mb-3">
        <CardContent>
          <Questionnaire
            ref={formRef}
            className="mx-auto max-w-md"
            shortcuts="letters"
            items={evaluation_items}
            onSubmit={handleSubmit}
          >
            {evaluation_items.map((question) => (
              <QuestionnaireItem
                key={question.name}
                name={question.name}
                required={question.required}
              >
                <QuestionnaireTitle>{question.prompt}</QuestionnaireTitle>
                <QuestionnaireDescription>
                  {question.description}
                </QuestionnaireDescription>
                <QuestionnaireChoices>
                  {question.choices.map((choice) => (
                    <QuestionnaireChoice key={choice.value} value={choice.value}>
                      {"description" in choice ? (
                        <span className={`text-muted-foreground ${choice.value === "no_good_option" ? "italic" : ""}`}>
                          {choice.description}
                        </span>
                      ) : null}
                    </QuestionnaireChoice>
                  ))}
                </QuestionnaireChoices>
                <QuestionnaireError />
              </QuestionnaireItem>
            ))}
            <QuestionnaireActions>
              <QuestionnaireSubmit>
                Υποβολή
              </QuestionnaireSubmit>
            </QuestionnaireActions>
          </Questionnaire >
        </CardContent>
      </Card>
    </>
  );
}

function Main() {
  const { data: evaluations, error: evaluationsError } = useQuery({ queryKey: ["evaluations"], queryFn: getEvaluations });
  if (evaluationsError) {
    let description = evaluationsError instanceof Error ? evaluationsError.message : String(evaluationsError);
    if (evaluationsError instanceof AxiosError) {
       console.error(evaluationsError.response);
      description = evaluationsError.response?.data.message;
    }
    toast.add({
      title: "Error loading evaluations",
      description: description,
      type: "error",
    });
  }
  const finished = evaluations?.finished;
  const { data: evaluation } = useQuery({ queryKey: ["evaluations", evaluations?.unanswered[0]], queryFn: () => getEvaluationData(evaluations!.unanswered[0]), enabled: !!evaluations && !finished })
  return (
    <>
      <MessageScrollerProvider autoScroll>
        <Card className="mx-auto w-full max-w-3xl my-5">
          <CardHeader className="border-b">
            <CardTitle>Αξιολόγηση προτάσεων διαλόγου</CardTitle>
            <CardDescription>
              Παρακαλώ επιλέξτε την πρόταση που θα σας έκανε να θέλετε να συνεχίσετε την συζήτηση.
            </CardDescription>
          </CardHeader>
          <CardContent className="min-h-0 flex-1 overflow-hidden px-4">
            {
              finished ?
                <EvaluationFinished />
                : evaluation && <EvaluationInProgress evaluation={evaluation} />
            }
          </CardContent>
        </Card >
      </MessageScrollerProvider>

    </>
  )
}

export function App() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        refetchOnWindowFocus: false,
      },
    },
  })
  return (
    <QueryClientProvider client={queryClient}>
      <Main />
      <Toaster />
    </QueryClientProvider >
  )
}