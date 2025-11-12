from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from datetime import datetime, timedelta
import jwt
from passlib.context import CryptContext
from bson import ObjectId
import random


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

logger = logging.getLogger(__name__)

# ============= Models =============

class UserSignup(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    cash_balance: float

class Stock(BaseModel):
    symbol: str
    name: str
    current_price: float
    change_percent: float
    change_amount: float
    market_cap: str
    volume: str
    high_24h: float
    low_24h: float
    price_history: List[dict]

class PortfolioItem(BaseModel):
    symbol: str
    name: str
    quantity: float
    average_price: float
    current_price: float
    current_value: float
    total_invested: float
    profit_loss: float
    profit_loss_percent: float

class PortfolioSummary(BaseModel):
    total_value: float
    total_invested: float
    cash_balance: float
    total_profit_loss: float
    total_profit_loss_percent: float
    holdings: List[PortfolioItem]

class TransactionCreate(BaseModel):
    symbol: str
    type: str  # 'buy' or 'sell'
    quantity: float
    price: float

class Transaction(BaseModel):
    id: str
    symbol: str
    name: str
    type: str
    quantity: float
    price: float
    total_amount: float
    timestamp: datetime

class WatchlistItem(BaseModel):
    symbol: str
    name: str
    current_price: float
    change_percent: float
    change_amount: float

# ============= Helper Functions =============

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        user = await db.users.find_one({"_id": ObjectId(user_id)})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

def generate_price_history(base_price: float, days: int = 30) -> List[dict]:
    """Generate realistic price history for a stock"""
    history = []
    current_price = base_price
    current_date = datetime.utcnow() - timedelta(days=days)
    
    for i in range(days * 24):  # Hourly data
        # Random walk with slight upward bias
        change_percent = random.uniform(-2, 2.5)
        current_price = current_price * (1 + change_percent / 100)
        
        history.append({
            "timestamp": current_date.isoformat(),
            "price": round(current_price, 2)
        })
        current_date += timedelta(hours=1)
    
    return history

async def initialize_mock_stocks():
    """Initialize mock stock data in database"""
    mock_stocks = [
        {"symbol": "AAPL", "name": "Apple Inc.", "base_price": 175.50, "market_cap": "2.7T"},
        {"symbol": "GOOGL", "name": "Alphabet Inc.", "base_price": 142.30, "market_cap": "1.8T"},
        {"symbol": "MSFT", "name": "Microsoft Corp.", "base_price": 378.90, "market_cap": "2.8T"},
        {"symbol": "AMZN", "name": "Amazon.com Inc.", "base_price": 156.20, "market_cap": "1.6T"},
        {"symbol": "TSLA", "name": "Tesla Inc.", "base_price": 248.50, "market_cap": "790B"},
        {"symbol": "META", "name": "Meta Platforms Inc.", "base_price": 485.60, "market_cap": "1.2T"},
        {"symbol": "NFLX", "name": "Netflix Inc.", "base_price": 587.30, "market_cap": "252B"},
        {"symbol": "NVDA", "name": "NVIDIA Corp.", "base_price": 725.40, "market_cap": "1.8T"},
        {"symbol": "AMD", "name": "Advanced Micro Devices", "base_price": 165.80, "market_cap": "268B"},
        {"symbol": "INTC", "name": "Intel Corp.", "base_price": 43.20, "market_cap": "182B"},
        {"symbol": "JPM", "name": "JPMorgan Chase", "base_price": 178.90, "market_cap": "520B"},
        {"symbol": "V", "name": "Visa Inc.", "base_price": 267.50, "market_cap": "545B"},
        {"symbol": "DIS", "name": "Walt Disney Co.", "base_price": 112.40, "market_cap": "205B"},
        {"symbol": "COIN", "name": "Coinbase Global", "base_price": 215.30, "market_cap": "54B"},
        {"symbol": "PYPL", "name": "PayPal Holdings", "base_price": 78.60, "market_cap": "82B"},
    ]
    
    existing_count = await db.stocks.count_documents({})
    if existing_count == 0:
        for stock_data in mock_stocks:
            base_price = stock_data["base_price"]
            price_history = generate_price_history(base_price)
            current_price = price_history[-1]["price"]
            yesterday_price = price_history[-25]["price"]  # ~24 hours ago
            
            change_amount = current_price - yesterday_price
            change_percent = (change_amount / yesterday_price) * 100
            
            stock_doc = {
                "symbol": stock_data["symbol"],
                "name": stock_data["name"],
                "current_price": current_price,
                "change_percent": round(change_percent, 2),
                "change_amount": round(change_amount, 2),
                "market_cap": stock_data["market_cap"],
                "volume": f"{random.randint(10, 100)}M",
                "high_24h": round(current_price * 1.03, 2),
                "low_24h": round(current_price * 0.97, 2),
                "price_history": price_history,
                "last_updated": datetime.utcnow()
            }
            await db.stocks.insert_one(stock_doc)
        logger.info(f"Initialized {len(mock_stocks)} mock stocks")

# ============= Auth Routes =============

@api_router.post("/auth/signup")
async def signup(user_data: UserSignup):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create new user
    user_doc = {
        "email": user_data.email,
        "password_hash": get_password_hash(user_data.password),
        "name": user_data.name,
        "cash_balance": 10000.00,  # Starting balance
        "created_at": datetime.utcnow()
    }
    
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    # Create access token
    access_token = create_access_token(data={"sub": user_id})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "email": user_data.email,
            "name": user_data.name,
            "cash_balance": 10000.00
        }
    }

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    # Find user
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Create access token
    user_id = str(user["_id"])
    access_token = create_access_token(data={"sub": user_id})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "email": user["email"],
            "name": user["name"],
            "cash_balance": user["cash_balance"]
        }
    }

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {
        "id": str(current_user["_id"]),
        "email": current_user["email"],
        "name": current_user["name"],
        "cash_balance": current_user["cash_balance"]
    }

