// The addresses of all sounds: `tone-<name>`, and `<voice>/<delivery>-<phrase>` for each voice. About
// 1,500 lines of plain addresses, so sounds.ts loads this only when something is to be heard.
const found = import.meta.glob<string>('../sounds/**/*.mp3', { query: '?url&no-inline', import: 'default', eager: true });

export const urlOf = (name: string): string | undefined => found[`../sounds/${name}.mp3`];
