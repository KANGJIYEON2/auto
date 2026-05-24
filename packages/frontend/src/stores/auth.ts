import { create } from "zustand";
import api from "../api/client";

interface AuthState {
  token: string | null;
  user: { id: number; email: string; name: string } | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  logout: () => void;
  loadUser: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: localStorage.getItem("token"),
  user: null,

  login: async (email, password) => {
    const { data } = await api.post("/auth/login", { email, password });
    localStorage.setItem("token", data.access_token);
    set({ token: data.access_token });
  },

  register: async (email, password, name) => {
    await api.post("/auth/register", { email, password, name });
  },

  logout: () => {
    localStorage.removeItem("token");
    set({ token: null, user: null });
  },

  loadUser: async () => {
    try {
      const { data } = await api.get("/auth/me");
      set({ user: data });
    } catch {
      set({ token: null, user: null });
      localStorage.removeItem("token");
    }
  },
}));
