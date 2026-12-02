import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Admin } from "./Admin";
import { ResultPage, Session, Setup, Vehicles } from "./Consultation";
import Home from "./Home";
import "./style.css";
import { api, err } from "./types";
import { Alert, Footer, Header, Load, Side } from "./ui";
import { Dashboard, Docs, HistoryPage, Knowledge } from "./Workspace";
function App() {
  const [hash, route] = useState(location.hash.slice(1) || "/"),
    [ready, setReady] = useState(false),
    [admin, auth] = useState(false),
    [error, msg] = useState(""),
    [retry, again] = useState(0);
  useEffect(() => {
    const fn = () => {
      route(location.hash.slice(1) || "/");
      window.scrollTo(0, 0);
    };
    addEventListener("hashchange", fn);
    return () => removeEventListener("hashchange", fn);
  }, []);
  useEffect(() => {
    msg("");
    api<{ admin: boolean }>("/workspace", "POST")
      .then((x) => {
        auth(x.admin);
        setReady(true);
      })
      .catch((e) => msg(err(e)));
  }, [retry]);
  const [path, q] = hash.split("?"),
    [page, id] = path.slice(1).split("/");
  const pages: Record<string, React.ReactNode> = {
    dashboard: <Dashboard />,
    vehicles: <Vehicles />,
    diagnosis: <Setup key={hash} query={new URLSearchParams(q)} />,
    history: <HistoryPage />,
    knowledge: <Knowledge />,
    docs: <Docs />,
    admin: <Admin authorized={admin} auth={auth} />,
    session: <Session key={id} id={id} />,
    report: <ResultPage key={id} id={id} />,
    explain: <ResultPage key={id} id={id} trace />,
  };
  return (
    <>
      <a
        href="#main"
        className="skip"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("main")?.focus();
        }}
      >
        Skip to content
      </a>
      <Header path={path} />
      {!page ? (
        <main id="main" tabIndex={-1}>
          <Home />
        </main>
      ) : (
        <div className="bound workspace">
          <Side path={path} />
          <main className="content" id="main" tabIndex={-1}>
            {!ready ? (
              error ? (
                <Alert>
                  {error}{" "}
                  <button onClick={() => again(retry + 1)}>Retry</button>
                </Alert>
              ) : (
                <Load />
              )
            ) : (
              pages[page] || (
                <div className="panel">
                  <h1>Page not found</h1>
                  <a href="#/">Return to overview</a>
                </div>
              )
            )}
          </main>
        </div>
      )}
      <Footer />
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
