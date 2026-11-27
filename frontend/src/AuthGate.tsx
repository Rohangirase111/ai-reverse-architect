import { useEffect, useState } from "react";
import App from "./App";
import { AuthPage } from "./AuthPage";
import { fetchCurrentUser, logoutAccount, type AuthResponse, type AuthUser } from "./api";

// Shows the login screen first. After sign-in, it shows the existing app.
export function AuthGate() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    // Ask the backend whether a saved token is still valid.
    let active = true;
    fetchCurrentUser()
      .then((current) => {
        if (active) setUser(current);
      })
      .catch(() => {
        if (active) setUser(null);
      })
      .finally(() => {
        if (active) setChecking(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (checking) {
    return (
      <main className="auth-page">
        <p>Checking your session...</p>
      </main>
    );
  }

  if (!user) {
    return <AuthPage onSignedIn={(auth: AuthResponse) => setUser(auth.user)} />;
  }

  return (
    <>
      <button
        type="button"
        className="auth-logout"
        onClick={async () => {
          await logoutAccount();
          setUser(null);
        }}
      >
        Log out
      </button>
      <App />
    </>
  );
}