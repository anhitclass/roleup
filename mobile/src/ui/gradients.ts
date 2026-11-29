export type Gradient = readonly [string, string];

export const gradients = {
  ink: ["#2A3B85", "#141D4A"],
  fire: ["#FF9A3C", "#E8414A"],
  gold: ["#F7C948", "#E0890B"],
  level: ["#3CC48E", "#137355"],
  chat: ["#7B61FF", "#2B4FBF"],
  silver: ["#D5DDEA", "#8C99B3"],
  bronze: ["#F0B27A", "#A85F32"],
} as const satisfies Record<string, Gradient>;

/** amount > 0 halka, < 0 gehra. */
export function shade(hex: string, amount: number): string {
  const raw = hex.replace("#", "");
  const full = raw.length === 3 ? raw.split("").map((c) => c + c).join("") : raw.slice(0, 6);
  const num = parseInt(full, 16);
  const channel = (shift: number) => {
    const value = (num >> shift) & 255;
    const next = amount < 0 ? value * (1 + amount) : value + (255 - value) * amount;
    return Math.max(0, Math.min(255, Math.round(next)));
  };
  return `#${[16, 8, 0].map((shift) => channel(shift).toString(16).padStart(2, "0")).join("")}`;
}

export function personaGradient(color?: string | null): Gradient {
  const base = color || "#1D2B64";
  return [shade(base, 0.1), shade(base, -0.4)];
}

export function styleGradient(style: string, color?: string | null): Gradient {
  if (style === "fire") return gradients.fire;
  if (style === "gold") return gradients.gold;
  if (style === "level") return gradients.level;
  return personaGradient(color);
}
