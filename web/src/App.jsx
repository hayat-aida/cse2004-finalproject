import { useEffect, useState } from "react";
import Translate from "./pages/Translate.jsx";
import Contribute from "./pages/Contribute.jsx";
import Review from "./pages/Review.jsx";
import Record from "./pages/Record.jsx";

// Simple page switching with the URL hash (#translate, #contribute, #review),
// so no router library is needed.
const PAGES = {
  translate: { label: "Translate", Component: Translate },
  contribute: { label: "Add sentences", Component: Contribute },
  record: { label: "Record voices", Component: Record },
  review: { label: "Review", Component: Review },
};

function currentPage() {
  const name = window.location.hash.slice(1);
  return name in PAGES ? name : "translate";
}

export default function App() {
  const [page, setPage] = useState(currentPage);

  useEffect(() => {
    const onHash = () => {
      setPage(currentPage());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const { Component } = PAGES[page];

  return (
    <>
      <header className="topbar">
        <div className="wrap topbar-inner">
          <a className="brand" href="#translate">
            <span className="brand-mark" aria-hidden="true">ጌ</span>
            <span className="brand-text">
              Gey Sinan <small>Harari translator</small>
            </span>
          </a>
          <nav className="nav" aria-label="Main">
            {Object.entries(PAGES).map(([key, { label }]) => (
              <a key={key} href={`#${key}`} className={key === page ? "active" : ""}
                aria-current={key === page ? "page" : undefined}>
                {label}
              </a>
            ))}
          </nav>
        </div>
      </header>

      <main className="wrap">
        <Component />
      </main>

      <footer className="wrap footer">
        <p>Translations of a low-resource language can be wrong. Check important text with a fluent speaker.</p>
      </footer>
    </>
  );
}
