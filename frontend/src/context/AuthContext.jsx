import { createContext, useCallback, useContext, useEffect, useState } from "react";
import api, { tokens } from "../services/api";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(tokens.access));

  const loadMe = useCallback(async () => {
    try {
      const { data } = await api.get("/auth/me/");
      setUser(data);
    } catch {
      tokens.clear();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { if (tokens.access) loadMe(); }, [loadMe]);

  const login = async (username, password) => {
    const { data } = await api.post("/auth/login/", { username, password });
    tokens.set(data.access, data.refresh);
    try {
      const me = await api.get("/auth/me/");
      setUser(me.data);
    } catch (err) {
      tokens.clear();
      setUser(null);
      throw err;
    } finally {
      setLoading(false);
    }
  };
  const logout = () => { tokens.clear(); setUser(null); };

  const isStaff = ["ADMIN", "MANAGER", "RECEPTIONIST"].includes(user?.role);
  return (
    <AuthContext.Provider value={{ user, loading, login, logout, isStaff }}>
      {children}
    </AuthContext.Provider>
  );
}
