export type Pillar = "body" | "mind" | "skill" | "discipline";
export type Language = "hinglish" | "hi" | "en";
export type Intensity = "easy" | "normal" | "pro";

export type Tokens = { access: string; refresh: string };

export type Level = {
  number: number;
  name: string;
  next_name: string | null;
  xp_floor: number;
  next_at: number | null;
  progress: number;
};

export type PersonaCategory = "general" | "govt";

export type PersonaMini = {
  slug: string;
  /** "govt" wale role models app me "Sarkari Naukri" section me dikhte hain */
  category?: PersonaCategory;
  name: string;
  emoji: string;
  color: string;
  coach_name: string;
  level_names: string[];
};

export type Persona = PersonaMini & {
  creator_name?: string;
  creator_bio?: string;
  tagline: string;
  description: string;
  pillar_focus: Partial<Record<Pillar, number>>;
};

export type Profile = {
  username: string;
  language: Language;
  persona: PersonaMini | null;
  occupation: string;
  busy_start: string | null;
  busy_end: string | null;
  wake_time: string;
  sleep_time: string;
  free_minutes: number;
  fitness_level: string;
  goal: string;
  health_notes: string;
  intensity: Intensity;
  onboarding_complete: boolean;
  solo_mode: boolean;
  share_achievements: boolean;
  total_xp: number;
  streak: number;
  longest_streak: number;
  streak_freezes: number;
  league_tier: number;
  league_tier_name: string;
  level: Level;
  sleep_hours: number;
  referral_code: string | null;
  organization_name: string | null;
  track: string;
  track_name: string;
};

export type OnboardingPayload = {
  language: Language;
  persona_slug: string;
  occupation: string;
  busy_start: string | null;
  busy_end: string | null;
  wake_time: string;
  sleep_time: string;
  free_minutes: number;
  fitness_level: string;
  goal: string;
  intensity: Intensity;
  health_notes: string;
};

export type ProfilePatch = Partial<
  Pick<Profile, "language" | "solo_mode" | "share_achievements" | "intensity" | "free_minutes" | "health_notes">
> & { persona_slug?: string };

export type Task = {
  id: number;
  time: string;
  title: string;
  why: string;
  pillar: Pillar;
  duration_min: number;
  points: number;
  proof: string;
  status: "pending" | "done";
  awarded_points: number;
  was_late: boolean;
  completed_at: string | null;
  opens_at: string;
  late_after: string;
};

export type Plan = {
  id: number;
  date: string;
  source: "ai" | "template";
  coach_message: string;
  persona: { slug: string; name: string; emoji: string; color: string; coach_name: string } | null;
  points_earned: number;
  daily_cap: number;
  perfect_bonus_awarded: boolean;
  bonus_points: number;
  can_regenerate: boolean;
  tasks: Task[];
};

export type Badge = {
  code: string;
  name: string;
  emoji: string;
  description: string;
  earned?: boolean;
  count?: number;
};

export type CompleteResult = {
  task_id: number;
  awarded: number;
  bonus: number;
  gained: number;
  late: boolean;
  capped: boolean;
  streak: number;
  plan_points: number;
  done_count: number;
  task_count: number;
  total_xp: number;
  level: Level;
  level_up: boolean;
  new_badges: Badge[];
  comeback?: boolean;
  message: string;
};

export type UndoResult = {
  task_id: number;
  removed: number;
  plan_points: number;
  total_xp: number;
  level: Level;
  message: string;
};

export type MemberRow = {
  rank: number;
  username: string;
  persona_emoji: string;
  persona_name: string;
  level_name: string;
  weekly_points: number;
  is_me: boolean;
  can_chat: boolean;
  persona_color: string;
};

export type LeagueInfo = {
  id: number;
  tier: number;
  tier_name: string;
  week_start: string;
  week_end: string;
  size: number;
  promote_count: number;
  demote_count: number;
  track: string;
  track_name: string;
};

export type LeagueResponse = {
  solo: boolean;
  league?: LeagueInfo | null;
  members?: MemberRow[];
  chat_unlocked?: boolean;
  last_week: { rank: number | null; result: string; points: number } | null;
};

export type PersonaBoard = {
  persona: { slug: string; name: string; emoji: string };
  members: MemberRow[];
};

export type WeekStats = {
  days: { date: string; label: string; done: number; total: number; points: number }[];
  pillars: Record<Pillar, number>;
  week_points: number;
};

