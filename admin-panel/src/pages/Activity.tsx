import { useState } from "react";
import { Link } from "react-router-dom";

import { DataTable } from "../components/DataTable";
import { PageHeader, Pill, TextInput } from "../components/ui";
import { ago, day, num } from "../lib/format";
import { useMeta } from "../lib/meta";
import type { FocusRow, JourneyRow, MissionRow, UserMini } from "../lib/types";

function UserLink({ user }: { user: UserMini }) {
  return (
    <Link to={`/users/${user.id}`} onClick={(event) => event.stopPropagation()}>
      {user.persona_emoji} {user.username}
    </Link>
  );
}

function daysBetween(from: string, to: Date): number {
  const start = new Date(`${from}T00:00:00`);
  return Math.floor((to.getTime() - start.getTime()) / 86_400_000);
}

// ---------------- Journeys ----------------

export function Journeys() {
  const meta = useMeta();
  const today = new Date();
  return (
    <>
      <PageHeader title="90-day journeys" note="A role model's 90-day roadmap, or an approved creator program. Each user runs one journey at a time." />
      <DataTable<JourneyRow>
        endpoint="/admin/journeys/"
        initialFilters={{ active: "true" }}
        searchPlaceholder="Username or title"
        filters={[
          { param: "active", label: "Running and ended", options: [{ value: "true", label: "Running only" }, { value: "false", label: "Ended only" }] },
          { param: "persona", label: "All role models", options: (meta?.personas ?? []).map((p) => ({ value: p.slug, label: `${p.emoji} ${p.name}` })) },
        ]}
        columns={[
          { key: "user", header: "User", render: (j) => <UserLink user={j.user} /> },
          {
            key: "title",
            header: "Journey",
            render: (j) => (
              <span>
                <span className="strong">{j.title}</span>
                {j.is_creator_program ? <span className="tag">creator program</span> : null}
              </span>
            ),
          },
          { key: "persona", header: "Role model", hideOnMobile: true, render: (j) => (j.persona ? `${j.persona.emoji} ${j.persona.name}` : "-") },
          {
            key: "day",
            header: "Day",
            align: "right",
            render: (j) => (j.ended_at ? "-" : `${Math.min(90, daysBetween(j.started_on, today) + 1)}/90`),
          },
          { key: "milestones", header: "Milestones", align: "right", hideOnMobile: true, render: (j) => num(j.milestones) },
          { key: "state", header: "Status", render: (j) => (j.ended_at ? <Pill tone="muted">Ended {day(j.ended_at)}</Pill> : <Pill tone="good">Started {day(j.started_on)}</Pill>) },
        ]}
      />
    </>
  );
}

// ---------------- Focus ----------------

const FOCUS_STATUS = {
  running: <Pill tone="info">Running</Pill>,
  completed: <Pill tone="good">Completed</Pill>,
  abandoned: <Pill tone="muted">Abandoned</Pill>,
};

export function Focus() {
  const [date, setDate] = useState("");
  return (
    <>
      <PageHeader title="Focus timer" note="Focus sessions: minutes planned and minutes actually focused. Leaving the app midway counts as abandoned." />
      <DataTable<FocusRow>
        endpoint="/admin/focus-sessions/"
        baseQuery={{ date }}
        searchPlaceholder="Username"
        toolbarExtra={
          <label className="inline-field">
            <span>Date</span>
            <TextInput type="date" value={date} onChange={(e) => setDate(e.target.value)} aria-label="Pick a date" />
          </label>
        }
        filters={[{ param: "status", label: "All statuses", options: [{ value: "running", label: "Running" }, { value: "completed", label: "Completed" }, { value: "abandoned", label: "Abandoned" }] }]}
        columns={[
          { key: "user", header: "User", render: (f) => <UserLink user={f.user} /> },
          { key: "date", header: "Date", render: (f) => day(f.date) },
          { key: "minutes", header: "Focused / planned", align: "right", render: (f) => `${f.focused_minutes}/${f.planned_minutes} min` },
          { key: "points", header: "Points", align: "right", render: (f) => num(f.points) },
          { key: "when", header: "Started", align: "right", hideOnMobile: true, render: (f) => ago(f.started_at) },
          { key: "status", header: "Status", render: (f) => FOCUS_STATUS[f.status] ?? f.status },
        ]}
      />
    </>
  );
}

// ---------------- Missions ----------------

export function Missions() {
  const today = new Date();
  return (
    <>
      <PageHeader title="Missions" note="Each user's big goal and its date (like an exam day). Countdown notifications go out 30, 7, 3 and 1 days before, and on the morning of the day." />
      <DataTable<MissionRow>
        endpoint="/admin/missions/"
        searchPlaceholder="Username or mission"
        columns={[
          { key: "user", header: "User", render: (m) => <UserLink user={m.user} /> },
          { key: "title", header: "Mission", render: (m) => <span className="strong">{m.title}</span> },
          { key: "date", header: "Target date", align: "right", render: (m) => day(m.target_date) },
          {
            key: "left",
            header: "Days left",
            align: "right",
            render: (m) => {
              const left = -daysBetween(m.target_date, today);
              if (left < 0) return <Pill tone="muted">Passed</Pill>;
              if (left === 0) return <Pill tone="warn">Today</Pill>;
              return `${num(left)} ${left === 1 ? "day" : "days"}`;
            },
          },
          { key: "made", header: "Created", align: "right", hideOnMobile: true, render: (m) => day(m.created_at) },
        ]}
      />
    </>
  );
}
