import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { DataTable } from "../components/DataTable";
import { Button, ErrorBox, Loading, PageHeader, Pill, Section, TextInput, useConfirm } from "../components/ui";
import { del, messageOf, post } from "../lib/api";
import { ago, clock, day, num, timeOf } from "../lib/format";
import { useFetch } from "../lib/hooks";
import { useMeta } from "../lib/meta";
import { useToast } from "../lib/toast";
import type { PlanDetail as PlanDetailData, PlanRow, PostRow } from "../lib/types";

const PILLAR_LABEL: Record<string, string> = { body: "Body", mind: "Mind", skill: "Skill", discipline: "Discipline" };
const PROOF_LABEL: Record<string, string> = { none: "", note: "📝 note", photo: "📷 photo", steps: "👣 steps" };
const TAG_LABEL: Record<string, string> = { win: "Big win", study: "Study", fitness: "Fitness", career: "Career", other: "Other" };

// ---------------- Plans ----------------

export function Plans() {
  const meta = useMeta();
  const navigate = useNavigate();
  const [date, setDate] = useState("");
  return (
    <>
      <PageHeader title="Daily plans" note="Every user's plan for every day. AI plans were written by Claude; template plans come from the role model's task library." />
      <DataTable<PlanRow>
        endpoint="/admin/plans/"
        baseQuery={{ date }}
        searchPlaceholder="Username"
        onRowClick={(row) => navigate(`/plans/${row.id}`)}
        toolbarExtra={
          <label className="inline-field">
            <span>Date</span>
            <TextInput type="date" value={date} onChange={(e) => setDate(e.target.value)} aria-label="Pick a date" />
          </label>
        }
        filters={[
          { param: "source", label: "AI and template", options: [{ value: "ai", label: "AI only" }, { value: "template", label: "Template only" }] },
          { param: "persona", label: "All role models", options: (meta?.personas ?? []).map((p) => ({ value: p.slug, label: `${p.emoji} ${p.name}` })) },
        ]}
        sortOptions={[
          { value: "-date", label: "Latest day first" },
          { value: "-points_earned", label: "Most points" },
          { value: "-created_at", label: "Recently created" },
        ]}
        columns={[
          { key: "date", header: "Date", render: (p) => day(p.date) },
          { key: "user", header: "User", render: (p) => <span className="strong">{p.user.username}</span> },
          { key: "persona", header: "Role model", hideOnMobile: true, render: (p) => (p.persona ? `${p.persona.emoji} ${p.persona.name}` : "-") },
          { key: "source", header: "Made by", render: (p) => (p.source === "ai" ? <Pill tone="info">AI</Pill> : <Pill tone="muted">Template</Pill>) },
          { key: "tasks", header: "Done", align: "right", render: (p) => `${p.done_count}/${p.task_count}` },
          { key: "points", header: "Points", align: "right", render: (p) => num(p.points_earned + p.bonus_points) },
          { key: "regen", header: "Remade", align: "right", hideOnMobile: true, render: (p) => (p.regenerations ? `${p.regenerations}×` : "-") },
        ]}
      />
    </>
  );
}

