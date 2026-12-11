import { useCallback, useEffect, useRef, useState } from "react";
import { ActivityIndicator } from "react-native";

import { useI18n } from "../i18n";
import type { StringKey } from "../i18n/strings";
import { api, messageOf } from "../lib/api";
import { shareViewAsImage } from "../lib/share";
import type { Pillar, Wrapped } from "../lib/types";
import { Button } from "../ui/Button";
import { personaGradient } from "../ui/gradients";
import { ShareCard, type CardRef } from "../ui/ShareCard";
import { StackScreen } from "../ui/StackScreen";
import { colors } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

const PILLAR_KEYS: Record<Pillar, StringKey> = {
  body: "pillarBody",
  mind: "pillarMind",
  skill: "pillarSkill",
  discipline: "pillarDiscipline",
};

export default function WrappedScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [data, setData] = useState<Wrapped | null>(null);
  const [sharing, setSharing] = useState(false);
  const card = useRef<CardRef>(null);

  const load = useCallback(async () => {
    try {
      setData(await api.wrapped());
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
  }, [load]);

  async function share() {
    setSharing(true);
    try {
      await shareViewAsImage(card, t("tileWrapped"));
    } catch {
      show(t("shareFailed"));
    } finally {
      setSharing(false);
    }
  }

  return (
    <StackScreen title={t("tileWrapped")} emoji="📊" colors={["#FFB74D", "#F4511E"]} overlay={toast.node}>
      {!data ? (
        <ActivityIndicator color={colors.ink} />
      ) : (
        <>
          {data.tasks_done === 0 ? <Txt variant="small">{t("wrappedEmpty")}</Txt> : null}
          <ShareCard
            ref={card}
            colors={personaGradient(data.persona_color)}
            emoji={data.persona_emoji}
            title={t("wrappedHeading", { name: data.username, month: data.label })}
            subtitle={data.top_pillar ? t("wrappedTopPillar", { pillar: t(PILLAR_KEYS[data.top_pillar]) }) : data.persona_name}
            stats={[
              { label: t("wrappedTasks"), value: String(data.tasks_done) },
              { label: t("wrappedPoints"), value: String(data.points) },
              { label: t("wrappedDays"), value: String(data.active_days) },
              { label: t("wrappedStreak"), value: `🔥 ${data.best_streak}` },
              { label: t("wrappedFocus"), value: `⏱️ ${data.focus_minutes}` },
              { label: t("wrappedBadges"), value: `🏅 ${data.badges}` },
            ]}
            footer={t("wrappedFooter")}
          />
          <Button label={t("shareCard")} onPress={() => void share()} loading={sharing} />
        </>
      )}
    </StackScreen>
  );
}

