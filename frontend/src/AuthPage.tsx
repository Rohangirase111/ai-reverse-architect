import { useState, type FormEvent } from "react";
import { loginAccount, registerAccount, type AuthResponse } from "./api";
import "./AuthPage.css";

type AuthPageProps = {
  onSignedIn: (auth: AuthResponse) => void;
};

export function AuthPage({ onSignedIn }: AuthPageProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const isRegister = mode === "register";

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const auth = isRegister
        ? await registerAccount(email, displayName, password)
        : await loginAccount(email, password);
      onSignedIn(auth);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit}>
        <h1>Reverse Architect</h1>
        <p className="auth-subtitle">{isRegister ? "Create an account" : "Log in to continue"}</p>

        {isRegister && (
          <label>
            Display name
            <input
              type="text"
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
              minLength={2}
              maxLength={100}
              required
            />
          </label>
        )}

        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            maxLength={254}
            required
          />
        </label>

        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            minLength={isRegister ? 8 : 1}
            maxLength={200}
            required
          />
        </label>

        {error && <p className="auth-error" role="alert">{error}</p>}

        <button type="submit" disabled={busy}>
          {busy ? "Please wait..." : isRegister ? "Create account" : "Log in"}
        </button>

        <button
          type="button"
          className="auth-switch"
          onClick={() => {
            setError("");
            setMode(isRegister ? "login" : "register");
          }}
        >
          {isRegister ? "Already have an account? Log in" : "New here? Create an account"}
        </button>
      </form>
    </main>
  );
}