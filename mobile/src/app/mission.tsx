import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, Text, TextInput, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import { parseDMY, toDMY } from "../lib/dates";
import type { Mission } from "../lib/types";
import { Button } from "../ui/Button";
import { HeroCard } from "../ui/HeroCard";
import { gradients } from "../ui/gradients";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

export default function MissionScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [mission, setMission] = useState<Mission | null | undefined>(undefined);
  const [title, setTitle] = useState("");
  const [date, setDate] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const result = await api.mission();
      setMission(result.mission);
      if (result.mission) {
        setTitle(result.mission.title);
        setDate(toDMY(result.mission.target_date));
      }
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
  }, [load]);

  async function save() {
    const iso = parseDMY(date);
    if (!iso) {
      show(t("dateInvalid"));
      return;
    }
    setBusy(true);
    try {
      const result = await api.saveMission(title.trim(), iso);
      setMission(result.mission);
      show(t("saved"));
    } catch (err) {
      show(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setBusy(true);
    try {
      await api.deleteMission();
      setMission(null);
      setTitle("");
      setDate("");
    } catch (err) {
      show(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <StackScreen title={t("tileMission")} emoji="🎯" overlay={toast.node}>
      {mission === undefined ? (
        <ActivityIndicator color={colors.ink} />
      ) : (
        <>
          <HeroCard colors={gradients.ink} sticker="🎯">
            {mission ? (
              <>
                <Text style={styles.big}>{mission.days_left}</Text>
                <Txt variant="heading" style={styles.white}>
                  {mission.days_left === 0 ? t("missionToday", { title: mission.title }) : t("missionChip", { title: mission.title, n: mission.days_left })}
                </Txt>
              </>
            ) : (
              <Txt style={styles.white}>{t("missionIntro")}</Txt>
            )}
          </HeroCard>
          <View style={styles.card}>
            <TextInput value={title} onChangeText={setTitle} placeholder={t("missionNamePh")} placeholderTextColor={colors.pencil} maxLength={60} style={styles.input} />
            <TextInput
              value={date}
              onChangeText={setDate}
              placeholder={t("missionDatePh")}
              placeholderTextColor={colors.pencil}
              keyboardType="numbers-and-punctuation"
              maxLength={10}
              style={styles.input}
            />
            <Button label={t("missionSave")} onPress={() => void save()} loading={busy} disabled={title.trim().length < 3 || date.length < 8} />
            {mission ? <Button label={t("missionRemove")} kind="quiet" onPress={() => void remove()} /> : null}
          </View>
        </>
      )}
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  big: { color: "#FFFFFF", fontFamily: fonts.handBold, fontSize: 64, lineHeight: 72 },
  white: { color: "#FFFFFF" },
  card: { backgroundColor: colors.white, borderRadius: 18, padding: 14, gap: 10, borderWidth: 1, borderColor: colors.rule },
  input: {
    backgroundColor: colors.paper,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: colors.rule,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontFamily: fonts.body,
    fontSize: 16,
    color: colors.ink,
  },
});
