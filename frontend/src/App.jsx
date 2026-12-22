import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import { useAuth } from "./context/AuthContext";
import Admin from "./pages/Admin";
import Assistant from "./pages/Assistant";
import Dashboard from "./pages/Dashboard";
import FrontDesk from "./pages/FrontDesk";
import Login from "./pages/Login";
import MyBookings from "./pages/MyBookings";
import Register from "./pages/Register";
import Reviews from "./pages/Reviews";
import Rooms from "./pages/Rooms";

const STAFF = ["ADMIN", "MANAGER", "RECEPTIONIST"];

function Home() {
  const { user, isStaff } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={isStaff ? "/dashboard" : "/rooms"} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
        <Route path="/" element={<Home />} />
        <Route path="/rooms" element={<Rooms />} />
        <Route path="/assistant" element={<ProtectedRoute roles={["CUSTOMER"]}><Assistant /></ProtectedRoute>} />
        <Route path="/my-bookings" element={<ProtectedRoute roles={["CUSTOMER"]}><MyBookings /></ProtectedRoute>} />
        <Route path="/reviews" element={<ProtectedRoute roles={["CUSTOMER"]}><Reviews /></ProtectedRoute>} />
        <Route path="/dashboard" element={<ProtectedRoute roles={STAFF}><Dashboard /></ProtectedRoute>} />
        <Route path="/front-desk" element={<ProtectedRoute roles={STAFF}><FrontDesk /></ProtectedRoute>} />
        <Route path="/admin" element={<ProtectedRoute roles={["ADMIN"]}><Admin /></ProtectedRoute>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
