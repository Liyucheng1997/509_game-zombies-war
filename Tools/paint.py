"""Runs the local Z-Image Turbo model (optionally steered by a control image). Input: a json list of jobs
{prompt, out, w, h, seed, control?, scale?, steps?}. Uses the environment of the 111 image project; nothing leaves this machine."""
import os, sys, json, time
os.environ['HF_HUB_OFFLINE'] = '1'; import torch
from PIL import Image
M = 'F:/我的编程项目/111_AI生图/models/'
from diffusers import ZImagePipeline, ZImageControlNetModel, ZImageControlNetPipeline
jobs = json.load(open(sys.argv[1], encoding='utf8')); jobs = [j for j in jobs if not os.path.exists(j['out']) or j.get('force')]
if not jobs: print('nothing to paint'); sys.exit()
t = time.time(); pipe = ZImagePipeline.from_pretrained(M + 'Z-Image-Turbo', torch_dtype=torch.bfloat16); pipe.transformer.enable_layerwise_casting(storage_dtype=torch.float8_e4m3fn, compute_dtype=torch.bfloat16); pipe.enable_model_cpu_offload(); print('loaded %.0fs' % (time.time() - t), flush=True); cp = None
def ctl():
    global cp
    if cp: return cp
    cn = ZImageControlNetModel.from_pretrained(M + 'controlnet/Z-Image-Turbo-ControlNet-Union-2.1-lite-2602', torch_dtype=torch.bfloat16); own = [m for _, m in cn.named_children()]; st = {'on': False}; tr = pipe.transformer
    def mv(d): [m.to(d) for m in own]; st['on'] = d != 'cpu'; d == 'cpu' and torch.cuda.empty_cache()
    def pre(_m, _a):
        h = getattr(tr, '_hf_hook', None)
        if h is not None and hasattr(h, 'pre_forward'): h.pre_forward(tr)
        if not st['on']: mv('cuda')
    cn.register_forward_pre_hook(pre); cp = (ZImageControlNetPipeline(**pipe.components, controlnet=cn), mv); return cp
for j in jobs:
    t = time.time(); steps = j.get('steps', 9); kw = dict(prompt=j['prompt'], width=j['w'], height=j['h'], num_inference_steps=steps, guidance_scale=0.0, generator=torch.Generator('cuda').manual_seed(j.get('seed', 1))); p = pipe
    if j.get('control'):
        p, mv = ctl(); kw.update(control_image=Image.open(j['control']).convert('RGB').resize((j['w'], j['h']), Image.LANCZOS), controlnet_conditioning_scale=j.get('scale', .8))
        def cb(_p, i, _t, k): (i + 1 >= steps) and mv('cpu'); return k
        kw['callback_on_step_end'] = cb
    im = p(**kw).images[0]; os.makedirs(os.path.dirname(j['out']), exist_ok=True); im.save(j['out']); print('%.0fs %s' % (time.time() - t, j['out']), flush=True)
