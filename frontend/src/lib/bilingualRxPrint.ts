/** Bilingual (English + Hindi) A4 @media print prescription sheet generator (zero backend load). */

export interface BilingualRxInput {
  rxId?: string;
  patientName: string;
  doctorName: string;
  doctorSpecialty?: string;
  doctorRegNo?: string;
  clinicName?: string;
  medicationName: string;
  genericName?: string;
  brandName?: string;
  frequency: number;
  mealTiming?: string;
  durationDays?: number;
  dispenseQuantity?: number;
  dispenseUnit?: string;
  indication?: string;
  notes?: string;
  status?: string;
  issuedAt?: string | Date | null;
  signatureHash?: string | null;
}

export const MEAL_TIMING_BILINGUAL: Record<string, { en: string; hi: string }> = {
  before_meals: { en: "Before meals (AC)", hi: "खाने से पहले" },
  with_meals: { en: "With meals (CC)", hi: "खाने के साथ" },
  after_meals: { en: "After meals (PC)", hi: "खाने के बाद" },
  at_bedtime: { en: "At bedtime (HS)", hi: "रात को सोते समय" },
  anytime: { en: "As directed", hi: "डॉक्टर के निर्देशानुसार" },
};

export function toDosageMatrix(
  frequency: number,
  mealTiming?: string
): { pattern: string; en: string; hi: string; morning: number; afternoon: number; night: number } {
  if (frequency <= 1 && mealTiming === "at_bedtime") {
    return { pattern: "0-0-1", en: "Once at night", hi: "दिन में 1 बार — रात को", morning: 0, afternoon: 0, night: 1 };
  }
  if (frequency <= 1) {
    return { pattern: "1-0-0", en: "Once daily (Morning)", hi: "दिन में 1 बार — सुबह", morning: 1, afternoon: 0, night: 0 };
  }
  if (frequency === 2) {
    return { pattern: "1-0-1", en: "Twice daily (Morning & Night)", hi: "सुबह और रात (2 बार)", morning: 1, afternoon: 0, night: 1 };
  }
  if (frequency === 3) {
    return { pattern: "1-1-1", en: "Thrice daily", hi: "सुबह, दोपहर और रात (3 बार)", morning: 1, afternoon: 1, night: 1 };
  }
  return { pattern: "SOS / q6h", en: "Every 6 hrs / as needed", hi: "हर 6 घंटे / आवश्यकतानुसार", morning: 1, afternoon: 1, night: 1 };
}

function escapeHtml(raw: string | number | null | undefined): string {
  return String(raw ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatIst(value?: string | Date | null): string {
  const dt = value ? new Date(value) : new Date();
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  }).format(Number.isNaN(dt.getTime()) ? new Date() : dt) + " IST";
}

