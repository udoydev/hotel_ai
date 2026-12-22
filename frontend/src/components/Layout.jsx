import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const roleLabel = { ADMIN: "Administrator", MANAGER: "Manager", RECEPTIONIST: "Receptionist", CUSTOMER: "Guest" };

export default function Layout() {
  const { user, logout, isStaff } = useAuth();
  const nav = useNavigate();
  const links = isStaff
    ? [["/dashboard", "Dashboard"], ["/front-desk", "Front desk"], ["/rooms", "Find rooms"],
       ...(user.role === "ADMIN" ? [["/admin", "Administration"]] : [])]
    : [["/rooms", "Find rooms"], ["/assistant", "Assistant"], ["/my-bookings", "My bookings"], ["/reviews", "Reviews"]];
  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">HotelAI</div>
        <nav aria-label="Main">
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} className={({ isActive }) => (isActive ? "active" : "")}>{label}</NavLink>
          ))}
        </nav>
        <div className="who">
          <span>{user.username} · {roleLabel[user.role]}</span>
          <button className="ghost" onClick={() => { logout(); nav("/login"); }}>Sign out</button>
        </div>
      </header>
      <main><Outlet /></main>
    </div>
  );
}
