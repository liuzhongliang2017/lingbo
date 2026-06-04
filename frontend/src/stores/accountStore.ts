/**
 * 平台账号 store
 */

import { create } from 'zustand';
import type { PlatformAccount } from '@/types/account';
import { listBilibiliAccounts } from '@/lib/bilibili';

interface AccountStore {
  accounts: PlatformAccount[];
  loading: boolean;
  error: string | null;
  lastFetched: number | null;
  fetchAccounts: (force?: boolean) => Promise<void>;
  reset: () => void;
}

const STALE_MS = 60_000; // 1 分钟缓存

export const useAccountStore = create<AccountStore>((set, get) => ({
  accounts: [],
  loading: false,
  error: null,
  lastFetched: null,

  fetchAccounts: async (force = false) => {
    const { lastFetched, loading } = get();
    if (loading) return;
    if (!force && lastFetched && Date.now() - lastFetched < STALE_MS) return;
    set({ loading: true, error: null });
    try {
      const accounts = await listBilibiliAccounts();
      set({ accounts, loading: false, lastFetched: Date.now() });
    } catch (e) {
      const msg = e instanceof Error ? e.message : '获取账号失败';
      set({ loading: false, error: msg });
    }
  },

  reset: () => set({ accounts: [], loading: false, error: null, lastFetched: null }),
}));
