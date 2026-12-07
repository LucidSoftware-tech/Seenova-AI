"use client";

import { useMutation } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { Modal } from "@/shared/components/modal";
import { Segmented, SegmentedButton } from "@/shared/components/segmented";
import { Button } from "@/shared/components/ui/button";
import { Hint } from "@/shared/components/hint";
import { useRouter } from "@/i18n/navigation";
import { ApiError, adminApi } from "@/shared/api/client";
import type { AdminPlanChange, AdminPlanChoice, Plan, PromptLanguage } from "@/shared/types/api";

const CHOICES: AdminPlanChoice[] = ["trial", "start", "business", "agency"];

/** What a choice does for the owner, as the backend counts it (`plan_mail.kind_of`): the email they get, if any. */
function changeOf(current: AdminPlanChoice, chosen: AdminPlanChoice): AdminPlanChange["change"] {
  if (chosen === current) return null;
  if (current === "trial") return "given";
  return chosen === "trial" ? "ended" : "changed";
}

/**
 * A project's plan on the admin page, and the control that changes it (7 Dec 2026, the user: "I can give any plan for any
 * user and if I give it must send an email to each user about their plan"). A plan lasts until it is changed again; the
 * owner is emailed every change, in their language; a plan given to a project never checked by its plan starts its first
 * check. A project Stripe keeps the plan of shows it and is changed on Stripe's side.
 */
export function PlanControl({ projectId, site, owner, plan, paid, stripe, language }: { projectId: string; site: string; owner: string | null; plan: Plan; paid: boolean; stripe: boolean; language: PromptLanguage }) {
  const t = useTranslations("Admin.plan");
  const router = useRouter();
  const current: AdminPlanChoice = paid ? plan : "trial";
  const [open, setOpen] = useState(false);
  const [chosen, setChosen] = useState<AdminPlanChoice>(current);
  const save = useMutation({
    mutationFn: () => adminApi.setPlan(projectId, chosen),
    onSuccess: () => {
      setOpen(false);
      router.refresh();
    },
  });
  const change = changeOf(current, chosen);
  const languageName = t(`languages.${language}`);
  const done = save.data;

  return (
    <div className="flex flex-col items-start gap-1">
      <span className="whitespace-nowrap">
        {t(`choices.${current}`)}
        {paid && <span className="text-muted-foreground"> · {stripe ? t("viaStripe") : t("byHand")}</span>}
      </span>
      {stripe ? (
        <Hint text={t("stripeHint")}>
          <span className="text-xs text-muted-foreground underline decoration-dotted underline-offset-2">{t("stripeLocked")}</span>
        </Hint>
      ) : (
        <Button
          size="sm"
          variant="outline"
          className="h-7 px-2 text-xs"
          onClick={() => {
            setChosen(current);
            save.reset();
            setOpen(true);
          }}
        >
          {t("change")}
        </Button>
      )}
      {done && (
        <p role="status" className="max-w-56 text-xs text-pretty text-muted-foreground">
          {done.change === null
            ? t("doneNothing")
            : done.emailed
              ? t("doneEmailed", { language: t(`languages.${done.language}`) })
              : t("doneNotEmailed")}
          {done.firstCheck && ` ${t("doneFirstCheck")}`}
        </p>
      )}

      <Modal
        open={open}
        onOpenChange={setOpen}
        title={t("title", { site })}
        description={owner ? t("owner", { owner, language: languageName }) : t("noOwner")}
        footer={
          <>
            <Button variant="outline" disabled={save.isPending} onClick={() => setOpen(false)}>
              {t("cancel")}
            </Button>
            <Button disabled={save.isPending || change === null} onClick={() => save.mutate()}>
              {save.isPending ? t("saving") : change === null ? t("confirmNone") : change === "ended" ? t("confirmEnd") : change === "given" ? t("confirmGive", { plan: t(`choices.${chosen}`) }) : t("confirmChange", { plan: t(`choices.${chosen}`) })}
            </Button>
          </>
        }
      >
        <div className="flex flex-col gap-4">
          <Segmented label={t("choiceLabel")} className="w-full flex-wrap">
            {CHOICES.map((choice) => (
              <SegmentedButton key={choice} pressed={chosen === choice} onClick={() => setChosen(choice)}>
                {t(`choices.${choice}`)}
                {choice === current && <span className="text-xs text-muted-foreground">{t("current")}</span>}
              </SegmentedButton>
            ))}
          </Segmented>
          {chosen !== "trial" && <p className="text-sm text-pretty text-muted-foreground">{t(`what.${chosen}`)}</p>}
          <p className="text-sm text-pretty">
            {change === null
              ? t("same")
              : change === "given"
                ? t("willGive", { plan: t(`choices.${chosen}`) })
                : change === "changed"
                  ? t("willChange", { plan: t(`choices.${chosen}`) })
                  : t("willEnd")}
            {change !== null && owner && ` ${t("willEmail", { language: languageName })}`}
          </p>
          {save.isError && (
            <p role="alert" className="text-sm text-negative">
              {save.error instanceof ApiError && save.error.status === 409 ? t("stripeHint") : t("failed")}
            </p>
          )}
        </div>
      </Modal>
    </div>
  );
}
