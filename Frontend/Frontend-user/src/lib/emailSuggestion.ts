const COMMON_EMAIL_DOMAINS: readonly string[] = [
  "gmail.com",
  "yahoo.com",
  "yahoo.fr",
  "hotmail.com",
  "hotmail.fr",
  "outlook.com",
  "outlook.fr",
  "icloud.com",
  "live.fr",
  "orange.fr",
  "proton.me",
];

function damerauLevenshtein(a: string, b: string): number {
  const rows = a.length + 1;
  const cols = b.length + 1;
  const distances: number[][] = Array.from({ length: rows }, () =>
    Array.from({ length: cols }, () => 0),
  );
  for (let i = 0; i < rows; i += 1) {
    distances[i]![0] = i;
  }
  for (let j = 0; j < cols; j += 1) {
    distances[0]![j] = j;
  }
  for (let i = 1; i < rows; i += 1) {
    const row = distances[i]!;
    const prevRow = distances[i - 1]!;
    const prevPrevRow = distances[i - 2];
    for (let j = 1; j < cols; j += 1) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      let value = Math.min(
        prevRow[j]! + 1,
        row[j - 1]! + 1,
        prevRow[j - 1]! + cost,
      );
      if (
        i > 1 &&
        j > 1 &&
        a[i - 1] === b[j - 2] &&
        a[i - 2] === b[j - 1] &&
        prevPrevRow
      ) {
        value = Math.min(value, prevPrevRow[j - 2]! + 1);
      }
      row[j] = value;
    }
  }
  return distances[a.length]![b.length]!;
}

export function suggestEmailCorrection(email: string): string | null {
  const trimmed = email.trim();
  const at = trimmed.lastIndexOf("@");
  if (at <= 0 || at === trimmed.length - 1) {
    return null;
  }
  const local = trimmed.slice(0, at);
  const domain = trimmed.slice(at + 1).toLowerCase();
  if (!domain.includes(".") || COMMON_EMAIL_DOMAINS.includes(domain)) {
    return null;
  }
  let bestDomain: string | null = null;
  let bestDistance = Number.POSITIVE_INFINITY;
  for (const candidate of COMMON_EMAIL_DOMAINS) {
    const distance = damerauLevenshtein(domain, candidate);
    if (distance < bestDistance) {
      bestDistance = distance;
      bestDomain = candidate;
    }
  }
  const threshold = domain.length >= 8 ? 2 : 1;
  if (bestDomain === null || bestDistance > threshold || bestDistance === 0) {
    return null;
  }
  return `${local}@${bestDomain}`;
}
