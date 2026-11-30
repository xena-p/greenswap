import axios from 'axios';
import { clearSession, getSession } from './session';

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

// ---- Types matching the Flask backend's JSON ----

export interface UserProfile {
  bio: string;
  location: string;
  avatar: string;
}

export interface UserStats {
  items_posted: number;
  items_exchanged: number;
  likes_received: number;
  rating: number;
}

export interface User {
  user_id: string;
  username: string;
  email?: string; // only returned for your own account
  profile: UserProfile;
  stats: UserStats;
}

export interface Owner {
  user_id: string;
  username: string;
  profile: UserProfile;
  stats: UserStats;
}

export type ItemStatus = 'available' | 'exchanged' | 'removed';

export interface Item {
  _id: string;
  user_id: string;
  title: string;
  description: string;
  category: string;
  condition: string;
  location: string;
  images: string[];
  status: ItemStatus;
  created_at: string;
  updated_at: string;
  likes: string[];
  likes_count: number;
  owner?: Owner;
}

export interface MatchItem {
  id: string;
  title: string;
  description: string;
  category?: string;
  location?: string;
  images: string[];
}

export interface Match {
  match_id: string;
  liked_item: MatchItem & { owner: Owner };
  user_item: MatchItem;
  status: string;
}

export interface ExchangeItemDetails {
  title: string;
  description: string;
  category?: string;
  location?: string;
  images: string[];
}

export interface ExchangeUserDetails {
  username: string;
  profile: UserProfile;
  stats?: UserStats;
}

export type ExchangeStatus = 'pending' | 'confirmed' | 'completed' | 'cancelled';

export interface Exchange {
  _id: string;
  user1_id: string;
  user2_id: string;
  item1_id: string;
  item2_id: string;
  status: ExchangeStatus;
  created_at: string;
  updated_at: string;
  completion_date: string | null;
  messages: { user_id: string; message: string; timestamp: string }[];
  item1_details?: ExchangeItemDetails;
  item2_details?: ExchangeItemDetails;
  user1_details?: ExchangeUserDetails;
  user2_details?: ExchangeUserDetails;
}

export interface LoginResponse extends User {
  token: string;
}

// ---- Helpers ----

/** Grey placeholder shown when an item or user has no image. */
export const PLACEHOLDER_IMAGE =
  'data:image/svg+xml;utf8,' +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300"><rect width="100%" height="100%" fill="#e2e8f0"/><text x="50%" y="50%" fill="#94a3b8" font-family="sans-serif" font-size="20" text-anchor="middle" dominant-baseline="middle">No photo</text></svg>'
  );

/** Turn a backend path like "/uploads/x.jpg" into a full URL; leave absolute URLs alone. */
export function assetUrl(path?: string | null): string {
  if (!path) return '';
  if (/^(https?:|data:|blob:)/.test(path)) return path;
  return `${API_BASE_URL}${path.startsWith('/') ? '' : '/'}${path}`;
}

/** First image of an item as a full URL, or the placeholder. */
export function itemImage(images?: string[]): string {
  return assetUrl(images?.[0]) || PLACEHOLDER_IMAGE;
}

/** Pull a readable message out of an axios error. */
export function errorMessage(e: unknown, fallback: string): string {
  const err = e as { response?: { data?: { error?: string } }; request?: unknown };
  if (err?.response?.data?.error) return err.response.data.error;
  if (err?.request && !err?.response) {
    // The request never got a response: backend down, wrong URL, or blocked by CORS
    return `Can't reach the server at ${API_BASE_URL}. Make sure the backend is running and this site's address is in CORS_ORIGINS.`;
  }
  return fallback;
}

// ---- Axios instance ----

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach the login token to every request.
api.interceptors.request.use((config) => {
  const token = getSession()?.token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// If the token is missing/expired, drop the session and go back to the sign-in page.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url: string = error?.config?.url || '';
    const isAuthCall = url.startsWith('/login') || url.startsWith('/signup');
    if (error?.response?.status === 401 && !isAuthCall && typeof window !== 'undefined') {
      clearSession();
      window.location.href = '/';
    }
    return Promise.reject(error);
  }
);

// ---- API calls ----

export const apiService = {
  // User endpoints
  signup: async (userData: { username: string; email: string; password: string }) => {
    const response = await api.post<{ message: string }>('/signup', userData);
    return response.data;
  },

  login: async (credentials: { email: string; password: string }) => {
    const response = await api.post<LoginResponse>('/login', credentials);
    return response.data;
  },

  getUser: async (userId: string) => {
    const response = await api.get<User>(`/user/${userId}`);
    return response.data;
  },

  updateProfile: async (userId: string, profileData: Partial<UserProfile>) => {
    const response = await api.put<{ message: string }>(`/user/${userId}/profile`, profileData);
    return response.data;
  },

  // Item endpoints
  createItem: async (itemData: {
    title: string;
    description: string;
    category: string;
    condition: string;
    location: string;
    images: string[];
  }) => {
    const response = await api.post<{ message: string; item_id: string }>('/items', itemData);
    return response.data;
  },

  /** Items available to browse for the signed-in user (excludes their own). */
  getItems: async () => {
    const response = await api.get<{ items: Item[] }>('/items');
    return response.data;
  },

  getUserItems: async (userId: string) => {
    const response = await api.get<{ items: Item[] }>(`/items/user/${userId}`);
    return response.data;
  },

  getItem: async (itemId: string) => {
    const response = await api.get<Item>(`/items/${itemId}`);
    return response.data;
  },

  likeItem: async (itemId: string) => {
    const response = await api.post<{ message: string }>(`/items/${itemId}/like`);
    return response.data;
  },

  unlikeItem: async (itemId: string) => {
    const response = await api.post<{ message: string }>(`/items/${itemId}/unlike`);
    return response.data;
  },

  passItem: async (itemId: string) => {
    const response = await api.post<{ message: string }>(`/items/${itemId}/pass`);
    return response.data;
  },

  updateItemStatus: async (itemId: string, status: ItemStatus) => {
    const response = await api.put<{ message: string }>(`/items/${itemId}/status`, { status });
    return response.data;
  },

  getLikedItems: async (userId: string) => {
    const response = await api.get<{ items: Item[] }>(`/items/liked/${userId}`);
    return response.data;
  },

  getMatches: async (userId: string) => {
    const response = await api.get<{ matches: Match[] }>(`/items/matches/${userId}`);
    return response.data;
  },

  // Image upload
  uploadImage: async (imageFile: File) => {
    const formData = new FormData();
    formData.append('image', imageFile);

    const response = await api.post<{ message: string; image_url: string }>(
      '/items/upload-image',
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    );
    return response.data;
  },

  // Exchange endpoints
  getUserExchanges: async (userId: string) => {
    const response = await api.get<{ exchanges: Exchange[] }>(`/exchanges/user/${userId}`);
    return response.data;
  },

  /** Propose a swap: your item (item1) for their item (item2). */
  createExchange: async (exchangeData: { user2_id: string; item1_id: string; item2_id: string }) => {
    const response = await api.post<{ message: string; exchange_id: string }>('/exchanges', exchangeData);
    return response.data;
  },

  updateExchangeStatus: async (exchangeId: string, status: ExchangeStatus) => {
    const response = await api.put<{ message: string }>(`/exchanges/${exchangeId}/status`, { status });
    return response.data;
  },

  completeExchange: async (exchangeId: string) => {
    const response = await api.post<{ message: string }>(`/exchanges/${exchangeId}/complete`);
    return response.data;
  },
};

export default apiService;
