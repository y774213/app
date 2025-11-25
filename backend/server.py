from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
import bcrypt
import jwt
from bson import ObjectId

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Settings
SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24 * 7  # 7 days

# Create the main app
app = FastAPI(title="Lens Beauty E-commerce API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

security = HTTPBearer()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== HELPER FUNCTIONS ====================

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

async def get_admin_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    user = await get_current_user(credentials)
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

# ==================== PYDANTIC MODELS ====================

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    phone: Optional[str] = None
    preferred_language: str = "en"  # 'en' or 'ar'

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    preferred_language: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    phone: Optional[str] = None
    role: str
    preferred_language: str
    created_at: datetime

class AddressCreate(BaseModel):
    title: str  # Home, Work, etc.
    full_name: str
    phone: str
    street_address: str
    city: str
    state: Optional[str] = None
    postal_code: str
    country: str = "Saudi Arabia"
    is_default: bool = False

class AddressResponse(BaseModel):
    id: str
    user_id: str
    title: str
    full_name: str
    phone: str
    street_address: str
    city: str
    state: Optional[str] = None
    postal_code: str
    country: str
    is_default: bool

class CategoryCreate(BaseModel):
    name_en: str
    name_ar: str
    description_en: Optional[str] = None
    description_ar: Optional[str] = None
    image_url: Optional[str] = None
    is_active: bool = True

class CategoryResponse(BaseModel):
    id: str
    name_en: str
    name_ar: str
    description_en: Optional[str] = None
    description_ar: Optional[str] = None
    image_url: Optional[str] = None
    is_active: bool
    created_at: datetime

class ProductCreate(BaseModel):
    name_en: str
    name_ar: str
    description_en: str
    description_ar: str
    price: float
    sale_price: Optional[float] = None
    category_id: str
    images: List[str] = []  # Base64 encoded images
    stock: int = 0
    sku: Optional[str] = None
    brand: Optional[str] = None
    specifications: Optional[dict] = None  # For contact lenses: power, base_curve, etc.
    is_active: bool = True
    is_featured: bool = False

class ProductUpdate(BaseModel):
    name_en: Optional[str] = None
    name_ar: Optional[str] = None
    description_en: Optional[str] = None
    description_ar: Optional[str] = None
    price: Optional[float] = None
    sale_price: Optional[float] = None
    category_id: Optional[str] = None
    images: Optional[List[str]] = None
    stock: Optional[int] = None
    sku: Optional[str] = None
    brand: Optional[str] = None
    specifications: Optional[dict] = None
    is_active: Optional[bool] = None
    is_featured: Optional[bool] = None

class ProductResponse(BaseModel):
    id: str
    name_en: str
    name_ar: str
    description_en: str
    description_ar: str
    price: float
    sale_price: Optional[float] = None
    category_id: str
    category_name_en: Optional[str] = None
    category_name_ar: Optional[str] = None
    images: List[str]
    stock: int
    sku: Optional[str] = None
    brand: Optional[str] = None
    specifications: Optional[dict] = None
    is_active: bool
    is_featured: bool
    created_at: datetime
    updated_at: datetime

class CartItemCreate(BaseModel):
    product_id: str
    quantity: int = 1
    specifications: Optional[dict] = None  # For contact lenses selections

class CartItemResponse(BaseModel):
    id: str
    product_id: str
    product_name_en: str
    product_name_ar: str
    product_image: Optional[str]
    price: float
    quantity: int
    specifications: Optional[dict] = None
    subtotal: float

class CartResponse(BaseModel):
    items: List[CartItemResponse]
    total: float
    item_count: int

class OrderItemCreate(BaseModel):
    product_id: str
    quantity: int
    price: float
    specifications: Optional[dict] = None

class OrderCreate(BaseModel):
    address_id: str
    payment_method: str  # mocked: stc_pay, apple_pay, tamara, tabby, mada, visa, mastercard
    notes: Optional[str] = None

class OrderResponse(BaseModel):
    id: str
    order_number: str
    user_id: str
    items: List[dict]
    subtotal: float
    shipping_fee: float
    total: float
    status: str
    payment_method: str
    payment_status: str
    shipping_address: dict
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class OrderStatusUpdate(BaseModel):
    status: str  # pending, confirmed, processing, shipped, delivered, cancelled

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register", response_model=dict)
async def register(user_data: UserCreate):
    # Check if email exists
    existing_user = await db.users.find_one({"email": user_data.email.lower()})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_dict = {
        "email": user_data.email.lower(),
        "password": hash_password(user_data.password),
        "name": user_data.name,
        "phone": user_data.phone,
        "role": "customer",
        "preferred_language": user_data.preferred_language,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    result = await db.users.insert_one(user_dict)
    user_id = str(result.inserted_id)
    
    # Create empty cart for user
    await db.carts.insert_one({
        "user_id": user_id,
        "items": [],
        "updated_at": datetime.utcnow()
    })
    
    # Generate token
    token = create_access_token({"user_id": user_id, "role": "customer"})
    
    return {
        "token": token,
        "user": {
            "id": user_id,
            "email": user_dict["email"],
            "name": user_dict["name"],
            "phone": user_dict["phone"],
            "role": user_dict["role"],
            "preferred_language": user_dict["preferred_language"]
        }
    }

@api_router.post("/auth/login", response_model=dict)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email.lower()})
    if not user or not verify_password(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_access_token({"user_id": str(user["_id"]), "role": user["role"]})
    
    return {
        "token": token,
        "user": {
            "id": str(user["_id"]),
            "email": user["email"],
            "name": user["name"],
            "phone": user.get("phone"),
            "role": user["role"],
            "preferred_language": user.get("preferred_language", "en")
        }
    }

@api_router.get("/auth/me", response_model=dict)
async def get_me(user = Depends(get_current_user)):
    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "name": user["name"],
        "phone": user.get("phone"),
        "role": user["role"],
        "preferred_language": user.get("preferred_language", "en")
    }

