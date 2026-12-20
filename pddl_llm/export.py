"""Merge LoRA into a full HF model before external llama.cpp GGUF conversion."""
import argparse
def main():
    p=argparse.ArgumentParser();p.add_argument("--model",required=True);p.add_argument("--adapter",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    model=AutoModelForCausalLM.from_pretrained(a.model,torch_dtype=torch.float16,device_map={"":"cpu"},low_cpu_mem_usage=True)
    merged=PeftModel.from_pretrained(model,a.adapter).merge_and_unload(safe_merge=True)
    merged.save_pretrained(a.output,safe_serialization=True)
    AutoTokenizer.from_pretrained(a.adapter).save_pretrained(a.output)
if __name__=="__main__":main()
