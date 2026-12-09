export type QuestionType = "rating" | "yesno" | "text";

export interface Question {
  id: string;
  type: QuestionType;
  text: string;
  required: boolean;
  max_length?: number;
  /** Wording for each point of a 1-5 rating, e.g. {"1": "Poor", ..., "5": "Excellent"}. */
  labels?: Record<string, string>;
}

export interface QuestionsResponse {
  questions: Question[];
}

export interface RatingSummary {
  id: string;
  text: string;
  average: number | null;
  distribution: Record<string, number>;
}

export interface ResponseRow {
  id: number;
  submitted_at: string;
  anonymous: 0 | 1;
  name: string | null;
  email: string | null;
  q1_experience: number;
  q2_talks: number;
  q3_return: number;
  q4_venue: number;
  q5_sponsors: 0 | 1;
  q6_comments: string | null;
}

export interface AdminSummary {
  total: number;
  anonymous: number;
  named: number;
  sponsors: { yes: number; no: number };
  ratings: RatingSummary[];
  responses: ResponseRow[];
}
