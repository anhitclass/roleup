import Constants from "expo-constants";
import { Platform } from "react-native";

import { currentLang, translate } from "../i18n";
import { getItem, removeItem, setItem } from "./storage";
import type {
  Badge,
  Challenge,
  ChallengeDetail,
  ChatMessage,
  ChatStatus,
  CoachMsg,
  CoachThread,
  CompleteResult,
  Conversation,
  Detail,
  Duel,
  DuelsResponse,
  FeedPage,
  FeedPost,
  FocusFinish,
  FocusSessionInfo,
  FocusSummary,
  LeagueResponse,
  Mission,
  NotificationPage,
  NotificationPrefs,
  OnboardingPayload,
  Org,
  OrgBoard,
  Persona,
  PersonaBoard,
  Plan,
  Profile,
  ProfilePatch,
  Referral,
  SeasonResponse,
  Squad,
  SquadBoardRow,
  Tokens,
  UndoResult,
  WeekStats,
  Wrapped,
} from "./types";

// Backend ka port. Doosra port chahiye toh mobile/.env me EXPO_PUBLIC_API_PORT likho
// aur backend ko bhi usi port par chalao: python manage.py runserver 0.0.0.0:<port>
const API_PORT = process.env.EXPO_PUBLIC_API_PORT?.trim() || "8001";

function resolveApiUrl(): string {
  // Asli app (EAS build aur EAS update): server ka address app.json ke "extra.apiUrl" se aata hai.
  // mobile/.env EAS build tak nahi pahunchti (.gitignore me hai), isliye production address yahi rakha hai.
  const production = Constants.expoConfig?.extra?.apiUrl;
  if (!__DEV__ && typeof production === "string" && production.trim()) return production.trim().replace(/\/+$/, "");
  // Expo Go / development: mobile/.env ka EXPO_PUBLIC_API_URL, ya apne aap computer ka IP.
  const fromEnv = process.env.EXPO_PUBLIC_API_URL;
  if (fromEnv) return fromEnv.replace(/\/+$/, "");
  // Expo Go me hostUri jaisa "192.168.1.5:8081" hota hai: wahi computer backend bhi chala raha hai.
  const hostUri = Constants.expoConfig?.hostUri;
  if (hostUri) return `http://${hostUri.split(":")[0]}:${API_PORT}`;
  return Platform.OS === "android" ? `http://10.0.2.2:${API_PORT}` : `http://localhost:${API_PORT}`;
}

export const API_URL = resolveApiUrl();
const TOKEN_KEY = "roleup.tokens";

