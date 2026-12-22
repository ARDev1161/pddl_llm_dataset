"""QLoRA with assistant-only loss; Transformers Trainer, no TRL dependency."""
import argparse,json
from pathlib import Path
from .core import read_jsonl,messages

def encode(tokenizer,row,max_length):
    prompt=tokenizer.apply_chat_template(messages(row),tokenize=False,add_generation_prompt=True,enable_thinking=False)
    ids=tokenizer(prompt,add_special_tokens=False)["input_ids"]
    answer=messages(row,True)[-1]["content"]
    target=tokenizer(answer,add_special_tokens=False)["input_ids"]+[tokenizer.eos_token_id]
    if len(ids)+len(target)>max_length: raise ValueError(f"{row['id']}: {len(ids)+len(target)} tokens exceeds {max_length}; increase context")
    return {"input_ids":ids+target,"labels":[-100]*len(ids)+target}
def main():
    p=argparse.ArgumentParser();p.add_argument("--config",required=True);p.add_argument("--data",default="dataset");p.add_argument("--output",required=True);p.add_argument("--limit",type=int);p.add_argument("--max-steps",type=int,default=-1);p.add_argument("--resume",default=None);p.add_argument("--fixed-budget",action="store_true");a=p.parse_args()
    if a.fixed_budget and a.max_steps<1: p.error("positive --max-steps required")
    from itertools import islice
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig,Trainer,TrainingArguments,set_seed
    from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training
    c=json.loads(Path(a.config).read_text()); set_seed(c["seed"])
    if not torch.cuda.is_available(): raise RuntimeError("CUDA GPU required for this QLoRA script")
    if not torch.cuda.is_bf16_supported(): raise RuntimeError("BF16 CUDA support required")
    tokenizer=AutoTokenizer.from_pretrained(c["model"])
    if tokenizer.pad_token_id is None: tokenizer.pad_token=tokenizer.eos_token
    quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.bfloat16)
    model=AutoModelForCausalLM.from_pretrained(c["model"],quantization_config=quant,torch_dtype=torch.bfloat16,device_map={"":0})
    model.config.use_cache=False
    ckpt=c.get("gradient_checkpointing",True)  # off is faster when short rows fit in memory
    model=prepare_model_for_kbit_training(model,use_gradient_checkpointing=ckpt,gradient_checkpointing_kwargs={"use_reentrant":False})
    model=get_peft_model(model,LoraConfig(r=c["rank"],lora_alpha=c["alpha"],lora_dropout=c["dropout"],bias="none",task_type="CAUSAL_LM",target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]))
    model.print_trainable_parameters()
    def load(split):
        rows=read_jsonl(Path(a.data)/f"{split}.jsonl")
        if a.limit: rows=islice(rows,a.limit)
        return [encode(tokenizer,row,c["max_length"]) for row in rows]
    def collate(items):
        size=max(len(x["input_ids"]) for x in items); size=(size+7)//8*8
        ids=[]; labels=[]; masks=[]
        for x in items:
            n=size-len(x["input_ids"]); ids.append(x["input_ids"]+[tokenizer.pad_token_id]*n)
            labels.append(x["labels"]+[-100]*n); masks.append([1]*len(x["input_ids"])+[0]*n)
        return {"input_ids":torch.tensor(ids),"labels":torch.tensor(labels),"attention_mask":torch.tensor(masks)}
    training=TrainingArguments(output_dir=a.output,per_device_train_batch_size=c["batch_size"],per_device_eval_batch_size=1,
        gradient_accumulation_steps=c["gradient_accumulation"],num_train_epochs=c["epochs"],learning_rate=c["learning_rate"],
        bf16=True,optim="paged_adamw_8bit",lr_scheduler_type="cosine",warmup_ratio=.03,max_grad_norm=1.0,
        logging_steps=10,eval_strategy="no" if a.fixed_budget else "epoch",
        save_strategy="no" if a.fixed_budget else "epoch",save_total_limit=2,load_best_model_at_end=not a.fixed_budget,
        metric_for_best_model="eval_loss",greater_is_better=False,gradient_checkpointing=ckpt,
        gradient_checkpointing_kwargs={"use_reentrant":False},report_to="none",seed=c["seed"],
        max_steps=a.max_steps,remove_unused_columns=False)
    trainer=Trainer(model=model,args=training,train_dataset=load("train"),eval_dataset=load("validation"),data_collator=collate)
    trainer.train(resume_from_checkpoint=a.resume)
    output=Path(a.output)/"adapter";trainer.save_model(str(output));tokenizer.save_pretrained(output)
    c.update(max_steps=a.max_steps,limit=a.limit,fixed_budget=a.fixed_budget)
    (output/"experiment.json").write_text(json.dumps(c,indent=2))
if __name__=="__main__":main()
