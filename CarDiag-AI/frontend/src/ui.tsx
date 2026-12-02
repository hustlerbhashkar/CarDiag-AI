import {
  Activity,
  BatteryCharging,
  BookOpen,
  Boxes,
  CarFront,
  CircleHelp,
  Disc3,
  Gauge,
  History,
  LayoutDashboard,
  LibraryBig,
  LoaderCircle,
  Menu,
  Power,
  Scan,
  ScanLine,
  Settings2,
  ShieldCheck,
  SlidersHorizontal,
  Thermometer,
  TriangleAlert,
  X,
  Zap,
} from "lucide-react";
import React, { useEffect, useState } from "react";
import { api, err, systems } from "./types";
export const icons = [
  Power,
  Zap,
  BatteryCharging,
  Thermometer,
  Disc3,
  Settings2,
  ScanLine,
  Gauge,
  CircleHelp,
];
export const descriptions = [
  "Starting, combustion and idle issues",
  "Charging and power delivery",
  "12 V battery and starting power",
  "Temperature and coolant issues",
  "Pedal feel, noise and fluid levels",
  "Gear changes and fluid levels",
  "Cranking and starter response",
  "Power loss and exhaust symptoms",
  "Narrow down an unfamiliar issue",
];
export const topLinks = [
  ["Overview", "/"],
  ["Dashboard", "/dashboard"],
  ["Knowledge base", "/knowledge"],
  ["Documentation", "/docs"],
];
export const navLinks = [
  ["Dashboard", "/dashboard", LayoutDashboard],
  ["New diagnosis", "/diagnosis", ScanLine],
  ["My vehicles", "/vehicles", CarFront],
  ["History", "/history", History],
  ["Knowledge base", "/knowledge", LibraryBig],
  ["Documentation", "/docs", BookOpen],
  ["Administration", "/admin", ShieldCheck],
] as const;
export function useData<T>(url: string) {
  const [data, set] = useState<T>(),
    [error, setError] = useState(""),
    [ver, refresh] = useState(0);
  useEffect(() => {
    let live = true;
    set(undefined);
    setError("");
    api<T>(url)
      .then((x) => {
        if (live) set(x);
      })
      .catch((e) => {
        if (live) setError(err(e));
      });
    return () => {
      live = false;
    };
  }, [url, ver]);
  return { data, error, reload: () => refresh((n) => n + 1), set };
}
export function Logo() {
  return (
    <a className="brand" href="#/" aria-label="CarDiag-AI home">
      <span className="brand-icon">
        <Activity size={25} strokeWidth={3} />
      </span>
      <span>
        CarDiag<span className="cyan">-AI</span>
      </span>
    </a>
  );
}
export function Header({ path }: { path: string }) {
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(false), [path]);
  return (
    <header className="top">
      <div className="bound top-inner">
        <Logo />
        <nav aria-label="Primary" className="desktop-nav">
          {topLinks.map(([n, l]) => (
            <a key={l} className={path === l ? "active" : ""} href={"#" + l}>
              {n}
            </a>
          ))}
        </nav>
        <div className="top-actions">
          <a className="btn small" href="#/diagnosis">
            <ScanLine size={16} />
            Start Diagnosis
          </a>
          <button
            className="hamb"
            aria-expanded={open}
            aria-label="Toggle navigation"
            onClick={() => setOpen(!open)}
          >
            {open ? <X /> : <Menu />}
          </button>
        </div>
      </div>
      {open && (
        <nav className="mobile-nav">
          {[["Overview", "/"], ...navLinks].map(([n, l]) => (
            <a key={l} href={"#" + l}>
              {n}
            </a>
          ))}
        </nav>
      )}
    </header>
  );
}
export function Side({ path }: { path: string }) {
  return (
    <aside className="side">
      <p className="eyebrow">Workspace</p>
      {navLinks.map(([n, l, I]) => (
        <a key={l} className={path === l ? "selected" : ""} href={"#" + l}>
          <I size={18} />
          {n}
        </a>
      ))}
    </aside>
  );
}
export function PageTitle({
  tag,
  title,
  sub,
}: {
  tag: string;
  title: string;
  sub?: string;
}) {
  return (
    <div className="page-title">
      <p className="eyebrow">{tag}</p>
      <h1>{title}</h1>
      {sub && <p>{sub}</p>}
    </div>
  );
}
export function Alert({ children }: { children: React.ReactNode }) {
  return (
    <div role="alert" className="alert">
      <TriangleAlert size={19} />
      <span>{children}</span>
    </div>
  );
}
export function Load({ error }: { error?: string }) {
  return error ? (
    <Alert>{error}</Alert>
  ) : (
    <div className="load" role="status">
      <LoaderCircle className="spin" />
      Loading…
    </div>
  );
}
export function Empty({
  icon: Icon = Scan,
  title,
  children,
}: {
  icon?: typeof Scan;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="empty">
      <Icon size={28} />
      <h3>{title}</h3>
      {children}
    </div>
  );
}
export function Systems({
  items = systems,
  onPick,
  selected,
}: {
  items?: string[];
  onPick: (s: string) => void;
  selected?: string;
}) {
  return (
    <div className="systems">
      {items.map((n) => {
        const i = systems.indexOf(n),
          Icon = icons[i];
        return (
          <button
            type="button"
            aria-pressed={selected === n}
            onClick={() => onPick(n)}
            key={n}
            className={"system " + (selected === n ? "chosen" : "")}
          >
            <span className="sys-icon">
              <Icon size={23} />
            </span>
            <span>
              <strong>{n}</strong>
              <small>{descriptions[i]}</small>
            </span>
          </button>
        );
      })}
    </div>
  );
}
export function Footer() {
  return (
    <footer>
      <div className="bound foot">
        <Logo />
        <p>
          Academic diagnostic aid. Leave hazardous inspections and repairs to a
          qualified mechanic.
        </p>
        <div>
          <a href="#/docs">Documentation</a>
          <a href="#/admin">Admin</a>
        </div>
      </div>
    </footer>
  );
}
export const featureList = [
  [
    SlidersHorizontal,
    "Adaptive questions",
    "Each answer narrows the next question to a relevant symptom.",
  ],
  [
    Boxes,
    "Explainable inference",
    "Follow the facts and rules behind every supported fault.",
  ],
  [
    ShieldCheck,
    "Evidence-aware reports",
    "Review uncertainty, safety alerts and next steps in one report.",
  ],
] as const;
export function jumpFeatures() {
  document.getElementById("systems")?.scrollIntoView({ behavior: "smooth" });
}
