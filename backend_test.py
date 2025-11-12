#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Stock Trading Platform
Tests all authentication, stock, portfolio, transaction, watchlist, and dashboard endpoints
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional

# Configuration
BASE_URL = "https://market-buddy-47.preview.emergentagent.com/api"
TEST_USER_EMAIL = "john.trader@example.com"
TEST_USER_PASSWORD = "SecurePass123!"
TEST_USER_NAME = "John Trader"

class StockTradingAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.auth_token = None
        self.user_data = None
        self.test_results = []
        
    def log_test(self, test_name: str, success: bool, details: str, response_data: Any = None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "response_data": response_data
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {details}")
        
    def make_request(self, method: str, endpoint: str, data: Dict = None, headers: Dict = None) -> requests.Response:
        """Make HTTP request with proper error handling"""
        url = f"{self.base_url}{endpoint}"
        default_headers = {"Content-Type": "application/json"}
        
        if self.auth_token:
            default_headers["Authorization"] = f"Bearer {self.auth_token}"
            
        if headers:
            default_headers.update(headers)
            
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=default_headers, timeout=30)
            elif method.upper() == "POST":
                response = requests.post(url, json=data, headers=default_headers, timeout=30)
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=default_headers, timeout=30)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
                
            return response
        except requests.exceptions.RequestException as e:
            print(f"Request failed: {e}")
            raise
    
    def test_auth_signup(self):
        """Test user registration"""
        test_name = "POST /api/auth/signup"
        
        # Test with valid data
        signup_data = {
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD,
            "name": TEST_USER_NAME
        }
        
        try:
            response = self.make_request("POST", "/auth/signup", signup_data)
            
            if response.status_code == 201 or response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.auth_token = data["access_token"]
                    self.user_data = data["user"]
                    self.log_test(test_name, True, f"User registered successfully with starting balance ${data['user']['cash_balance']}", data)
                else:
                    self.log_test(test_name, False, "Missing access_token or user in response", data)
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_auth_signup_duplicate(self):
        """Test signup with duplicate email"""
        test_name = "POST /api/auth/signup (duplicate email)"
        
        signup_data = {
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD,
            "name": TEST_USER_NAME
        }
        
        try:
            response = self.make_request("POST", "/auth/signup", signup_data)
            
            if response.status_code == 400:
                error_data = response.json()
                if "already registered" in error_data.get("detail", "").lower():
                    self.log_test(test_name, True, "Correctly rejected duplicate email")
                else:
                    self.log_test(test_name, False, f"Wrong error message: {error_data.get('detail')}")
            else:
                self.log_test(test_name, False, f"Expected 400, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_auth_login_valid(self):
        """Test login with valid credentials"""
        test_name = "POST /api/auth/login (valid)"
        
        login_data = {
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        }
        
        try:
            response = self.make_request("POST", "/auth/login", login_data)
            
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.auth_token = data["access_token"]
                    self.user_data = data["user"]
                    self.log_test(test_name, True, f"Login successful for user {data['user']['name']}", data)
                else:
                    self.log_test(test_name, False, "Missing access_token or user in response", data)
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_auth_login_invalid(self):
        """Test login with invalid credentials"""
        test_name = "POST /api/auth/login (invalid)"
        
        login_data = {
            "email": TEST_USER_EMAIL,
            "password": "wrongpassword"
        }
        
        try:
            response = self.make_request("POST", "/auth/login", login_data)
            
            if response.status_code == 401:
                error_data = response.json()
                if "invalid" in error_data.get("detail", "").lower():
                    self.log_test(test_name, True, "Correctly rejected invalid credentials")
                else:
                    self.log_test(test_name, False, f"Wrong error message: {error_data.get('detail')}")
            else:
                self.log_test(test_name, False, f"Expected 401, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_auth_me_valid(self):
        """Test getting current user with valid token"""
        test_name = "GET /api/auth/me (valid token)"
        
        try:
            response = self.make_request("GET", "/auth/me")
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "email", "name", "cash_balance"]
                if all(field in data for field in required_fields):
                    self.log_test(test_name, True, f"User profile retrieved: {data['name']} ({data['email']})", data)
                else:
                    missing = [f for f in required_fields if f not in data]
                    self.log_test(test_name, False, f"Missing fields: {missing}", data)
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_auth_me_invalid(self):
        """Test getting current user with invalid token"""
        test_name = "GET /api/auth/me (invalid token)"
        
        # Temporarily use invalid token
        original_token = self.auth_token
        self.auth_token = "invalid_token_12345"
        
        try:
            response = self.make_request("GET", "/auth/me")
            
            if response.status_code == 401:
                self.log_test(test_name, True, "Correctly rejected invalid token")
            else:
                self.log_test(test_name, False, f"Expected 401, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
        finally:
            # Restore original token
            self.auth_token = original_token
    
    def test_stocks_get_all(self):
        """Test getting all stocks"""
        test_name = "GET /api/stocks"
        
        try:
            response = self.make_request("GET", "/stocks")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    stock = data[0]
                    required_fields = ["symbol", "name", "current_price", "change_percent", "market_cap"]
                    if all(field in stock for field in required_fields):
                        self.log_test(test_name, True, f"Retrieved {len(data)} stocks", {"count": len(data), "sample": stock})
                    else:
                        missing = [f for f in required_fields if f not in stock]
                        self.log_test(test_name, False, f"Missing fields in stock data: {missing}")
                else:
                    self.log_test(test_name, False, "No stocks returned or invalid format")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_stocks_search(self):
        """Test searching stocks"""
        test_name = "GET /api/stocks (with search)"
        
        try:
            response = self.make_request("GET", "/stocks?search=AAPL")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    if len(data) > 0:
                        # Check if AAPL is in results
                        aapl_found = any(stock["symbol"] == "AAPL" for stock in data)
                        if aapl_found:
                            self.log_test(test_name, True, f"Search returned {len(data)} results including AAPL")
                        else:
                            self.log_test(test_name, False, f"AAPL not found in search results: {[s['symbol'] for s in data]}")
                    else:
                        self.log_test(test_name, False, "Search returned no results")
                else:
                    self.log_test(test_name, False, "Invalid response format")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_stock_detail_valid(self):
        """Test getting stock details for valid symbols"""
        test_name = "GET /api/stocks/{symbol} (valid)"
        
        for symbol in ["AAPL", "GOOGL"]:
            try:
                response = self.make_request("GET", f"/stocks/{symbol}")
                
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["symbol", "name", "current_price", "price_history", "high_24h", "low_24h"]
                    if all(field in data for field in required_fields):
                        history_count = len(data.get("price_history", []))
                        self.log_test(f"{test_name} ({symbol})", True, 
                                    f"Stock details retrieved with {history_count} price points", 
                                    {"symbol": data["symbol"], "price": data["current_price"]})
                    else:
                        missing = [f for f in required_fields if f not in data]
                        self.log_test(f"{test_name} ({symbol})", False, f"Missing fields: {missing}")
                else:
                    error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                    self.log_test(f"{test_name} ({symbol})", False, f"Status {response.status_code}: {error_msg}")
                    
            except Exception as e:
                self.log_test(f"{test_name} ({symbol})", False, f"Exception: {str(e)}")
    
    def test_stock_detail_invalid(self):
        """Test getting stock details for invalid symbol"""
        test_name = "GET /api/stocks/{symbol} (invalid)"
        
        try:
            response = self.make_request("GET", "/stocks/INVALID")
            
            if response.status_code == 404:
                self.log_test(test_name, True, "Correctly returned 404 for invalid stock")
            else:
                self.log_test(test_name, False, f"Expected 404, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_portfolio_empty(self):
        """Test getting portfolio for new user"""
        test_name = "GET /api/portfolio (empty)"
        
        try:
            response = self.make_request("GET", "/portfolio")
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["total_value", "cash_balance", "holdings"]
                if all(field in data for field in required_fields):
                    if len(data["holdings"]) == 0 and data["total_value"] == 0:
                        self.log_test(test_name, True, f"Empty portfolio with cash balance ${data['cash_balance']}", data)
                    else:
                        self.log_test(test_name, True, f"Portfolio with {len(data['holdings'])} holdings, value ${data['total_value']}", data)
                else:
                    missing = [f for f in required_fields if f not in data]
                    self.log_test(test_name, False, f"Missing fields: {missing}")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_buy_stock_valid(self):
        """Test buying stocks with valid data"""
        test_name = "POST /api/transactions/buy (valid)"
        
        # Buy AAPL shares
        buy_data = {
            "symbol": "AAPL",
            "type": "buy",
            "quantity": 5.0,
            "price": 175.50
        }
        
        try:
            response = self.make_request("POST", "/transactions/buy", buy_data)
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "symbol", "type", "quantity", "price", "total_amount", "new_balance"]
                if all(field in data for field in required_fields):
                    total_cost = buy_data["quantity"] * buy_data["price"]
                    if abs(data["total_amount"] - total_cost) < 0.01:
                        self.log_test(test_name, True, 
                                    f"Bought {data['quantity']} {data['symbol']} shares for ${data['total_amount']}, new balance: ${data['new_balance']}", 
                                    data)
                    else:
                        self.log_test(test_name, False, f"Total amount mismatch: expected {total_cost}, got {data['total_amount']}")
                else:
                    missing = [f for f in required_fields if f not in data]
                    self.log_test(test_name, False, f"Missing fields: {missing}")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_buy_stock_insufficient_funds(self):
        """Test buying stocks with insufficient funds"""
        test_name = "POST /api/transactions/buy (insufficient funds)"
        
        # Try to buy expensive stock with large quantity
        buy_data = {
            "symbol": "AAPL",
            "type": "buy",
            "quantity": 1000.0,  # Very large quantity
            "price": 175.50
        }
        
        try:
            response = self.make_request("POST", "/transactions/buy", buy_data)
            
            if response.status_code == 400:
                error_data = response.json()
                if "insufficient" in error_data.get("detail", "").lower():
                    self.log_test(test_name, True, "Correctly rejected insufficient funds")
                else:
                    self.log_test(test_name, False, f"Wrong error message: {error_data.get('detail')}")
            else:
                self.log_test(test_name, False, f"Expected 400, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_buy_stock_invalid(self):
        """Test buying invalid stock"""
        test_name = "POST /api/transactions/buy (invalid stock)"
        
        buy_data = {
            "symbol": "INVALID",
            "type": "buy",
            "quantity": 1.0,
            "price": 100.0
        }
        
        try:
            response = self.make_request("POST", "/transactions/buy", buy_data)
            
            if response.status_code == 404:
                self.log_test(test_name, True, "Correctly rejected invalid stock symbol")
            else:
                self.log_test(test_name, False, f"Expected 404, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_portfolio_with_holdings(self):
        """Test getting portfolio after buying stocks"""
        test_name = "GET /api/portfolio (with holdings)"
        
        try:
            response = self.make_request("GET", "/portfolio")
            
            if response.status_code == 200:
                data = response.json()
                if len(data.get("holdings", [])) > 0:
                    holding = data["holdings"][0]
                    required_fields = ["symbol", "quantity", "current_price", "current_value", "profit_loss"]
                    if all(field in holding for field in required_fields):
                        self.log_test(test_name, True, 
                                    f"Portfolio has {len(data['holdings'])} holdings, total value: ${data['total_value']}", 
                                    data)
                    else:
                        missing = [f for f in required_fields if f not in holding]
                        self.log_test(test_name, False, f"Missing fields in holding: {missing}")
                else:
                    self.log_test(test_name, False, "No holdings found after purchase")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_sell_stock_valid(self):
        """Test selling stocks with valid data"""
        test_name = "POST /api/transactions/sell (valid)"
        
        # Sell some AAPL shares (assuming we bought 5 earlier)
        sell_data = {
            "symbol": "AAPL",
            "type": "sell",
            "quantity": 2.0,
            "price": 176.00
        }
        
        try:
            response = self.make_request("POST", "/transactions/sell", sell_data)
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "symbol", "type", "quantity", "price", "total_amount", "new_balance"]
                if all(field in data for field in required_fields):
                    total_proceeds = sell_data["quantity"] * sell_data["price"]
                    if abs(data["total_amount"] - total_proceeds) < 0.01:
                        self.log_test(test_name, True, 
                                    f"Sold {data['quantity']} {data['symbol']} shares for ${data['total_amount']}, new balance: ${data['new_balance']}", 
                                    data)
                    else:
                        self.log_test(test_name, False, f"Total amount mismatch: expected {total_proceeds}, got {data['total_amount']}")
                else:
                    missing = [f for f in required_fields if f not in data]
                    self.log_test(test_name, False, f"Missing fields: {missing}")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_sell_stock_insufficient_shares(self):
        """Test selling more shares than owned"""
        test_name = "POST /api/transactions/sell (insufficient shares)"
        
        # Try to sell more shares than we have
        sell_data = {
            "symbol": "AAPL",
            "type": "sell",
            "quantity": 100.0,  # More than we own
            "price": 175.50
        }
        
        try:
            response = self.make_request("POST", "/transactions/sell", sell_data)
            
            if response.status_code == 400:
                error_data = response.json()
                if "insufficient" in error_data.get("detail", "").lower():
                    self.log_test(test_name, True, "Correctly rejected insufficient shares")
                else:
                    self.log_test(test_name, False, f"Wrong error message: {error_data.get('detail')}")
            else:
                self.log_test(test_name, False, f"Expected 400, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_sell_stock_no_holdings(self):
        """Test selling stock not owned"""
        test_name = "POST /api/transactions/sell (no holdings)"
        
        sell_data = {
            "symbol": "GOOGL",  # Assuming we don't own GOOGL
            "type": "sell",
            "quantity": 1.0,
            "price": 142.30
        }
        
        try:
            response = self.make_request("POST", "/transactions/sell", sell_data)
            
            if response.status_code == 400:
                error_data = response.json()
                if "insufficient" in error_data.get("detail", "").lower():
                    self.log_test(test_name, True, "Correctly rejected selling unowned stock")
                else:
                    self.log_test(test_name, False, f"Wrong error message: {error_data.get('detail')}")
            else:
                self.log_test(test_name, False, f"Expected 400, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_transaction_history(self):
        """Test getting transaction history"""
        test_name = "GET /api/transactions/history"
        
        try:
            response = self.make_request("GET", "/transactions/history")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    if len(data) > 0:
                        transaction = data[0]
                        required_fields = ["id", "symbol", "type", "quantity", "price", "timestamp"]
                        if all(field in transaction for field in required_fields):
                            buy_count = sum(1 for t in data if t["type"] == "buy")
                            sell_count = sum(1 for t in data if t["type"] == "sell")
                            self.log_test(test_name, True, 
                                        f"Retrieved {len(data)} transactions ({buy_count} buys, {sell_count} sells)", 
                                        {"count": len(data), "sample": transaction})
                        else:
                            missing = [f for f in required_fields if f not in transaction]
                            self.log_test(test_name, False, f"Missing fields in transaction: {missing}")
                    else:
                        self.log_test(test_name, True, "No transaction history (empty list)")
                else:
                    self.log_test(test_name, False, "Invalid response format")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_watchlist_empty(self):
        """Test getting empty watchlist"""
        test_name = "GET /api/watchlist (empty)"
        
        try:
            response = self.make_request("GET", "/watchlist")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test(test_name, True, f"Watchlist retrieved with {len(data)} items")
                else:
                    self.log_test(test_name, False, "Invalid response format")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_watchlist_add_valid(self):
        """Test adding stocks to watchlist"""
        test_name = "POST /api/watchlist/add (valid)"
        
        for symbol in ["GOOGL", "MSFT"]:
            try:
                response = self.make_request("POST", f"/watchlist/add?symbol={symbol}")
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("symbol") == symbol:
                        self.log_test(f"{test_name} ({symbol})", True, f"Added {symbol} to watchlist", data)
                    else:
                        self.log_test(f"{test_name} ({symbol})", False, f"Symbol mismatch in response: {data}")
                else:
                    error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                    self.log_test(f"{test_name} ({symbol})", False, f"Status {response.status_code}: {error_msg}")
                    
            except Exception as e:
                self.log_test(f"{test_name} ({symbol})", False, f"Exception: {str(e)}")
    
    def test_watchlist_add_duplicate(self):
        """Test adding duplicate stock to watchlist"""
        test_name = "POST /api/watchlist/add (duplicate)"
        
        try:
            response = self.make_request("POST", "/watchlist/add?symbol=GOOGL")
            
            if response.status_code == 400:
                error_data = response.json()
                if "already" in error_data.get("detail", "").lower():
                    self.log_test(test_name, True, "Correctly rejected duplicate watchlist item")
                else:
                    self.log_test(test_name, False, f"Wrong error message: {error_data.get('detail')}")
            else:
                self.log_test(test_name, False, f"Expected 400, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_watchlist_add_invalid(self):
        """Test adding invalid stock to watchlist"""
        test_name = "POST /api/watchlist/add (invalid)"
        
        try:
            response = self.make_request("POST", "/watchlist/add?symbol=INVALID")
            
            if response.status_code == 404:
                self.log_test(test_name, True, "Correctly rejected invalid stock symbol")
            else:
                self.log_test(test_name, False, f"Expected 404, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_watchlist_with_items(self):
        """Test getting watchlist with items"""
        test_name = "GET /api/watchlist (with items)"
        
        try:
            response = self.make_request("GET", "/watchlist")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    item = data[0]
                    required_fields = ["symbol", "name", "current_price", "change_percent"]
                    if all(field in item for field in required_fields):
                        symbols = [item["symbol"] for item in data]
                        self.log_test(test_name, True, f"Watchlist has {len(data)} items: {symbols}", data)
                    else:
                        missing = [f for f in required_fields if f not in item]
                        self.log_test(test_name, False, f"Missing fields in watchlist item: {missing}")
                else:
                    self.log_test(test_name, True, "Watchlist is empty")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_watchlist_remove_valid(self):
        """Test removing stock from watchlist"""
        test_name = "DELETE /api/watchlist/remove/{symbol} (valid)"
        
        try:
            response = self.make_request("DELETE", "/watchlist/remove/MSFT")
            
            if response.status_code == 200:
                data = response.json()
                if data.get("symbol") == "MSFT":
                    self.log_test(test_name, True, "Removed MSFT from watchlist", data)
                else:
                    self.log_test(test_name, False, f"Symbol mismatch in response: {data}")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_watchlist_remove_not_found(self):
        """Test removing stock not in watchlist"""
        test_name = "DELETE /api/watchlist/remove/{symbol} (not found)"
        
        try:
            response = self.make_request("DELETE", "/watchlist/remove/TSLA")
            
            if response.status_code == 404:
                self.log_test(test_name, True, "Correctly returned 404 for stock not in watchlist")
            else:
                self.log_test(test_name, False, f"Expected 404, got {response.status_code}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def test_dashboard(self):
        """Test dashboard data aggregation"""
        test_name = "GET /api/dashboard"
        
        try:
            response = self.make_request("GET", "/dashboard")
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["portfolio_value", "cash_balance", "total_assets", "watchlist", "top_gainers", "top_losers"]
                if all(field in data for field in required_fields):
                    self.log_test(test_name, True, 
                                f"Dashboard data: ${data['total_assets']} total assets, {len(data['watchlist'])} watchlist items, {len(data['top_gainers'])} gainers", 
                                data)
                else:
                    missing = [f for f in required_fields if f not in data]
                    self.log_test(test_name, False, f"Missing fields: {missing}")
            else:
                error_msg = response.json().get("detail", "Unknown error") if response.content else "No response content"
                self.log_test(test_name, False, f"Status {response.status_code}: {error_msg}")
                
        except Exception as e:
            self.log_test(test_name, False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run comprehensive test suite"""
        print(f"🚀 Starting comprehensive backend API testing for Stock Trading Platform")
        print(f"📍 Base URL: {self.base_url}")
        print("=" * 80)
        
        # Authentication Tests
        print("\n🔐 AUTHENTICATION TESTS")
        self.test_auth_signup()
        time.sleep(1)
        self.test_auth_signup_duplicate()
        time.sleep(1)
        self.test_auth_login_valid()
        time.sleep(1)
        self.test_auth_login_invalid()
        time.sleep(1)
        self.test_auth_me_valid()
        time.sleep(1)
        self.test_auth_me_invalid()
        
        # Stock Tests
        print("\n📈 STOCK TESTS")
        self.test_stocks_get_all()
        time.sleep(1)
        self.test_stocks_search()
        time.sleep(1)
        self.test_stock_detail_valid()
        time.sleep(1)
        self.test_stock_detail_invalid()
        
        # Portfolio Tests
        print("\n💼 PORTFOLIO TESTS")
        self.test_portfolio_empty()
        
        # Transaction Tests
        print("\n💰 TRANSACTION TESTS")
        self.test_buy_stock_valid()
        time.sleep(1)
        self.test_buy_stock_insufficient_funds()
        time.sleep(1)
        self.test_buy_stock_invalid()
        time.sleep(1)
        self.test_portfolio_with_holdings()
        time.sleep(1)
        self.test_sell_stock_valid()
        time.sleep(1)
        self.test_sell_stock_insufficient_shares()
        time.sleep(1)
        self.test_sell_stock_no_holdings()
        time.sleep(1)
        self.test_transaction_history()
        
        # Watchlist Tests
        print("\n👀 WATCHLIST TESTS")
        self.test_watchlist_empty()
        time.sleep(1)
        self.test_watchlist_add_valid()
        time.sleep(1)
        self.test_watchlist_add_duplicate()
        time.sleep(1)
        self.test_watchlist_add_invalid()
        time.sleep(1)
        self.test_watchlist_with_items()
        time.sleep(1)
        self.test_watchlist_remove_valid()
        time.sleep(1)
        self.test_watchlist_remove_not_found()
        
        # Dashboard Tests
        print("\n📊 DASHBOARD TESTS")
        self.test_dashboard()
        
        # Summary
        print("\n" + "=" * 80)
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"📋 TEST SUMMARY")
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print(f"\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  • {result['test']}: {result['details']}")
        
        print(f"\n🎯 Authentication Token: {'✅ Valid' if self.auth_token else '❌ None'}")
        if self.user_data:
            print(f"👤 Test User: {self.user_data.get('name')} ({self.user_data.get('email')})")
            print(f"💰 Cash Balance: ${self.user_data.get('cash_balance', 0)}")

if __name__ == "__main__":
    tester = StockTradingAPITester()
    tester.run_all_tests()