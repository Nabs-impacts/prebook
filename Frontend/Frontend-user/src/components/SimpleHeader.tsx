import { Link } from "react-router-dom";

export function SimpleHeader() {
  return (
    <header className="site-header">
      <div className="container site-header-inner">
        <Link to="/" className="brand">
          Prebook
        </Link>
        <Link to="/downloads/resend" className="nav-link">
          Retrouver mon achat
        </Link>
      </div>
    </header>
  );
}
