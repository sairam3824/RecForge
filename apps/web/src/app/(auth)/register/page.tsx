import { AppShell } from "@/components/app-shell";
import { AuthForm } from "@/components/auth-form";

export default function RegisterPage() {
  return (
    <AppShell>
      <div className="mx-auto max-w-lg">
        <AuthForm mode="register" />
      </div>
    </AppShell>
  );
}

