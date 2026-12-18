export type Page<T> = { count: number; page: number; pages: number; results: T[] };

export type Me = { id: number; username: string; email: string; is_superuser: boolean };

export type PersonaMini = { id: number; slug: string; name: string; emoji: string; color: string; category: "general" | "govt" };

export type UserMini = { id: number; username: string; persona_emoji: string };

export type Option<T = string> = { value: T; label: string };

export type Meta = {
  personas: PersonaMini[];
  badges: { code: string; emoji: string; name: string }[];
  notification_categories: string[];
  languages: Option[];
  tiers: Option<number>[];
  tracks: Option[];
  pillars: string[];
  proofs: string[];
  slots: string[];
  occupations: Option[];
  goals: Option[];
  intensities: Option[];
  fitness_levels: Option[];
  persona_categories: Option[];
};

export type SeriesPoint = { date: string; value: number };

export type UserRow = {
  id: number;
  username: string;
  email: string;
  date_joined: string;
  last_login: string | null;
  is_active: boolean;
  is_staff: boolean;
  is_superuser: boolean;
  persona: PersonaMini | null;
  language: string;
  total_xp: number;
  streak: number;
  league_tier: number;
  solo_mode: boolean;
  onboarding_complete: boolean;
  devices: number;
  level: number;
};

export type Dashboard = {
  cards: Record<string, number>;
  series: { signups: SeriesPoint[]; active_users: SeriesPoint[]; tasks_done: SeriesPoint[] };
  personas: { slug: string; name: string; emoji: string; category: string; users: number }[];
  languages: { language: string; n: number }[];
  tiers: { league_tier: number; n: number }[];
  recent_users: UserRow[];
};

export type Profile = {
  language: string;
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
  intensity: string;
  onboarding_complete: boolean;
  solo_mode: boolean;
  share_achievements: boolean;
  date_of_birth: string | null;
  referral_code: string | null;
  referred_by: { id: number; username: string } | null;
  organization: { id: number; name: string } | null;
  total_xp: number;
  current_streak: number;
  longest_streak: number;
  last_active_date: string | null;
  streak_freezes: number;
  league_tier: number;
  created_at: string;
};

export type UserDetail = {
  id: number;
  username: string;
  email: string;
  date_joined: string;
  last_login: string | null;
  is_active: boolean;
  is_staff: boolean;
  is_superuser: boolean;
  profile: Profile;
  streak: number;
};

export type PlanRow = {
  id: number;
  user: UserMini;
  date: string;
  persona: PersonaMini | null;
  source: "ai" | "template";
  coach_message: string;
  points_earned: number;
  bonus_points: number;
  regenerations: number;
  created_at: string;
  task_count: number;
  done_count: number;
};

export type TaskRow = {
  id: number;
  order: number;
  time: string;
  title: string;
  why: string;
  pillar: string;
  duration_min: number;
  points: number;
  proof: string;
  status: "pending" | "done";
  completed_at: string | null;
  awarded_points: number;
  was_late: boolean;
};

export type PlanDetail = PlanRow & { tasks: TaskRow[] };

export type BadgeRow = { id: number; user: UserMini; code: string; awarded_at: string; meta: Record<string, unknown> };

export type DeviceRow = {
  id: number;
  user: UserMini;
  platform: string;
  app_version: string;
  is_active: boolean;
  last_error: string;
  created_at: string;
  last_seen_at: string;
  token_preview: string;
};

export type NotificationRow = {
  id: number;
  user: UserMini;
  category: string;
  kind: string;
  title: string;
  body: string;
  url: string;
  in_inbox: boolean;
  read_at: string | null;
  push_state: "pending" | "sending" | "sent" | "failed" | "skipped";
  push_error: string;
  push_attempts: number;
  pushed_at: string | null;
  created_at: string;
};

export type MembershipRow = {
  id: number;
  user: UserMini;
  weekly_points: number;
  final_rank: number | null;
  result: string;
  joined_at: string;
};

export type UserActivity = {
  plans: PlanRow[];
  badges: BadgeRow[];
  devices: DeviceRow[];
  notifications: NotificationRow[];
  reports_against: number;
  reports_open: number;
  leagues: MembershipRow[];
  journey: { id: number; title: string; started_on: string } | null;
  mission: { title: string; target_date: string } | null;
};

export type LibraryTask = {
  key: string;
  title: string;
  why: string;
  pillar: string;
  duration: number;
  points: number;
  slot: string;
  proof: string;
};

export type PersonaTranslation = {
  name?: string;
  tagline?: string;
  description?: string;
  coach_name?: string;
  coach_lines?: string[];
  level_names?: string[];
  tasks?: Record<string, [string, string]>;
};

export type Persona = {
  id: number;
  slug: string;
  category: "general" | "govt";
  name: string;
  emoji: string;
  color: string;
  tagline: string;
  description: string;
  coach_name: string;
  coach_lines: string[];
  pillar_focus: Record<string, number>;
  level_names: string[];
  task_library: LibraryTask[];
  ai_brief: string;
  translations: { en?: PersonaTranslation; hi?: PersonaTranslation };
  creator_name: string;
  creator_bio: string;
  order: number;
  is_active: boolean;
  users: number;
};