let tokens: Tokens | null = null;
let onUnauthorized: (() => void) | null = null;
let refreshing: Promise<boolean> | null = null;

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(status: number, message: string, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function messageOf(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return translate("genericError");
}

export function setUnauthorizedHandler(handler: () => void) {
  onUnauthorized = handler;
}

export async function loadTokens(): Promise<boolean> {
  try {
    const raw = await getItem(TOKEN_KEY);
    tokens = raw ? (JSON.parse(raw) as Tokens) : null;
  } catch {
    tokens = null;
  }
  return tokens !== null;
}

export async function saveTokens(next: Tokens): Promise<void> {
  tokens = next;
  await setItem(TOKEN_KEY, JSON.stringify(next));
}

export async function clearTokens(): Promise<void> {
  tokens = null;
  await removeItem(TOKEN_KEY);
}

function extractMessage(data: unknown): string {
  if (data && typeof data === "object") {
    const record = data as Record<string, unknown>;
    if (typeof record.detail === "string") return record.detail;
    for (const value of Object.values(record)) {
      if (typeof value === "string") return value;
      if (Array.isArray(value) && typeof value[0] === "string") return value[0];
    }
  }
  return translate("genericError");
}

async function refreshAccess(): Promise<boolean> {
  if (!tokens?.refresh) return false;
  try {
    const response = await fetch(`${API_URL}/api/auth/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ refresh: tokens.refresh }),
    });
    if (!response.ok) return false;
    const data = (await response.json()) as Partial<Tokens>;
    if (!data.access) return false;
    await saveTokens({ access: data.access, refresh: data.refresh ?? tokens.refresh });
    return true;
  } catch {
    return false;
  }
}

type RequestOptions = { method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE"; body?: unknown; auth?: boolean };

export async function request<T>(path: string, { method = "GET", body, auth = true }: RequestOptions = {}): Promise<T> {
  const send = () =>
    fetch(`${API_URL}/api${path}`, {
      method,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        "X-App-Language": currentLang(),
        ...(auth && tokens ? { Authorization: `Bearer ${tokens.access}` } : {}),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });

  let response: Response;
  try {
    response = await send();
  } catch {
    throw new ApiError(0, translate("connectError", { url: API_URL }));
  }

  if (response.status === 401 && auth && tokens?.refresh) {
    refreshing ??= refreshAccess().finally(() => {
      refreshing = null;
    });
    if (await refreshing) {
      response = await send();
    } else {
      await clearTokens();
      onUnauthorized?.();
      throw new ApiError(401, translate("sessionExpired"));
    }
  }

  if (response.status === 204) return undefined as T;
  let data: unknown = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const code = data && typeof data === "object" ? (data as { code?: string }).code : undefined;
    throw new ApiError(response.status, extractMessage(data), code);
  }
  return data as T;
}

export type ReportBody = {
  kind: "coach" | "task";
  reason: "harmful" | "wrong";
  plan_id?: number;
  task_id?: number;
};

/** Backend par bane Privacy Policy, Terms aur account delete ke pages. */
export function legalUrl(path: "/privacy/" | "/terms/" | "/delete-account/", lang: string | null): string {
  return `${API_URL}${path}?lang=${lang === "hi" ? "hi" : "en"}`;
}

export const api = {
  register: (username: string, password: string, email: string, dateOfBirth: string, referralCode: string) =>
    request<Tokens>("/auth/register/", {
      method: "POST",
      body: { username, password, email, age_confirmed: true, date_of_birth: dateOfBirth, referral_code: referralCode },
      auth: false,
    }),
  login: (username: string, password: string) =>
    request<Tokens>("/auth/login/", { method: "POST", body: { username, password }, auth: false }),
  me: () => request<Profile>("/me/"),
  updateMe: (patch: ProfilePatch) => request<Profile>("/me/", { method: "PATCH", body: patch }),
  deleteMe: () => request<void>("/me/", { method: "DELETE" }),
  personas: () => request<Persona[]>("/personas/", { auth: false }),
  onboarding: (payload: OnboardingPayload) => request<Profile>("/onboarding/", { method: "POST", body: payload }),
  todayPlan: () => request<Plan>("/plans/today/"),
  regeneratePlan: () => request<Plan>("/plans/today/regenerate/", { method: "POST" }),
  completeTask: (id: number) => request<CompleteResult>(`/tasks/${id}/complete/`, { method: "POST" }),
  undoTask: (id: number) => request<UndoResult>(`/tasks/${id}/undo/`, { method: "POST" }),
  league: () => request<LeagueResponse>("/league/current/"),
  personaBoard: (slug: string) => request<PersonaBoard>(`/leaderboard/persona/${slug}/`),
  badges: () => request<Badge[]>("/badges/"),
  weekStats: () => request<WeekStats>("/stats/week/"),
  report: (body: ReportBody) => request<{ detail: string }>("/reports/", { method: "POST", body }),
  feed: (before?: number) => request<FeedPage>(`/feed/${before ? `?before=${before}` : ""}`),
  createPost: (text: string, tag: string) => request<FeedPost>("/feed/", { method: "POST", body: { text, tag } }),
  cheer: (id: number) => request<{ cheers: number; cheered: boolean }>(`/feed/${id}/cheer/`, { method: "POST" }),
  deletePost: (id: number) => request<void>(`/feed/${id}/`, { method: "DELETE" }),
  reportPost: (id: number, reason: "harmful" | "spam") =>
    request<{ detail: string }>(`/feed/${id}/report/`, { method: "POST", body: { reason } }),
  block: (username: string) =>
    request<{ detail: string }>(`/users/${encodeURIComponent(username)}/block/`, { method: "POST" }),
  chatStatus: () => request<ChatStatus>("/chat/status/"),
  conversations: () => request<Conversation[]>("/chat/conversations/"),
  startChat: (username: string) => request<Conversation>("/chat/conversations/", { method: "POST", body: { username } }),
  messages: (id: number, after?: number) =>
    request<ChatMessage[]>(`/chat/conversations/${id}/messages/${after ? `?after=${after}` : ""}`),
  sendMessage: (id: number, text: string) =>
    request<ChatMessage>(`/chat/conversations/${id}/messages/`, { method: "POST", body: { text } }),
  focus: () => request<FocusSummary>("/focus/"),
  focusStart: (minutes: number) => request<FocusSessionInfo>("/focus/start/", { method: "POST", body: { minutes } }),
  focusFinish: (id: number, gaveUp: boolean) =>
    request<FocusFinish>(`/focus/${id}/finish/`, { method: "POST", body: { gave_up: gaveUp } }),
  duels: () => request<DuelsResponse>("/duels/"),
  createDuel: (username: string) => request<Detail & { duel: Duel }>("/duels/", { method: "POST", body: { username } }),
  duelAction: (id: number, action: "accept" | "decline" | "cancel") =>
    request<Detail>(`/duels/${id}/${action}/`, { method: "POST" }),
  squad: () => request<{ squad: Squad | null }>("/squad/"),
  createSquad: (name: string) => request<{ squad: Squad }>("/squad/", { method: "POST", body: { name } }),
  joinSquad: (code: string) => request<Detail & { squad: Squad }>("/squad/join/", { method: "POST", body: { code } }),
  leaveSquad: () => request<Detail>("/squad/leave/", { method: "POST" }),
  squadBoard: () => request<SquadBoardRow[]>("/squad/leaderboard/"),
  season: () => request<SeasonResponse>("/season/"),
  challenges: () => request<Challenge[]>("/challenges/"),
  challenge: (slug: string) => request<ChallengeDetail>(`/challenges/${slug}/`),
  joinChallenge: (slug: string) => request<Detail>(`/challenges/${slug}/join/`, { method: "POST" }),
  checkIn: (slug: string) =>
    request<Detail & { check_ins: number; completed: boolean }>(`/challenges/${slug}/checkin/`, { method: "POST" }),
  orgs: (query: string) => request<Org[]>(`/orgs/?q=${encodeURIComponent(query)}`),
  joinOrg: (name: string, kind: string, city: string) =>
    request<Detail>("/orgs/join/", { method: "POST", body: { name, kind, city } }),
  leaveOrg: () => request<Detail>("/orgs/leave/", { method: "POST" }),
  orgBoard: () => request<OrgBoard>("/orgs/leaderboard/"),
  mission: () => request<{ mission: Mission | null }>("/mission/"),
  saveMission: (title: string, targetDate: string) =>
    request<{ mission: Mission }>("/mission/", { method: "PUT", body: { title, target_date: targetDate } }),
  deleteMission: () => request<{ mission: null }>("/mission/", { method: "DELETE" }),
  referral: () => request<Referral>("/referral/"),
  wrapped: () => request<Wrapped>("/wrapped/"),
  coach: () => request<CoachThread>("/coach/"),
  reportCoach: (id: number) => request<Detail>(`/coach/${id}/report/`, { method: "POST" }),
  askCoach: (text: string) => request<{ question: CoachMsg; answer: CoachMsg }>("/coach/", { method: "POST", body: { text } }),
  notifications: (before?: number) => request<NotificationPage>(`/notifications/${before ? `?before=${before}` : ""}`),
  unreadCount: () => request<{ unread: number }>("/notifications/unread/"),
  markRead: (ids?: number[]) => request<{ unread: number }>("/notifications/read/", { method: "POST", body: ids ? { ids } : {} }),
  notificationPrefs: () => request<NotificationPrefs>("/notifications/preferences/"),
  saveNotificationPrefs: (body: { categories?: Record<string, boolean>; quiet_hours?: boolean }) =>
    request<NotificationPrefs>("/notifications/preferences/", { method: "PUT", body }),
  registerDevice: (body: { token: string; platform: string; app_version: string }) =>
    request<{ id: number }>("/notifications/devices/", { method: "POST", body }),
  unregisterDevice: (token: string) => request<void>("/notifications/devices/", { method: "DELETE", body: { token } }),
  testPush: () => request<{ sent: boolean; detail: string }>("/notifications/test/", { method: "POST" }),
  reportMessage: (id: number, reason: "harmful" | "spam") =>
    request<{ detail: string }>(`/chat/messages/${id}/report/`, { method: "POST", body: { reason } }),
};