# ============= Stock Routes =============

@api_router.get("/stocks")
async def get_stocks(search: Optional[str] = None):
    query = {}
    if search:
        query = {
            "$or": [
                {"symbol": {"$regex": search, "$options": "i"}},
                {"name": {"$regex": search, "$options": "i"}}
            ]
        }
    
    stocks = await db.stocks.find(query).to_list(100)
    return [{
        "symbol": s["symbol"],
        "name": s["name"],
        "current_price": s["current_price"],
        "change_percent": s["change_percent"],
        "change_amount": s["change_amount"],
        "market_cap": s["market_cap"],
        "volume": s["volume"]
    } for s in stocks]

@api_router.get("/stocks/{symbol}")
async def get_stock_detail(symbol: str):
    stock = await db.stocks.find_one({"symbol": symbol.upper()})
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    
    return {
        "symbol": stock["symbol"],
        "name": stock["name"],
        "current_price": stock["current_price"],
        "change_percent": stock["change_percent"],
        "change_amount": stock["change_amount"],
        "market_cap": stock["market_cap"],
        "volume": stock["volume"],
        "high_24h": stock["high_24h"],
        "low_24h": stock["low_24h"],
        "price_history": stock["price_history"][-168:]  # Last 7 days hourly
    }

# ============= Portfolio Routes =============

@api_router.get("/portfolio")
async def get_portfolio(current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]
    
    # Get all portfolio items
    portfolio_items = await db.portfolio.find({"user_id": user_id}).to_list(100)
    
    holdings = []
    total_value = 0
    total_invested = 0
    
    for item in portfolio_items:
        # Get current stock price
        stock = await db.stocks.find_one({"symbol": item["symbol"]})
        if stock:
            current_price = stock["current_price"]
            current_value = item["quantity"] * current_price
            total_invested_item = item["average_price"] * item["quantity"]
            profit_loss = current_value - total_invested_item
            profit_loss_percent = (profit_loss / total_invested_item) * 100 if total_invested_item > 0 else 0
            
            holdings.append({
                "symbol": item["symbol"],
                "name": stock["name"],
                "quantity": item["quantity"],
                "average_price": item["average_price"],
                "current_price": current_price,
                "current_value": round(current_value, 2),
                "total_invested": round(total_invested_item, 2),
                "profit_loss": round(profit_loss, 2),
                "profit_loss_percent": round(profit_loss_percent, 2)
            })
            
            total_value += current_value
            total_invested += total_invested_item
    
    total_profit_loss = total_value - total_invested
    total_profit_loss_percent = (total_profit_loss / total_invested) * 100 if total_invested > 0 else 0
    
    return {
        "total_value": round(total_value, 2),
        "total_invested": round(total_invested, 2),
        "cash_balance": current_user["cash_balance"],
        "total_profit_loss": round(total_profit_loss, 2),
        "total_profit_loss_percent": round(total_profit_loss_percent, 2),
        "holdings": holdings
    }

