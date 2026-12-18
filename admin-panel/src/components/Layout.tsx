import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "../lib/auth";
import { useCountsRefresh, useFetch } from "../lib/hooks";
import { Button } from "./ui";

type Counts = { moderation: number; programs: number; push_failed_24h: number };

const NAV: { group: string; items: { to: string; label: string; count?: keyof Counts }[] }[] = [
  {
    group: "Daily",
    items: [
      { to: "/", label: "Overview" },
      { to: "/moderation", label: "Moderation", count: "moderation" },
      { to: "/notifications", label: "Notifications", count: "push_failed_24h" },
    ],
  },
  {
    group: "People",
    items: [
      { to: "/users", label: "Users" },
      { to: "/plans", label: "Daily plans" },
      { to: "/posts", label: "Feed posts" },
    ],
  },
  {
    group: "App content",
    items: [
      { to: "/personas", label: "Role models" },
      { to: "/challenges", label: "21-day challenges" },
      { to: "/programs", label: "Creator programs", count: "programs" },
      { to: "/organizations", label: "Colleges & companies" },
    ],
  },
  {
    group: "Competition",
    items: [
      { to: "/leagues", label: "Leagues" },
      { to: "/duels", label: "Duels" },
      { to: "/squads", label: "Squads" },
      { to: "/seasons", label: "Seasons" },
      { to: "/badges", label: "Badges" },
    ],
  },
  {
    group: "Activity",
    items: [
      { to: "/journeys", label: "90-day journeys" },
      { to: "/focus", label: "Focus timer" },
      { to: "/missions", label: "Missions" },
    ],
  },
  {
    group: "System",
    items: [
      { to: "/audit", label: "Audit log" },
      { to: "/system", label: "Server status" },
    ],
  },
];

export function Layout() {
  const { me, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const { data: counts, reload } = useFetch<Counts>("/admin/counts/");
  useCountsRefresh(reload);

  useEffect(() => {
    setOpen(false);
    void reload();
  }, [location.pathname, reload]);

  useEffect(() => {
    const timer = window.setInterval(() => void reload(), 120_000);
    return () => window.clearInterval(timer);
  }, [reload]);

  // Mobile drawer: Escape se band
  useEffect(() => {
    if (!open) return undefined;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <div className={`app${open ? " nav-open" : ""}`}>
      <a href="#main" className="skip-link">
        Skip to content
      </a>
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-name">RoleUp</span>
          <span className="brand-sub">Admin panel</span>
        </div>
        <nav aria-label="Main">
          {NAV.map((group) => (
            <div key={group.group} className="nav-group">
              <p className="nav-group-label">{group.group}</p>
              {group.items.map((item) => {
                const count = item.count && counts ? counts[item.count] : 0;
                return (
                  <NavLink key={item.to} to={item.to} end={item.to === "/"} className="nav-link">
                    <span>{item.label}</span>
                    {count ? (
                      <span className="nav-count" aria-label={`${count} pending`}>
                        {count}
                      </span>
                    ) : null}
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>
        <div className="sidebar-foot">
          <p>
            {me?.username}
            {me?.is_superuser ? <small> (superuser)</small> : <small> (staff)</small>}
          </p>
          <Button kind="ghost" onClick={signOut}>
            Sign out
          </Button>
        </div>
      </aside>
      {open ? <button type="button" className="nav-backdrop" aria-label="Close menu" onClick={() => setOpen(false)} /> : null}
      <div className="topbar">
        <button type="button" className="menu-btn" onClick={() => setOpen((v) => !v)} aria-expanded={open} aria-label="Menu">
          ☰
        </button>
        <span className="brand-name">RoleUp</span>
      </div>
      <main id="main" className="main" tabIndex={-1}>
        <Outlet />
      </main>
    </div>
  );
}
