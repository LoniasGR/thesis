import type { EvaluationsList, EvaluationSubmit, SingleEvaluation } from '#/types/evaluations';
import { API_HOST } from "#/utils/constants";
import axios from "axios";

const instance = axios.create({
    baseURL: API_HOST,
    withCredentials: true,
})

export async function getEvaluations() {
    const response = await instance.get<EvaluationsList>("/");
    if (response.status === 500) {
        throw new Error(`Failed to fetch evaluation data for: ${response.status} - ${response.statusText}`);
    }
    return response.data;
}

export async function getEvaluationData(evaluationId: string) {
    const response = await instance.get<SingleEvaluation>(`/${evaluationId}`)
    if (response.status == 200) {
        return response.data;
    }
    if (response.status === 500) {
        throw new Error(`Failed to fetch evaluation data for: ${response.status} - ${response.statusText}`);
    }
}

export async function submitEvaluation(evaluationId: string, data: EvaluationSubmit) {
    console.log(`Submitting evaluation for: ${evaluationId}, Data: ${JSON.stringify(data)}`)
    const response = await instance.post(`/${evaluationId}`, data)
    if (response.status == 200) {
        return response.data;
    }
    if (response.status !== 200) {
        throw new Error(`Failed to submit evaluation for: ${response.status} - ${response.statusText}`);
    }
}