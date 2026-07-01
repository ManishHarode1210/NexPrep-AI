import torch
from torch.utils.data import Dataset, DataLoader
# pyrefly: ignore [missing-import]
from transformers import AutoTokenizer, AutoModelForSequenceClassification, get_linear_schedule_with_warmup
from torch.optim import AdamW
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from tqdm import tqdm
import os

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MAX_LEN = 256
BATCH_SIZE = 16
EPOCHS = 3
LEARNING_RATE = 2e-5

class InterviewDataset(Dataset):
    def __init__(self, questions, answers, scores, tokenizer, max_len):
        self.questions = questions
        self.answers = answers
        self.scores = scores
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.questions)

    def __getitem__(self, item):
        question = str(self.questions[item])
        answer = str(self.answers[item])
        score = float(self.scores[item])

        # We normalize the score from 0-100 to 0-1 for regression
        normalized_score = score / 100.0

        encoding = self.tokenizer(
            text=question,
            text_pair=answer,
            add_special_tokens=True,
            max_length=self.max_len,
            return_token_type_ids=True,
            padding='max_length',
            truncation=True,
            return_attention_mask=True,
            return_tensors='pt',
        )

        return {
            'input_ids': encoding['input_ids'].flatten(),
            'attention_mask': encoding['attention_mask'].flatten(),
            'token_type_ids': encoding['token_type_ids'].flatten(),
            'labels': torch.tensor(normalized_score, dtype=torch.float)
        }

def train_model():
    data_path = os.path.join(os.path.dirname(__file__), 'train_data.csv')
    if not os.path.exists(data_path):
        print(f"Data file not found: {data_path}")
        return

    df = pd.read_csv(data_path)
    
    # Train test split
    df_train, df_val = train_test_split(df, test_size=0.2, random_state=42)

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    
    # num_labels=1 sets up the model for regression (MSE Loss)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=1)

    train_dataset = InterviewDataset(
        questions=df_train.question.to_numpy(),
        answers=df_train.answer.to_numpy(),
        scores=df_train.score.to_numpy(),
        tokenizer=tokenizer,
        max_len=MAX_LEN
    )
    val_dataset = InterviewDataset(
        questions=df_val.question.to_numpy(),
        answers=df_val.answer.to_numpy(),
        scores=df_val.score.to_numpy(),
        tokenizer=tokenizer,
        max_len=MAX_LEN
    )

    train_data_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
    val_data_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    model = model.to(device)

    optimizer = AdamW(model.parameters(), lr=LEARNING_RATE)
    total_steps = len(train_data_loader) * EPOCHS
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=0,
        num_training_steps=total_steps
    )

    for epoch in range(EPOCHS):
        print(f"Epoch {epoch + 1}/{EPOCHS}")
        print("-" * 10)

        model.train()
        train_losses = []
        for d in tqdm(train_data_loader, desc="Training"):
            input_ids = d["input_ids"].to(device)
            attention_mask = d["attention_mask"].to(device)
            token_type_ids = d["token_type_ids"].to(device)
            labels = d["labels"].to(device)

            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                token_type_ids=token_type_ids,
                labels=labels
            )

            loss = outputs.loss
            train_losses.append(loss.item())

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            scheduler.step()
            optimizer.zero_grad()

        avg_train_loss = np.mean(train_losses)
        print(f"Train loss {avg_train_loss}")

        model.eval()
        val_losses = []
        with torch.no_grad():
            for d in val_data_loader:
                input_ids = d["input_ids"].to(device)
                attention_mask = d["attention_mask"].to(device)
                token_type_ids = d["token_type_ids"].to(device)
                labels = d["labels"].to(device)

                outputs = model(
                    input_ids=input_ids,
                    attention_mask=attention_mask,
                    token_type_ids=token_type_ids,
                    labels=labels
                )

                loss = outputs.loss
                val_losses.append(loss.item())
        
        avg_val_loss = np.mean(val_losses)
        print(f"Val loss {avg_val_loss}")

    # Save the model
    save_path = os.path.join(os.path.dirname(__file__), 'saved_model')
    model.save_pretrained(save_path)
    tokenizer.save_pretrained(save_path)
    print(f"Model saved to {save_path}")

if __name__ == "__main__":
    train_model()
