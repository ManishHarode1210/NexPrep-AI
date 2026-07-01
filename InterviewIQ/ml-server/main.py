from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import torch
# pyrefly: ignore [missing-import]
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import os

app = FastAPI(title="InterviewIQ ML Server")

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'saved_model')

# We load the model lazily when the first request comes, or ideally on startup
model = None
tokenizer = None
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

@app.on_event("startup")
def load_model():
    global model, tokenizer
    if os.path.exists(MODEL_PATH):
        print(f"Loading model from {MODEL_PATH}")
        tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
        model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
        model.to(device)
        model.eval()
    else:
        print("Model not found. Please train it first.")

class ScoreRequest(BaseModel):
    question: str 
    answer: str

class ScoreResponse(BaseModel):
    score: float
    label: str

def get_label_from_score(score: float) -> str:
    if score >= 85:
        return "excellent"
    elif score >= 60:
        return "good"
    elif score >= 40:
        return "average"
    else:
        return "poor"

@app.post("/model/score", response_model=ScoreResponse)
async def score_answer(request: ScoreRequest):
    if model is None or tokenizer is None:
        raise HTTPException(status_code=503, detail="Model is not loaded. Please train it first.")
        
    try:
        inputs = tokenizer(
            text=request.question,
            text_pair=request.answer,
            add_special_tokens=True,
            max_length=256,
            return_token_type_ids=True,
            padding='max_length',
            truncation=True,
            return_attention_mask=True,
            return_tensors='pt',
        )

        input_ids = inputs['input_ids'].to(device)
        attention_mask = inputs['attention_mask'].to(device)
        token_type_ids = inputs['token_type_ids'].to(device)

        with torch.no_grad():
            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                token_type_ids=token_type_ids
            )
            
            # The model outputs a continuous value between 0 and 1
            prediction = outputs.logits.squeeze().item()
            
            # Convert back to 0-100 scale
            final_score = max(0, min(100, prediction * 100))
            label = get_label_from_score(final_score)
            
            return ScoreResponse(score=round(final_score, 2), label=label)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
