import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { getAccessToken, setAccessToken } from "../api/client";
import { authApi, profileApi } from "../api/services";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadProfile = useCallback(async () => {
    if (!getAccessToken()) {
      setProfile(null);
      setLoading(false);
      return;
    }
    try {
      const res = await profileApi.get();
      setProfile(res.data);
    } catch {
      setAccessToken("");
      setProfile(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  const login = async (email, password) => {
    const res = await authApi.login(email, password);
    setAccessToken(res.data.access);
    await loadProfile();
    return res.data.user;
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } finally {
      setAccessToken("");
      setProfile(null);
    }
  };

  const user = profile?.user || null;
  const isAdmin = user?.role_code === "ADMIN" || user?.role_code === "SUPER_ADMIN";
  const isSuperAdmin = user?.role_code === "SUPER_ADMIN";

  return (
    <AuthContext.Provider value={{ user, profile, loading, isAdmin, isSuperAdmin, login, logout, refreshProfile: loadProfile }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
