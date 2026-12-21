"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { ApiError, apiFetch } from "@/lib/api";
import { clearSession, getAccessToken } from "@/lib/auth-session";
import { saveFlashMessage } from "@/lib/flash-message";
import { Button } from "./ui/button";

export function LogoutButton({ className = "" }: { className?: string }) {
  const router = useRouter();
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleLogout() {
    setIsSubmitting(true);
    const token = getAccessToken();
    try {
      if (token) await apiFetch("/logout/", { method: "POST", token });
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 401)) {
        saveFlashMessage({ message: "ログアウトできませんでした。", variant: "error" });
        setIsSubmitting(false);
        return;
      }
    }
    clearSession();
    router.replace("/login/");
  }

  return (
    <Button
      type="button"
      variant="simple"
      className={className}
      isLoading={isSubmitting}
      onClick={handleLogout}
    >
      ログアウト
    </Button>
  );
}