export type FeedPost = {
  id: number;
  kind: "story" | "achievement";
  tag: string;
  text: string;
  emoji: string;
  style: string;
  username: string;
  persona_emoji: string;
  persona_color: string;
  persona_name: string;
  level_name: string;
  cheers: number;
  cheered: boolean;
  is_mine: boolean;
  created_at: string;
};

export type FeedPage = { posts: FeedPost[]; next_before: number | null };

export type ChatStatus = { unlocked: boolean; streak: number; xp: number; need_streak: number; need_xp: number };

export type ChatUser = {
  username: string;
  persona_emoji: string;
  persona_color: string;
  persona_name: string;
  level_name: string;
};

export type ChatMessage = { id: number; text: string; from_me: boolean; created_at: string };

export type Conversation = { id: number; other: ChatUser; last_message: ChatMessage | null; unread: number };

export type Detail = { detail: string };
export type RankedUser = ChatUser & { rank: number; points: number; is_me?: boolean };

export type FocusSessionInfo = {
  id: number;
  planned_minutes: number;
  started_at: string;
  ends_at: string;
  elapsed_seconds: number;
  status: string;
};
export type FocusSummary = {
  running: FocusSessionInfo | null;
  today_minutes: number;
  today_points: number;
  week_minutes: number;
  daily_point_cap: number;
  choices: number[];
  board: (ChatUser & { rank: number; minutes: number; is_me: boolean })[];
};
export type FocusFinish = Detail & { status: "completed" | "abandoned"; points: number };

export type Duel = {
  id: number;
  status: "pending" | "active" | "declined" | "cancelled" | "finished";
  role: "incoming" | "outgoing";
  other: ChatUser;
  my_score: number;
  their_score: number;
  start_date: string | null;
  end_date: string | null;
  days_left: number | null;
  result: "won" | "lost" | "draw" | null;
};
export type DuelsResponse = { open: Duel[]; recent: Duel[]; max_open: number };

export type SquadMemberRow = ChatUser & { today_done: number; today_total: number; week_points: number; is_me: boolean };
export type Squad = {
  id: number;
  name: string;
  code: string;
  max_members: number;
  week_points: number;
  streak: number;
  rank: number | null;
  squad_count: number;
  members: SquadMemberRow[];
};
export type SquadBoardRow = { rank: number; name: string; points: number; members: number; is_mine: boolean };

export type SeasonResponse = {
  key: string;
  label: string;
  days_left: number;
  my_points: number;
  my_rank: number | null;
  top: RankedUser[];
  hall_of_fame: { key: string; label: string; winners: RankedUser[] }[];
};

export type ChallengeMine = { check_ins: number; checked_today: boolean; completed: boolean; expired: boolean; days_left: number };
export type Challenge = {
  slug: string;
  emoji: string;
  days: number;
  title: string;
  description: string;
  task: string;
  participants: number;
  my: ChallengeMine | null;
};
export type ChallengeDetail = Challenge & {
  leaders: (ChatUser & { rank: number; check_ins: number; completed: boolean; is_me: boolean })[];
};

export type Org = {
  id: number;
  name: string;
  kind: "college" | "company";
  city: string;
  verified: boolean;
  members: number;
  points: number | null;
  rank: number | null;
};
export type OrgBoard = { orgs: Org[]; mine: Org | null; team: RankedUser[] };

export type Mission = { title: string; target_date: string; days_left: number };
export type Referral = { code: string; invited: number; rewarded: number; share_text: string };
export type Wrapped = {
  month: string;
  label: string;
  username: string;
  persona_emoji: string;
  persona_color: string;
  persona_name: string;
  tasks_done: number;
  points: number;
  active_days: number;
  best_streak: number;
  focus_minutes: number;
  top_pillar: Pillar | null;
  badges: number;
  challenges_completed: number;
};
export type CoachMsg = { id: number; role: "user" | "coach"; text: string; created_at: string };
export type CoachThread = { coach_name: string; greeting: string; messages: CoachMsg[] };

export type NotificationItem = {
  id: number;
  category: string;
  title: string;
  body: string;
  url: string;
  data: Record<string, unknown>;
  read: boolean;
  created_at: string;
};

export type NotificationPage = { items: NotificationItem[]; unread: number; next_before: number | null };

export type NotificationCategory = { key: string; name: string; description: string; enabled: boolean };

export type NotificationPrefs = { categories: NotificationCategory[]; quiet_hours: boolean; push_ready: boolean };
