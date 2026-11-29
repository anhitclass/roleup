import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Share, StyleSheet, Text, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import type { Referral } from "../lib/types";
import { Button } from "../ui/Button";
import { HeroCard } from "../ui/HeroCard";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

const COLORS = ["#66BB6A", "#2E7D32"] as const;

export default function InviteScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [data, setData] = useState<Referral | null>(null);

  const load = useCallback(async () => {
    try {
      setData(await api.referral());
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <StackScreen title={t("tileInvite")} emoji="🤝" colors={COLORS} overlay={toast.node}>
      {!data ? (
        <ActivityIndicator color={colors.ink} />
      ) : (
        <>
          <HeroCard colors={COLORS} sticker="🤝">
            <Txt style={styles.white}>{t("inviteCode")}</Txt>
            <Text style={styles.code} selectable>
              {data.code}
            </Text>
          </HeroCard>
          <Txt>{t("inviteIntro")}</Txt>
          <Button label={t("inviteShare")} onPress={() => void Share.share({ message: data.share_text })} />
          <View style={styles.card}>
            <Txt variant="bodyMedium">{t("inviteStats", { invited: data.invited, rewarded: data.rewarded })}</Txt>
          </View>
        </>
      )}
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  white: { color: "#FFFFFF" },
  code: { color: "#FFFFFF", fontFamily: fonts.bodyBold, fontSize: 40, letterSpacing: 6 },
  card: { backgroundColor: colors.white, borderRadius: 18, padding: 14, borderWidth: 1, borderColor: colors.rule },
});