export function buildBilingualRxHtml(rx: BilingualRxInput): string {
  const matrix = toDosageMatrix(rx.frequency, rx.mealTiming);
  const meal = MEAL_TIMING_BILINGUAL[rx.mealTiming || "anytime"] || MEAL_TIMING_BILINGUAL.anytime;
  const issued = formatIst(rx.issuedAt);
  const statusLabel = (rx.status || (rx.signatureHash ? "signed" : "draft")).toUpperCase();
  const digestText = rx.signatureHash ? escapeHtml(rx.signatureHash) : "Unsigned draft";

  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>NIRMAYA Rx — ${escapeHtml(rx.patientName)}</title>
<style>
  body { font-family: "Segoe UI", "Nirmala UI", "Noto Sans Devanagari", Arial, sans-serif; color: #111827; margin: 24px; line-height: 1.45; }
  .hdr { background: #0b4d8c; color: #fff; padding: 16px 20px; border-radius: 8px; display: flex; justify-content: space-between; align-items: flex-start; }
  .hdr h1 { margin: 0; font-size: 18px; }
  .hdr p { margin: 3px 0 0; font-size: 12px; opacity: 0.92; }
  .meta { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 16px 0; padding: 12px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 12px; }
  table { width: 100%; border-collapse: collapse; margin-top: 14px; font-size: 13px; }
  th, td { border: 1px solid #d1d5db; padding: 10px; text-align: left; vertical-align: top; }
  th { background: #f0f6ff; color: #0b4d8c; font-size: 12px; }
  .dose { font-family: monospace; font-size: 15px; font-weight: 700; color: #0b4d8c; }
  .slots { display: flex; gap: 6px; margin-top: 4px; font-size: 11px; }
  .slot { padding: 2px 6px; border-radius: 4px; border: 1px solid #d1d5db; background: #f9fafb; }
  .slot.on { background: #ecfdf5; border-color: #10b981; color: #065f46; font-weight: 700; }
  .notes { margin-top: 14px; font-size: 12px; padding: 10px 12px; border-left: 3px solid #0b4d8c; background: #f8fafc; }
  .ftr { margin-top: 24px; padding-top: 12px; border-top: 1px dashed #9ca3af; font-size: 11px; color: #4b5563; }
  .no-print { margin-top: 18px; }
  @media print { .no-print { display: none; } body { margin: 12mm; } }
</style>
</head>
<body>
  <div class="hdr">
    <div>
      <h1>NIRMAYA | Prescription (पर्ची / नुस्खा)</h1>
      <p>${escapeHtml(rx.clinicName || "Independent Pilot Clinic")}</p>
    </div>
    <div style="text-align:right;font-size:12px;">
      <div><strong>${escapeHtml(statusLabel)}</strong></div>
      <div>${escapeHtml(issued)}</div>
    </div>
  </div>

  <div class="meta">
    <div><strong>Patient (मरीज़):</strong> ${escapeHtml(rx.patientName)}<br/><strong>Rx ID:</strong> ${escapeHtml(rx.rxId || "Preview")}</div>
    <div><strong>Doctor (डॉक्टर):</strong> ${escapeHtml(rx.doctorName)} ${rx.doctorSpecialty ? `(${escapeHtml(rx.doctorSpecialty)})` : ""}<br/><strong>Reg. No.:</strong> ${escapeHtml(rx.doctorRegNo || "Pending Verification")}</div>
  </div>

  ${rx.indication ? `<div style="font-size:12px;margin-bottom:8px;"><strong>Diagnosis / Indication (निदान):</strong> ${escapeHtml(rx.indication)}</div>` : ""}

  <table>
    <thead>
      <tr>
        <th>Medicine (दवाई)</th>
        <th>Dosage Schedule (खुराक: सुबह-दोपहर-रात)</th>
        <th>Timing (समय)</th>
        <th>Duration / Qty (अवधि / मात्रा)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>
          <strong>${escapeHtml(rx.medicationName)}</strong>
          ${rx.genericName ? `<div style="font-size:11px;color:#4b5563;">Generic: ${escapeHtml(rx.genericName)}</div>` : ""}
          ${rx.brandName ? `<div style="font-size:11px;color:#4b5563;">Indian Brand: ${escapeHtml(rx.brandName)}</div>` : ""}
        </td>
        <td>
          <div class="dose">${escapeHtml(matrix.pattern)}</div>
          <div>${escapeHtml(matrix.en)} / ${escapeHtml(matrix.hi)}</div>
          <div class="slots">
            <span class="slot ${matrix.morning ? "on" : ""}">सुबह ${matrix.morning || 0}</span>
            <span class="slot ${matrix.afternoon ? "on" : ""}">दोपहर ${matrix.afternoon || 0}</span>
            <span class="slot ${matrix.night ? "on" : ""}">रात ${matrix.night || 0}</span>
          </div>
        </td>
        <td>${escapeHtml(meal.en)}<br/><span>${escapeHtml(meal.hi)}</span></td>
        <td>${rx.durationDays ? `${escapeHtml(rx.durationDays)} days (${escapeHtml(rx.durationDays)} दिन)` : "As directed"}${rx.dispenseQuantity ? `<br/>Qty: ${escapeHtml(rx.dispenseQuantity)} ${escapeHtml(rx.dispenseUnit || "")}` : ""}</td>
      </tr>
    </tbody>
  </table>

  ${rx.notes ? `<div class="notes"><strong>Instructions (निर्देश):</strong> ${escapeHtml(rx.notes)}</div>` : ""}

  <div class="ftr">
    <div><strong>SHA-256 Digest:</strong> <span style="font-family:monospace;word-break:break-all;">${digestText}</span></div>
    <div style="margin-top:4px;">Pilot clinical document — not Aadhaar eSign notarized. For urgent care call 108 / 112.</div>
  </div>
  <div class="no-print"><button onclick="window.print()" style="padding:8px 16px;background:#0b4d8c;color:#fff;border:none;border-radius:6px;cursor:pointer;">Print / Save as PDF</button></div>
</body>
</html>`;
}

export function openBilingualRxPrint(rx: BilingualRxInput): void {
  const win = window.open("", "_blank", "width=840,height=920");
  if (!win) return;
  win.document.open();
  win.document.write(buildBilingualRxHtml(rx));
  win.document.close();
  win.focus();
  setTimeout(() => win.print(), 250);
}
