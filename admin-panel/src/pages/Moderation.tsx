import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { DataTable } from "../components/DataTable";
import { Button, Loading, Modal, PageHeader, Pill, Tabs, useConfirm } from "../components/ui";
import { del, messageOf, post } from "../lib/api";
import { ago, dateTime } from "../lib/format";
import { refreshCounts, useFetch } from "../lib/hooks";
import { useToast } from "../lib/toast";
import type { CoachReportRow, ContentReportRow, PostRow, SocialReportRow } from "../lib/types";

type Tab = "social" | "content" | "coach" | "hidden";
type Counts = { social_reports: number; content_reports: number; coach_reports: number };

export function Moderation() {
  const [params, setParams] = useSearchParams();
  const tab = (params.get("tab") as Tab) || "social";
  const { data: counts, reload } = useFetch<Counts>("/admin/counts/");
  const reloadCounts = () => {
    void reload();
    refreshCounts();
  };

  return (
    <>
      <PageHeader
        title="Moderation"
        note="Check this daily for Google Play: feed and chat reports, plus AI tasks and coach replies that users flagged as wrong or unsafe."
      />
      <Tabs
        value={tab}
        onChange={(next) => setParams({ tab: next })}
        tabs={[
          { key: "social", label: "Feed & chat reports", count: counts?.social_reports },
          { key: "content", label: "AI tasks & coach lines", count: counts?.content_reports },
          { key: "coach", label: "AI coach replies", count: counts?.coach_reports },
          { key: "hidden", label: "Hidden posts" },
        ]}
      />
      {tab === "social" ? <SocialReports onChanged={reloadCounts} /> : null}
      {tab === "content" ? <ContentReports onChanged={reloadCounts} /> : null}
      {tab === "coach" ? <CoachReports onChanged={reloadCounts} /> : null}
      {tab === "hidden" ? <HiddenPosts /> : null}
    </>
  );
}

const STATUS_FILTER = [
  { value: "open", label: "Open only" },
  { value: "reviewed", label: "Reviewed" },
];

