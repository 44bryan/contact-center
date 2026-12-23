/** Choosing a new password: after an administrator's reset, and from My Account. */
import { useMutation } from "@tanstack/react-query";
import { Button, Field, Form, Input, toast } from "./ui";
import { api, setToken } from "../lib/api";
import { useApp } from "../lib/app";

export function ChangePasswordForm({ onDone, forced }: { onDone?: () => void; forced?: boolean }) {
  const { t, refresh } = useApp();
  const change = useMutation({
    mutationFn: (v: Record<string, any>) => {
      if (v.next !== v.again) throw new Error(t("The two new passwords are not the same."));
      return api<{ access_token: string }>("/auth/me/password", { body: { current_password: v.current, new_password: v.next } });
    },
    onSuccess: async (r) => { setToken(r.access_token); toast("Password changed"); await refresh(); onDone?.(); },
  });
  return (
    <Form error={change.error} onSubmit={(v) => change.mutate(v)}>
      <Field label={forced ? "Temporary password" : "Current password"}><Input name="current" type="password" required autoComplete="current-password" autoFocus={forced} /></Field>
      <Field label="New password" hint="At least 10 characters, with a capital letter and a number."><Input name="next" type="password" required minLength={10} pattern="(?=.*[A-Z])(?=.*[0-9]).{10,}" autoComplete="new-password" /></Field>
      <Field label="New password again"><Input name="again" type="password" required autoComplete="new-password" /></Field>
      <div><Button type="submit" kind="primary" busy={change.isPending}>Change password</Button></div>
    </Form>
  );
}
