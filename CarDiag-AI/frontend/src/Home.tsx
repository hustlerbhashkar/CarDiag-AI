import { motion, useReducedMotion } from "framer-motion";
import {
  Activity,
  BookOpen,
  ChevronDown,
  FileText,
  Focus,
  Layers3,
  Scan,
  ScanLine,
  Workflow,
} from "lucide-react";
import { useState } from "react";
import { go, systems } from "./types";
import { Systems, featureList, jumpFeatures } from "./ui";
export default function Home() {
  const [all, setAll] = useState(false);
  const reduced = useReducedMotion();
  return (
    <>
      <section className="hero">
        <div className="bound hero-grid">
          <div className="hero-copy">
            <div className="hero-kicker">
              <i />
              Automotive expert system
            </div>
            <h1>
              Your Car's Problems.
              <br />
              <em>
                Diagnosed <br />
                Intelligently.
              </em>
            </h1>
            <p>
              An AI-powered automotive expert system that identifies probable
              vehicle faults through intelligent symptom analysis and
              explainable reasoning.
            </p>
            <div className="actions">
              <a className="btn" href="#/diagnosis">
                <ScanLine size={19} />
                Start Diagnosis
              </a>
              <button className="btn outline" onClick={jumpFeatures}>
                <Layers3 size={18} />
                Explore Features
              </button>
            </div>
          </div>
          <motion.figure
            className="scanner"
            initial={reduced ? false : { opacity: 0, y: 9 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65 }}
          >
            <div className="scan-grid" />
            <div className="scan-sweep" aria-hidden="true" />
            <img
              src="/vehicle-scan.webp"
              alt="Graphite sedan with a cyan diagnostic wireframe across its front wheel and bonnet"
            />
            <div className="scan-frame">
              <b />
              <b />
              <b />
              <b />
            </div>
            <figcaption>
              <div>
                <Focus size={15} /> VEHICLE SCAN
              </div>
              <span>3D VISUALIZATION</span>
            </figcaption>
            <div className="scan-foot">
              <span>
                <i />
                Vehicle systems view
              </span>
              <Activity size={20} />
            </div>
          </motion.figure>
        </div>
      </section>
      <div className="factsbar">
        <div className="bound facts-grid">
          {[
            [Scan, "09", "Diagnostic subsystems"],
            [Workflow, "Hybrid", "Inference strategy"],
            [FileText, "Traceable", "Diagnostic reports"],
          ].map(([I, v, l]) => {
            const Icon = I as typeof Scan;
            return (
              <div className="fact" key={String(l)}>
                <Icon />
                <div>
                  <b>{String(v)}</b>
                  <span>{String(l)}</span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
      <section id="systems" className="bound home-section">
        <div className="section-head">
          <div>
            <p className="eyebrow">
              <i />
              System coverage
            </p>
            <h2>Explore vehicle systems</h2>
            <p>Choose the area that best describes your vehicle’s symptoms.</p>
          </div>
          <button className="text-btn" onClick={() => setAll(!all)}>
            {all ? "Show fewer systems" : "View all 9 systems"}
            <ChevronDown
              size={16}
              style={{ transform: all ? "rotate(180deg)" : "" }}
            />
          </button>
        </div>
        <Systems
          items={all ? systems : ["Engine", "Electrical", "Cooling"]}
          onPick={(s) => go("/diagnosis?system=" + s)}
        />
      </section>
      <section className="home-panel">
        <div className="bound home-section">
          <p className="eyebrow">
            <i />
            How it works
          </p>
          <h2>From symptoms to a clear report</h2>
          <div className="feature-grid">
            {featureList.map(([I, title, copy]) => (
              <div key={title}>
                <I />
                <h3>{title}</h3>
                <p>{copy}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
      <section className="bound home-section why">
        <div>
          <p className="eyebrow">
            <i />
            Why choose CarDiag-AI
          </p>
          <h2>See the evidence behind a finding</h2>
          <p>
            Open any report to see which observations supported a rule, which
            contradicted it and which were missing. An incomplete case can end
            without a diagnosis.
          </p>
        </div>
        <div className="sample-rule">
          <p className="eyebrow">Example inference · R4</p>
          <div>
            <code>IF</code> Overheating reported + low coolant
          </div>
          <div>
            <code>THEN</code> Suspect a coolant leak or radiator fault
          </div>
          <a className="text-btn" href="#/knowledge">
            Explore the rules
          </a>
        </div>
      </section>
      <section className="bound home-section tech">
        <div>
          <p className="eyebrow">
            <i />
            Project technology
          </p>
          <h2>Inside the expert system</h2>
          <p>
            React powers the consultation. FastAPI runs the Python inference
            engine, and SQLite keeps the rules and diagnostic records.
          </p>
        </div>
        <a className="btn outline" href="#/docs">
          <BookOpen size={17} />
          Read documentation
        </a>
      </section>
    </>
  );
}