export type ContentReportRow = {
  id: number;
  user: UserMini;
  kind: "coach" | "task";
  reason: "harmful" | "wrong";
  content: string;
  source: string;
  status: "open" | "reviewed";
  created_at: string;
};

export type SocialReportRow = {
  id: number;
  reporter: UserMini;
  reported_user: UserMini & { is_active: boolean };
  reason: "harmful" | "spam";
  content: string;
  status: "open" | "reviewed";
  created_at: string;
  post: { id: number; text: string; is_hidden: boolean; kind: string } | null;
  message: { id: number; text: string; conversation_id: number } | null;
  reports_on_target: number;
};

export type CoachReportRow = { id: number; user: UserMini; text: string; question: string; report_reviewed: boolean; created_at: string };

export type PostRow = {
  id: number;
  user: UserMini;
  kind: "story" | "achievement";
  tag: string;
  text: string;
  meta: Record<string, unknown>;
  is_hidden: boolean;
  created_at: string;
  cheers: number;
  reports: number;
};

export type LeagueRow = {
  id: number;
  tier: number;
  track: string;
  week_start: string;
  is_closed: boolean;
  created_at: string;
  size: number;
  total_points: number | null;
};

export type ChallengeTexts = Record<string, { title?: string; description?: string; task?: string }>;

export type ChallengeRow = {
  id: number;
  slug: string;
  emoji: string;
  days: number;
  texts: ChallengeTexts;
  order: number;
  is_active: boolean;
  participants: number;
  completed: number;
};

export type OrgRow = { id: number; name: string; kind: "college" | "company"; city: string; verified: boolean; created_at: string; members: number };

export type DuelRow = {
  id: number;
  challenger: UserMini;
  opponent: UserMini;
  status: string;
  start_date: string | null;
  end_date: string | null;
  winner: UserMini | null;
  challenger_score: number;
  opponent_score: number;
  created_at: string;
};

export type SquadRow = { id: number; name: string; code: string; created_at: string; members: (UserMini & { joined_at: string })[] };

export type SeasonRow = { id: number; season: string; user: UserMini; rank: number; points: number; created_at: string };

export type ProgramRow = {
  id: number;
  creator: UserMini;
  persona: PersonaMini | null;
  title: string;
  description: string;
  objectives: string[];
  status: "pending" | "approved" | "rejected";
  created_at: string;
  enrolled: number;
};

export type BroadcastRow = {
  id: number;
  created_by: string | null;
  title: Record<string, string>;
  body: Record<string, string>;
  url: string;
  audience: Record<string, unknown>;
  recipients: number;
  created_at: string;
  sent: number;
  failed: number;
  skipped: number;
  read: number;
};

export type AuditRow = {
  id: number;
  admin: string | null;
  action: string;
  target_type: string;
  target_id: string;
  summary: string;
  data: Record<string, unknown>;
  created_at: string;
};

export type SystemInfo = {
  debug: boolean;
  database: string;
  database_name: string;
  django: string;
  ai_enabled: boolean;
  ai_model: string;
  push_enabled: boolean;
  push_dispatch: string;
  expo_access_token: boolean;
  pending_pushes: number;
  stuck_pushes: number;
  last_push_at: string | null;
  ticket_errors: { error: string; n: number }[];
  receipt_errors: { receipt_error: string; n: number }[];
  open_leagues: number;
  stale_leagues: number;
  allowed_hosts: string[];
  time_zone: string;
  server_time: string;
};

export type NotificationStats = {
  by_state: { push_state: string; n: number }[];
  by_category: { category: string; n: number }[];
  skip_reasons: { push_error: string; n: number }[];
  devices: { platform: string; is_active: boolean; n: number }[];
  ticket_errors: { error: string; n: number }[];
  receipt_errors: { receipt_error: string; n: number }[];
};

export type LeagueDetail = LeagueRow & { members: MembershipRow[] };

export type ChallengeEntryRow = {
  id: number;
  user: UserMini;
  challenge: string;
  joined_on: string;
  check_in_count: number;
  last_check_in: string | null;
  completed_on: string | null;
};

export type JourneyRow = {
  id: number;
  user: UserMini;
  persona: PersonaMini | null;
  title: string;
  started_on: string;
  ended_at: string | null;
  is_creator_program: boolean;
  program_id: number | null;
  milestones: number;
};

export type FocusRow = {
  id: number;
  user: UserMini;
  date: string;
  planned_minutes: number;
  focused_minutes: number;
  points: number;
  status: "running" | "completed" | "abandoned";
  started_at: string;
  ended_at: string | null;
};

export type MissionRow = { id: number; user: UserMini; title: string; target_date: string; created_at: string };

export type Audience = {
  languages?: string[];
  personas?: string[];
  category?: string;
  tiers?: number[];
  active_days?: number;
  inactive_days?: number;
  with_device?: boolean;
  usernames?: string;
};
