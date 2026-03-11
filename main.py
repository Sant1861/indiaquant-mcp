

from fastapi import FastAPI
import yfinance as yf
import requests
import math
from scipy.stats import norm

app = FastAPI()

# ---------- Probability Calculation ----------

def calculate_probability(stock):

    data = yf.download(stock, period="1y")

    if data.empty:
        return {"error": "No stock data found"}

    close_prices = data["Close"].squeeze()

    returns = close_prices.pct_change().dropna()

    up_prob = (returns > 0.02).sum() / len(returns)
    down_prob = (returns < -0.02).sum() / len(returns)

    last_price = float(close_prices.iloc[-1])

    return {
        "stock": stock,
        "current_price": last_price,
        "probability_up_2%": float(up_prob),
        "probability_down_2%": float(down_prob)
    }


@app.get("/probability/{stock}")
def get_probability(stock: str):
    return calculate_probability(stock)


# ---------- Live Price Tool ----------

@app.get("/get_live_price/{symbol}")
def get_live_price(symbol: str):

    ticker = yf.Ticker(symbol)

    # get last 2 days so we can calculate change
    data = ticker.history(period="2d")

    if data.empty:
        return {"error": "No data"}

    price = float(data["Close"].iloc[-1])
    volume = int(data["Volume"].iloc[-1])

    # calculate percentage change safely
    if len(data) > 1:
        change = ((data["Close"].iloc[-1] - data["Close"].iloc[-2]) / data["Close"].iloc[-2]) * 100
    else:
        change = 0

    return {
        "symbol": symbol,
        "price": price,
        "change_percent": round(float(change), 2),
        "volume": volume
    }

@app.get("/get_options_chain/{symbol}")
def get_options_chain(symbol: str):

    ticker = yf.Ticker(symbol)

    expiries = ticker.options

    if not expiries:
        return {"error": "No options data"}

    expiry = expiries[0]

    opt = ticker.option_chain(expiry)

    calls = opt.calls[['strike','openInterest','volume','lastPrice']].head(10).to_dict(orient="records")
    puts = opt.puts[['strike','openInterest','volume','lastPrice']].head(10).to_dict(orient="records")

    return {
        "symbol": symbol,
        "expiry": expiry,
        "calls": calls,
        "puts": puts
    }


@app.get("/analyze_sentiment/{symbol}")
def analyze_sentiment(symbol: str):

    api_key = "YOUR_NEWSAPI_KEY"

    url = f"https://newsapi.org/v2/everything?q={symbol}&apiKey={api_key}"

    response = requests.get(url)

    data = response.json()

    articles = data.get("articles", [])[:5]

    headlines = [a["title"] for a in articles]

    positive_words = ["growth","profit","gain","rise","upgrade","beat"]
    negative_words = ["loss","drop","fall","downgrade","risk"]

    score = 0

    for h in headlines:
        text = h.lower()

        for w in positive_words:
            if w in text:
                score += 1

        for w in negative_words:
            if w in text:
                score -= 1

    signal = "HOLD"

    if score > 1:
        signal = "BUY"
    elif score < -1:
        signal = "SELL"

    return {
        "symbol": symbol,
        "sentiment_score": score,
        "signal": signal,
        "headlines": headlines
    }


@app.get("/generate_signal/{symbol}")
def generate_signal(symbol: str):

    data = yf.download(symbol, period="6mo")

    if data.empty:
        return {"error": "No data"}

    close = data["Close"].squeeze()

    # RSI
    delta = close.diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(14).mean()
    avg_loss = loss.rolling(14).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))

    # MACD
    ema12 = close.ewm(span=12).mean()
    ema26 = close.ewm(span=26).mean()

    macd = ema12 - ema26

    # Bollinger Bands
    sma20 = close.rolling(20).mean()
    std20 = close.rolling(20).std()

    upper = sma20 + (2 * std20)
    lower = sma20 - (2 * std20)

    last_price = float(close.iloc[-1])
    last_rsi = float(rsi.iloc[-1])
    last_macd = float(macd.iloc[-1])
    last_upper = float(upper.iloc[-1])
    last_lower = float(lower.iloc[-1])

    score = 0

    if last_rsi < 30:
        score += 40
    elif last_rsi > 70:
        score -= 40

    if last_macd > 0:
        score += 30
    else:
        score -= 30

    if last_price < last_lower:
        score += 30
    elif last_price > last_upper:
        score -= 30

    if score > 30:
        signal = "BUY"
    elif score < -30:
        signal = "SELL"
    else:
        signal = "HOLD"

    confidence = min(abs(score), 100)

    return {
        "symbol": symbol,
        "signal": signal,
        "confidence": confidence,
        "rsi": round(last_rsi,2),
        "price": round(last_price,2)
    }

    

