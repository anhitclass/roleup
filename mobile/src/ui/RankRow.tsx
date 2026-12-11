import type { ReactNode } from "react";
import { StyleSheet, Text, View } from "react-native";

import { Avatar } from "./Avatar";
import { colors, fonts } from "./theme";
import { Txt } from "./Txt";

type Person = { username: string; persona_emoji: string; persona_color?: string | null };

/** Leaderboard ki ek line: rank, avatar, naam, chhoti line, value aur (optional) button. */
export function RankRow({ rank, user, sub, value, highlight, right }: { rank?: number; user: Person; sub?: string; value?: string; highlight?: boolean; right?: ReactNode }) {
  const medal = rank === 1 ? "🥇" : rank === 2 ? "🥈" : rank === 3 ? "🥉" : null;
  return (
    <View style={[styles.row, highlight && styles.me]}>
      {rank !== undefined ? <Text style={styles.rank}>{medal ?? `#${rank}`}</Text> : null}
      <Avatar emoji={user.persona_emoji} color={user.persona_color} size={38} />
      <View style={styles.flex}>
        <Txt variant="bodyMedium" numberOfLines={1}>
          {user.username}
        </Txt>
        {sub ? (
          <Txt variant="small" numberOfLines={1}>
            {sub}
          </Txt>
        ) : null}
      </View>
      {value ? <Text style={styles.value}>{value}</Text> : null}
      {right}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: 10, paddingVertical: 8, paddingHorizontal: 10, borderRadius: 14 },
  me: { backgroundColor: "rgba(247,201,72,0.22)" },
  rank: { width: 34, textAlign: "center", fontFamily: fonts.bodyBold, fontSize: 15, color: colors.ink },
  flex: { flex: 1 },
  value: { fontFamily: fonts.bodyBold, fontSize: 15, color: colors.ink },
});