# ============= Transaction Routes =============

@api_router.post("/transactions/buy")
async def buy_stock(transaction: TransactionCreate, current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]
    
    # Validate stock exists
    stock = await db.stocks.find_one({"symbol": transaction.symbol.upper()})
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    
    total_cost = transaction.quantity * transaction.price
    
    # Check if user has enough balance
    if current_user["cash_balance"] < total_cost:
        raise HTTPException(status_code=400, detail="Insufficient funds")
    
    # Update user's cash balance
    new_balance = current_user["cash_balance"] - total_cost
    await db.users.update_one(
        {"_id": user_id},
        {"$set": {"cash_balance": new_balance}}
    )
    
    # Update or create portfolio item
    portfolio_item = await db.portfolio.find_one({"user_id": user_id, "symbol": transaction.symbol.upper()})
    
    if portfolio_item:
        # Update existing position
        new_quantity = portfolio_item["quantity"] + transaction.quantity
        new_average_price = ((portfolio_item["average_price"] * portfolio_item["quantity"]) + 
                            (transaction.price * transaction.quantity)) / new_quantity
        
        await db.portfolio.update_one(
            {"_id": portfolio_item["_id"]},
            {"$set": {
                "quantity": new_quantity,
                "average_price": new_average_price
            }}
        )
    else:
        # Create new position
        await db.portfolio.insert_one({
            "user_id": user_id,
            "symbol": transaction.symbol.upper(),
            "quantity": transaction.quantity,
            "average_price": transaction.price
        })
    
    # Record transaction
    transaction_doc = {
        "user_id": user_id,
        "symbol": transaction.symbol.upper(),
        "name": stock["name"],
        "type": "buy",
        "quantity": transaction.quantity,
        "price": transaction.price,
        "total_amount": total_cost,
        "timestamp": datetime.utcnow()
    }
    result = await db.transactions.insert_one(transaction_doc)
    
    return {
        "id": str(result.inserted_id),
        "symbol": transaction.symbol.upper(),
        "name": stock["name"],
        "type": "buy",
        "quantity": transaction.quantity,
        "price": transaction.price,
        "total_amount": total_cost,
        "timestamp": transaction_doc["timestamp"],
        "new_balance": new_balance
    }

@api_router.post("/transactions/sell")
async def sell_stock(transaction: TransactionCreate, current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]
    
    # Validate stock exists
    stock = await db.stocks.find_one({"symbol": transaction.symbol.upper()})
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    
    # Check if user has enough shares
    portfolio_item = await db.portfolio.find_one({"user_id": user_id, "symbol": transaction.symbol.upper()})
    if not portfolio_item or portfolio_item["quantity"] < transaction.quantity:
        raise HTTPException(status_code=400, detail="Insufficient shares to sell")
    
    total_proceeds = transaction.quantity * transaction.price
    
    # Update user's cash balance
    new_balance = current_user["cash_balance"] + total_proceeds
    await db.users.update_one(
        {"_id": user_id},
        {"$set": {"cash_balance": new_balance}}
    )
    
    # Update portfolio
    new_quantity = portfolio_item["quantity"] - transaction.quantity
    if new_quantity <= 0:
        # Remove position entirely
        await db.portfolio.delete_one({"_id": portfolio_item["_id"]})
    else:
        # Update quantity
        await db.portfolio.update_one(
            {"_id": portfolio_item["_id"]},
            {"$set": {"quantity": new_quantity}}
        )
    
    # Record transaction
    transaction_doc = {
        "user_id": user_id,
        "symbol": transaction.symbol.upper(),
        "name": stock["name"],
        "type": "sell",
        "quantity": transaction.quantity,
        "price": transaction.price,
        "total_amount": total_proceeds,
        "timestamp": datetime.utcnow()
    }
    result = await db.transactions.insert_one(transaction_doc)
    
    return {
        "id": str(result.inserted_id),
        "symbol": transaction.symbol.upper(),
        "name": stock["name"],
        "type": "sell",
        "quantity": transaction.quantity,
        "price": transaction.price,
        "total_amount": total_proceeds,
        "timestamp": transaction_doc["timestamp"],
        "new_balance": new_balance
    }

