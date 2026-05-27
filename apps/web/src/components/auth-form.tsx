"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const { setSession } = useAuth();
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    if (mode === "register" && password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setSubmitting(true);
    try {
      const payload =
        mode === "login"
          ? await api.login({ email, password })
          : await api.register({ email, full_name: fullName, password });
      setSession(payload.access_token, payload.user);
      router.push(payload.user.preferred_genres.length ? "/home" : "/onboarding");
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Unable to authenticate");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={submit} className="rounded-[2rem] border border-white/70 bg-white/90 p-8 shadow-card">
      <h1 className="font-display text-4xl font-semibold text-ink">{mode === "login" ? "Welcome back" : "Create your account"}</h1>
      <p className="mt-3 text-sm text-ink/65">
        {mode === "login"
          ? "Sign in to see collaborative, content, and LLM-assisted recommendations."
          : "Start with movies today and reuse the platform later for products or articles."}
      </p>
      <div className="mt-8 space-y-4">
        {mode === "register" ? (
          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-ink">Full name</span>
            <input
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              className="w-full rounded-2xl border border-ink/10 bg-sand/50 px-4 py-3 outline-none transition focus:border-surf"
              placeholder="Maya Chen"
              required
            />
          </label>
        ) : null}
        <label className="block">
          <span className="mb-2 block text-sm font-semibold text-ink">Email</span>
          <input
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            type="email"
            className="w-full rounded-2xl border border-ink/10 bg-sand/50 px-4 py-3 outline-none transition focus:border-surf"
            placeholder="maya@recforge.dev"
            required
          />
        </label>
        <label className="block">
          <span className="mb-2 block text-sm font-semibold text-ink">Password</span>
          <input
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            type="password"
            className="w-full rounded-2xl border border-ink/10 bg-sand/50 px-4 py-3 outline-none transition focus:border-surf"
            placeholder="••••••••"
            minLength={mode === "register" ? 8 : undefined}
            required
          />
          {mode === "register" && (
            <p className="mt-1 text-xs text-ink/50">Minimum 8 characters</p>
          )}
        </label>
      </div>
      {error ? <p className="mt-4 rounded-2xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}
      <button
        type="submit"
        disabled={submitting}
        className="mt-6 w-full rounded-full bg-ink px-5 py-3 text-sm font-semibold text-white transition hover:bg-ink/90 disabled:opacity-70"
      >
        {submitting ? "Working..." : mode === "login" ? "Sign In" : "Create Account"}
      </button>
    </form>
  );
}

