import requests
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("indiaquant")

BASE_URL = "http://127.0.0.1:8000"


@mcp.tool()
def get_live_price(symbol: str):
    return requests.get(f"{BASE_URL}/get_live_price/{symbol}").json()


@mcp.tool()
def generate_signal(symbol: str):
    return requests.get(f"{BASE_URL}/generate_signal/{symbol}").json()


@mcp.tool()
def analyze_sentiment(symbol: str):
    return requests.get(f"{BASE_URL}/analyze_sentiment/{symbol}").json()


@mcp.tool()
def scan_market():
    return requests.get(f"{BASE_URL}/scan_market").json()


@mcp.tool()
def get_sector_heatmap():
    return requests.get(f"{BASE_URL}/sector_heatmap").json()


@mcp.tool()
def detect_unusual_activity(symbol: str):
    return requests.get(f"{BASE_URL}/detect_unusual_activity/{symbol}").json()


@mcp.tool()
def get_options_chain(symbol: str):
    return requests.get(f"{BASE_URL}/get_options_chain/{symbol}").json()


@mcp.tool()
def get_portfolio_pnl():
    return requests.get(f"{BASE_URL}/get_portfolio_pnl").json()


@mcp.tool()
def place_virtual_trade(symbol: str, quantity: int):
    return requests.post(
        f"{BASE_URL}/place_virtual_trade",
        params={"symbol": symbol, "quantity": quantity}
    ).json()


@mcp.tool()
def calculate_greeks(S: float, K: float, T: float, r: float, sigma: float):
    return requests.get(
        f"{BASE_URL}/calculate_greeks",
        params={"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
    ).json()


if __name__ == "__main__":
    mcp.run(transport="stdio")