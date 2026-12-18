import { request } from "./api";

export type Stage = {
  index: number; title: string; start: number; end: number; skill: string;
  objective: string; action: string; pillar: string; note: string | null; unlocked: boolean;
};
export type Journey = {
  id: number; title: string; program_id: number | null; persona_id: number | null;
  started_on: string; day: number; window_complete: boolean; milestones_completed: number;
  stages: Stage[]; practice: { pillar: string; completed: number; minutes: number }[];
};
export type JourneyState = { journey: Journey | null; persona_matches: boolean; persona: string | null };
export type Program = { id: number; title: string; description: string; creator: string; persona: string; objectives: string[]; status: "pending" | "approved" | "rejected" };
export const journeyApi = {
  current: () => request<JourneyState>("/journey/"),
  start: (replace = false, programId?: number) => request<Journey>("/journey/start/", { method: "POST", body: { replace, ...(programId === undefined ? {} : { program_id: programId }) } }),
  outcome: (journeyId: number, index: number, note: string) => request<Journey>(`/journey/${journeyId}/outcomes/${index}/`, { method: "PUT", body: { note } }),
  removeOutcome: (journeyId: number, index: number) => request<Journey>(`/journey/${journeyId}/outcomes/${index}/`, { method: "DELETE" }),
  programs: () => request<{ programs: Program[]; mine: Program[] }>("/journey/programs/"),
  submit: (title: string, description: string, objectives: string[]) => request<Program>("/journey/programs/", { method: "POST", body: { title, description, objectives } }),
};
