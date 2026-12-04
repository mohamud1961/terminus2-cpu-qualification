#!/usr/bin/env python3
"""Replay a public fixture prompt and examine declared end-token behavior."""
import json
import time
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

torch.set_num_threads(4)
torch.set_num_interop_threads(1)
weights = Path('.models/tmax')
sample = json.loads(Path('diagnostics/first-native-prompt.json').read_text())
tokenizer = AutoTokenizer.from_pretrained(weights, local_files_only=True, trust_remote_code=False)
model = AutoModelForCausalLM.from_pretrained(weights, local_files_only=True, trust_remote_code=False,
                                             dtype=torch.bfloat16).eval()
inputs = tokenizer.apply_chat_template(sample['messages'], tokenize=True, add_generation_prompt=True,
                                       return_tensors='pt', enable_thinking=False)
if not isinstance(inputs, torch.Tensor):
    inputs = inputs['input_ids']
num_input = int(inputs.shape[1])
generation_eos = model.generation_config.eos_token_id
generation_ids = [generation_eos] if isinstance(generation_eos, int) else list(generation_eos or [])
tokenizer_eos = tokenizer.eos_token_id

def generate(extra):
    start=time.perf_counter()
    with torch.inference_mode():
        output=model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs), max_new_tokens=384,
                              do_sample=False, pad_token_id=tokenizer.eos_token_id, **extra)
    return output[0,num_input:].tolist(),round(time.perf_counter()-start,4)

baseline, elapsed = generate({})
positions=[i for i, value in enumerate(baseline) if value==tokenizer_eos]
report={'input_tokens':num_input,'recorded_input_tokens':sample['recorded_input_tokens'],
        'generation_eos_ids':generation_ids,'generation_eos_tokens':tokenizer.convert_ids_to_tokens(generation_ids),
        'tokenizer_eos_id':tokenizer_eos,'tokenizer_eos_token':tokenizer.convert_ids_to_tokens(tokenizer_eos),
        'baseline_tokens':len(baseline),'baseline_seconds':elapsed,'baseline_token_ids':baseline,
        'tokenizer_eos_positions':positions,'baseline_response':tokenizer.decode(baseline,skip_special_tokens=True)}
if positions and tokenizer_eos not in generation_ids:
    fixed, fixed_seconds = generate({'eos_token_id':list(dict.fromkeys(generation_ids+[tokenizer_eos]))})
    report['declared_eos_replay']={'tokens':len(fixed),'seconds':fixed_seconds,'ids':fixed,
       'ended_on_tokenizer_eos':bool(fixed and fixed[-1]==tokenizer_eos),
       'identical_prefix_through_first_eos':fixed==baseline[:positions[0]+1],
       'response':tokenizer.decode(fixed,skip_special_tokens=True)}
Path('reports').mkdir(exist_ok=True)
Path('reports/eos-diagnostic.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('baseline_token_ids','baseline_response','declared_eos_replay')},indent=2))
if 'declared_eos_replay' in report:
 print(json.dumps({k:v for k,v in report['declared_eos_replay'].items() if k not in ('ids','response')},indent=2))
