import axios from 'axios';
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

const API_URL = process.env.EXPO_PUBLIC_BACKEND_URL || '';

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Token storage helpers
export const getToken = async (): Promise<string | null> => {
  if (Platform.OS === 'web') {
    return localStorage.getItem('auth_token');
  }
  return await SecureStore.getItemAsync('auth_token');
};

export const setToken = async (token: string): Promise<void> => {
  if (Platform.OS === 'web') {
    localStorage.setItem('auth_token', token);
  } else {
    await SecureStore.setItemAsync('auth_token', token);
  }
};

export const removeToken = async (): Promise<void> => {
  if (Platform.OS === 'web') {
    localStorage.removeItem('auth_token');
  } else {
    await SecureStore.deleteItemAsync('auth_token');
  }
};

// Request interceptor to add token
api.interceptors.request.use(
  async (config) => {
    const token = await getToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Auth APIs
export const authAPI = {
  register: (data: { email: string; password: string; name: string; phone?: string; preferred_language?: string }) =>
    api.post('/auth/register', data),
  login: (data: { email: string; password: string }) =>
    api.post('/auth/login', data),
  getMe: () => api.get('/auth/me'),
  updateMe: (data: { name?: string; phone?: string; preferred_language?: string }) =>
    api.put('/auth/me', data),
};

// Category APIs
export const categoryAPI = {
  getAll: (activeOnly = true) =>
    api.get(`/categories?active_only=${activeOnly}`),
};

// Product APIs
export const productAPI = {
  getAll: (params?: { category_id?: string; search?: string; featured_only?: boolean }) =>
    api.get('/products', { params }),
  getById: (id: string) => api.get(`/products/${id}`),
};

// Cart APIs
export const cartAPI = {
  get: () => api.get('/cart'),
  add: (data: { product_id: string; quantity: number; specifications?: Record<string, string> }) =>
    api.post('/cart/add', data),
  update: (itemId: string, quantity: number) =>
    api.put(`/cart/update/${itemId}?quantity=${quantity}`),
  remove: (itemId: string) => api.delete(`/cart/remove/${itemId}`),
  clear: () => api.delete('/cart/clear'),
};

// Address APIs
export const addressAPI = {
  getAll: () => api.get('/addresses'),
  create: (data: {
    title: string;
    full_name: string;
    phone: string;
    street_address: string;
    city: string;
    state?: string;
    postal_code: string;
    country?: string;
    is_default?: boolean;
  }) => api.post('/addresses', data),
  delete: (id: string) => api.delete(`/addresses/${id}`),
};

// Order APIs
export const orderAPI = {
  create: (data: { address_id: string; payment_method: string; notes?: string }) =>
    api.post('/orders', data),
  getAll: () => api.get('/orders'),
  getById: (id: string) => api.get(`/orders/${id}`),
};

// Admin APIs
export const adminAPI = {
  getDashboard: () => api.get('/admin/analytics/dashboard'),
  getOrders: (status?: string) =>
    api.get('/admin/orders', { params: { status } }),
  updateOrderStatus: (orderId: string, status: string) =>
    api.put(`/admin/orders/${orderId}/status`, { status }),
  getCustomers: () => api.get('/admin/customers'),
  createProduct: (data: any) => api.post('/admin/products', data),
  updateProduct: (id: string, data: any) => api.put(`/admin/products/${id}`, data),
  deleteProduct: (id: string) => api.delete(`/admin/products/${id}`),
  createCategory: (data: any) => api.post('/admin/categories', data),
  updateCategory: (id: string, data: any) => api.put(`/admin/categories/${id}`, data),
  deleteCategory: (id: string) => api.delete(`/admin/categories/${id}`),
};

export default api;
