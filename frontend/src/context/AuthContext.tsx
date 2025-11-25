import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { authAPI, setToken, removeToken, getToken } from '../services/api';
import { User } from '../types';

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: { email: string; password: string; name: string; phone?: string }) => Promise<void>;
  logout: () => Promise<void>;
  updateUser: (data: { name?: string; phone?: string; preferred_language?: string }) => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    try {
      const token = await getToken();
      if (token) {
        const response = await authAPI.getMe();
        setUser(response.data);
      }
    } catch (error) {
      await removeToken();
    } finally {
      setIsLoading(false);
    }
  };

  const login = async (email: string, password: string) => {
    const response = await authAPI.login({ email, password });
    await setToken(response.data.token);
    setUser(response.data.user);
  };

  const register = async (data: { email: string; password: string; name: string; phone?: string }) => {
    const response = await authAPI.register(data);
    await setToken(response.data.token);
    setUser(response.data.user);
  };

  const logout = async () => {
    await removeToken();
    setUser(null);
  };

  const updateUser = async (data: { name?: string; phone?: string; preferred_language?: string }) => {
    const response = await authAPI.updateMe(data);
    setUser(response.data);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: !!user,
        login,
        register,
        logout,
        updateUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
