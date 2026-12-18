import { Link, Route, Routes } from "react-router-dom";

import { Layout } from "./components/Layout";
import { Loading } from "./components/ui";
import { useAuth } from "./lib/auth";
import { MetaProvider } from "./lib/meta";
import { Journeys, Focus, Missions } from "./pages/Activity";
import { Challenges, Organizations, Programs } from "./pages/AppContent";
import { Badges, Duels, LeagueDetail, Leagues, Seasons, Squads } from "./pages/Competition";
import { PlanDetail, Plans, Posts } from "./pages/Content";
import { Dashboard } from "./pages/Dashboard";
import { Login } from "./pages/Login";
import { Moderation } from "./pages/Moderation";
import { Notifications } from "./pages/Notifications";
import { PersonaEditor, Personas } from "./pages/Personas";
import { Audit, System } from "./pages/System";
import { UserDetail, Users } from "./pages/Users";

export function App() {
  const { status } = useAuth();

  if (status === "loading") {
    return (
      <div className="login-page">
        <Loading label="Opening the admin panel…" />
      </div>
    );
  }
  if (status !== "signedIn") return <Login />;

  return (
    <MetaProvider>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="moderation" element={<Moderation />} />
          <Route path="notifications" element={<Notifications />} />
          <Route path="users" element={<Users />} />
          <Route path="users/:id" element={<UserDetail />} />
          <Route path="plans" element={<Plans />} />
          <Route path="plans/:id" element={<PlanDetail />} />
          <Route path="posts" element={<Posts />} />
          <Route path="personas" element={<Personas />} />
          <Route path="personas/:id" element={<PersonaEditor />} />
          <Route path="challenges" element={<Challenges />} />
          <Route path="programs" element={<Programs />} />
          <Route path="organizations" element={<Organizations />} />
          <Route path="leagues" element={<Leagues />} />
          <Route path="leagues/:id" element={<LeagueDetail />} />
          <Route path="duels" element={<Duels />} />
          <Route path="squads" element={<Squads />} />
          <Route path="seasons" element={<Seasons />} />
          <Route path="badges" element={<Badges />} />
          <Route path="journeys" element={<Journeys />} />
          <Route path="focus" element={<Focus />} />
          <Route path="missions" element={<Missions />} />
          <Route path="audit" element={<Audit />} />
          <Route path="system" element={<System />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </MetaProvider>
  );
}

function NotFound() {
  return (
    <div className="empty-page">
      <h1 className="page-title">Page not found</h1>
      <p className="page-note">The link may be out of date.</p>
      <Link className="btn btn--primary" to="/">
        Go to Overview
      </Link>
    </div>
  );
}
