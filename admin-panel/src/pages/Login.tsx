import { useState, type FormEvent } from "react";

import { Button, Field, TextInput } from "../components/ui";
import { messageOf } from "../lib/api";
import { useAuth } from "../lib/auth";

export function Login() {
  const { signIn, status, signOut } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await signIn(username.trim(), password);
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-page">
      <form className="login-card" onSubmit={submit}>
        <h1 className="brand-name brand-name--big">RoleUp</h1>
        <p className="login-note">Admin panel. Only staff accounts can sign in here.</p>
        {status === "forbidden" ? (
          <div className="error-box" role="alert">
            <p>This account is not a staff account. Ask a superuser to turn on “Staff” for it on the Users page.</p>
            <Button kind="ghost" onClick={signOut}>
              Sign in with another account
            </Button>
          </div>
        ) : null}
        <Field label="Username">
          {(id) => <TextInput id={id} value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required autoFocus />}
        </Field>
        <Field label="Password">
          {(id) => (
            <TextInput id={id} type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
          )}
        </Field>
        {error ? (
          <p className="field-error" role="alert">
            {error}
          </p>
        ) : null}
        <Button kind="primary" type="submit" busy={busy} className="btn--block">
          Sign in
        </Button>
        <p className="login-help">
          Create the first admin account on the server: <code>python manage.py createsuperuser</code>
        </p>
      </form>
    </div>
  );
}