@api_router.put("/auth/me", response_model=dict)
async def update_me(update_data: UserUpdate, user = Depends(get_current_user)):
    update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
    if update_dict:
        update_dict["updated_at"] = datetime.utcnow()
        await db.users.update_one({"_id": user["_id"]}, {"$set": update_dict})
    
    updated_user = await db.users.find_one({"_id": user["_id"]})
    return {
        "id": str(updated_user["_id"]),
        "email": updated_user["email"],
        "name": updated_user["name"],
        "phone": updated_user.get("phone"),
        "role": updated_user["role"],
        "preferred_language": updated_user.get("preferred_language", "en")
    }

# ==================== ADDRESS ROUTES ====================

@api_router.post("/addresses", response_model=AddressResponse)
async def create_address(address_data: AddressCreate, user = Depends(get_current_user)):
    user_id = str(user["_id"])
    
    # If setting as default, unset other defaults
    if address_data.is_default:
        await db.addresses.update_many(
            {"user_id": user_id},
            {"$set": {"is_default": False}}
        )
    
    address_dict = address_data.dict()
    address_dict["user_id"] = user_id
    address_dict["created_at"] = datetime.utcnow()
    
    result = await db.addresses.insert_one(address_dict)
    address_dict["id"] = str(result.inserted_id)
    
    return AddressResponse(**address_dict)

@api_router.get("/addresses", response_model=List[AddressResponse])
async def get_addresses(user = Depends(get_current_user)):
    user_id = str(user["_id"])
    addresses = await db.addresses.find({"user_id": user_id}).to_list(100)
    return [AddressResponse(id=str(a["_id"]), **{k: v for k, v in a.items() if k != "_id"}) for a in addresses]

@api_router.delete("/addresses/{address_id}")
async def delete_address(address_id: str, user = Depends(get_current_user)):
    result = await db.addresses.delete_one({"_id": ObjectId(address_id), "user_id": str(user["_id"])})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Address not found")
    return {"message": "Address deleted"}

# ==================== CATEGORY ROUTES ====================

@api_router.get("/categories", response_model=List[CategoryResponse])
async def get_categories(active_only: bool = True):
    query = {"is_active": True} if active_only else {}
    categories = await db.categories.find(query).to_list(100)
    return [CategoryResponse(id=str(c["_id"]), **{k: v for k, v in c.items() if k != "_id"}) for c in categories]

