import { useEffect, useState } from "react";
import App from "./App";
import { AuthPage } from "./AuthPage";
import { LandingPage } from "./LandingPage";
import {
  fetchCurrentUser,
  logoutAccount,
  type AuthResponse,
  type AuthUser,
} from "./api";

// Signed-out visitors see the landing page first, then the sign-in form.
// Signed-in users see the app, which opens on the dashboard.
export function AuthGate() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [checking, setChecking] = useState(true);
  const [showSignIn, setShowSignIn] = useState(false);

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

  async function handleSignOut() {
    await logoutAccount();
    setUser(null);
    setShowSignIn(false);
  }

  if (checking) {
    return (
      <main className="auth-page">
        <p>Checking your session...</p>
      </main>
    );
  }

  if (!user) {
    if (!showSignIn) {
      return (
        <LandingPage
          onSignIn={() => setShowSignIn(true)}
          onCreateAccount={() => setShowSignIn(true)}
        />
      );
    }
    return <AuthPage onSignedIn={(auth: AuthResponse) => setUser(auth.user)} />;
  }

  return <App onSignOut={handleSignOut} />;
}