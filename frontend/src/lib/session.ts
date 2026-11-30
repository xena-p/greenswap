"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { LoginResponse } from "./api";

const SESSION_KEY = "gs_user";

/** The signed-in user saved by the login page, or null. */
export function getSession(): LoginResponse | null {
  if (typeof window === "undefined") return null;
  try {
    const session = JSON.parse(localStorage.getItem(SESSION_KEY) || "null");
    return session?.token && session?.user_id ? session : null;
  } catch {
    return null;
  }
}

export function saveSession(data: LoginResponse) {
  try {
    localStorage.setItem(SESSION_KEY, JSON.stringify(data));
  } catch {}
}

export function clearSession() {
  try {
    localStorage.removeItem(SESSION_KEY);
  } catch {}
}

/**
 * Use on pages under /<page>/[userId]. Sends signed-out visitors to the sign-in
 * page, and anyone viewing another user's URL to their own page instead.
 * Returns the session once it's confirmed, otherwise null.
 */
export function useRequireSession(userId: string, page: string) {
  const router = useRouter();
  const [session, setSession] = useState<LoginResponse | null>(null);

  useEffect(() => {
    const current = getSession();
    if (!current) {
      router.replace("/");
      return;
    }
    if (userId && current.user_id !== userId) {
      router.replace(`/${page}/${current.user_id}`);
      return;
    }
    setSession(current);
  }, [userId, page, router]);

  return session;
}