@api_router.post("/admin/categories", response_model=CategoryResponse)
async def create_category(category_data: CategoryCreate, admin = Depends(get_admin_user)):
    category_dict = category_data.dict()
    category_dict["created_at"] = datetime.utcnow()
    category_dict["updated_at"] = datetime.utcnow()
    
    result = await db.categories.insert_one(category_dict)
    category_dict["id"] = str(result.inserted_id)
    
    return CategoryResponse(**category_dict)

@api_router.put("/admin/categories/{category_id}", response_model=CategoryResponse)
async def update_category(category_id: str, category_data: CategoryCreate, admin = Depends(get_admin_user)):
    category_dict = category_data.dict()
    category_dict["updated_at"] = datetime.utcnow()
    
    result = await db.categories.update_one(
        {"_id": ObjectId(category_id)},
        {"$set": category_dict}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Category not found")
    
    updated = await db.categories.find_one({"_id": ObjectId(category_id)})
    return CategoryResponse(id=str(updated["_id"]), **{k: v for k, v in updated.items() if k != "_id"})

@api_router.delete("/admin/categories/{category_id}")
async def delete_category(category_id: str, admin = Depends(get_admin_user)):
    result = await db.categories.delete_one({"_id": ObjectId(category_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Category not found")
    return {"message": "Category deleted"}

# ==================== PRODUCT ROUTES ====================

@api_router.get("/products", response_model=List[ProductResponse])
async def get_products(
    category_id: Optional[str] = None,
    search: Optional[str] = None,
    featured_only: bool = False,
    active_only: bool = True,
    skip: int = 0,
    limit: int = 50
):
    query = {}
    if active_only:
        query["is_active"] = True
    if category_id:
        query["category_id"] = category_id
    if featured_only:
        query["is_featured"] = True
    if search:
        query["$or"] = [
            {"name_en": {"$regex": search, "$options": "i"}},
            {"name_ar": {"$regex": search, "$options": "i"}},
            {"description_en": {"$regex": search, "$options": "i"}},
            {"description_ar": {"$regex": search, "$options": "i"}}
        ]
    
    products = await db.products.find(query).skip(skip).limit(limit).to_list(limit)
    
    # Get category names
    category_ids = list(set([p["category_id"] for p in products]))
    categories = await db.categories.find({"_id": {"$in": [ObjectId(cid) for cid in category_ids]}}).to_list(100)
    category_map = {str(c["_id"]): c for c in categories}
    
    result = []
    for p in products:
        cat = category_map.get(p["category_id"], {})
        result.append(ProductResponse(
            id=str(p["_id"]),
            name_en=p["name_en"],
            name_ar=p["name_ar"],
            description_en=p["description_en"],
            description_ar=p["description_ar"],
            price=p["price"],
            sale_price=p.get("sale_price"),
            category_id=p["category_id"],
            category_name_en=cat.get("name_en"),
            category_name_ar=cat.get("name_ar"),
            images=p.get("images", []),
            stock=p.get("stock", 0),
            sku=p.get("sku"),
            brand=p.get("brand"),
            specifications=p.get("specifications"),
            is_active=p.get("is_active", True),
            is_featured=p.get("is_featured", False),
            created_at=p.get("created_at", datetime.utcnow()),
            updated_at=p.get("updated_at", datetime.utcnow())
        ))
    
    return result

@api_router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: str):
    product = await db.products.find_one({"_id": ObjectId(product_id)})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    category = await db.categories.find_one({"_id": ObjectId(product["category_id"])})
    
    return ProductResponse(
        id=str(product["_id"]),
        name_en=product["name_en"],
        name_ar=product["name_ar"],
        description_en=product["description_en"],
        description_ar=product["description_ar"],
        price=product["price"],
        sale_price=product.get("sale_price"),
        category_id=product["category_id"],
        category_name_en=category.get("name_en") if category else None,
        category_name_ar=category.get("name_ar") if category else None,
        images=product.get("images", []),
        stock=product.get("stock", 0),
        sku=product.get("sku"),
        brand=product.get("brand"),
        specifications=product.get("specifications"),
        is_active=product.get("is_active", True),
        is_featured=product.get("is_featured", False),
        created_at=product.get("created_at", datetime.utcnow()),
        updated_at=product.get("updated_at", datetime.utcnow())
    )

@api_router.post("/admin/products", response_model=ProductResponse)
async def create_product(product_data: ProductCreate, admin = Depends(get_admin_user)):
    product_dict = product_data.dict()
    product_dict["created_at"] = datetime.utcnow()
    product_dict["updated_at"] = datetime.utcnow()
    
    result = await db.products.insert_one(product_dict)
    product_dict["id"] = str(result.inserted_id)
    
    category = await db.categories.find_one({"_id": ObjectId(product_dict["category_id"])})
    
    return ProductResponse(
        **product_dict,
        category_name_en=category.get("name_en") if category else None,
        category_name_ar=category.get("name_ar") if category else None
    )

@api_router.put("/admin/products/{product_id}", response_model=ProductResponse)
async def update_product(product_id: str, product_data: ProductUpdate, admin = Depends(get_admin_user)):
    update_dict = {k: v for k, v in product_data.dict().items() if v is not None}
    if update_dict:
        update_dict["updated_at"] = datetime.utcnow()
        result = await db.products.update_one(
            {"_id": ObjectId(product_id)},
            {"$set": update_dict}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Product not found")
    
    return await get_product(product_id)

@api_router.delete("/admin/products/{product_id}")
async def delete_product(product_id: str, admin = Depends(get_admin_user)):
    result = await db.products.delete_one({"_id": ObjectId(product_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted"}

# ==================== CART ROUTES ====================

@api_router.get("/cart", response_model=CartResponse)
async def get_cart(user = Depends(get_current_user)):
    user_id = str(user["_id"])
    cart = await db.carts.find_one({"user_id": user_id})
    
    if not cart:
        return CartResponse(items=[], total=0, item_count=0)
    
    items = []
    total = 0
    
    for item in cart.get("items", []):
        product = await db.products.find_one({"_id": ObjectId(item["product_id"])})
        if product:
            price = product.get("sale_price") or product["price"]
            subtotal = price * item["quantity"]
            total += subtotal
            items.append(CartItemResponse(
                id=item.get("id", str(uuid.uuid4())),
                product_id=item["product_id"],
                product_name_en=product["name_en"],
                product_name_ar=product["name_ar"],
                product_image=product["images"][0] if product.get("images") else None,
                price=price,
                quantity=item["quantity"],
                specifications=item.get("specifications"),
                subtotal=subtotal
            ))
    
    return CartResponse(items=items, total=total, item_count=len(items))

@api_router.post("/cart/add", response_model=CartResponse)
async def add_to_cart(item_data: CartItemCreate, user = Depends(get_current_user)):
    user_id = str(user["_id"])
    
    # Verify product exists and has stock
    product = await db.products.find_one({"_id": ObjectId(item_data.product_id)})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if product.get("stock", 0) < item_data.quantity:
        raise HTTPException(status_code=400, detail="Insufficient stock")
    
    cart = await db.carts.find_one({"user_id": user_id})
    
    if not cart:
        cart = {"user_id": user_id, "items": [], "updated_at": datetime.utcnow()}
        await db.carts.insert_one(cart)
    
    # Check if product already in cart
    existing_item = None
    for i, item in enumerate(cart.get("items", [])):
        if item["product_id"] == item_data.product_id:
            existing_item = (i, item)
            break
    
    if existing_item:
        # Update quantity
        idx, item = existing_item
        new_quantity = item["quantity"] + item_data.quantity
        if product.get("stock", 0) < new_quantity:
            raise HTTPException(status_code=400, detail="Insufficient stock")
        cart["items"][idx]["quantity"] = new_quantity
    else:
        # Add new item
        cart["items"].append({
            "id": str(uuid.uuid4()),
            "product_id": item_data.product_id,
            "quantity": item_data.quantity,
            "specifications": item_data.specifications
        })
    
    await db.carts.update_one(
        {"user_id": user_id},
        {"$set": {"items": cart["items"], "updated_at": datetime.utcnow()}}
    )
    
    return await get_cart(user)

@api_router.put("/cart/update/{item_id}", response_model=CartResponse)
async def update_cart_item(item_id: str, quantity: int, user = Depends(get_current_user)):
    user_id = str(user["_id"])
    cart = await db.carts.find_one({"user_id": user_id})
    
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")
    
    for i, item in enumerate(cart.get("items", [])):
        if item.get("id") == item_id or item["product_id"] == item_id:
            if quantity <= 0:
                cart["items"].pop(i)
            else:
                product = await db.products.find_one({"_id": ObjectId(item["product_id"])})
                if product and product.get("stock", 0) < quantity:
                    raise HTTPException(status_code=400, detail="Insufficient stock")
                cart["items"][i]["quantity"] = quantity
            break
    
    await db.carts.update_one(
        {"user_id": user_id},
        {"$set": {"items": cart["items"], "updated_at": datetime.utcnow()}}
    )
    
    return await get_cart(user)

@api_router.delete("/cart/remove/{item_id}", response_model=CartResponse)
async def remove_from_cart(item_id: str, user = Depends(get_current_user)):
    return await update_cart_item(item_id, 0, user)

@api_router.delete("/cart/clear", response_model=CartResponse)
async def clear_cart(user = Depends(get_current_user)):
    user_id = str(user["_id"])
    await db.carts.update_one(
        {"user_id": user_id},
        {"$set": {"items": [], "updated_at": datetime.utcnow()}}
    )
    return CartResponse(items=[], total=0, item_count=0)

# ==================== ORDER ROUTES ====================

@api_router.post("/orders", response_model=OrderResponse)
async def create_order(order_data: OrderCreate, user = Depends(get_current_user)):
    user_id = str(user["_id"])
    
    # Get cart
    cart = await db.carts.find_one({"user_id": user_id})
    if not cart or not cart.get("items"):
        raise HTTPException(status_code=400, detail="Cart is empty")
    
    # Get address
    address = await db.addresses.find_one({"_id": ObjectId(order_data.address_id), "user_id": user_id})
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    
    # Build order items and calculate total
    order_items = []
    subtotal = 0
    
    for item in cart["items"]:
        product = await db.products.find_one({"_id": ObjectId(item["product_id"])})
        if not product:
            continue
        if product.get("stock", 0) < item["quantity"]:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for {product['name_en']}")
        
        price = product.get("sale_price") or product["price"]
        item_total = price * item["quantity"]
        subtotal += item_total
        
        order_items.append({
            "product_id": item["product_id"],
            "product_name_en": product["name_en"],
            "product_name_ar": product["name_ar"],
            "product_image": product["images"][0] if product.get("images") else None,
            "quantity": item["quantity"],
            "price": price,
            "specifications": item.get("specifications"),
            "subtotal": item_total
        })
        
        # Reduce stock
        await db.products.update_one(
            {"_id": ObjectId(item["product_id"])},
            {"$inc": {"stock": -item["quantity"]}}
        )
    
    shipping_fee = 15.0 if subtotal < 200 else 0  # Free shipping over 200 SAR
    total = subtotal + shipping_fee
    
    # Generate order number
    order_count = await db.orders.count_documents({})
    order_number = f"LB{str(order_count + 1).zfill(6)}"
    
    order_dict = {
        "order_number": order_number,
        "user_id": user_id,
        "items": order_items,
        "subtotal": subtotal,
        "shipping_fee": shipping_fee,
        "total": total,
        "status": "pending",
        "payment_method": order_data.payment_method,
        "payment_status": "paid",  # Mocked - always successful
        "shipping_address": {
            "title": address["title"],
            "full_name": address["full_name"],
            "phone": address["phone"],
            "street_address": address["street_address"],
            "city": address["city"],
            "state": address.get("state"),
            "postal_code": address["postal_code"],
            "country": address["country"]
        },
        "notes": order_data.notes,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    result = await db.orders.insert_one(order_dict)
    order_dict["id"] = str(result.inserted_id)
    
    # Clear cart
    await db.carts.update_one(
        {"user_id": user_id},
        {"$set": {"items": [], "updated_at": datetime.utcnow()}}
    )
    
    return OrderResponse(**order_dict)

@api_router.get("/orders", response_model=List[OrderResponse])
async def get_orders(user = Depends(get_current_user), skip: int = 0, limit: int = 50):
    user_id = str(user["_id"])
    orders = await db.orders.find({"user_id": user_id}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    return [OrderResponse(id=str(o["_id"]), **{k: v for k, v in o.items() if k != "_id"}) for o in orders]

@api_router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(order_id: str, user = Depends(get_current_user)):
    user_id = str(user["_id"])
    order = await db.orders.find_one({"_id": ObjectId(order_id), "user_id": user_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return OrderResponse(id=str(order["_id"]), **{k: v for k, v in order.items() if k != "_id"})

# ==================== ADMIN ORDER ROUTES ====================

@api_router.get("/admin/orders", response_model=List[OrderResponse])
async def get_all_orders(admin = Depends(get_admin_user), status: Optional[str] = None, skip: int = 0, limit: int = 100):
    query = {}
    if status:
        query["status"] = status
    orders = await db.orders.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    return [OrderResponse(id=str(o["_id"]), **{k: v for k, v in o.items() if k != "_id"}) for o in orders]

@api_router.put("/admin/orders/{order_id}/status", response_model=OrderResponse)
async def update_order_status(order_id: str, status_data: OrderStatusUpdate, admin = Depends(get_admin_user)):
    valid_statuses = ["pending", "confirmed", "processing", "shipped", "delivered", "cancelled"]
    if status_data.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    result = await db.orders.update_one(
        {"_id": ObjectId(order_id)},
        {"$set": {"status": status_data.status, "updated_at": datetime.utcnow()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Order not found")
    
    order = await db.orders.find_one({"_id": ObjectId(order_id)})
    return OrderResponse(id=str(order["_id"]), **{k: v for k, v in order.items() if k != "_id"})

# ==================== ADMIN ANALYTICS ROUTES ====================

@api_router.get("/admin/analytics/dashboard")
async def get_dashboard_analytics(admin = Depends(get_admin_user)):
    # Total orders and revenue
    pipeline = [
        {"$group": {
            "_id": None,
            "total_orders": {"$sum": 1},
            "total_revenue": {"$sum": "$total"},
            "avg_order_value": {"$avg": "$total"}
        }}
    ]
    order_stats = await db.orders.aggregate(pipeline).to_list(1)
    order_stats = order_stats[0] if order_stats else {"total_orders": 0, "total_revenue": 0, "avg_order_value": 0}
    
    # Orders by status
    status_pipeline = [
        {"$group": {"_id": "$status", "count": {"$sum": 1}}}
    ]
    status_stats = await db.orders.aggregate(status_pipeline).to_list(10)
    orders_by_status = {s["_id"]: s["count"] for s in status_stats}
    
    # Total customers
    total_customers = await db.users.count_documents({"role": "customer"})
    
    # Total products
    total_products = await db.products.count_documents({})
    active_products = await db.products.count_documents({"is_active": True})
    
    # Low stock products (less than 10)
    low_stock = await db.products.count_documents({"stock": {"$lt": 10}, "is_active": True})
    
    # Recent orders
    recent_orders = await db.orders.find().sort("created_at", -1).limit(5).to_list(5)
    
    return {
        "total_orders": order_stats.get("total_orders", 0),
        "total_revenue": round(order_stats.get("total_revenue", 0), 2),
        "avg_order_value": round(order_stats.get("avg_order_value", 0), 2),
        "orders_by_status": orders_by_status,
        "total_customers": total_customers,
        "total_products": total_products,
        "active_products": active_products,
        "low_stock_products": low_stock,
        "recent_orders": [
            {
                "id": str(o["_id"]),
                "order_number": o["order_number"],
                "total": o["total"],
                "status": o["status"],
                "created_at": o["created_at"]
            }
            for o in recent_orders
        ]
    }

@api_router.get("/admin/customers")
async def get_customers(admin = Depends(get_admin_user), skip: int = 0, limit: int = 50):
    customers = await db.users.find({"role": "customer"}).skip(skip).limit(limit).to_list(limit)
    result = []
    for c in customers:
        order_count = await db.orders.count_documents({"user_id": str(c["_id"])})
        total_spent_pipeline = [
            {"$match": {"user_id": str(c["_id"])}},
            {"$group": {"_id": None, "total": {"$sum": "$total"}}}
        ]
        total_spent = await db.orders.aggregate(total_spent_pipeline).to_list(1)
        total_spent = total_spent[0]["total"] if total_spent else 0
        
        result.append({
            "id": str(c["_id"]),
            "email": c["email"],
            "name": c["name"],
            "phone": c.get("phone"),
            "order_count": order_count,
            "total_spent": round(total_spent, 2),
            "created_at": c.get("created_at")
        })
    
    return result

# ==================== SEED DATA ====================

@api_router.post("/admin/seed")
async def seed_data(admin = Depends(get_admin_user)):
    """Seed initial categories and sample products"""
    
    # Check if already seeded
    existing_categories = await db.categories.count_documents({})
    if existing_categories > 0:
        return {"message": "Data already seeded"}
    
    # Create categories
    categories = [
        {
            "name_en": "Beauty",
            "name_ar": "الجمال",
            "description_en": "Makeup, cosmetics, and beauty essentials",
            "description_ar": "المكياج ومستحضرات التجميل وأساسيات الجمال",
            "image_url": "https://images.unsplash.com/photo-1676570092589-a6c09ecbb373?w=400",
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "name_en": "Personal Care",
            "name_ar": "العناية الشخصية",
            "description_en": "Skincare, body care, and hygiene products",
            "description_ar": "منتجات العناية بالبشرة والجسم والنظافة",
            "image_url": "https://images.unsplash.com/photo-1725172045778-9dfab406a432?w=400",
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "name_en": "Contact Lenses",
            "name_ar": "العدسات اللاصقة",
            "description_en": "Colored and corrective contact lenses",
            "description_ar": "العدسات اللاصقة الملونة والتصحيحية",
            "image_url": "https://images.unsplash.com/photo-1687717002957-23fa760873a3?w=400",
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
    ]
    
    cat_results = await db.categories.insert_many(categories)
    cat_ids = [str(cid) for cid in cat_results.inserted_ids]
    
    # Create sample products
    products = [
        # Beauty products
        {
            "name_en": "Velvet Matte Lipstick",
            "name_ar": "أحمر شفاه مخملي مطفي",
            "description_en": "Long-lasting velvet matte finish lipstick with rich pigmentation",
            "description_ar": "أحمر شفاه مطفي مخملي يدوم طويلاً مع صبغة غنية",
            "price": 85.0,
            "sale_price": 69.0,
            "category_id": cat_ids[0],
            "images": [],
            "stock": 50,
            "sku": "LB-LIP-001",
            "brand": "Lens Beauty",
            "is_active": True,
            "is_featured": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "name_en": "HD Foundation SPF 30",
            "name_ar": "كريم أساس عالي الدقة SPF 30",
            "description_en": "Buildable coverage foundation with SPF 30 protection",
            "description_ar": "كريم أساس قابل للبناء مع حماية SPF 30",
            "price": 150.0,
            "category_id": cat_ids[0],
            "images": [],
            "stock": 30,
            "sku": "LB-FND-001",
            "brand": "Lens Beauty",
            "is_active": True,
            "is_featured": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "name_en": "Volume Mascara",
            "name_ar": "ماسكارا لتكثيف الرموش",
            "description_en": "Dramatic volume mascara for fuller lashes",
            "description_ar": "ماسكارا دراماتيكية لرموش أكثر كثافة",
            "price": 75.0,
            "sale_price": 59.0,
            "category_id": cat_ids[0],
            "images": [],
            "stock": 45,
            "sku": "LB-MAS-001",
            "brand": "Lens Beauty",
            "is_active": True,
            "is_featured": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        # Personal Care products
        {
            "name_en": "Hydrating Face Cream",
            "name_ar": "كريم مرطب للوجه",
            "description_en": "Deep hydrating cream with hyaluronic acid",
            "description_ar": "كريم مرطب عميق بحمض الهيالورونيك",
            "price": 120.0,
            "sale_price": 99.0,
            "category_id": cat_ids[1],
            "images": [],
            "stock": 40,
            "sku": "LB-SKN-001",
            "brand": "Lens Beauty Care",
            "is_active": True,
            "is_featured": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "name_en": "Vitamin C Serum",
            "name_ar": "سيروم فيتامين سي",
            "description_en": "Brightening serum with 20% Vitamin C",
            "description_ar": "سيروم تفتيح بتركيز 20% فيتامين سي",
            "price": 180.0,
            "category_id": cat_ids[1],
            "images": [],
            "stock": 25,
            "sku": "LB-SRM-001",
            "brand": "Lens Beauty Care",
            "is_active": True,
            "is_featured": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "name_en": "Body Lotion - Rose",
            "name_ar": "لوشن للجسم - الورد",
            "description_en": "Luxurious rose-scented body lotion",
            "description_ar": "لوشن فاخر للجسم برائحة الورد",
            "price": 65.0,
            "category_id": cat_ids[1],
            "images": [],
            "stock": 60,
            "sku": "LB-LOT-001",
            "brand": "Lens Beauty Care",
            "is_active": True,
            "is_featured": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        # Contact Lenses
        {
            "name_en": "Natural Brown Lenses",
            "name_ar": "عدسات بني طبيعي",
            "description_en": "Monthly natural brown colored contact lenses",
            "description_ar": "عدسات لاصقة شهرية بلون بني طبيعي",
            "price": 95.0,
            "sale_price": 79.0,
            "category_id": cat_ids[2],
            "images": [],
            "stock": 100,
            "sku": "LB-CL-BRN-001",
            "brand": "Lens Beauty Vision",
            "specifications": {
                "type": "colored",
                "duration": "monthly",
                "power_range": "-0.00 to -8.00",
                "base_curve": "8.6mm",
                "diameter": "14.2mm"
            },
            "is_active": True,
            "is_featured": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "name_en": "Ocean Blue Lenses",
            "name_ar": "عدسات أزرق محيطي",
            "description_en": "Daily disposable ocean blue contact lenses",
            "description_ar": "عدسات لاصقة يومية بلون أزرق محيطي",
            "price": 120.0,
            "category_id": cat_ids[2],
            "images": [],
            "stock": 80,
            "sku": "LB-CL-BLU-001",
            "brand": "Lens Beauty Vision",
            "specifications": {
                "type": "colored",
                "duration": "daily",
                "power_range": "-0.00 to -10.00",
                "base_curve": "8.5mm",
                "diameter": "14.0mm"
            },
            "is_active": True,
            "is_featured": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "name_en": "Hazel Green Lenses",
            "name_ar": "عدسات أخضر عسلي",
            "description_en": "Monthly hazel green colored contact lenses",
            "description_ar": "عدسات لاصقة شهرية بلون أخضر عسلي",
            "price": 89.0,
            "category_id": cat_ids[2],
            "images": [],
            "stock": 70,
            "sku": "LB-CL-GRN-001",
            "brand": "Lens Beauty Vision",
            "specifications": {
                "type": "colored",
                "duration": "monthly",
                "power_range": "-0.00 to -8.00",
                "base_curve": "8.6mm",
                "diameter": "14.2mm"
            },
            "is_active": True,
            "is_featured": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
    ]
    
    await db.products.insert_many(products)
    
    return {"message": "Data seeded successfully", "categories": len(categories), "products": len(products)}

@api_router.post("/admin/create-admin")
async def create_admin_user():
    """Create default admin user if not exists"""
    existing_admin = await db.users.find_one({"email": "admin@lensbeauty.com"})
    if existing_admin:
        return {"message": "Admin user already exists"}
    
    admin_dict = {
        "email": "admin@lensbeauty.com",
        "password": hash_password("Admin123!"),
        "name": "Admin User",
        "phone": "+966500000000",
        "role": "admin",
        "preferred_language": "en",
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    await db.users.insert_one(admin_dict)
    return {"message": "Admin user created", "email": "admin@lensbeauty.com", "password": "Admin123!"}

# ==================== ROOT ROUTE ====================

@api_router.get("/")
async def root():
    return {"message": "Lens Beauty E-commerce API", "version": "1.0.0"}

@api_router.get("/health")
async def health_check():
    return {"status": "healthy"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
