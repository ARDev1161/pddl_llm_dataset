"""Evaluate strict JSON and normalized PDDL literal sets; never use gold in inference."""
import argparse,json,time,statistics,urllib.request
from collections import defaultdict
from pathlib import Path
from itertools import islice
from .core import read_jsonl,messages,parse_output,parse_goal
from .domains import DOMAINS,domain_for

def assess(row,raw):
    d=domain_for(row); objects=row["objects"]
    gold_status,gold=parse_output(json.dumps(row["output"]),d.predicates,objects)
    try: status,goal=parse_output(raw,d.predicates,objects)
    except (ValueError,TypeError,KeyError,RecursionError): return {"valid":0,"status_correct":0,"exact":0,"goal_exact":0,"ok_gold":int(gold_status=="ok"),"false_accept":0,"non_ok_gold":int(gold_status!="ok"),"tp":0,"fp":0,"fn":len(gold or [])}
    detail_ok=status!="clarify" or json.loads(raw)==row["output"]
    return {"valid":1,"asked":int(status=="clarify"),"status_correct":int(status==gold_status),"exact":int(detail_ok and (status,goal)==(gold_status,gold)),
            "goal_exact":int(gold_status=="ok" and goal==gold),"ok_gold":int(gold_status=="ok"),
            "false_accept":int(gold_status!="ok" and status=="ok"),"non_ok_gold":int(gold_status!="ok"),
            "tp":len((gold or set())&(goal or set())),"fp":len((goal or set())-(gold or set())),"fn":len((gold or set())-(goal or set()))}
def summarize(rows):
    n=len(rows); total=lambda k:sum(r[k] for r in rows)
    ratio=lambda a,b:a/b if b else None
    lat=sorted(r["latency_ms"] for r in rows)
    return dict(count=n,clarify_rate=sum(r.get("asked",0) for r in rows)/n,valid_output=ratio(total("valid"),n),unnecessary_clarify_on_ok=ratio(sum(r.get("asked",0)*r["ok_gold"] for r in rows),total("ok_gold")),status_accuracy=ratio(total("status_correct"),n),
        exact_accuracy=ratio(total("exact"),n),goal_exact_on_ok=ratio(total("goal_exact"),total("ok_gold")),
        false_accept_rate=ratio(total("false_accept"),total("non_ok_gold")),
        literal_precision=ratio(total("tp"),total("tp")+total("fp")),literal_recall=ratio(total("tp"),total("tp")+total("fn")),
        latency_median_ms=statistics.median(lat),latency_p95_ms=lat[min(n-1,int(.95*n))])
def hf_predictor(a):
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig
    tokenizer=AutoTokenizer.from_pretrained(a.adapter or a.model)
    kwargs={"device_map":"auto","torch_dtype":"auto"}
    if a.quant4:
        kwargs["quantization_config"]=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",bnb_4bit_compute_dtype=torch.bfloat16,bnb_4bit_use_double_quant=True)
    model=AutoModelForCausalLM.from_pretrained(a.model,**kwargs)
    if a.adapter:
        from peft import PeftModel
        model=PeftModel.from_pretrained(model,a.adapter)
    model.eval()
    def predict(row):
        text=tokenizer.apply_chat_template(messages(row),tokenize=False,add_generation_prompt=True,enable_thinking=False)
        inputs=tokenizer(text,return_tensors="pt",add_special_tokens=False).to(model.device)
        with torch.inference_mode():
            output=model.generate(**inputs,max_new_tokens=a.max_new_tokens,do_sample=False,pad_token_id=tokenizer.eos_token_id)
        return tokenizer.decode(output[0,inputs["input_ids"].shape[1]:],skip_special_tokens=True).strip()
    return predict
def http_predictor(a):
    def predict(row):
        payload={"model":a.model,"messages":messages(row),"temperature":0,"max_tokens":a.max_new_tokens,"chat_template_kwargs":{"enable_thinking":False}}
        req=urllib.request.Request(a.url.rstrip("/")+"/chat/completions",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=120) as f: data=json.load(f)
        return data["choices"][0]["message"]["content"]
    return predict
def group_scores(groups):
    from .augment import KINDS
    full=[g for g in groups.values() if set(g)==set(KINDS)]
    return dict(complete_groups=len(full),group_exact=sum(all(g.values()) for g in full)/len(full) if full else None)

def main():
    p=argparse.ArgumentParser();p.add_argument("--data",default="dataset/validation.jsonl");p.add_argument("--backend",choices=["oracle","hf","http","predictions"],required=True)
    p.add_argument("--model");p.add_argument("--adapter");p.add_argument("--quant4",action="store_true");p.add_argument("--url",default="http://localhost:8080/v1");p.add_argument("--predictions");p.add_argument("--limit",type=int);p.add_argument("--max-new-tokens",type=int,default=256);p.add_argument("--out",required=True);a=p.parse_args()
    if a.backend in ("hf","http") and not a.model: p.error("--model required")
    if a.backend=="predictions" and not a.predictions: p.error("--predictions required")
    if a.backend=="oracle": predict=lambda r:json.dumps(r["output"])
    elif a.backend=="hf": predict=hf_predictor(a)
    elif a.backend=="http": predict=http_predictor(a)
    else:
        preds={r["id"]:r["raw"] for r in read_jsonl(a.predictions)}
        predict=lambda r:preds[r["id"]]
    rows=read_jsonl(a.data); rows=islice(rows,a.limit) if a.limit else rows
    contrasts=defaultdict(dict)
    groups=defaultdict(list); out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    with (out/"predictions.jsonl").open("w",encoding="utf-8") as f:
        for row in rows:
            t=time.perf_counter(); raw=predict(row); latency=(time.perf_counter()-t)*1000
            result={**assess(row,raw),"latency_ms":latency}
            if "group" in row:
                contrasts[row["group"]][row["case"].split("_")[1]]=result["exact"]
            for key in ("overall","lang:"+row["lang"],"domain:"+row["domain"],"case:"+row["case"],"status:"+row["output"]["status"]): groups[key].append(result)
            f.write(json.dumps({"id":row["id"],"raw":raw,**result},ensure_ascii=False)+"\n")
    report={"backend":a.backend,"model":a.model,"adapter":a.adapter,"data":a.data,"metrics":{k:summarize(v) for k,v in sorted(groups.items())}}
    if contrasts:
        report["metrics"]["overall"].update(group_scores(contrasts))
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report["metrics"]["overall"],indent=2))
if __name__=="__main__":main()