@api_router.get("/transactions/history")
async def get_transaction_history(current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]
    
    transactions = await db.transactions.find({"user_id": user_id}).sort("timestamp", -1).to_list(100)
    
    return [{
        "id": str(t["_id"]),
        "symbol": t["symbol"],
        "name": t["name"],
        "type": t["type"],
        "quantity": t["quantity"],
        "price": t["price"],
        "total_amount": t["total_amount"],
        "timestamp": t["timestamp"]
    } for t in transactions]

# ============= Watchlist Routes =============

@api_router.get("/watchlist")
async def get_watchlist(current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]
    
    watchlist_items = await db.watchlist.find({"user_id": user_id}).to_list(100)
    
    result = []
    for item in watchlist_items:
        stock = await db.stocks.find_one({"symbol": item["symbol"]})
        if stock:
            result.append({
                "symbol": stock["symbol"],
                "name": stock["name"],
                "current_price": stock["current_price"],
                "change_percent": stock["change_percent"],
                "change_amount": stock["change_amount"]
            })
    
    return result

@api_router.post("/watchlist/add")
async def add_to_watchlist(symbol: str, current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]
    
    # Check if stock exists
    stock = await db.stocks.find_one({"symbol": symbol.upper()})
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    
    # Check if already in watchlist
    existing = await db.watchlist.find_one({"user_id": user_id, "symbol": symbol.upper()})
    if existing:
        raise HTTPException(status_code=400, detail="Stock already in watchlist")
    
    # Add to watchlist
    await db.watchlist.insert_one({
        "user_id": user_id,
        "symbol": symbol.upper(),
        "added_at": datetime.utcnow()
    })
    
    return {"message": "Added to watchlist", "symbol": symbol.upper()}

@api_router.delete("/watchlist/remove/{symbol}")
async def remove_from_watchlist(symbol: str, current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]
    
    result = await db.watchlist.delete_one({"user_id": user_id, "symbol": symbol.upper()})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Stock not in watchlist")
    
    return {"message": "Removed from watchlist", "symbol": symbol.upper()}

# ============= Dashboard Routes =============

@api_router.get("/dashboard")
async def get_dashboard(current_user: dict = Depends(get_current_user)):
    user_id = current_user["_id"]
    
    # Get portfolio summary
    portfolio_items = await db.portfolio.find({"user_id": user_id}).to_list(100)
    total_value = 0
    for item in portfolio_items:
        stock = await db.stocks.find_one({"symbol": item["symbol"]})
        if stock:
            total_value += item["quantity"] * stock["current_price"]
    
    # Get watchlist (top 5)
    watchlist_items = await db.watchlist.find({"user_id": user_id}).limit(5).to_list(5)
    watchlist = []
    for item in watchlist_items:
        stock = await db.stocks.find_one({"symbol": item["symbol"]})
        if stock:
            watchlist.append({
                "symbol": stock["symbol"],
                "name": stock["name"],
                "current_price": stock["current_price"],
                "change_percent": stock["change_percent"]
            })
    
    # Get market movers (top gainers and losers)
    all_stocks = await db.stocks.find().to_list(100)
    sorted_by_change = sorted(all_stocks, key=lambda x: x["change_percent"], reverse=True)
    
    top_gainers = [{
        "symbol": s["symbol"],
        "name": s["name"],
        "current_price": s["current_price"],
        "change_percent": s["change_percent"]
    } for s in sorted_by_change[:3]]
    
    top_losers = [{
        "symbol": s["symbol"],
        "name": s["name"],
        "current_price": s["current_price"],
        "change_percent": s["change_percent"]
    } for s in sorted_by_change[-3:]]
    
    # Get recent transactions (last 5)
    recent_transactions = await db.transactions.find({"user_id": user_id}).sort("timestamp", -1).limit(5).to_list(5)
    transactions = [{
        "symbol": t["symbol"],
        "type": t["type"],
        "quantity": t["quantity"],
        "price": t["price"],
        "timestamp": t["timestamp"]
    } for t in recent_transactions]
    
    return {
        "portfolio_value": round(total_value, 2),
        "cash_balance": current_user["cash_balance"],
        "total_assets": round(total_value + current_user["cash_balance"], 2),
        "watchlist": watchlist,
        "top_gainers": top_gainers,
        "top_losers": top_losers,
        "recent_transactions": transactions
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

@app.on_event("startup")
async def startup_event():
    await initialize_mock_stocks()
    logger.info("Application started successfully")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
