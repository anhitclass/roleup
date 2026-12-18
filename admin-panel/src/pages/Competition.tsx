import { useState, type ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { DataTable } from "../components/DataTable";
import { Button, ErrorBox, Field, Loading, Modal, PageHeader, Pill, Section, Select, TextInput, useConfirm } from "../components/ui";
import { del, messageOf, post } from "../lib/api";
import { ago, day, num } from "../lib/format";
import { useFetch } from "../lib/hooks";
import { TIER_LABEL, TRACK_LABEL, useMeta } from "../lib/meta";
import { useToast } from "../lib/toast";
import type { BadgeRow, DuelRow, LeagueDetail as LeagueDetailData, LeagueRow, SeasonRow, SquadRow } from "../lib/types";

// ---------------- Leagues ----------------

export function Leagues() {
  const navigate = useNavigate();
  const toast = useToast();
  const [reloadKey, setReloadKey] = useState(0);
  const [busy, setBusy] = useState(false);

  async function closePending() {
    setBusy(true);
    try {
      const { closed } = await post<{ closed: number }>("/admin/leagues/close-pending/");
      toast.show(closed ? `Closed ${closed} past ${closed === 1 ? "league" : "leagues"}; results and notifications were sent.` : "No past leagues were open.");
      setReloadKey((k) => k + 1);
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader
        title="Leagues"
        note="Weekly leagues (Monday to Sunday) of up to 30 people. A cron job closes the past week every Monday morning; if it didn't run, close it here."
        actions={
          <Button onClick={closePending} busy={busy}>
            Close past weeks now
          </Button>
        }
      />
      <DataTable<LeagueRow>
        endpoint="/admin/leagues/"
        searchable={false}
        reloadKey={reloadKey}
        onRowClick={(row) => navigate(`/leagues/${row.id}`)}
        filters={[
          { param: "tier", label: "All tiers", options: TIER_LABEL.map((label, value) => ({ value, label })) },
          { param: "track", label: "All tracks", options: Object.entries(TRACK_LABEL).filter(([value]) => value).map(([value, label]) => ({ value, label })) },
          { param: "is_closed", label: "Running and closed", options: [{ value: "false", label: "Running only" }, { value: "true", label: "Closed only" }] },
        ]}
        sortOptions={[
          { value: "-week_start", label: "Latest week first" },
          { value: "-size", label: "Largest first" },
          { value: "-total_points", label: "Most points" },
        ]}
        columns={[
          { key: "week", header: "Week of", render: (l) => day(l.week_start) },
          { key: "tier", header: "Tier", render: (l) => <span className="strong">{TIER_LABEL[l.tier]}</span> },
          { key: "track", header: "Track", hideOnMobile: true, render: (l) => TRACK_LABEL[l.track] ?? l.track },
          { key: "size", header: "Members", align: "right", render: (l) => `${l.size}/30` },
          { key: "points", header: "Total points", align: "right", render: (l) => num(l.total_points ?? 0) },
          { key: "state", header: "Status", render: (l) => (l.is_closed ? <Pill tone="muted">Closed</Pill> : <Pill tone="good">Running</Pill>) },
        ]}
      />
    </>
  );
}

const RESULT_PILL: Record<string, ReactNode> = {
  promoted: <Pill tone="good" icon="▲">Promoted</Pill>,
  demoted: <Pill tone="bad" icon="▼">Demoted</Pill>,
  stayed: <Pill tone="muted">Stayed</Pill>,
};

export function LeagueDetail() {
  const { id } = useParams();
  const { data: league, error, reload } = useFetch<LeagueDetailData>(`/admin/leagues/${id}/`);
  if (error && !league) return <ErrorBox message={error} onRetry={reload} />;
  if (!league) return <Loading />;
  return (
    <>
      <PageHeader
        title={`${TIER_LABEL[league.tier]} league`}
        note={`Week of ${day(league.week_start)}, ${TRACK_LABEL[league.track] ?? league.track}, ${league.size} members, ${league.is_closed ? "closed" : "running"}`}
      />
      <Section title="Standings" note="When the week closes, the top 5 move up and the bottom 5 move down in a full league (fewer in small ones). Nobody with 0 points moves up.">
        <div className="sheet sheet--ruled">
          <table className="register">
            <thead>
              <tr>
                <th className="margin-cell">Rank</th>
                <th>User</th>
                <th className="align-right">Week points</th>
                <th>Result</th>
                <th className="align-right hide-sm">Joined</th>
              </tr>
            </thead>
            <tbody>
              {league.members.map((m, index) => (
                <tr key={m.id}>
                  <td className="margin-cell">
                    <span className="margin-num">{m.final_rank ?? index + 1}</span>
                  </td>
                  <td>
                    <Link to={`/users/${m.user.id}`}>
                      {m.user.persona_emoji} {m.user.username}
                    </Link>
                  </td>
                  <td className="align-right">{num(m.weekly_points)}</td>
                  <td>{m.result ? RESULT_PILL[m.result] ?? m.result : league.is_closed ? "-" : "In progress"}</td>
                  <td className="align-right hide-sm">{ago(m.joined_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>
    </>
  );
}

// ---------------- Badges ----------------

export function Badges() {
  const meta = useMeta();
  const toast = useToast();
  const confirm = useConfirm();
  const [open, setOpen] = useState(false);
  const [username, setUsername] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const badgeName = (value: string) => {
    const badge = meta?.badges.find((b) => b.code === value);
    return badge ? `${badge.emoji} ${badge.name}` : value;
  };

  async function give() {
    setBusy(true);
    try {
      await post("/admin/badges/", { username: username.trim(), code });
      toast.show(`Badge given to ${username}, and they were notified.`);
      setOpen(false);
      setUsername("");
      setReloadKey((k) => k + 1);
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader
        title="Badges"
        note="Badges users earn automatically. You can also give one by hand, for an event or to fix a mistake."
        actions={
          <Button kind="primary" onClick={() => setOpen(true)}>
            Give badge
          </Button>
        }
      />
      <DataTable<BadgeRow>
        endpoint="/admin/badges/"
        reloadKey={reloadKey}
        searchPlaceholder="Username or badge code"
        filters={[{ param: "code", label: "All badges", options: (meta?.badges ?? []).map((b) => ({ value: b.code, label: `${b.emoji} ${b.name}` })) }]}
        columns={[
          { key: "badge", header: "Badge", render: (b) => <span className="strong">{badgeName(b.code)}</span> },
          { key: "user", header: "User", render: (b) => <Link to={`/users/${b.user.id}`}>{b.user.username}</Link> },
          { key: "when", header: "Earned", align: "right", render: (b) => day(b.awarded_at) },
          { key: "by", header: "How", hideOnMobile: true, render: (b) => (b.meta?.by_admin ? `Given by ${String(b.meta.by_admin)}` : "Earned in app") },
        ]}
        actions={(b, reload) => (
          <Button
            kind="ghost"
            onClick={async () => {
              if (!(await confirm({ title: "Take this badge back?", body: `${badgeName(b.code)} is removed from ${b.user.username}'s profile. XP is not taken back.`, confirmLabel: "Remove badge", tone: "danger" }))) return;
              try {
                await del(`/admin/badges/${b.id}/`);
                toast.show("Badge removed.");
                reload();
              } catch (err) {
                toast.show(messageOf(err), "error");
              }
            }}
          >
            Remove
          </Button>
        )}
      />
      <Modal
        open={open}
        title="Give a badge"
        onClose={() => setOpen(false)}
        footer={
          <>
            <Button kind="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button kind="primary" onClick={give} busy={busy} disabled={!username.trim() || !code}>
              Give badge
            </Button>
          </>
        }
      >
        <Field label="Username">{(fid) => <TextInput id={fid} value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="off" />}</Field>
        <Field label="Badge">
          {(fid) => (
            <Select id={fid} value={code} onChange={(e) => setCode(e.target.value)} placeholder="Pick a badge" options={(meta?.badges ?? []).map((b) => ({ value: b.code, label: `${b.emoji} ${b.name}` }))} />
          )}
        </Field>
      </Modal>
    </>
  );
}

// ---------------- Duels ----------------

const DUEL_STATUS: Record<string, ReactNode> = {
  pending: <Pill tone="warn">Awaiting reply</Pill>,
  active: <Pill tone="info">In progress</Pill>,
  finished: <Pill tone="good">Finished</Pill>,
  declined: <Pill tone="muted">Declined</Pill>,
  cancelled: <Pill tone="muted">Cancelled</Pill>,
};

export function Duels() {
  const toast = useToast();
  const confirm = useConfirm();
  return (
    <>
      <PageHeader title="Duels" note="7-day head-to-head contests. A challenge with no reply in 48 hours is cancelled automatically." />
      <DataTable<DuelRow>
        endpoint="/admin/duels/"
        searchPlaceholder="Username"
        filters={[{ param: "status", label: "All statuses", options: [{ value: "pending", label: "Awaiting reply" }, { value: "active", label: "In progress" }, { value: "finished", label: "Finished" }, { value: "declined", label: "Declined" }, { value: "cancelled", label: "Cancelled" }] }]}
        columns={[
          {
            key: "who",
            header: "Players",
            render: (d) => (
              <span>
                <Link to={`/users/${d.challenger.id}`}>{d.challenger.username}</Link> vs <Link to={`/users/${d.opponent.id}`}>{d.opponent.username}</Link>
              </span>
            ),
          },
          { key: "score", header: "Score", align: "center", render: (d) => (d.status === "pending" ? "-" : `${num(d.challenger_score)} : ${num(d.opponent_score)}`) },
          { key: "dates", header: "Dates", hideOnMobile: true, render: (d) => (d.start_date ? `${day(d.start_date)} to ${day(d.end_date)}` : `sent ${ago(d.created_at)}`) },
          { key: "winner", header: "Winner", render: (d) => (d.winner ? `🏆 ${d.winner.username}` : d.status === "finished" ? "Draw" : "-") },
          { key: "status", header: "Status", render: (d) => DUEL_STATUS[d.status] ?? d.status },
        ]}
        actions={(d, reload) =>
          d.status === "pending" || d.status === "active" ? (
            <Button
              kind="ghost"
              onClick={async () => {
                if (!(await confirm({ title: "Cancel this duel?", body: "The contest stops for both players. Points are not affected.", confirmLabel: "Cancel duel", tone: "danger" }))) return;
                try {
                  await post(`/admin/duels/${d.id}/cancel/`);
                  toast.show("Duel cancelled.");
                  reload();
                } catch (err) {
                  toast.show(messageOf(err), "error");
                }
              }}
            >
              Cancel
            </Button>
          ) : null
        }
      />
    </>
  );
}

// ---------------- Squads ----------------

export function Squads() {
  const toast = useToast();
  const confirm = useConfirm();
  const [reloadKey, setReloadKey] = useState(0);

  async function removeMember(squad: SquadRow, userId: number, username: string) {
    const last = squad.members.length === 1;
    const ok = await confirm({
      title: `Remove ${username} from ${squad.name}?`,
      body: last ? "They are the last member, so the squad will be deleted too." : undefined,
      confirmLabel: "Remove",
      tone: "danger",
    });
    if (!ok) return;
    try {
      await post(`/admin/squads/${squad.id}/remove-member/`, { user_id: userId });
      toast.show(`${username} removed from the squad.`);
      setReloadKey((k) => k + 1);
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  return (
    <>
      <PageHeader title="Squads" note="Groups of up to 5 friends. Remove squads with bad names or members who cause trouble." />
      <DataTable<SquadRow>
        endpoint="/admin/squads/"
        reloadKey={reloadKey}
        searchPlaceholder="Squad name or code"
        columns={[
          {
            key: "name",
            header: "Squad",
            render: (sq) => (
              <span>
                <span className="strong">{sq.name}</span> <code>{sq.code}</code>
              </span>
            ),
          },
          {
            key: "members",
            header: "Members",
            render: (sq) => (
              <ul className="chip-list">
                {sq.members.map((m) => (
                  <li key={m.id} className="chip">
                    <Link to={`/users/${m.id}`}>
                      {m.persona_emoji} {m.username}
                    </Link>
                    <button type="button" className="chip-x" aria-label={`Remove ${m.username} from the squad`} onClick={() => removeMember(sq, m.id, m.username)}>
                      ✕
                    </button>
                  </li>
                ))}
              </ul>
            ),
          },
          { key: "size", header: "Size", align: "right", render: (sq) => `${sq.members.length}/5` },
          { key: "made", header: "Created", align: "right", hideOnMobile: true, render: (sq) => day(sq.created_at) },
        ]}
        actions={(sq, reload) => (
          <Button
            kind="danger"
            onClick={async () => {
              if (!(await confirm({ title: `Delete the ${sq.name} squad?`, body: "All members will be removed from it.", confirmLabel: "Delete squad", tone: "danger" }))) return;
              try {
                await del(`/admin/squads/${sq.id}/`);
                toast.show("Squad deleted.");
                reload();
              } catch (err) {
                toast.show(messageOf(err), "error");
              }
            }}
          >
            Delete squad
          </Button>
        )}
      />
    </>
  );
}

// ---------------- Seasons ----------------

export function Seasons() {
  const toast = useToast();
  const [season, setSeason] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const [busy, setBusy] = useState(false);

  async function closePrevious() {
    setBusy(true);
    try {
      toast.show((await post<{ detail: string }>("/admin/seasons/close-previous/")).detail);
      setReloadKey((k) => k + 1);
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader
        title="Seasons"
        note="The top 3 each month get a trophy. A season closes on its own with the first activity of the new month."
        actions={
          <Button onClick={closePrevious} busy={busy}>
            Close last season now
          </Button>
        }
      />
      <DataTable<SeasonRow>
        endpoint="/admin/seasons/"
        searchable={false}
        baseQuery={{ season }}
        reloadKey={reloadKey}
        margin={(row) => <span className="margin-num">{row.rank === 1 ? "🥇" : row.rank === 2 ? "🥈" : row.rank === 3 ? "🥉" : row.rank}</span>}
        toolbarExtra={
          <label className="inline-field">
            <span>Month</span>
            <TextInput type="month" value={season} onChange={(e) => setSeason(e.target.value)} aria-label="Pick a month" />
          </label>
        }
        columns={[
          { key: "season", header: "Season", render: (r) => r.season },
          { key: "user", header: "User", render: (r) => <Link to={`/users/${r.user.id}`}>{r.user.persona_emoji} {r.user.username}</Link> },
          { key: "points", header: "Points", align: "right", render: (r) => num(r.points) },
        ]}
      />
    </>
  );
}
