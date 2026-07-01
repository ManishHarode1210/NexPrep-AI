import torch
# pyrefly: ignore [missing-import]
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import os

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'saved_model')

def get_label_from_score(score: float) -> str:
    if score >= 85:
        return "excellent"
    elif score >= 60:
        return "good"
    elif score >= 40:
        return "average"
    else:
        return "poor"

def test_model():
    if not os.path.exists(MODEL_PATH):
        print(f"Model not found at {MODEL_PATH}. Is it still training?")
        return

    print("Loading custom InterviewIQ model...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device) 
    model.eval()

    print("\n--- Model Loaded Successfully ---\n")
    
    question = "What is the difference between a list and a tuple in Python?"
    answer = "Lists are mutable and use square brackets, while tuples are immutable and use parentheses."
    
    print(f"Question: {question}")
    print(f"Candidate Answer: {answer}")
    
    inputs = tokenizer(
        text=question,
        text_pair=answer,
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
        
        prediction = outputs.logits.squeeze().item()
        final_score = max(0, min(100, prediction * 100))
        label = get_label_from_score(final_score)
        
        print(f"\n[InterviewIQ AI Score]: {final_score:.2f} / 100")
        print(f"[Quality Label]: {label.upper()}")

if __name__ == "__main__":
    test_model()
