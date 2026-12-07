const WORDS = ['One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine'];

/** 1-9 become words ("Three"), anything else stays as digits. */
export function countWord(n: number): string {
  return Number.isInteger(n) && n >= 1 && n <= 9 ? WORDS[n - 1] : String(n);
}