@app.get("/calculate_greeks")
def calculate_greeks(S: float, K: float, T: float, r: float, sigma: float):

    d1 = (math.log(S/K) + (r + sigma**2/2)*T) / (sigma*math.sqrt(T))
    d2 = d1 - sigma*math.sqrt(T)

    delta = norm.cdf(d1)
    gamma = norm.pdf(d1)/(S*sigma*math.sqrt(T))
    theta = -(S*norm.pdf(d1)*sigma)/(2*math.sqrt(T)) - r*K*math.exp(-r*T)*norm.cdf(d2)
    vega = S*norm.pdf(d1)*math.sqrt(T)

    return {
        "delta": delta,
        "gamma": gamma,
        "theta": theta,
        "vega": vega
    }

@app.get("/scan_market")
def scan_market():

    symbols = [
        "RELIANCE.NS",
        "TCS.NS",
        "INFY.NS",
        "HDFCBANK.NS",
        "ICICIBANK.NS"
    ]

    results = []

    for s in symbols:

        ticker = yf.Ticker(s)
        data = ticker.history(period="2d")

        if len(data) < 2:
            continue

        change = ((data["Close"].iloc[-1] - data["Close"].iloc[-2]) / data["Close"].iloc[-2]) * 100

        results.append({
            "symbol": s,
            "change_percent": round(float(change), 2)
        })

    return results

@app.get("/detect_unusual_activity/{symbol}")
def detect_unusual_activity(symbol: str):

    ticker = yf.Ticker(symbol)

    expiries = ticker.options

    if not expiries:
        return {"error": "No options data"}

    expiry = expiries[0]

    chain = ticker.option_chain(expiry)

    calls = chain.calls
    puts = chain.puts

    unusual_calls = calls[calls["volume"] > calls["openInterest"]]
    unusual_puts = puts[puts["volume"] > puts["openInterest"]]

    return {
        "symbol": symbol,
        "expiry": expiry,
        "unusual_calls": unusual_calls[["strike","volume","openInterest"]].head(5).to_dict("records"),
        "unusual_puts": unusual_puts[["strike","volume","openInterest"]].head(5).to_dict("records")
    }

portfolio = {}

@app.get("/get_portfolio_pnl")
def get_portfolio_pnl():

    pnl = {}
    total_value = 0

    for symbol, qty in portfolio.items():

        ticker = yf.Ticker(symbol)
        data = ticker.history(period="1d")

        if data.empty:
            continue

        price = float(data["Close"].iloc[-1])
        value = price * qty

        pnl[symbol] = {
            "quantity": qty,
            "price": price,
            "value": value
        }

        total_value += value

    return {
        "positions": pnl,
        "total_portfolio_value": total_value
    }

@app.post("/portfolio/add")
def add_to_portfolio(symbol: str, quantity: int):

    if symbol in portfolio:
        portfolio[symbol] += quantity
    else:
        portfolio[symbol] = quantity

    return {
        "message": "Added to portfolio",
        "portfolio": portfolio
    }

@app.post("/place_virtual_trade")
def place_virtual_trade(symbol: str, quantity: int):

    ticker = yf.Ticker(symbol)
    data = ticker.history(period="1d")

    if data.empty:
        return {"error": "No data"}

    price = float(data["Close"].iloc[-1])

    trade_value = price * quantity

    return {
        "symbol": symbol,
        "price": price,
        "quantity": quantity,
        "trade_value": trade_value,
        "status": "SIMULATED"
    }

@app.get("/sector_heatmap")
def sector_heatmap():

    sectors = {
        "BANKING": ["HDFCBANK.NS","ICICIBANK.NS"],
        "IT": ["TCS.NS","INFY.NS"],
        "ENERGY": ["RELIANCE.NS"]
    }

    result = {}

    for sector, stocks in sectors.items():

        changes = []

        for s in stocks:

            ticker = yf.Ticker(s)
            data = ticker.history(period="2d")

            if len(data) < 2:
                continue

            change = ((data["Close"].iloc[-1] - data["Close"].iloc[-2]) /
                      data["Close"].iloc[-2]) * 100

            changes.append(change)

        if changes:
            result[sector] = round(sum(changes)/len(changes),2)

    return result