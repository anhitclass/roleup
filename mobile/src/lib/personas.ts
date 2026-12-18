import type { StringKey } from "../i18n";
import type { PersonaCategory, PersonaMini } from "./types";

/** Role model picker ke sections: pehle aam role models, phir "Sarkari Naukri". */
export const PERSONA_SECTIONS: { key: PersonaCategory; title: StringKey; note: StringKey }[] = [
  { key: "general", title: "personaSectionGeneral", note: "personaSectionGeneralNote" },
  { key: "govt", title: "personaSectionGovt", note: "personaSectionGovtNote" },
];

export function groupPersonas<T extends PersonaMini>(personas: T[]): { key: PersonaCategory; title: StringKey; note: StringKey; items: T[] }[] {
  return PERSONA_SECTIONS.map((section) => ({
    ...section,
    items: personas.filter((persona) => (persona.category ?? "general") === section.key),
  })).filter((section) => section.items.length > 0);
}
