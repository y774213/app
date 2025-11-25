export interface User {
  id: string;
  email: string;
  name: string;
  phone?: string;
  role: string;
  preferred_language: string;
}

export interface Category {
  id: string;
  name_en: string;
  name_ar: string;
  description_en?: string;
  description_ar?: string;
  image_url?: string;
  is_active: boolean;
  created_at: string;
}

export interface Product {
  id: string;
  name_en: string;
  name_ar: string;
  description_en: string;
  description_ar: string;
  price: number;
  sale_price?: number;
  category_id: string;
  category_name_en?: string;
  category_name_ar?: string;
  images: string[];
  stock: number;
  sku?: string;
  brand?: string;
  specifications?: Record<string, string>;
  is_active: boolean;
  is_featured: boolean;
  created_at: string;
  updated_at: string;
}

export interface CartItem {
  id: string;
  product_id: string;
  product_name_en: string;
  product_name_ar: string;
  product_image?: string;
  price: number;
  quantity: number;
  specifications?: Record<string, string>;
  subtotal: number;
}

export interface Cart {
  items: CartItem[];
  total: number;
  item_count: number;
}

export interface Address {
  id: string;
  user_id: string;
  title: string;
  full_name: string;
  phone: string;
  street_address: string;
  city: string;
  state?: string;
  postal_code: string;
  country: string;
  is_default: boolean;
}

export interface OrderItem {
  product_id: string;
  product_name_en: string;
  product_name_ar: string;
  product_image?: string;
  quantity: number;
  price: number;
  specifications?: Record<string, string>;
  subtotal: number;
}

export interface Order {
  id: string;
  order_number: string;
  user_id: string;
  items: OrderItem[];
  subtotal: number;
  shipping_fee: number;
  total: number;
  status: string;
  payment_method: string;
  payment_status: string;
  shipping_address: {
    title: string;
    full_name: string;
    phone: string;
    street_address: string;
    city: string;
    state?: string;
    postal_code: string;
    country: string;
  };
  notes?: string;
  created_at: string;
  updated_at: string;
}
