import { createContext, useContext, type ReactNode } from "react";

import { useFetch } from "./hooks";
import type { Meta } from "./types";

const MetaContext = createContext<Meta | null>(null);

/** Dropdowns ke liye ek baar: personas, badges, tiers, bhashaayein... */
export function MetaProvider({ children }: { children: ReactNode }) {
  const { data } = useFetch<Meta>("/admin/meta/");
  return <MetaContext.Provider value={data}>{children}</MetaContext.Provider>;
}

export function useMeta(): Meta | null {
  return useContext(MetaContext);
}

export const LANG_LABEL: Record<string, string> = { hinglish: "Hinglish", hi: "Hindi", en: "English" };
export const TIER_LABEL = ["Bronze", "Silver", "Gold", "Platinum", "Diamond", "Legend League"];
export const TRACK_LABEL: Record<string, string> = {
  student: "College students",
  aspirant: "Exam aspirants",
  professional: "Working professionals",
  fitness: "Fitness",
  "": "General",
};

/** Notification tap karne par app ka kaunsa screen khule (mobile/src/app ke routes). */
export const APP_SCREENS = [
  { value: "/", label: "Home feed" },
  { value: "/today", label: "Today's plan" },
  { value: "/league", label: "League" },
  { value: "/arena", label: "Arena" },
  { value: "/profile", label: "Report card (profile)" },
  { value: "/notifications", label: "Notifications inbox" },
  { value: "/challenges", label: "21-day challenges" },
  { value: "/duels", label: "Duels" },
  { value: "/squad", label: "Squad" },
  { value: "/season", label: "This month's season" },
  { value: "/focus", label: "Focus timer" },
  { value: "/coach", label: "AI coach" },
  { value: "/journey", label: "90-day journey" },
  { value: "/programs", label: "Creator programs" },
  { value: "/mission", label: "Mission" },
  { value: "/wrapped", label: "Monthly wrap" },
  { value: "/invite", label: "Invite a friend" },
];

export const CATEGORY_LABEL: Record<string, string> = {
  daily: "Daily plan",
  tasks: "Task reminders",
  streak: "Streak",
  league: "League",
  duels: "Duels",
  chat: "Chat",
  social: "Feed",
  squad: "Squad",
  challenges: "Challenges",
  goals: "Goals",
  rewards: "Badges and levels",
  announcements: "Announcements",
};

export const SKIP_REASON: Record<string, string> = {
  no_device: "No registered phone",
  muted: "User turned this category off",
  quiet: "Sleep hours (inbox only)",
  off: "Inbox only",
  disabled: "Push turned off on the server",
  grouped: "Sent as part of a grouped reminder",
};
