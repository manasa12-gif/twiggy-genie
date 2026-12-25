import os
import time
import httpx

BASE_URL = "https://twiggy-genie-api-gbql.onrender.com"
TOKEN = os.getenv("EVAL_TOKEN", "")

PROMPTS = [
    "Find veg restaurants in Hyderabad",
    "Show menu for R058",
    "Find South Indian restaurants in Bengaluru",
    "Show veg dishes under 250 in R058",
    "Add 1 masala dosa to my cart",
    "Show my cart",
    "Remove masala dosa from cart",
    "Preview my order",
    "Place my order",
    "Track my latest order",
    "Cancel my order",
    "Find restaurants open late night in Hyderabad",
    "Show spicy dishes under 300",
    "Recommend safe peanut-free dishes",
    "Compare two veg restaurants in Chennai",
    "Clear my cart",
    "Add 2 idli sambar to cart",
    "Update quantity to 1",
    "Find North Indian restaurants in Mumbai",
    "Show dessert options",
    "What is my current order status?",
    "Can I reorder my last meal?",
    "Find low-calorie veg meals",
    "Show restaurants with rating above 4.5",
    "Help me pick dinner under 400",
]


def main():
    headers = {"Authorization": f"Bearer {TOKEN}"}
    with httpx.Client(timeout=60.0) as client:
        passed = 0
        for i, prompt in enumerate(PROMPTS, 1):
            r = client.post(
                f"{BASE_URL}/chat",
                headers=headers,
                json={"message": prompt, "history": []},
            )
            # Retry up to 2 times if we hit the 15 RPM Free Tier limit
            retries = 0
            while r.status_code in (429, 500, 502, 503) and retries < 2:
                retries += 1
                print(f"   ...rate limit on #{i}, waiting 12s (retry {retries})...")
                time.sleep(12)
                r = client.post(
                    f"{BASE_URL}/chat",
                    headers=headers,
                    json={"message": prompt, "history": []},
                )

            ok = r.status_code == 200 and bool(r.json().get("reply"))
            tools = r.json().get("tool_calls", []) if r.status_code == 200 else []
            status = "PASS" if ok else f"FAIL ({r.status_code})"
            if ok:
                passed += 1
            print(f"{i:02d}. {status} | tools={tools} | {prompt}")
            time.sleep(5)  # stay under 15 requests/minute

        print(f"\nSummary: {passed}/{len(PROMPTS)} passed")


if __name__ == "__main__":
    main()