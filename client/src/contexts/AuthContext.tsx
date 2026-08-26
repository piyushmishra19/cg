import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  type ReactNode,
} from 'react';
import { UserRole } from '@caregate/shared';
import { AuthUser, getDashboardPath } from '@/lib/auth';
import { DEMO_ACCOUNTS, DEMO_PASSWORD, mapApiUser } from '@/lib/roles';
import { caregateApi } from '@/services/api';
import { http, UNAUTHORIZED_EVENT } from '@/services/http';

interface AuthContextType {
  user: AuthUser | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  loginAsRole: (role: UserRole) => Promise<void>;
  register: (input: {
    email: string;
    password: string;
    firstName: string;
    lastName: string;
    role: UserRole;
    phone?: string;
  }) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const bootToken = http.getToken();
    if (!bootToken) {
      setIsLoading(false);
      return;
    }

    caregateApi.auth
      .me()
      .then((response) => {
        if (cancelled || http.getToken() !== bootToken) return;
        if (response.data) {
          setUser(mapApiUser(response.data));
        } else {
          http.setToken(null);
        }
      })
      .catch(() => {
        if (cancelled || http.getToken() !== bootToken) return;
        http.setToken(null);
        setUser(null);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const onUnauthorized = () => setUser(null);
    window.addEventListener(UNAUTHORIZED_EVENT, onUnauthorized);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, onUnauthorized);
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const response = await caregateApi.auth.login(email, password);
    if (!response.data?.token) {
      throw new Error(response.error ?? 'Login failed');
    }
    http.setToken(response.data.token);
    setUser(mapApiUser(response.data.user));
  }, []);

  const loginAsRole = useCallback(
    async (role: UserRole) => {
      await login(DEMO_ACCOUNTS[role], DEMO_PASSWORD);
    },
    [login],
  );

  const register = useCallback(async (input: {
    email: string;
    password: string;
    firstName: string;
    lastName: string;
    role: UserRole;
    phone?: string;
  }) => {
    const response = await caregateApi.auth.register({
      email: input.email,
      password: input.password,
      first_name: input.firstName,
      last_name: input.lastName,
      role: input.role,
      phone: input.phone || undefined,
    });
    if (!response.data?.token) {
      throw new Error(response.error ?? 'Registration failed');
    }
    http.setToken(response.data.token);
    setUser(mapApiUser(response.data.user));
  }, []);

  const logout = useCallback(() => {
    http.setToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: !!user,
        login,
        loginAsRole,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}

export { getDashboardPath };
