export type CsvCell = string | number | null;

// A text a spreadsheet would run as a formula: one that starts with =, +, -, @, a tab or a carriage return (an AI
// answer that opens with "- " broke its cell in Excel, and a web page could plant one in an answer: 6 Dec 2026, the
// audit). A plain number, signed or not, is left as it is
const FORMULA = /^[=+\-@\t\r]/;
const NUMBER = /^[+-]?\d+(?:[.,]\d+)?%?$/;

/** One cell, quoted, a text that starts like a formula kept as text by a leading apostrophe. */
const cell = (value: CsvCell) => {
  const text = String(value ?? "");
  const safe = typeof value === "string" && FORMULA.test(text) && !NUMBER.test(text) ? `'${text}` : text;
  return `"${safe.replaceAll('"', '""')}"`;
};

/** The rows as CSV text, with the byte order mark that makes Excel read Cyrillic and Uzbek letters correctly. */
export function toCsv(rows: CsvCell[][]): string {
  return `﻿${rows.map((row) => row.map(cell).join(",")).join("\r\n")}`;
}

/**
 * Downloads rows as a CSV file, built in the browser from data already on the page. `filename` comes without its
 * extension: ".csv" is added here.
 */
export function downloadCsv(filename: string, rows: CsvCell[][]) {
  const url = URL.createObjectURL(new Blob([toCsv(rows)], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `${filename.replace(/\.csv$/i, "")}.csv`;
  link.click();
  URL.revokeObjectURL(url);
}