export function PlanDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const confirm = useConfirm();
  const { data: plan, error, reload } = useFetch<PlanDetailData>(`/admin/plans/${id}/`);

  if (error && !plan) return <ErrorBox message={error} onRetry={reload} />;
  if (!plan) return <Loading />;

  async function remove() {
    if (!plan) return;
    const ok = await confirm({
      title: "Remove this plan?",
      body: "No task in this plan has been ticked. The user gets a new plan the next time they open the app.",
      confirmLabel: "Remove plan",
    });
    if (!ok) return;
    try {
      await del(`/admin/plans/${plan.id}/`);
      toast.show("Plan removed.");
      navigate("/plans");
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  return (
    <>
      <PageHeader
        title={`${plan.user.username}'s plan`}
        note={
          <>
            {day(plan.date)}, {plan.persona ? `${plan.persona.emoji} ${plan.persona.name}` : "no role model"}, {plan.source === "ai" ? "written by AI" : "made from template"}
            {plan.regenerations ? `, remade ${plan.regenerations}×` : ""}
          </>
        }
        actions={
          <>
            <Link className="btn btn--secondary" to={`/users/${plan.user.id}`}>
              User profile
            </Link>
            {plan.done_count === 0 ? (
              <Button kind="danger" onClick={remove}>
                Remove plan
              </Button>
            ) : null}
          </>
        }
      />
      {plan.coach_message ? (
        <blockquote className="coach-note">
          <p>{plan.coach_message}</p>
        </blockquote>
      ) : null}
      <Section title="Tasks" note={`${plan.done_count}/${plan.task_count} done, ${num(plan.points_earned)} points${plan.bonus_points ? ` + ${num(plan.bonus_points)} bonus` : ""}`}>
        <div className="sheet sheet--ruled">
          <table className="register">
            <thead>
              <tr>
                <th className="margin-cell">
                  <span className="sr-only">#</span>
                </th>
                <th>Time</th>
                <th>Task</th>
                <th className="hide-sm">Pillar</th>
                <th className="align-right hide-sm">Minutes</th>
                <th className="align-right">Points</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {plan.tasks.map((task, index) => (
                <tr key={task.id}>
                  <td className="margin-cell">
                    <span className="margin-num">{index + 1}</span>
                  </td>
                  <td className="nowrap">{clock(task.time)}</td>
                  <td>
                    <span className="strong">{task.title}</span>
                    {task.why ? <p className="meta-line">{task.why}</p> : null}
                    {PROOF_LABEL[task.proof] ? <p className="meta-line">Proof: {PROOF_LABEL[task.proof]}</p> : null}
                  </td>
                  <td className="hide-sm">{PILLAR_LABEL[task.pillar] ?? task.pillar}</td>
                  <td className="align-right hide-sm">{task.duration_min}</td>
                  <td className="align-right">{task.status === "done" ? num(task.awarded_points) : num(task.points)}</td>
                  <td>
                    {task.status === "done" ? (
                      <Pill tone="good">
                        Done {task.completed_at ? timeOf(task.completed_at) : ""}
                        {task.was_late ? " (late)" : ""}
                      </Pill>
                    ) : (
                      <Pill tone="muted">Pending</Pill>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>
    </>
  );
}

// ---------------- Posts ----------------

export function Posts() {
  const toast = useToast();
  const confirm = useConfirm();

  async function act(row: PostRow, action: "hide" | "unhide" | "delete", reload: () => void) {
    try {
      if (action === "delete") {
        const ok = await confirm({
          title: "Delete this post?",
          body: row.kind === "story" ? "The post is removed for good and the user is notified." : "The achievement post is removed for good.",
          confirmLabel: "Delete",
          tone: "danger",
        });
        if (!ok) return;
        await del(`/admin/posts/${row.id}/`);
        toast.show("Post deleted.");
      } else {
        toast.show((await post<{ detail: string }>(`/admin/posts/${row.id}/${action}/`)).detail);
      }
      reload();
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  return (
    <>
      <PageHeader title="Feed posts" note="All posts in the home feed. A post is hidden automatically after reports from 3 different users; you can unhide it here." />
      <DataTable<PostRow>
        endpoint="/admin/posts/"
        searchPlaceholder="Text or username"
        filters={[
          { param: "kind", label: "Stories and achievements", options: [{ value: "story", label: "Stories only" }, { value: "achievement", label: "Achievements only" }] },
          { param: "tag", label: "All tags", options: Object.entries(TAG_LABEL).map(([value, label]) => ({ value, label })) },
          { param: "is_hidden", label: "Visible and hidden", options: [{ value: "false", label: "Visible only" }, { value: "true", label: "Hidden only" }] },
        ]}
        sortOptions={[
          { value: "-created_at", label: "Newest first" },
          { value: "-cheer_count", label: "Most cheers" },
          { value: "-report_count", label: "Most reports" },
        ]}
        columns={[
          {
            key: "text",
            header: "Post",
            render: (p) => (
              <div className="report-content">
                <p className="quote">{p.text || <em>{p.kind === "achievement" ? "Achievement post" : "(empty)"}</em>}</p>
                <p className="meta-line">
                  {p.user.persona_emoji} {p.user.username}, {p.kind === "story" ? TAG_LABEL[p.tag] ?? p.tag : "achievement"}, {ago(p.created_at)}
                </p>
              </div>
            ),
          },
          { key: "cheers", header: "Cheers", align: "right", render: (p) => num(p.cheers) },
          { key: "reports", header: "Reports", align: "right", render: (p) => (p.reports ? <Pill tone={p.reports >= 3 ? "bad" : "warn"}>{p.reports}</Pill> : "0") },
          { key: "state", header: "Status", render: (p) => (p.is_hidden ? <Pill tone="bad">Hidden</Pill> : <Pill tone="good">In feed</Pill>) },
        ]}
        actions={(p, reload) => (
          <>
            {p.is_hidden ? <Button onClick={() => act(p, "unhide", reload)}>Unhide</Button> : <Button onClick={() => act(p, "hide", reload)}>Hide</Button>}
            <Button kind="danger" onClick={() => act(p, "delete", reload)}>
              Delete
            </Button>
          </>
        )}
      />
    </>
  );
}
