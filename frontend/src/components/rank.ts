export interface Option {
  code: string;
  label: string;
  system?: string;
  unit?: string;
  aliases?: string[];
}

function distance(a: string, b: string) {
  const row = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    let previous = row[0];
    row[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const keep = row[j];
      row[j] = Math.min(row[j] + 1, row[j - 1] + 1, previous + (a[i - 1] === b[j - 1] ? 0 : 1));
      previous = keep;
    }
  }
  return row[b.length];
}

/** 0 exact code or label · 1 prefix · 2 alias · 3 contained or similar spelling · null no match. */
export function score(option: Option, query: string): number | null {
  const q = query.trim().toLowerCase();
  if (!q) return 3;
  const label = option.label.toLowerCase();
  const code = option.code.toLowerCase();
  const aliases = (option.aliases ?? []).map((a) => a.toLowerCase());
  if (label === q || code === q) return 0;
  const words = label.split(/[^a-z0-9]+/);
  if (label.startsWith(q) || code.startsWith(q) || words.some((w) => w.startsWith(q))) return 1;
  if (aliases.some((a) => a.startsWith(q))) return 2;
  if (label.includes(q)) return 3;
  if (q.length >= 4 && !/^\d/.test(q)) {
    const allowed = q.length >= 7 ? 2 : 1;
    const near = [...words, ...aliases].some((w) => w.length >= 3 && Math.min(distance(q, w), distance(q, w.slice(0, q.length))) <= allowed);
    if (near) return 3.5;
  }
  return null;
}

export function rank<T extends Option>(options: T[], query: string): T[] {
  return options
    .map((option, index) => ({ option, index, value: score(option, query) }))
    .filter((r): r is { option: T; index: number; value: number } => r.value !== null)
    .sort((a, b) => a.value - b.value || a.index - b.index)
    .map((r) => r.option);
}
