/**
 * Zustand auth store
 */

import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import type { AuthState, User } from '@/types/user';
import { fetchCurrentUser, logout as doLogout } from '@/lib/auth';

interface AuthStore extends AuthState {
  setUser: (u: User | null) => void;
  setToken: (t: string | null) => void;
  setLoading: (b: boolean) => void;
  refreshUser: () => Promise<void>;
  logout: () => void;
  reset: () => void;
}

export const useAuthStore = create<AuthStore>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: false,

      setUser: (user) => set({ user, isAuthenticated: !!user }),
      setToken: (token) => set({ token }),
      setLoading: (isLoading) => set({ isLoading }),

      refreshUser: async () => {
        set({ isLoading: true });
        try {
          const user = await fetchCurrentUser();
          set({ user, isAuthenticated: true, isLoading: false });
        } catch {
          set({ user: null, isAuthenticated: false, isLoading: false, token: null });
        }
      },

      logout: () => {
        doLogout();
        set({ user: null, token: null, isAuthenticated: false });
      },

      reset: () => set({ user: null, token: null, isAuthenticated: false, isLoading: false }),
    }),
    {
      name: 'lingbo-auth',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        user: state.user,
        token: state.token,
        isAuthenticated: state.isAuthenticated,
      }),
    },
  ),
);
