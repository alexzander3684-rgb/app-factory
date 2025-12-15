from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import OpenAI
import stripe, os, time

app = FastAPI()

# ENV VARS (set in Railway)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")

client = OpenAI(api_key=OPENAI_API_KEY)
if STRIPE_SECRET_KEY:
    stripe.api_key = STRIPE_SECRET_KEY

# simple in-memory rate limit (upgrade later)
USAGE = {}

FREE_LIMIT = 3

class GenerateReq(BaseModel):
    user_id: str
    prompt: str
    system_prompt: str
    paid: bool = False

@app.post("/generate")
def generate(req: GenerateReq):
    now = int(time.time())
    user = USAGE.get(req.user_id, {"count": 0, "ts": now})

    if not req.paid and user["count"] >= FREE_LIMIT:
        raise HTTPException(status_code=402, detail="Free limit reached")

    res = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": req.system_prompt},
            {"role": "user", "content": req.prompt}
        ]
    )

    user["count"] += 1
    USAGE[req.user_id] = user

    return {"result": res.choices[0].message.content}
