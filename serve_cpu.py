"""Loopback OpenAI Chat Completions transport, without policy or task logic."""
import argparse,hashlib,json,time,uuid
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer
p=argparse.ArgumentParser()
p.add_argument('--model-path',type=Path,default=Path('../models/tmax'))
p.add_argument('--model-id',default='tmax-local')
p.add_argument('--port',type=int,default=18792)
p.add_argument('--new-tokens',type=int,default=384)
p.add_argument('--context',type=int,default=8192)
p.add_argument('--log',type=Path,default=Path('endpoint.jsonl'))
a=p.parse_args()
torch.set_num_threads(4);torch.set_num_interop_threads(1)
t=AutoTokenizer.from_pretrained(a.model_path,local_files_only=True,trust_remote_code=False)
m=AutoModelForCausalLM.from_pretrained(a.model_path,local_files_only=True,trust_remote_code=False,dtype=torch.bfloat16).eval()
# Respect both the checkpoint generation EOS and the tokenizer's chat EOS.
# Some checkpoints declare different tokens for end-of-text and end-of-turn.
eos_ids=[]
for declared in (m.generation_config.eos_token_id,t.eos_token_id):
 for token in (declared if isinstance(declared,(list,tuple)) else [declared]):
  if token is not None and token not in eos_ids:eos_ids.append(token)
class Server(BaseHTTPRequestHandler):
 def result(self,status,value):
  b=json.dumps(value).encode()
  self.send_response(status);self.send_header('Content-Type','application/json')
  self.send_header('Content-Length',str(len(b)));self.end_headers()
  try:self.wfile.write(b)
  except (BrokenPipeError,ConnectionResetError):pass
 def do_GET(self):
  if self.path in ('/health','/v1/models'):self.result(200,{'object':'list','data':[{'id':a.model_id,'object':'model'}]})
  else:self.result(404,{'error':{'message':'not found'}})
 def do_POST(self):
  if self.path!='/v1/chat/completions':return self.result(404,{'error':{'message':'not found'}})
  try:
   size=int(self.headers.get('Content-Length',0))
   if not 0<size<=524288:raise ValueError('invalid request size')
   q=json.loads(self.rfile.read(size))
   if q.get('model')!=a.model_id:raise ValueError('model not hosted here')
   if q.get('tools') or q.get('stream') or q.get('stop') or q.get('n',1)!=1:raise ValueError('unsupported non-default API option')
   if q.get('temperature',0) not in (0,None):raise ValueError('CPU transport configured for greedy decoding')
   h=q['messages']
   if not h or any(row['role'] not in ('system','user','assistant') or not isinstance(row['content'],str) for row in h):
    raise ValueError('expected plain-text chat messages')
   h=[{'role':row['role'],'content':row['content']} for row in h]
   n=q.get('max_completion_tokens') or q.get('max_tokens') or a.new_tokens
   if type(n)!=int or n<1:raise ValueError('invalid generation cap')
   cap=min(n,a.new_tokens)
   x=t.apply_chat_template(h,tokenize=True,add_generation_prompt=True,return_tensors='pt',enable_thinking=False)
   if not isinstance(x,torch.Tensor):x=x['input_ids']
   count=int(x.shape[1])
   if count+cap>a.context:raise ValueError('context exceeds declared transport limit; no truncation')
  except (TypeError,ValueError,KeyError,AttributeError) as e:
   print('request rejected:',str(e),flush=True)
   return self.result(400,{'error':{'message':str(e),'type':'invalid_request_error'}})
  start=time.perf_counter()
  with torch.inference_mode():
   z=m.generate(input_ids=x,attention_mask=torch.ones_like(x),max_new_tokens=cap,do_sample=False,pad_token_id=t.eos_token_id,eos_token_id=eos_ids or None)
  out=z[0,count:];new=int(out.numel());seconds=time.perf_counter()-start
  raw=t.decode(out,skip_special_tokens=True)
  stopped=bool(new and int(out[-1]) in eos_ids)
  finish='stop' if stopped or new<cap else 'length'
  ident='chatcmpl-'+uuid.uuid4().hex
  log={'id':ident,'model':a.model_id,'settings':{'cap':cap,'context':a.context,'temperature':0,'thinking':False},'request_options':sorted(q),
       'seconds':round(seconds,4),'input_tokens':count,'output_tokens':new,'finish_reason':finish,
       'declared_eos_ids':eos_ids,'last_token_id':int(out[-1]) if new else None,
       'messages':h,'response':raw}
  with a.log.open('a') as fd:fd.write(json.dumps(log)+'\n')
  self.result(200,{'id':ident,'object':'chat.completion','created':int(time.time()),'model':a.model_id,
    'choices':[{'index':0,'message':{'role':'assistant','content':raw},'finish_reason':finish}],
    'usage':{'prompt_tokens':count,'completion_tokens':new,'total_tokens':count+new}})
print(f'LOOPBACK READY {a.port} {a.model_id}',flush=True)
HTTPServer(('127.0.0.1',a.port),Server).serve_forever()
