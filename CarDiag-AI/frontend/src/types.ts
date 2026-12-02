export type Vehicle = {
  id: string;
  manufacturer: string;
  model: string;
  year: number;
  fuel: string;
  transmission: string;
  km: number;
};
export type Symptom = {
  key: string;
  label: string;
  question: string;
  hint: string;
  options: string[];
};
export type Fault = {
  key: string;
  name: string;
  system: string;
  severity: string;
  explanation: string;
  advice: string;
};
export type Rule = {
  code: string;
  categories: string[];
  fuels: string[];
  conditions: Record<string, string>;
  kind: "fault" | "fact";
  target: string;
  cf: number;
};
export type KB = { symptoms: Symptom[]; faults: Fault[]; rules: Rule[] };
export type Answer = {
  key: string;
  label: string;
  value: string;
  goal: string | null;
};
export type Consultation = {
  id: string;
  revision: number;
  category: string;
  vehicle: Vehicle;
  answers: Answer[];
  warnings: string[];
  question:
    | (Symptom & { goal: string | null; warnings: Record<string, string> })
    | null;
  complete: boolean;
  progress: number;
  stopped: boolean;
  final: boolean;
};
export type Finding = Fault & {
  cf: number;
  confidence: string;
  rules: string[];
  counted: string[];
};
export type Probe = {
  code: string;
  target: string;
  status: string;
  matched_text: string;
  missing_text: string;
  conflict_text: string;
  path: string[];
};
export type Report = {
  id: string;
  created: string;
  vehicle: Vehicle;
  category: string;
  results: Finding[];
  title: string;
  reason: string;
  warnings: string[];
  answers: Answer[];
  missing: string[];
  stopped: boolean;
  saved: boolean;
  trace: {
    probes: Probe[];
    derived: Record<string, string>;
    fired: string[];
    shortlist: string[];
    stages?: { observation: string; value: string; hypotheses: string[] }[];
  };
};
export type Row = {
  id: string;
  title: string;
  created: string;
  category: string;
  vehicle: Vehicle;
  confidence: string | null;
  saved: boolean;
};
export type Stats = {
  total: number;
  conclusive: number;
  saved: number;
  recent: Row[];
  frequent: [string, number][];
  trend: { date: string; sessions: number }[];
};
export const systems = [
  "Engine",
  "Electrical",
  "Battery",
  "Cooling",
  "Braking",
  "Transmission",
  "Starting",
  "Performance",
  "Other",
];
export const fuels = ["Petrol", "Diesel", "CNG", "Electric", "Hybrid"];
export const vehicleName = (v: Vehicle) =>
  [v.year, v.manufacturer, v.model].join(" ");
export const pretty = (t: string) =>
  t.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
export const dateTime = (t: string) =>
  new Date(t).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
export function go(to: string) {
  window.location.hash = to;
  window.scrollTo(0, 0);
}
export function err(e: unknown) {
  return e instanceof Error
    ? e.message
    : "Something went wrong. Please try again.";
}
export async function api<T>(
  path: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const r = await fetch("/api" + path, {
    method,
    headers: method === "GET" ? {} : { "Content-Type": "application/json" },
    body: method === "GET" ? undefined : JSON.stringify(data ?? {}),
  });
  if (!r.ok) {
    let message = "Request failed (" + r.status + ").";
    try {
      const x = await r.json();
      message = Array.isArray(x.detail)
        ? x.detail.map((d: { msg: string }) => d.msg).join(". ")
        : (x.detail ?? message);
    } catch {}
    throw new Error(message);
  }
  return r.json();
}