function SocialReports({ onChanged }: { onChanged: () => void }) {
  const toast = useToast();
  const confirm = useConfirm();
  const [contextFor, setContextFor] = useState<SocialReportRow | null>(null);

  async function resolve(report: SocialReportRow, action: string, reload: () => void) {
    if (action === "delete_post" || action === "delete_message" || action === "deactivate_user") {
      const labels: Record<string, [string, string]> = {
        delete_post: ["Delete this post?", "The post is removed for good and the user is notified."],
        delete_message: ["Delete this message?", "The message is removed from the chat for good."],
        deactivate_user: [`Disable ${report.reported_user.username}'s account?`, "They won't be able to sign in and push notifications to their phone stop. You can turn the account back on from the Users page."],
      };
      const ok = await confirm({ title: labels[action][0], body: labels[action][1], confirmLabel: "Yes, do it", tone: "danger" });
      if (!ok) return;
    }
    try {
      await post(`/admin/social-reports/${report.id}/resolve/`, { action });
      toast.show("Report resolved.");
      reload();
      onChanged();
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  return (
    <>
      <DataTable<SocialReportRow>
        endpoint="/admin/social-reports/"
        initialFilters={{ status: "open" }}
        searchPlaceholder="Text or username"
        filters={[
          { param: "status", label: "All reports", options: STATUS_FILTER },
          { param: "target", label: "Posts and chat", options: [{ value: "post", label: "Posts only" }, { value: "message", label: "Chat only" }] },
          { param: "reason", label: "All reasons", options: [{ value: "harmful", label: "Unsafe or offensive" }, { value: "spam", label: "Spam or fake" }] },
        ]}
        emptyText="No open reports."
        bulkActions={(ids, reload, clear) => (
          <Button
            kind="approve"
            onClick={async () => {
              await post("/admin/social-reports/review/", { ids });
              toast.show("Marked as reviewed.");
              clear();
              reload();
            onChanged();
            }}
          >
            ✓ Mark reviewed (no action)
          </Button>
        )}
        columns={[
          {
            key: "content",
            header: "Reported content",
            render: (r, reload) => (
              <div className="report-content">
                <p className="quote">{r.post?.text || r.message?.text || r.content || <em>(achievement post)</em>}</p>
                <p className="meta-line">
                  {r.post ? "Feed post" : "Chat message"} by{" "}
                  <Link to={`/users/${r.reported_user.id}`} onClick={(e) => e.stopPropagation()}>
                    {r.reported_user.username}
                  </Link>
                  {!r.reported_user.is_active ? " (disabled)" : ""}, reported by {r.reporter.username} {ago(r.created_at)}
                </p>
                <div className="row-actions row-actions--below">
                  {r.message ? <Button onClick={() => setContextFor(r)}>View chat</Button> : null}
                  {r.post && !r.post.is_hidden ? <Button onClick={() => resolve(r, "hide_post", reload)}>Hide</Button> : null}
                  {r.post?.is_hidden ? <Button onClick={() => resolve(r, "unhide_post", reload)}>Unhide</Button> : null}
                  {r.post ? (
                    <Button kind="danger" onClick={() => resolve(r, "delete_post", reload)}>
                      Delete post
                    </Button>
                  ) : null}
                  {r.message ? (
                    <Button kind="danger" onClick={() => resolve(r, "delete_message", reload)}>
                      Delete message
                    </Button>
                  ) : null}
                  {r.reported_user.is_active ? (
                    <Button kind="danger" onClick={() => resolve(r, "deactivate_user", reload)}>
                      Disable user
                    </Button>
                  ) : null}
                  {r.status === "open" ? (
                    <Button kind="ghost" onClick={() => resolve(r, "dismiss", reload)}>
                      Dismiss
                    </Button>
                  ) : null}
                </div>
              </div>
            ),
          },
          { key: "reason", header: "Reason", render: (r) => (r.reason === "harmful" ? <Pill tone="bad">Unsafe</Pill> : <Pill tone="warn">Spam</Pill>) },
          { key: "count", header: "Reports", align: "right", hideOnMobile: true, render: (r) => r.reports_on_target },
          {
            key: "status",
            header: "Status",
            hideOnMobile: true,
            render: (r) => (r.status === "open" ? <Pill tone="warn">Open</Pill> : <Pill tone="good">Reviewed</Pill>),
          },
        ]}
      />
      <ChatContext report={contextFor} onClose={() => setContextFor(null)} />
    </>
  );
}

function ChatContext({ report, onClose }: { report: SocialReportRow | null; onClose: () => void }) {
  const { data, loading } = useFetch<{ messages: { id: number; sender: string; text: string; created_at: string; reported: boolean }[] }>(
    report ? `/admin/social-reports/${report.id}/context/` : null,
  );
  return (
    <Modal open={report !== null} title="Messages around the reported one" onClose={onClose} wide>
      <p className="modal-note">As the Privacy Policy says, only the 10 messages before and after the reported one are shown. Viewing them is recorded in the audit log.</p>
      {loading && !data ? <Loading /> : null}
      <ol className="chat-context">
        {data?.messages.map((m) => (
          <li key={m.id} className={m.reported ? "is-reported" : undefined}>
            <span className="strong">{m.sender}</span> <small>{dateTime(m.created_at)}</small>
            <p>{m.text}</p>
            {m.reported ? <Pill tone="bad">Reported</Pill> : null}
          </li>
        ))}
      </ol>
    </Modal>
  );
}

function ContentReports({ onChanged }: { onChanged: () => void }) {
  const toast = useToast();
  return (
    <DataTable<ContentReportRow>
      endpoint="/admin/content-reports/"
      initialFilters={{ status: "open" }}
      searchPlaceholder="Content or username"
      filters={[
        { param: "status", label: "All reports", options: STATUS_FILTER },
        { param: "kind", label: "Tasks and coach lines", options: [{ value: "task", label: "Task" }, { value: "coach", label: "Coach line" }] },
        { param: "source", label: "AI and template", options: [{ value: "ai", label: "AI plan" }, { value: "template", label: "Template plan" }] },
      ]}
      emptyText="No open AI reports."
      bulkActions={(ids, reload, clear) => (
        <Button
          kind="approve"
          onClick={async () => {
            await post("/admin/content-reports/review/", { ids });
            toast.show("Marked as reviewed. If you spotted an unsafe pattern, add a rule to the guardrails.");
            clear();
            reload();
            onChanged();
          }}
        >
          ✓ Mark reviewed
        </Button>
      )}
      columns={[
        {
          key: "content",
          header: "Content",
          render: (r) => (
            <div className="report-content">
              <p className="quote">{r.content}</p>
              <p className="meta-line">
                {r.kind === "task" ? "Task" : "Coach line"}, {r.source === "ai" ? "AI plan" : "template plan"}, {r.user.username}, {ago(r.created_at)}
              </p>
            </div>
          ),
        },
        { key: "reason", header: "Reason", render: (r) => (r.reason === "harmful" ? <Pill tone="bad">Unsafe</Pill> : <Pill tone="warn">Wrong or unhelpful</Pill>) },
        { key: "status", header: "Status", render: (r) => (r.status === "open" ? <Pill tone="warn">Open</Pill> : <Pill tone="good">Reviewed</Pill>) },
      ]}
    />
  );
}

function CoachReports({ onChanged }: { onChanged: () => void }) {
  const toast = useToast();
  return (
    <DataTable<CoachReportRow>
      endpoint="/admin/coach-reports/"
      initialFilters={{ reviewed: "false" }}
      searchPlaceholder="Reply or username"
      filters={[{ param: "reviewed", label: "All", options: [{ value: "false", label: "Not reviewed" }, { value: "true", label: "Reviewed" }] }]}
      emptyText="No reported coach replies."
      bulkActions={(ids, reload, clear) => (
        <Button
          kind="approve"
          onClick={async () => {
            await post("/admin/coach-reports/review/", { ids });
            toast.show("Marked as reviewed.");
            clear();
            reload();
            onChanged();
          }}
        >
          ✓ Mark reviewed
        </Button>
      )}
      columns={[
        {
          key: "talk",
          header: "Conversation",
          render: (r) => (
            <div className="report-content">
              {r.question ? <p className="meta-line">User: {r.question}</p> : null}
              <p className="quote">Coach: {r.text}</p>
              <p className="meta-line">
                {r.user.username}, {ago(r.created_at)}
              </p>
            </div>
          ),
        },
        { key: "status", header: "Status", render: (r) => (r.report_reviewed ? <Pill tone="good">Reviewed</Pill> : <Pill tone="warn">Pending</Pill>) },
      ]}
    />
  );
}

function HiddenPosts() {
  const toast = useToast();
  const confirm = useConfirm();
  return (
    <DataTable<PostRow>
      endpoint="/admin/posts/"
      baseQuery={{ is_hidden: "true" }}
      searchPlaceholder="Text or username"
      emptyText="No hidden posts."
      columns={[
        {
          key: "text",
          header: "Post",
          render: (p) => (
            <div className="report-content">
              <p className="quote">{p.text || <em>(achievement post)</em>}</p>
              <p className="meta-line">
                {p.user.username}, {p.reports} reports, {ago(p.created_at)}
              </p>
            </div>
          ),
        },
      ]}
      actions={(p, reload) => (
        <>
          <Button
            onClick={async () => {
              try {
                await post(`/admin/posts/${p.id}/unhide/`);
                toast.show("Post is back in the feed.");
                reload();
              } catch (err) {
                toast.show(messageOf(err), "error");
              }
            }}
          >
            Unhide
          </Button>
          <Button
            kind="danger"
            onClick={async () => {
              if (!(await confirm({ title: "Delete this post?", confirmLabel: "Delete", tone: "danger" }))) return;
              await del(`/admin/posts/${p.id}/`);
              toast.show("Post deleted.");
              reload();
            }}
          >
            Delete
          </Button>
        </>
      )}
    />
  );
}

