import { DataTable } from "../components/DataTable";
import { ErrorBox, Loading, Mark, PageHeader, Pill, Section } from "../components/ui";
import { ago, dateTime } from "../lib/format";
import { useFetch } from "../lib/hooks";
import type { AuditRow, SystemInfo } from "../lib/types";

export function System() {
  const { data: info, error, reload } = useFetch<SystemInfo>("/admin/system/");
  if (error && !info) return <ErrorBox message={error} onRetry={reload} />;
  if (!info) return <Loading />;

  const postgres = info.database.includes("postgres");
  const checks: { ok: boolean; good: string; bad: string; fix: string }[] = [
    {
      ok: !info.debug,
      good: "DEBUG is off",
      bad: "DEBUG is on",
      fix: "Set DJANGO_DEBUG=False in backend/.env and restart gunicorn. With DEBUG on, error pages reveal server internals.",
    },
    {
      ok: postgres,
      good: "Database is PostgreSQL",
      bad: "Database is still SQLite",
      fix: "Follow DEPLOY-VPS.md to set up Postgres, set DATABASE_URL and move the data over.",
    },
    { ok: info.push_enabled, good: "Push notifications are on", bad: "Push notifications are off", fix: "Set PUSH_ENABLED=True in backend/.env." },
    {
      ok: info.stuck_pushes === 0,
      good: "No stuck pushes",
      bad: `${info.stuck_pushes} ${info.stuck_pushes === 1 ? "push is" : "pushes are"} stuck`,
      fix: "Check that notifications_tick runs every 5 minutes in cron (crontab -l).",
    },
    {
      ok: info.stale_leagues === 0,
      good: "Past weeks' leagues are being closed",
      bad: `${info.stale_leagues} past ${info.stale_leagues === 1 ? "league is" : "leagues are"} still open`,
      fix: "Check the Monday close_week cron job, or press “Close past weeks now” on the Leagues page.",
    },
  ];
  const bad = checks.filter((check) => !check.ok);

  return (
    <>
      <PageHeader title="Server status" note={`Server time ${dateTime(info.server_time)} (${info.time_zone}). This page is read-only; settings are changed in backend/.env.`} />
      <Section title="Production checklist">
        {bad.length ? null : <p className="all-clear">✓ Everything looks good.</p>}
        <ul className="checklist">
          {checks.map((check) => (
            <li key={check.good}>
              {check.ok ? <Pill tone="good">OK</Pill> : <Pill tone="bad">Fix</Pill>} {check.ok ? check.good : <Mark>{check.bad}</Mark>}
              {check.ok ? null : <p className="field-hint">{check.fix}</p>}
            </li>
          ))}
        </ul>
      </Section>
      <div className="two-col">
        <Section title="Backend">
          <dl className="facts">
            <dt>Django</dt>
            <dd>{info.django}</dd>
            <dt>Database</dt>
            <dd>
              {info.database} <small>{info.database_name}</small>
            </dd>
            <dt>DEBUG</dt>
            <dd>{info.debug ? <Pill tone="bad">On</Pill> : <Pill tone="good">Off</Pill>}</dd>
            <dt>Allowed hosts</dt>
            <dd>{info.allowed_hosts.join(", ") || "-"}</dd>
          </dl>
        </Section>
        <Section title="AI and push">
          <dl className="facts">
            <dt>AI plans</dt>
            <dd>{info.ai_enabled ? <Pill tone="good">On ({info.ai_model})</Pill> : <Pill tone="muted">Off (template plans)</Pill>}</dd>
            <dt>Push</dt>
            <dd>
              {info.push_enabled ? <Pill tone="good">On</Pill> : <Pill tone="bad">Off</Pill>} <code>{info.push_dispatch}</code>
            </dd>
            <dt>Queued / stuck</dt>
            <dd>
              {info.pending_pushes} / {info.stuck_pushes}
            </dd>
            <dt>Last push</dt>
            <dd>{info.last_push_at ? ago(info.last_push_at) : "None yet"}</dd>
            <dt>Open leagues</dt>
            <dd>{info.open_leagues}</dd>
          </dl>
        </Section>
      </div>
    </>
  );
}

const ACTION_LABEL: Record<string, string> = {
  create: "Created",
  update: "Updated",
  delete: "Deleted",
  set_password: "Changed password",
  notify_user: "Sent notification",
  reset_plan: "Removed today's plan",
  reseed_personas: "Restored role model texts",
  review_content_reports: "Reviewed AI reports",
  review_social_reports: "Reviewed reports",
  review_coach_reports: "Reviewed coach reports",
  view_chat_context: "Viewed reported chat",
  hide_post: "Hid post",
  unhide_post: "Unhid post",
  delete_post: "Deleted post",
  delete_message: "Deleted message",
  close_weeks: "Closed leagues",
  award_badge: "Gave badge",
  merge_org: "Merged organization",
  cancel_duel: "Cancelled duel",
  remove_squad_member: "Removed squad member",
  close_season: "Closed season",
  program_approved: "Approved program",
  program_rejected: "Rejected program",
  broadcast: "Sent announcement",
  run_tick: "Ran reminders and push",
};

function actionLabel(action: string): string {
  if (ACTION_LABEL[action]) return ACTION_LABEL[action];
  if (action.startsWith("report_")) return `Report: ${action.slice(7).replace(/_/g, " ")}`;
  return action.replace(/_/g, " ");
}

export function Audit() {
  return (
    <>
      <PageHeader title="Audit log" note="Every change made through the admin panel: who, when and what. This log can't be deleted." />
      <DataTable<AuditRow>
        endpoint="/admin/audit/"
        searchPlaceholder="Admin, action or detail"
        columns={[
          { key: "when", header: "When", render: (a) => dateTime(a.created_at) },
          { key: "admin", header: "Admin", render: (a) => <span className="strong">{a.admin ?? "-"}</span> },
          { key: "action", header: "Action", render: (a) => actionLabel(a.action) },
          { key: "target", header: "Target", hideOnMobile: true, render: (a) => (a.target_type ? `${a.target_type}${a.target_id ? ` #${a.target_id}` : ""}` : "-") },
          { key: "summary", header: "Detail", render: (a) => a.summary || "-" },
        ]}
      />
    </>
  );
}
