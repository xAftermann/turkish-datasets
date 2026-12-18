#!/usr/bin/env python3
"""Small DPO smoke test (LoRA) on the subset. (xafterman · woldan · xaeonn · wno91x)

  pip install torch transformers trl peft datasets accelerate   (torch: ROCm build for AMD)
  python subset.py
  python dpotest.py [model]

Default model: Qwen/Qwen2.5-0.5B-Instruct (Apache-2.0). Check the licence of any other base model before use.
This is a test of the pipeline and of whether the loss/accuracy moves, not a way to get a good model.
"""
import json
import os
import sys

import torch
from datasets import Dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import DPOConfig, DPOTrainer

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = sys.argv[1] if len(sys.argv) > 1 else "Qwen/Qwen2.5-0.5B-Instruct"


def load(name):
    rows = [json.loads(l) for l in open(os.path.join(HERE, name), encoding="utf-8") if l.strip()]
    return Dataset.from_list([{"prompt": [{"role": "user", "content": x["prompt"]}],
                               "chosen": [{"role": "assistant", "content": x["chosen"]}],
                               "rejected": [{"role": "assistant", "content": x["rejected"]}]} for x in rows])


def main():
    print("device available:", torch.cuda.is_available(), torch.version.hip or torch.version.cuda)
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16)
    cfg = DPOConfig(output_dir=os.path.join(HERE, "out"), num_train_epochs=1, per_device_train_batch_size=4, gradient_accumulation_steps=4,
                    learning_rate=5e-5, beta=0.1, max_length=512, bf16=True, logging_steps=5, eval_strategy="steps", eval_steps=25,
                    per_device_eval_batch_size=4, save_strategy="no", report_to="none", gradient_checkpointing=True)
    lora = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM")
    tr = DPOTrainer(model=model, args=cfg, train_dataset=load("train.jsonl"), eval_dataset=load("eval.jsonl"), processing_class=tok, peft_config=lora)
    tr.train()
    print(tr.evaluate())


if __name__ == "__main__":
    main()
