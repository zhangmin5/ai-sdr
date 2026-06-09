import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api, setAuthToken, clearAuthToken } from '../api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);

  const isAuthenticated = !!user && !!token;

  // On mount: check localStorage for token and validate
  useEffect(() => {
    const storedToken = localStorage.getItem('salesforge_token');
    if (storedToken) {
      setAuthToken(storedToken);
      setToken(storedToken);
      api.auth.getMe()
        .then((data) => {
          setUser(data?.user ?? data);
        })
        .catch(() => {
          // Token invalid, clear it
          clearAuthToken();
          localStorage.removeItem('salesforge_token');
          setToken(null);
          setUser(null);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = useCallback(async (email, password) => {
    const data = await api.auth.login({ email, password });
    const newToken = data?.token ?? data?.access_token;
    if (newToken) {
      localStorage.setItem('salesforge_token', newToken);
      setAuthToken(newToken);
      setToken(newToken);
      setUser(data?.user ?? { email });
    } else {
      setUser(data?.user ?? { email });
    }
    return data;
  }, []);

  const register = useCallback(async (email, password, fullName) => {
    const data = await api.auth.register({ email, password, full_name: fullName });
    const newToken = data?.token ?? data?.access_token;
    if (newToken) {
      localStorage.setItem('salesforge_token', newToken);
      setAuthToken(newToken);
      setToken(newToken);
      setUser(data?.user ?? { email, full_name: fullName });
    } else {
      setUser(data?.user ?? { email, full_name: fullName });
    }
    return data;
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('salesforge_token');
    clearAuthToken();
    setToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, token, login, register, logout, loading, isAuthenticated }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
