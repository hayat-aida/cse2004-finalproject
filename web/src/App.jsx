import { Link, Navigate, NavLink, Route, Routes } from "react-router-dom";
import Translate from "./pages/Translate.jsx";
import Dictionary from "./pages/Dictionary.jsx";
import Contribute from "./pages/Contribute.jsx";
import Review from "./pages/Review.jsx";

export default function App() {
  return (
    <>
      <header className="topbar">
        <div className="wrap topbar-inner">
          <Link className="brand" to="/">
            <span className="brand-mark" aria-hidden="true">ጌ</span>
            <span className="brand-text">
              Gey Sinan <small>Harari translator</small>
            </span>
          </Link>
          <nav className="nav" aria-label="Main">
            <NavLink to="/" end>Translate</NavLink>
            <NavLink to="/dictionary">Dictionary</NavLink>
            <NavLink to="/contribute">Contribute</NavLink>
            <NavLink to="/review">Review</NavLink>
          </nav>
        </div>
      </header>

      <main className="wrap">
        <Routes>
          <Route path="/" element={<Translate />} />
          <Route path="/dictionary" element={<Dictionary />} />
          <Route path="/contribute" element={<Contribute />} />
          <Route path="/review" element={<Review />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      <footer className="wrap footer">
        <p>Translations of a low-resource language can be wrong. Check important text with a fluent speaker.</p>
      </footer>
    </>
  );
}
