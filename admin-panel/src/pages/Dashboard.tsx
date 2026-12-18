import { Link, useNavigate } from "react-router-dom";

import { BarList, LineChart } from "../components/charts";
import { ErrorBox, Kpi, Loading, Mark, PageHeader, Pill, Section } from "../components/ui";
import { ago, num, weekday } from "../lib/format";
import { useFetch } from "../lib/hooks";
import { LANG_LABEL, TIER_LABEL } from "../lib/meta";
import type { Dashboard as DashboardData } from "../lib/types";

/** "Aaj ka haal": kya dhyan maangta hai, aaj ki ginti, 30 din ka trend aur kaun kis role model par hai. */
export function Dashboard() {
  const { data, error, loading, reload } = useFetch<DashboardData>("/admin/dashboard/");
  const navigate = useNavigate();

  if (error && !data) return <ErrorBox message={error} onRetry={reload} />;
  if (!data) return <Loading />;
  const c = data.cards;

  const attention = [
    { count: c.open_social_reports, text: "open feed/chat reports", to: "/moderation?tab=social" },
    { count: c.open_content_reports, text: "open AI task/coach line reports", to: "/moderation?tab=content" },
    { count: c.open_coach_reports, text: "reported AI coach replies", to: "/moderation?tab=coach" },
    { count: c.pending_programs, text: "creator programs waiting for approval", to: "/programs" },
    { count: c.push_failed_24h, text: "push notifications failed in the last 24 hours", to: "/notifications?tab=health" },
  ].filter((item) => item.count > 0);

  return (
    <div className={loading ? "is-refreshing" : undefined}>
      <PageHeader title="Overview" note={weekday(new Date())} />

      <Section title="Needs attention">
        {attention.length ? (
          <ul className="attention">
            {attention.map((item) => (
              <li key={item.to}>
                <Link to={item.to}>
                  <Mark>{num(item.count)}</Mark> {item.text}
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="all-clear">All clear. No open reports or pending approvals.</p>
        )}
      </Section>

      <Section title="Today">
        <dl className="kpis">
          <Kpi label="Total users" value={num(c.users)} sub={`${num(c.new_7d)} new this week, ${num(c.new_today)} today`} />
          <Kpi label="Active today" value={num(c.active_today)} sub={`${num(c.active_7d)} in the last 7 days`} />
          <Kpi label="Tasks done today" value={num(c.tasks_today)} sub={`${num(c.plans_today)} plans made, ${num(c.ai_plans_today)} by AI`} />
          <Kpi label="Focus minutes today" value={num(c.focus_minutes_today)} />
          <Kpi label="Phones with push" value={num(c.push_devices)} sub={`${num(c.push_sent_24h)} pushes sent (24 hours)`} />
        </dl>
      </Section>

      <Section title="Last 30 days" note="Hover over a chart, or press Tab and use ← → to move between days.">
        <div className="small-multiples">
          <LineChart title="New users" unit="signups" points={data.series.signups} />
          <LineChart title="Active users" unit="active users" points={data.series.active_users} />
          <LineChart title="Tasks done" unit="tasks" points={data.series.tasks_done} />
        </div>
      </Section>

      <div className="two-col">
        <Section title="Users by role model" note="Users who finished onboarding.">
          <BarList
            unit="users"
            rows={data.personas.map((p) => ({
              key: p.slug,
              value: p.users,
              label: (
                <>
                  <span aria-hidden>{p.emoji}</span> {p.name}
                  {p.category === "govt" ? (
                    <span className="tag" title="Government jobs (Sarkari Naukri) section">
                      Govt
                    </span>
                  ) : null}
                </>
              ),
            }))}
          />
        </Section>
        <div>
          <Section title="League tiers" note="Users in solo mode are not counted.">
            <BarList unit="users" rows={data.tiers.map((t) => ({ key: String(t.league_tier), value: t.n, label: TIER_LABEL[t.league_tier] ?? t.league_tier }))} />
          </Section>
          <Section title="App language">
            <BarList unit="users" rows={data.languages.map((l) => ({ key: l.language, value: l.n, label: LANG_LABEL[l.language] ?? l.language }))} />
          </Section>
        </div>
      </div>

      <Section title="Newest users">
        <div className="sheet sheet--ruled">
          <table className="register">
            <thead>
              <tr>
                <th className="margin-cell">
                  <span className="sr-only">#</span>
                </th>
                <th>Username</th>
                <th>Role model</th>
                <th>Onboarding</th>
                <th className="align-right">Joined</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_users.map((user, index) => (
                <tr key={user.id} className="is-clickable" tabIndex={0} onClick={() => navigate(`/users/${user.id}`)} onKeyDown={(e) => e.key === "Enter" && navigate(`/users/${user.id}`)}>
                  <td className="margin-cell">
                    <span className="margin-num">{index + 1}</span>
                  </td>
                  <td className="strong">{user.username}</td>
                  <td>{user.persona ? `${user.persona.emoji} ${user.persona.name}` : "-"}</td>
                  <td>{user.onboarding_complete ? <Pill tone="good">Done</Pill> : <Pill tone="warn">Not finished</Pill>}</td>
                  <td className="align-right">{ago(user.date_joined)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>
    </div>
  );
}
