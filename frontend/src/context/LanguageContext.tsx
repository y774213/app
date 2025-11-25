import React, { createContext, useContext, useState, ReactNode } from 'react';

type Language = 'en' | 'ar';

interface LanguageContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  t: (key: string) => string;
  isRTL: boolean;
}

const translations: Record<Language, Record<string, string>> = {
  en: {
    // Navigation
    home: 'Home',
    categories: 'Categories',
    cart: 'Cart',
    profile: 'Profile',
    admin: 'Admin',
    
    // Auth
    login: 'Login',
    register: 'Register',
    email: 'Email',
    password: 'Password',
    name: 'Name',
    phone: 'Phone',
    logout: 'Logout',
    
    // Home
    featured_products: 'Featured Products',
    view_all: 'View All',
    search_products: 'Search products...',
    
    // Products
    add_to_cart: 'Add to Cart',
    out_of_stock: 'Out of Stock',
    in_stock: 'In Stock',
    sar: 'SAR',
    
    // Cart
    shopping_cart: 'Shopping Cart',
    empty_cart: 'Your cart is empty',
    subtotal: 'Subtotal',
    shipping: 'Shipping',
    free_shipping: 'Free Shipping',
    total: 'Total',
    checkout: 'Checkout',
    continue_shopping: 'Continue Shopping',
    
    // Checkout
    select_address: 'Select Address',
    add_address: 'Add Address',
    payment_method: 'Payment Method',
    place_order: 'Place Order',
    order_notes: 'Order Notes (Optional)',
    
    // Orders
    my_orders: 'My Orders',
    order_number: 'Order #',
    order_status: 'Status',
    order_date: 'Date',
    no_orders: 'No orders yet',
    
    // Profile
    edit_profile: 'Edit Profile',
    my_addresses: 'My Addresses',
    language: 'Language',
    
    // Status
    pending: 'Pending',
    confirmed: 'Confirmed',
    processing: 'Processing',
    shipped: 'Shipped',
    delivered: 'Delivered',
    cancelled: 'Cancelled',
    
    // Admin
    dashboard: 'Dashboard',
    products: 'Products',
    orders: 'Orders',
    customers: 'Customers',
    total_orders: 'Total Orders',
    total_revenue: 'Total Revenue',
    total_customers: 'Total Customers',
    low_stock: 'Low Stock',
    
    // Common
    save: 'Save',
    cancel: 'Cancel',
    delete: 'Delete',
    edit: 'Edit',
    add: 'Add',
    loading: 'Loading...',
    error: 'Error',
    success: 'Success',
    
    // Address
    title: 'Title',
    full_name: 'Full Name',
    street_address: 'Street Address',
    city: 'City',
    postal_code: 'Postal Code',
    country: 'Country',
    set_default: 'Set as Default',
  },
  ar: {
    // Navigation
    home: 'الرئيسية',
    categories: 'الفئات',
    cart: 'السلة',
    profile: 'الملف الشخصي',
    admin: 'الإدارة',
    
    // Auth
    login: 'تسجيل الدخول',
    register: 'إنشاء حساب',
    email: 'البريد الإلكتروني',
    password: 'كلمة المرور',
    name: 'الاسم',
    phone: 'الهاتف',
    logout: 'تسجيل الخروج',
    
    // Home
    featured_products: 'منتجات مميزة',
    view_all: 'عرض الكل',
    search_products: 'ابحث عن المنتجات...',
    
    // Products
    add_to_cart: 'أضف للسلة',
    out_of_stock: 'نفذ المخزون',
    in_stock: 'متوفر',
    sar: 'ر.س',
    
    // Cart
    shopping_cart: 'سلة التسوق',
    empty_cart: 'سلتك فارغة',
    subtotal: 'المجموع الفرعي',
    shipping: 'الشحن',
    free_shipping: 'شحن مجاني',
    total: 'الإجمالي',
    checkout: 'إتمام الشراء',
    continue_shopping: 'مواصلة التسوق',
    
    // Checkout
    select_address: 'اختر العنوان',
    add_address: 'إضافة عنوان',
    payment_method: 'طريقة الدفع',
    place_order: 'تأكيد الطلب',
    order_notes: 'ملاحظات الطلب (اختياري)',
    
    // Orders
    my_orders: 'طلباتي',
    order_number: 'رقم الطلب',
    order_status: 'الحالة',
    order_date: 'التاريخ',
    no_orders: 'لا توجد طلبات',
    
    // Profile
    edit_profile: 'تعديل الملف',
    my_addresses: 'عناويني',
    language: 'اللغة',
    
    // Status
    pending: 'قيد الانتظار',
    confirmed: 'مؤكد',
    processing: 'قيد التجهيز',
    shipped: 'تم الشحن',
    delivered: 'تم التوصيل',
    cancelled: 'ملغي',
    
    // Admin
    dashboard: 'لوحة التحكم',
    products: 'المنتجات',
    orders: 'الطلبات',
    customers: 'العملاء',
    total_orders: 'إجمالي الطلبات',
    total_revenue: 'إجمالي الإيرادات',
    total_customers: 'إجمالي العملاء',
    low_stock: 'مخزون منخفض',
    
    // Common
    save: 'حفظ',
    cancel: 'إلغاء',
    delete: 'حذف',
    edit: 'تعديل',
    add: 'إضافة',
    loading: 'جاري التحميل...',
    error: 'خطأ',
    success: 'نجاح',
    
    // Address
    title: 'العنوان',
    full_name: 'الاسم الكامل',
    street_address: 'عنوان الشارع',
    city: 'المدينة',
    postal_code: 'الرمز البريدي',
    country: 'الدولة',
    set_default: 'تعيين كافتراضي',
  },
};

const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>('en');

  const t = (key: string): string => {
    return translations[language][key] || key;
  };

  return (
    <LanguageContext.Provider
      value={{
        language,
        setLanguage,
        t,
        isRTL: language === 'ar',
      }}
    >
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (context === undefined) {
    throw new Error('useLanguage must be used within a LanguageProvider');
  }
  return context;
}
